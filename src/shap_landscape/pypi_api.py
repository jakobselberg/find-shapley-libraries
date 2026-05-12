"""PyPI JSON API helper.

PyPI no longer offers a search API, but per-package metadata is available at
https://pypi.org/pypi/<name>/json with no authentication. We use it only for
enrichment of packages we already know about (from the seed list or from
GitHub search results that link to PyPI).
"""

from __future__ import annotations

from typing import Optional

import requests

PYPI_JSON = "https://pypi.org/pypi/{name}/json"


def get_package(name: str) -> Optional[dict]:
    """Return the full PyPI JSON blob for a package, or None if not found."""
    resp = requests.get(PYPI_JSON.format(name=name), timeout=30)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


def release_dates(pkg_json: dict) -> list[tuple[str, str]]:
    """Return a sorted list of (version, upload_iso_date) tuples.

    PyPI's `releases` dict maps version -> list of distribution files. We pick
    the earliest upload time across files for each version.
    """
    out: list[tuple[str, str]] = []
    for version, files in (pkg_json.get("releases") or {}).items():
        times = [f.get("upload_time_iso_8601") or f.get("upload_time") for f in files]
        times = [t for t in times if t]
        if times:
            out.append((version, min(times)))
    out.sort(key=lambda vt: vt[1])
    return out
