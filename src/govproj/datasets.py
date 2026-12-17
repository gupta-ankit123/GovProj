"""The dataset registry: every source the pipeline knows how to acquire.

Each :class:`DatasetSpec` ties together, in one place:
  - how to fetch it live (data.gov.in resource id, or a CKAN/CSV download URL),
  - the synthetic fixture to use when offline,
  - the citation URL kept for source traceability,
  - the bronze table it lands in.

Flagship theme: "Where India's Money Goes" — government budgets & public spending.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SourceKind(StrEnum):
    DATAGOVIN = "datagovin"   # data.gov.in datastore REST API (needs an API key)
    CKAN_CSV = "ckan_csv"     # a direct CSV download (e.g. OpenBudgetsIndia / CKAN)


@dataclass(frozen=True)
class LiveSpec:
    kind: SourceKind
    # For DATAGOVIN: the resource id. For CKAN_CSV: the full download URL.
    locator: str


@dataclass(frozen=True)
class DatasetSpec:
    key: str                 # stable id, also the bronze table name
    title: str
    description: str
    source_name: str         # e.g. "data.gov.in", "OpenBudgetsIndia"
    source_url: str          # citation / provenance link shown on the website
    fixture_file: str        # file under data/fixtures/
    grain: str               # human description of one row
    live: LiveSpec | None = None  # None -> fixtures only (no public live endpoint wired yet)

    @property
    def bronze_table(self) -> str:
        return self.key


# NOTE ON LIVE LOCATORS:
# The data.gov.in resource ids below are illustrative placeholders. data.gov.in
# resource ids are stable per dataset; drop in the real id for the equivalent
# budget resource once you have an API key, and live acquisition works unchanged.
DATASETS: list[DatasetSpec] = [
    DatasetSpec(
        key="ministry_allocations",
        title="Union Budget allocations by ministry",
        description=(
            "Budget Estimate and Revised Estimate (in ₹ crore) for each central "
            "ministry / department, by financial year."
        ),
        source_name="data.gov.in (Dept. of Economic Affairs)",
        source_url="https://www.indiabudget.gov.in/",
        fixture_file="ministry_allocations.csv",
        grain="one ministry per financial year",
        live=LiveSpec(SourceKind.DATAGOVIN, "REPLACE_WITH_REAL_RESOURCE_ID_ALLOCATIONS"),
    ),
    DatasetSpec(
        key="scheme_outlays",
        title="Major scheme outlays",
        description=(
            "Budget allocation (in ₹ crore) for major Central Sector and Centrally "
            "Sponsored schemes, by financial year."
        ),
        source_name="OpenBudgetsIndia",
        source_url="https://openbudgetsindia.org/",
        fixture_file="scheme_outlays.csv",
        grain="one scheme per financial year",
        live=LiveSpec(
            SourceKind.CKAN_CSV,
            "https://openbudgetsindia.org/dataset/REPLACE_WITH_REAL/resource/REPLACE.csv",
        ),
    ),
    DatasetSpec(
        key="expenditure_actuals",
        title="Actual expenditure by ministry (capital vs revenue)",
        description=(
            "Actual expenditure (in ₹ crore) split into capital and revenue, for "
            "each central ministry, by financial year."
        ),
        source_name="data.gov.in (Controller General of Accounts)",
        source_url="https://cga.nic.in/",
        fixture_file="expenditure_actuals.csv",
        grain="one ministry per financial year",
        live=LiveSpec(SourceKind.DATAGOVIN, "REPLACE_WITH_REAL_RESOURCE_ID_ACTUALS"),
    ),
]

DATASETS_BY_KEY: dict[str, DatasetSpec] = {d.key: d for d in DATASETS}


def get_dataset(key: str) -> DatasetSpec:
    try:
        return DATASETS_BY_KEY[key]
    except KeyError as exc:  # pragma: no cover - defensive
        raise KeyError(f"Unknown dataset '{key}'. Known: {sorted(DATASETS_BY_KEY)}") from exc
