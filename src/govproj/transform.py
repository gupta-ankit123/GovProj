"""Run the dbt transformations (silver + gold) against the DuckDB lakehouse.

We shell out to the dbt CLI (installed in the same venv) rather than import it,
pointing it at the repo's dbt project and the shared DuckDB file. This is also
how an orchestrator (Dagster) would invoke dbt.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from govproj.config import PATHS


def _dbt_executable() -> str:
    candidate = Path(sys.executable).parent / "dbt"
    return str(candidate) if candidate.exists() else "dbt"


def run_dbt(*args: str, check: bool = True) -> int:
    """Invoke dbt in the repo's dbt project with the shared DuckDB path."""
    env = os.environ.copy()
    env["GOVPROJ_DUCKDB_PATH"] = str(PATHS.duckdb_path)
    cmd = [
        _dbt_executable(),
        *args,
        "--profiles-dir",
        str(PATHS.dbt_dir),
        "--project-dir",
        str(PATHS.dbt_dir),
    ]
    proc = subprocess.run(cmd, env=env, cwd=str(PATHS.dbt_dir))
    if check and proc.returncode != 0:
        raise RuntimeError(f"dbt {' '.join(args)} failed with exit code {proc.returncode}")
    return proc.returncode


def build(select: str | None = None) -> None:
    """Seed, run and test all models (optionally a selection) in DAG order."""
    PATHS.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    args = ["build"]
    if select:
        args += ["--select", select]
    run_dbt(*args)
