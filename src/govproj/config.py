"""Central configuration: paths, settings, and the dataset registry.

Everything that needs a filesystem path or a knob (API keys, offline mode) reads
it from here, so the rest of the codebase never hard-codes locations.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load a local .env if present (never committed). Safe no-op when absent.
load_dotenv()


def _project_root() -> Path:
    # src/govproj/config.py -> project root is three parents up.
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    """All filesystem locations the pipeline uses, derived from the repo root."""

    root: Path = field(default_factory=_project_root)

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def fixtures(self) -> Path:
        """Committed synthetic sample data (NOT official figures)."""
        return self.data / "fixtures"

    @property
    def raw(self) -> Path:
        """Freshly downloaded source files (git-ignored)."""
        return self.data / "raw"

    @property
    def archive(self) -> Path:
        """Immutable copies of source files kept as evidence for traceability."""
        return self.data / "archive"

    @property
    def warehouse(self) -> Path:
        return self.root / "warehouse"

    @property
    def duckdb_path(self) -> Path:
        return self.warehouse / "govproj.duckdb"

    @property
    def dbt_dir(self) -> Path:
        return self.root / "dbt"

    @property
    def site_output(self) -> Path:
        return self.root / "site" / "output"

    @property
    def manifest_path(self) -> Path:
        """Provenance manifest: one row per acquired source file."""
        return self.archive / "manifest.jsonl"

    def ensure(self) -> None:
        """Create the writable working directories if they do not exist."""
        for p in (self.data, self.raw, self.archive, self.warehouse, self.site_output):
            p.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class Settings:
    """Runtime knobs, overridable via environment variables."""

    # data.gov.in API key. Empty by default; the pipeline then uses fixtures.
    datagovin_api_key: str = field(default_factory=lambda: os.getenv("DATAGOVIN_API_KEY", ""))
    # Force offline mode: never hit the network, always use data/fixtures/.
    offline: bool = field(default_factory=lambda: os.getenv("GOVPROJ_OFFLINE", "").lower() in {"1", "true", "yes"})
    # Public base URL used when generating absolute links in the site (optional).
    site_base_url: str = field(default_factory=lambda: os.getenv("GOVPROJ_SITE_BASE_URL", ""))
    request_timeout: int = 30
    http_retries: int = 3

    @property
    def has_api_key(self) -> bool:
        return bool(self.datagovin_api_key)

    @property
    def use_fixtures(self) -> bool:
        """True when we cannot (or are told not to) fetch live data."""
        return self.offline or not self.has_api_key


PATHS = Paths()
SETTINGS = Settings()

__all__ = ["PATHS", "SETTINGS", "Paths", "Settings"]
