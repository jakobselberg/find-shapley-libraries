"""Schema for a single library entry in the survey.

Update the dataclass when adding new fields. Notebooks should import from
here rather than redefining columns inline.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class LibraryEntry:
    # --- Identity ---
    name: str
    primary_url: str  # canonical URL: GitHub repo if it has one, else homepage

    # --- Packaging ---
    package_registry: Optional[str] = None  # "pypi", "cran", "julia", "github-only", ...
    package_name: Optional[str] = None      # name on the registry (may differ from `name`)
    language: Optional[str] = None          # primary language

    # --- License & description ---
    license: Optional[str] = None
    description: Optional[str] = None

    # --- GitHub metadata (None if no GitHub repo) ---
    github_repo: Optional[str] = None       # "owner/repo"
    github_stars: Optional[int] = None
    github_forks: Optional[int] = None
    github_open_issues: Optional[int] = None
    github_subscribers: Optional[int] = None  # watchers
    github_created_at: Optional[str] = None   # ISO date
    github_pushed_at: Optional[str] = None    # last push
    github_archived: Optional[bool] = None

    # --- PyPI metadata (None if not on PyPI) ---
    pypi_first_release: Optional[str] = None
    pypi_last_release: Optional[str] = None
    pypi_release_count: Optional[int] = None
    pypi_current_version: Optional[str] = None

    # --- Discovery provenance ---
    discovered_via: list[str] = field(default_factory=list)  # source identifiers
    discovered_at: Optional[str] = None  # ISO date when this entry was created

    # --- Manual tagging (filled in downstream, not here) ---
    tags: list[str] = field(default_factory=list)
    notes: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "LibraryEntry":
        # Forward-compatible: ignore unknown keys instead of crashing
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})
