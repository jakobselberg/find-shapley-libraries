# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.2
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 01 — Aggregate
#
# Discover candidate Shapley-related libraries from multiple sources and enrich
# them with metadata. **No filtering or analysis happens here** — that's the
# job of downstream notebooks. The output of this notebook is a single
# consolidated CSV plus all the raw API responses that produced it.
#
# **Sources used in this version:**
# 1. Manual seed list (libraries explicitly named in the project description)
# 2. GitHub repository search (multiple queries)
# 3. GitHub repo metadata enrichment (for every entry with a known repo)
# 4. PyPI JSON enrichment (for every entry with a known PyPI name)
#
# **Sources deferred to later notebooks:**
# - CRAN / METACRAN search
# - Julia General registry
# - libraries.io cross-registry search
# - Awesome-list parsing (XAI, interpretable ML)
#
# The deferred sources are useful for completeness but the four above already
# cover the bulk of the production-grade Shapley library space.

# %% [markdown]
# ## Setup

# %%
import json
import os
from datetime import date

import pandas as pd
from dotenv import load_dotenv
from tqdm import tqdm

from shap_landscape import github_api, pypi_api, seed
from shap_landscape.paths import ENV_FILE, PROCESSED_DIR, PROJECT_ROOT, RAW_DIR
from shap_landscape.schema import LibraryEntry

load_dotenv(ENV_FILE)
TOKEN = os.environ.get("GITHUB_TOKEN")
if not TOKEN:
    print("WARNING: no GITHUB_TOKEN in .env — you'll hit the 60 req/hour limit.")

TODAY = date.today().isoformat()
RAW = RAW_DIR
PROCESSED = PROCESSED_DIR
RAW.mkdir(parents=True, exist_ok=True)
PROCESSED.mkdir(parents=True, exist_ok=True)

print(f"PROJECT   = {PROJECT_ROOT}")
print(f"TODAY     = {TODAY}")
print(f"RAW       = {RAW}")
print(f"PROCESSED = {PROCESSED}")

# %% [markdown]
# ## Step 1 — Manual seed list
#
# Bootstrap with libraries we already know about. Every entry here will be
# enriched with GitHub and PyPI metadata in later steps.

# %%
seed_entries = []
for s in seed.as_dicts():
    entry = LibraryEntry(
        name=s["name"],
        primary_url=f"https://github.com/{s['github_repo']}" if s["github_repo"] else "",
        github_repo=s["github_repo"],
        package_registry="pypi" if s["pypi_name"] else (
            "cran" if s["cran_name"] else None),
        package_name=s["pypi_name"] or s["cran_name"],
        language=s["language"],
        discovered_via=["seed"],
        discovered_at=TODAY,
    )
    seed_entries.append(entry)

print(f"Seed entries: {len(seed_entries)}")
for e in seed_entries:
    print(
        f"  - {e.name:20s}  {e.github_repo or '(no repo)':40s}  {e.package_registry or '-'}")

# %% [markdown]
# ## Step 2 — GitHub repository search
#
# Run multiple queries to surface candidates we don't know about. Save the raw
# search responses to `data/raw/`. We're casting a wide net here; filtering
# happens in notebook 02.
#
# We include `stars:>=5` to remove the very long tail of toy / dead repos.
# That threshold is intentionally low — the goal of this step is recall, not
# precision. We'd rather review a few hundred entries downstream than risk
# missing a real library.

# %%
SEARCH_QUERIES = [
    "shapley",
    "shap",
    "shapley value",
    "shapley values",
    "shapley interaction",
    "kernelshap",
    "treeshap",
    "shapley explainer",
]

MIN_STARS = 5
MAX_RESULTS_PER_QUERY = 200  # GitHub search caps at 1000 per query anyway

raw_search_results = {}  # query -> list of repo dicts

for q in tqdm(SEARCH_QUERIES, desc="GitHub search"):
    items = github_api.search_repositories(
        q, min_stars=MIN_STARS, max_results=MAX_RESULTS_PER_QUERY, token=TOKEN
    )
    raw_search_results[q] = items
    print(f"  {q!r:35s} -> {len(items)} repos")

# Save raw responses (one combined file keeps the raw directory tidy)
search_path = RAW / f"github_search_{TODAY}.json"
search_path.write_text(json.dumps(raw_search_results, indent=2))
print(f"\nSaved raw search results to {search_path}")

# %% [markdown]
# ## Step 3 — Build entries from search results
#
# Convert each unique repo into a `LibraryEntry`. Dedupe by `owner/repo` (a
# single repo may appear in multiple query results). We don't try to detect
# PyPI/CRAN packaging here — that's a separate enrichment step.

# %%
search_entries: dict[str, LibraryEntry] = {}

for query, items in raw_search_results.items():
    for item in items:
        full_name = item["full_name"]  # "owner/repo"
        if full_name in search_entries:
            # Already seen via another query — just record provenance
            existing = search_entries[full_name]
            tag = f"github_search:{query}"
            if tag not in existing.discovered_via:
                existing.discovered_via.append(tag)
            continue

        search_entries[full_name] = LibraryEntry(
            name=item["name"],
            primary_url=item["html_url"],
            github_repo=full_name,
            language=item.get("language"),
            description=item.get("description"),
            license=(item.get("license") or {}).get("spdx_id"),
            github_stars=item.get("stargazers_count"),
            github_forks=item.get("forks_count"),
            github_open_issues=item.get("open_issues_count"),
            github_subscribers=item.get("subscribers_count"),
            github_created_at=item.get("created_at"),
            github_pushed_at=item.get("pushed_at"),
            github_archived=item.get("archived"),
            discovered_via=[f"github_search:{query}"],
            discovered_at=TODAY,
        )

print(f"Unique repos from GitHub search: {len(search_entries)}")

# %% [markdown]
# ## Step 4 — Merge seed entries with search entries
#
# If a seed entry's repo also appeared in search results, merge them: the
# search response has richer metadata, but we want to preserve the seed
# provenance and any seed-only fields (PyPI/CRAN package name, etc.).

# %%
all_entries: dict[str, LibraryEntry] = dict(
    search_entries)  # keyed by github_repo

for seed_e in seed_entries:
    key = seed_e.github_repo
    if key and key in all_entries:
        # Merge: keep search entry as base, fold in seed-only fields
        existing = all_entries[key]
        if seed_e.package_registry and not existing.package_registry:
            existing.package_registry = seed_e.package_registry
        if seed_e.package_name and not existing.package_name:
            existing.package_name = seed_e.package_name
        if seed_e.language and not existing.language:
            existing.language = seed_e.language
        if "seed" not in existing.discovered_via:
            existing.discovered_via.insert(0, "seed")
    else:
        # Seed entry not in search results — add it directly. We'll need to
        # enrich it with GitHub metadata in the next step.
        repo_key = key or f"_seed_only/{seed_e.name}"
        all_entries[repo_key] = seed_e

print(f"Total entries after merge: {len(all_entries)}")

# Quick sanity check: did all named seeds make it through?
seed_names = {s["name"] for s in seed.as_dicts()}
present_names = {e.name for e in all_entries.values()}
missing = seed_names - present_names
if missing:
    print(f"WARNING: seed libraries missing from merged set: {missing}")
else:
    print("All seed libraries present.")

# %% [markdown]
# ## Step 5 — Enrich seed-only entries with GitHub repo metadata
#
# Search results already carry repo metadata. Seed entries that didn't appear
# in search (typically because their stars are below `MIN_STARS`, or the name
# is too generic) need a direct repo fetch.

# %%
to_enrich = [
    e for e in all_entries.values()
    if e.github_repo and e.github_stars is None
]
print(f"Entries needing GitHub enrichment: {len(to_enrich)}")

raw_repo_responses: dict[str, dict] = {}

for entry in tqdm(to_enrich, desc="GitHub enrich"):
    try:
        repo = github_api.get_repo(entry.github_repo, token=TOKEN)
    except Exception as exc:
        print(f"  failed for {entry.github_repo}: {exc}")
        continue
    raw_repo_responses[entry.github_repo] = repo
    entry.primary_url = entry.primary_url or repo.get("html_url", "")
    entry.language = entry.language or repo.get("language")
    entry.description = entry.description or repo.get("description")
    entry.license = entry.license or (repo.get("license") or {}).get("spdx_id")
    entry.github_stars = repo.get("stargazers_count")
    entry.github_forks = repo.get("forks_count")
    entry.github_open_issues = repo.get("open_issues_count")
    entry.github_subscribers = repo.get("subscribers_count")
    entry.github_created_at = repo.get("created_at")
    entry.github_pushed_at = repo.get("pushed_at")
    entry.github_archived = repo.get("archived")

# Save raw repo responses
if raw_repo_responses:
    repo_path = RAW / f"github_repos_{TODAY}.json"
    repo_path.write_text(json.dumps(raw_repo_responses, indent=2))
    print(f"\nSaved {len(raw_repo_responses)} repo responses to {repo_path}")

# %% [markdown]
# ## Step 6 — PyPI enrichment
#
# For every entry with a known PyPI package name, fetch release history.
# This populates first/last release dates and total release count.
#
# We only enrich entries whose `package_registry == 'pypi'`. Entries from
# GitHub search don't get auto-attempted because the GitHub repo name often
# doesn't match the PyPI package name; we'd rather miss some now and add a
# mapping pass later than poison the dataset with wrong matches.

# %%
to_pypi = [e for e in all_entries.values() if e.package_registry ==
           "pypi" and e.package_name]
print(f"Entries needing PyPI enrichment: {len(to_pypi)}")

raw_pypi_responses: dict[str, dict] = {}

for entry in tqdm(to_pypi, desc="PyPI enrich"):
    try:
        pkg = pypi_api.get_package(entry.package_name)
    except Exception as exc:
        print(f"  failed for {entry.package_name}: {exc}")
        continue
    if pkg is None:
        print(f"  not found on PyPI: {entry.package_name}")
        continue
    raw_pypi_responses[entry.package_name] = pkg
    releases = pypi_api.release_dates(pkg)
    entry.pypi_release_count = len(releases)
    if releases:
        entry.pypi_first_release = releases[0][1]
        entry.pypi_last_release = releases[-1][1]
    entry.pypi_current_version = (pkg.get("info") or {}).get("version")

if raw_pypi_responses:
    pypi_path = RAW / f"pypi_{TODAY}.json"
    pypi_path.write_text(json.dumps(raw_pypi_responses, indent=2))
    print(f"\nSaved {len(raw_pypi_responses)} PyPI responses to {pypi_path}")

# %% [markdown]
# ## Step 7 — Consolidate and save
#
# Convert all entries to a DataFrame and write the processed CSV. Sort by
# GitHub stars descending so the most prominent candidates are at the top —
# purely for human readability when inspecting the file.

# %%
records = [e.to_dict() for e in all_entries.values()]
df = pd.DataFrame(records)

# Sort by stars desc, putting NaN-stars entries (failed enrichment) at the end
df = df.sort_values("github_stars", ascending=False, na_position="last")

# Lists like discovered_via and tags don't round-trip nicely through CSV;
# join them with semicolons. The raw JSON output preserves them faithfully.
for col in ("discovered_via", "tags"):
    if col in df.columns:
        df[col] = df[col].apply(lambda xs: ";".join(
            xs) if isinstance(xs, list) else xs)

csv_path = PROCESSED / f"candidates_{TODAY}.csv"
json_path = PROCESSED / f"candidates_{TODAY}.json"
df.to_csv(csv_path, index=False)
# JSON output preserves list fields as actual lists
with open(json_path, "w") as f:
    json.dump(records, f, indent=2, default=str)

print(f"Saved {len(df)} entries:")
print(f"  CSV  -> {csv_path}")
print(f"  JSON -> {json_path}")
df.head(20)

# %% [markdown]
# ## Quick sanity checks
#
# These aren't analysis — just basic verification that nothing went sideways
# during the fetch.

# %%
print(f"Total entries:                {len(df)}")
print(f"With GitHub repo:             {df['github_repo'].notna().sum()}")
print(f"With star count:              {df['github_stars'].notna().sum()}")
print(
    f"On PyPI (release count > 0):  {df['pypi_release_count'].fillna(0).gt(0).sum()}")
print(
    f"Archived on GitHub:           {df['github_archived'].fillna(False).sum()}")
print()
print("Top 10 by stars:")
print(df[['name', 'github_repo', 'github_stars', 'language']].head(
    10).to_string(index=False))

# %% [markdown]
# ## Next steps
#
# - **Notebook 02**: apply inclusion criteria (production-quality threshold,
#   release recency, etc.), dedupe across language ports, and add manual tags
#   (`production`, `abandoned`, `research-artifact`, `wrapper`, `adjacent`).
# - **Notebook 03**: comparison plots, ecosystem clustering, presentation
#   figures.
# - **Future fetch additions**: CRAN search, Julia registry, libraries.io
#   cross-registry, awesome-list parsing. Add as new sources in this notebook
#   (or a `01b-aggregate-r.ipynb`) — they should write to the same
#   `data/raw/` and produce entries in the same schema.
