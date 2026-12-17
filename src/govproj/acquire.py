"""Acquisition orchestrator: for each dataset, get the bytes and record provenance.

Decision per dataset:
  - offline mode OR no API key OR no live spec  -> use the committed fixture
  - otherwise                                   -> fetch live, and if that fails,
                                                   fall back to the fixture
This guarantees `govproj acquire` always produces something to load.
"""

from __future__ import annotations

import logging

from govproj.config import PATHS, SETTINGS, Settings
from govproj.datasets import DATASETS, DatasetSpec
from govproj.sources.base import AcquiredFile, archive_and_record
from govproj.sources.clients import fetch_live

log = logging.getLogger("govproj.acquire")


def _fixture_bytes(dataset: DatasetSpec) -> bytes:
    path = PATHS.fixtures / dataset.fixture_file
    if not path.exists():
        raise FileNotFoundError(
            f"Fixture missing for {dataset.key}: {path}. "
            "Run `python tools/generate_fixtures.py` to create the sample data."
        )
    return path.read_bytes()


def acquire_dataset(dataset: DatasetSpec, settings: Settings = SETTINGS) -> AcquiredFile:
    use_fixture = settings.use_fixtures or dataset.live is None
    if not use_fixture:
        try:
            data = fetch_live(dataset, settings)
            log.info("Fetched %s live from %s", dataset.key, dataset.source_name)
            return archive_and_record(
                dataset_key=dataset.key,
                source_name=dataset.source_name,
                source_url=dataset.source_url,
                filename=f"{dataset.key}.csv",
                data=data,
                mode="live",
            )
        except Exception as exc:  # noqa: BLE001 - intentional fallback to fixture
            log.warning("Live fetch failed for %s (%s); falling back to fixture", dataset.key, exc)

    data = _fixture_bytes(dataset)
    log.info("Using fixture for %s", dataset.key)
    return archive_and_record(
        dataset_key=dataset.key,
        source_name=f"{dataset.source_name} [SAMPLE FIXTURE]",
        source_url=dataset.source_url,
        filename=f"{dataset.key}.csv",
        data=data,
        mode="fixture",
    )


def acquire_all(settings: Settings = SETTINGS) -> list[AcquiredFile]:
    PATHS.ensure()
    results = [acquire_dataset(d, settings) for d in DATASETS]
    return results
