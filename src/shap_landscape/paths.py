"""Project paths, resolved relative to the package location (not cwd).

Because this file is at `src/shap_landscape/paths.py`, walking three parents
up gives the project root. This works for editable installs (where the
package source stays in place) and lets notebooks reference data paths
without caring about their working directory.
"""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"
ENV_FILE: Path = PROJECT_ROOT / ".env"
