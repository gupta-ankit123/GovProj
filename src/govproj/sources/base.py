"""Shared acquisition plumbing: archival + the provenance manifest.

Source traceability is a core feature (see CLAUDE.md). Whenever we acquire a
file we:
  1. write the raw bytes to data/raw/<key>/<timestamp>-<name>,
  2. copy that file into data/archive/ as immutable evidence,
  3. append one JSON line to data/archive/manifest.jsonl describing where it came
     from, when, and its sha256.

Every bronze table later carries _source_url / _source_file / _ingested_at so a
published figure can be traced back to the exact archived document.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from govproj.config import PATHS


@dataclass(frozen=True)
class AcquiredFile:
    """One acquired source file and everything needed to trace it."""

    dataset_key: str
    source_name: str
    source_url: str
    local_path: str      # path to the archived (evidence) copy
    raw_path: str        # path to the working copy under data/raw
    fetched_at: str      # ISO-8601 UTC
    sha256: str
    num_bytes: int
    mode: str            # "live" or "fixture"


def _utcnow() -> str:
    return datetime.now(UTC).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def archive_and_record(
    *,
    dataset_key: str,
    source_name: str,
    source_url: str,
    filename: str,
    data: bytes,
    mode: str,
) -> AcquiredFile:
    """Persist raw bytes to data/raw, archive a copy, and record provenance."""
    PATHS.ensure()
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    raw_dir = PATHS.raw / dataset_key
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{ts}-{filename}"
    raw_path.write_bytes(data)

    PATHS.archive.mkdir(parents=True, exist_ok=True)
    archive_path = PATHS.archive / f"{dataset_key}-{ts}-{filename}"
    shutil.copy2(raw_path, archive_path)

    acquired = AcquiredFile(
        dataset_key=dataset_key,
        source_name=source_name,
        source_url=source_url,
        local_path=str(archive_path),
        raw_path=str(raw_path),
        fetched_at=_utcnow(),
        sha256=sha256_bytes(data),
        num_bytes=len(data),
        mode=mode,
    )
    _append_manifest(acquired)
    return acquired


def _append_manifest(acquired: AcquiredFile) -> None:
    PATHS.manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with PATHS.manifest_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(acquired)) + "\n")


def read_manifest() -> list[dict]:
    """Return all provenance records (newest-last). Empty if none yet."""
    path: Path = PATHS.manifest_path
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows
