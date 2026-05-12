"""Manual seed list of libraries known to be relevant.

This list captures everything explicitly named in the project description
plus a few obvious omissions. The seed list serves two purposes:

1. Ensures known libraries are included even if our search misses them.
2. Provides a sanity check: if our search doesn't recover these, the search
   methodology has a gap.

Each entry is the minimal info needed to bootstrap an enrichment fetch.
Metadata is filled in by the GitHub/PyPI enrichment steps.
"""

from __future__ import annotations

# Each tuple: (display_name, github_repo_or_None, pypi_name_or_None, cran_name_or_None, language)
SEED_LIBRARIES: list[tuple] = [
    # --- Explicitly listed in project description ---
    ("shap",          "shap/shap",
     "shap",         None,     "Python"),
    ("shapiq",        "mmschlk/shapiq",
     "shapiq",       None,     "Python"),
    ("shapr",         "NorskRegnesentral/shapr",
     "shaprpy",      "shapr",  "R"),
    ("FastTreeSHAP",  "linkedin/FastTreeSHAP",
     "fasttreeshap", None,     "Python"),
    ("Woodelf",       "FFlorian1024/Woodelf",
     "woodelf",      None,     "Python"),
    ("LightSHAP",     "mayer79/lightshap",
     "lightshap",    None,     "Python"),
    ("captum",        "pytorch/captum",
     "captum",       None,     "Python"),
    ("fastshap",      "iancovert/fastshap",
     "fastshap",     None,     "Python"),
    ("GPUTreeSHAP",   "rapidsai/gputreeshap",
     None,           None,     "C++"),

    # --- Wrappers / general XAI toolkits that include SHAP ---
    ("alibi",         "SeldonIO/alibi",
     "alibi",        None,     "Python"),
    ("dalex",         "ModelOriented/DALEX",
     "dalex",        "DALEX",  "R/Python"),
    ("InterpretML",   "interpretml/interpret",
     "interpret",    None,     "Python"),
    ("iml",           "christophM/iml",
     None,           "iml",    "R"),

    # --- Specialized / niche (kept tagged 'adjacent' downstream) ---
    ("SAGE",          "iancovert/sage",
     "sage-importance", None,  "Python"),
    ("hypershap",     "automl/HyperSHAP",                    "hypershap",
     None,     "Python"),  # TODO: locate repo
    ("geoshapley",    "Ziqi-Li/geoshapley",
     "geoshapley",           None,     "Python"),  # TODO: locate repo
]


def as_dicts() -> list[dict]:
    """Return the seed list as a list of dicts for ergonomic use in notebooks."""
    keys = ("name", "github_repo", "pypi_name", "cran_name", "language")
    return [dict(zip(keys, row)) for row in SEED_LIBRARIES]
