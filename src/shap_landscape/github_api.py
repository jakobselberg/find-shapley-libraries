"""GitHub REST API helpers for search and repo metadata.

We deliberately keep this thin: each function returns the raw response (as a
dict or list of dicts), so callers can save it to disk for auditability.
Higher-level transformation into LibraryEntry happens in the notebook.
"""

from __future__ import annotations

import os
import time
from typing import Optional

import requests

GITHUB_API = "https://api.github.com"


def _headers(token: Optional[str] = None) -> dict:
    token = token or os.environ.get("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _request(url: str, params: Optional[dict] = None, token: Optional[str] = None) -> dict:
    """GET with minimal retry on rate-limit / transient errors."""
    for attempt in range(3):
        resp = requests.get(url, headers=_headers(token), params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            # Try to honor X-RateLimit-Reset
            reset = int(resp.headers.get("X-RateLimit-Reset", "0"))
            wait = max(reset - int(time.time()), 5)
            print(f"  rate limited, sleeping {wait}s ...")
            time.sleep(min(wait, 120))
            continue
        if resp.status_code in (502, 503, 504):
            time.sleep(2 ** attempt)
            continue
        # Anything else, raise with context
        resp.raise_for_status()
    resp.raise_for_status()
    return {}


def search_repositories(
    query: str,
    *,
    min_stars: int = 0,
    max_results: int = 100,
    token: Optional[str] = None,
) -> list[dict]:
    """Search GitHub repos. Returns up to `max_results` items (capped at 1000 by GitHub).

    `query` is appended with `stars:>=N` if `min_stars > 0` to filter noise.
    Results are sorted by stars descending.
    """
    if min_stars > 0:
        query = f"{query} stars:>={min_stars}"

    items: list[dict] = []
    per_page = 100
    pages = (max_results + per_page - 1) // per_page

    for page in range(1, pages + 1):
        data = _request(
            f"{GITHUB_API}/search/repositories",
            params={
                "q": query,
                "sort": "stars",
                "order": "desc",
                "per_page": per_page,
                "page": page,
            },
            token=token,
        )
        page_items = data.get("items", [])
        items.extend(page_items)
        if len(page_items) < per_page:
            break

    return items[:max_results]


def get_repo(repo_full_name: str, token: Optional[str] = None) -> dict:
    """Fetch full repo metadata. `repo_full_name` is 'owner/repo'."""
    return _request(f"{GITHUB_API}/repos/{repo_full_name}", token=token)
