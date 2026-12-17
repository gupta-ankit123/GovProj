#!/usr/bin/env python3
"""Generate the synthetic sample budget CSVs under data/fixtures/.

The output is deterministic (fixed seed) and intentionally *messy*, the way real
government data is, so the dbt silver layer has genuine cleaning to do:
  - inconsistent ministry name casing / trailing whitespace / short names,
  - financial year as "2019-20" and occasionally "2019-2020",
  - amounts as strings with Indian-style commas ("4,71,378"),
  - a couple of duplicate rows and a blank revised-estimate.

IMPORTANT: these numbers are SYNTHETIC and illustrative only. They are NOT
official figures and must never be cited as such.

Run:  python tools/generate_fixtures.py
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[1] / "data" / "fixtures"
SEED = 20261218
YEARS = ["2019-20", "2020-21", "2021-22", "2022-23", "2023-24"]

# (canonical name, base BE in ₹ crore, yearly growth) — synthetic scale only.
MINISTRIES = [
    ("Ministry of Defence", 471000, 0.06),
    ("Ministry of Railways", 160000, 0.09),
    ("Ministry of Road Transport and Highways", 118000, 0.12),
    ("Ministry of Consumer Affairs, Food and Public Distribution", 196000, 0.03),
    ("Ministry of Rural Development", 138000, 0.05),
    ("Ministry of Agriculture and Farmers Welfare", 131000, 0.04),
    ("Ministry of Home Affairs", 166000, 0.05),
    ("Ministry of Education", 99000, 0.08),
    ("Ministry of Health and Family Welfare", 86000, 0.10),
    ("Ministry of Finance", 178000, 0.07),
]

SCHEMES = [
    ("Mahatma Gandhi National Rural Employment Guarantee Scheme", "Ministry of Rural Development", "Centrally Sponsored", 71000, 0.02),
    ("Pradhan Mantri Awas Yojana", "Ministry of Rural Development", "Centrally Sponsored", 48000, 0.06),
    ("National Health Mission", "Ministry of Health and Family Welfare", "Centrally Sponsored", 37000, 0.07),
    ("Samagra Shiksha", "Ministry of Education", "Centrally Sponsored", 38000, 0.05),
    ("PM-KISAN", "Ministry of Agriculture and Farmers Welfare", "Central Sector", 60000, 0.03),
    ("Jal Jeevan Mission", "Ministry of Jal Shakti", "Centrally Sponsored", 30000, 0.20),
    ("Pradhan Mantri Gram Sadak Yojana", "Ministry of Rural Development", "Centrally Sponsored", 19000, 0.04),
    ("National Food Security Act", "Ministry of Consumer Affairs, Food and Public Distribution", "Central Sector", 170000, 0.03),
    ("Saubhagya / Power Sector Schemes", "Ministry of Power", "Central Sector", 15000, 0.08),
    ("Mid-Day Meal / PM POSHAN", "Ministry of Education", "Centrally Sponsored", 11000, 0.06),
]


def indian_commas(n: int) -> str:
    """Format an integer with Indian-style grouping, e.g. 471378 -> '4,71,378'."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    parts.insert(0, head)
    return ",".join(parts) + "," + tail


def messy_name(rng: random.Random, name: str) -> str:
    """Occasionally distort a ministry name the way real sources do."""
    roll = rng.random()
    if roll < 0.12:
        return name.upper() + " "            # shouting + trailing space
    if roll < 0.20:
        return "  " + name                    # leading whitespace
    if roll < 0.28 and name.startswith("Ministry of "):
        return name.replace("Ministry of ", "")  # short form
    return name


def messy_year(rng: random.Random, fy: str) -> str:
    if rng.random() < 0.1:
        start = fy.split("-")[0]
        return f"{start}-20{fy.split('-')[1]}"   # 2019-20 -> 2019-2020
    return fy


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {path.relative_to(FIXTURES.parents[1])} ({len(rows)} rows)")


def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    # 1) ministry_allocations: BE + RE
    rows = []
    for name, base, growth in MINISTRIES:
        for i, fy in enumerate(YEARS):
            be = int(base * (1 + growth) ** i * (1 + rng.uniform(-0.03, 0.03)))
            re = int(be * rng.uniform(0.95, 1.08))
            re_str = "" if (fy == YEARS[-1] and rng.random() < 0.3) else indian_commas(re)
            rows.append([messy_year(rng, fy), messy_name(rng, name), indian_commas(be), re_str])
    rows.insert(5, list(rows[4]))   # inject a duplicate row
    write_csv(
        FIXTURES / "ministry_allocations.csv",
        ["financial_year", "ministry", "budget_estimate_cr", "revised_estimate_cr"],
        rows,
    )

    # 2) scheme_outlays
    rows = []
    for scheme, ministry, stype, base, growth in SCHEMES:
        for i, fy in enumerate(YEARS):
            alloc = int(base * (1 + growth) ** i * (1 + rng.uniform(-0.04, 0.04)))
            rows.append([messy_year(rng, fy), scheme, messy_name(rng, ministry), stype, indian_commas(alloc)])
    write_csv(
        FIXTURES / "scheme_outlays.csv",
        ["financial_year", "scheme_name", "ministry", "scheme_type", "allocation_cr"],
        rows,
    )

    # 3) expenditure_actuals: capital + revenue (actual = capital + revenue)
    rows = []
    for name, base, growth in MINISTRIES:
        for i, fy in enumerate(YEARS):
            actual = int(base * (1 + growth) ** i * rng.uniform(0.9, 1.02))
            capital_share = rng.uniform(0.08, 0.55)
            capital = int(actual * capital_share)
            revenue = actual - capital
            rows.append([messy_year(rng, fy), messy_name(rng, name), indian_commas(capital), indian_commas(revenue)])
    write_csv(
        FIXTURES / "expenditure_actuals.csv",
        ["financial_year", "ministry", "capital_cr", "revenue_cr"],
        rows,
    )


if __name__ == "__main__":
    main()
