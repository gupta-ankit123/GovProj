"""Tests for the dataset registry and acquisition layer (offline/fixtures path)."""

from __future__ import annotations

import csv
import io
from pathlib import Path

import pytest

from govproj.acquire import acquire_all
from govproj.config import PATHS, Settings
from govproj.datasets import DATASETS, get_dataset
from govproj.sources.base import read_manifest, sha256_bytes


def test_every_dataset_has_a_parseable_fixture() -> None:
    assert DATASETS, "registry should not be empty"
    for d in DATASETS:
        path: Path = PATHS.fixtures / d.fixture_file
        assert path.exists(), f"missing fixture for {d.key}: {path}"
        rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"))))
        assert len(rows) > 1, f"fixture {d.key} has no data rows"


def test_get_dataset_unknown_raises() -> None:
    with pytest.raises(KeyError):
        get_dataset("does-not-exist")


def test_acquire_all_uses_fixtures_offline() -> None:
    settings = Settings(datagovin_api_key="", offline=True)
    results = acquire_all(settings)

    assert {r.dataset_key for r in results} == {d.key for d in DATASETS}
    for r in results:
        assert r.mode == "fixture"
        # archived evidence file exists and its sha256 matches what was recorded
        archived = Path(r.local_path)
        assert archived.exists()
        assert sha256_bytes(archived.read_bytes()) == r.sha256
        assert r.num_bytes > 0


def test_manifest_is_appended() -> None:
    settings = Settings(datagovin_api_key="", offline=True)
    before = len(read_manifest())
    acquire_all(settings)
    after = len(read_manifest())
    assert after >= before + len(DATASETS)
