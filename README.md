# SHAP Landscape — Library Survey

A semi-repeatable survey of the Shapley-value library ecosystem, conducted as
part of the LMU Munich practical course on `shapiq`.

The end goal: identify what shapiq needs to improve (or communicate) to become
the go-to library for Shapley-based explainability.

## Pipeline

The project is structured as a pipeline of notebooks, each consuming the
output of the previous one:

| Notebook | Purpose | Output |
|----------|---------|--------|
| `01-aggregate` | Discover candidate libraries from multiple sources and enrich with metadata | `data/processed/candidates_<date>.csv` + raw API responses in `data/raw/` |
| `02-filter` *(future)* | Apply inclusion criteria, dedupe, manually tag | `data/processed/included_<date>.csv` |
| `03-analysis` *(future)* | Comparison tables, plots, clustering | figures, tables |

## Notebook format: jupytext pairing

Each notebook lives as **two paired files** that stay automatically in sync:

- `notebooks/01-aggregate.py` — source of truth for diffs and IDE editing.
  Real Python file in jupytext "percent format" (cells delimited by `# %%`).
  Full IDE support: syntax highlighting, autocomplete, type checking, linting.
- `notebooks/01-aggregate.ipynb` — runnable notebook. Used for execution,
  output rendering, and presentation (RISE slides, `nbconvert`, etc.).

Both are committed. Jupytext keeps them in sync:

- Edit `.py` in your IDE, then run `jupytext --sync notebooks/01-aggregate.py`
  to update the `.ipynb`. Or open the `.py` in VS Code's Interactive Window
  and run cells directly without touching the `.ipynb` at all.
- Edit `.ipynb` in Jupyter — install the jupytext extension (ships with
  `pip install jupytext`) and pairing happens transparently on save. The
  format metadata is already in the file, so no extra setup is needed.

The `.ipynb` carries cell outputs (plots, tables, prints); the `.py` does not.
Diffs on the `.py` therefore show only logic changes, never re-execution noise.

If you want to wipe outputs from the `.ipynb` before committing (cleaner
history at the cost of re-running before each presentation):

```bash
jupyter nbconvert --clear-output --inplace notebooks/01-aggregate.ipynb
```

## Setup

```bash
pip install -e .
cp .env.example .env
# edit .env to add your GitHub personal access token
```

The editable install (`pip install -e .`) makes the `shap_landscape` package
importable from anywhere — including notebooks and ad-hoc Python sessions —
without any `sys.path` manipulation. Dependencies are declared in
`pyproject.toml`.

Unauthenticated GitHub requests are rate-limited at 60/hour. Authenticated
requests are 5000/hour, which is enough for this project.

## Repeatability

Every fetch step writes raw API responses to `data/raw/<source>_<date>.json`.
These raw files are committed to the repo. The analysis notebooks read only
from `data/processed/`, which is built deterministically from `data/raw/`.

This means:
- Re-running the analysis from a snapshot is fully reproducible.
- Re-fetching to update is reproducible *given the state of the internet at
  fetch time*.

The `data/raw/` files are the ground truth. If GitHub or PyPI restructures
their APIs, our analysis still works against the saved responses.

## Conventions

- All dates are ISO 8601 (`YYYY-MM-DD`).
- Raw response files are named `<source>_<YYYY-MM-DD>.json`.
- Processed CSVs include the date in the filename.
- The schema for a library entry lives in `src/schema.py`. Update there, not
  in individual notebooks.
