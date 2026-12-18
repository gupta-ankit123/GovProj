"""Live source clients: data.gov.in datastore API and CKAN/CSV downloads.

These are only used when an API key is configured and offline mode is off. When
they fail or are not configured, acquisition falls back to fixtures (see
govproj.acquire), so the pipeline is always runnable.
"""

from __future__ import annotations

import io
import time

import requests

from govproj.config import Settings
from govproj.datasets import DatasetSpec, SourceKind


class SourceError(RuntimeError):
    """Raised when a live source cannot be fetched."""


def _get_with_retries(url: str, *, params: dict | None, settings: Settings) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(settings.http_retries):
        try:
            resp = requests.get(
                url,
                params=params,
                timeout=settings.request_timeout,
                headers={"User-Agent": "govproj/0.1 (open-data pipeline)"},
            )
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:  # network / HTTP error
            last_exc = exc
            time.sleep(min(2**attempt, 8))
    raise SourceError(f"GET {url} failed after {settings.http_retries} attempts: {last_exc}")


def fetch_datagovin_csv(dataset: DatasetSpec, settings: Settings) -> bytes:
    """Fetch a data.gov.in datastore resource, paginating, as CSV bytes."""
    assert dataset.live and dataset.live.kind is SourceKind.DATAGOVIN
    if not settings.has_api_key:
        raise SourceError("DATAGOVIN_API_KEY is not set")

    resource_id = dataset.live.locator
    base = f"https://api.data.gov.in/resource/{resource_id}"
    limit = 1000
    offset = 0
    frames: list[str] = []
    header: str | None = None

    while True:
        resp = _get_with_retries(
            base,
            params={
                "api-key": settings.datagovin_api_key,
                "format": "csv",
                "limit": limit,
                "offset": offset,
            },
            settings=settings,
        )
        text = resp.text
        lines = text.splitlines()
        if not lines or (len(lines) == 1 and not lines[0].strip()):
            break
        if header is None:
            header = lines[0]
            frames.append(text)
        else:
            # Drop the repeated header on subsequent pages.
            frames.append("\n".join(lines[1:]))
        if len(lines) - 1 < limit:
            break
        offset += limit

    if header is None:
        raise SourceError(f"data.gov.in returned no rows for {resource_id}")
    return ("\n".join(f for f in frames if f.strip())).encode("utf-8")


def fetch_ckan_csv(dataset: DatasetSpec, settings: Settings) -> bytes:
    """Download a CSV from a CKAN resource URL (e.g. OpenBudgetsIndia)."""
    assert dataset.live and dataset.live.kind is SourceKind.CKAN_CSV
    resp = _get_with_retries(dataset.live.locator, params=None, settings=settings)
    # Validate it is parseable CSV, not an HTML error page.
    head = resp.content[:64].lstrip().lower()
    if head.startswith(b"<!doctype") or head.startswith(b"<html"):
        raise SourceError(f"{dataset.live.locator} returned HTML, not CSV")
    # Cheap sanity check that pandas can read it.
    import pandas as pd

    pd.read_csv(io.BytesIO(resp.content), nrows=5)
    return resp.content


def fetch_live(dataset: DatasetSpec, settings: Settings) -> bytes:
    if dataset.live is None:
        raise SourceError(f"{dataset.key} has no live source configured")
    if dataset.live.kind is SourceKind.DATAGOVIN:
        return fetch_datagovin_csv(dataset, settings)
    if dataset.live.kind is SourceKind.CKAN_CSV:
        return fetch_ckan_csv(dataset, settings)
    raise SourceError(f"Unsupported source kind: {dataset.live.kind}")
