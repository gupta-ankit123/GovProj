"""Generate the static public website from the DuckDB gold marts."""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from govproj.config import PATHS
from govproj.datasets import get_dataset
from govproj.lakehouse import connect
from govproj.site import charts
from govproj.site.format import indian_group, pct, rupee_cr, rupee_human, slug
from govproj.sources.base import read_manifest

SITE_NAME = "I ❤ Gov · India"


def _rows(con, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def _tick(v: float) -> str:
    return f"{v / 100000:.1f}"  # ₹ lakh crore, compact axis label


def _latest_provenance() -> list[dict]:
    latest: dict[str, dict] = {}
    for rec in read_manifest():
        latest[rec["dataset_key"]] = rec
    return list(latest.values())


def _env() -> Environment:
    return Environment(
        loader=PackageLoader("govproj.site", "templates"),
        autoescape=select_autoescape(["html"]),
    )


def generate() -> Path:
    out = PATHS.site_output
    if out.exists():
        shutil.rmtree(out)
    (out / "ministries").mkdir(parents=True, exist_ok=True)
    (out / "static").mkdir(parents=True, exist_ok=True)

    with connect(read_only=True) as con:
        national = _rows(con, "select * from gold.agg_national_year order by financial_year")
        fct = _rows(con, "select * from gold.fct_ministry_year order by ministry_name, financial_year")
        schemes = _rows(con, "select * from gold.fct_scheme_year order by financial_year, allocation_cr desc")
        sectors = _rows(con, "select * from gold.agg_sector_year order by financial_year, total_be_cr desc")

    if not national:
        raise RuntimeError("gold.agg_national_year is empty — run `govproj transform` first.")

    latest_fy = national[-1]["financial_year"]
    fys = [r["financial_year"] for r in national]
    built_at = date.today().isoformat()

    env = _env()
    common = dict(site_name=SITE_NAME, built_at=built_at, latest_fy=latest_fy, national=national)

    _write_index(env, out, common, national, fct, schemes, sectors, latest_fy, fys)
    _write_ministries(env, out, common, fct, latest_fy)
    _write_schemes(env, out, common, schemes, latest_fy)
    _write_methodology(env, out, common)
    _copy_static(out)
    return out


def _copy_static(out: Path) -> None:
    src = Path(__file__).parent / "static" / "site.css"
    shutil.copy2(src, out / "static" / "site.css")


def _write_index(env, out, common, national, fct, schemes, sectors, latest_fy, fys) -> None:
    latest = national[-1]
    prev = national[-2] if len(national) > 1 else national[-1]
    be_growth = 100.0 * (latest["total_be_cr"] - prev["total_be_cr"]) / (prev["total_be_cr"] or 1)
    k = {
        "total_be_human": rupee_human(latest["total_be_cr"]),
        "total_actual_human": rupee_human(latest["total_actual_cr"]),
        "util_pct": round(100.0 * latest["total_actual_cr"] / (latest["total_be_cr"] or 1), 1),
        "capital_share": latest["capital_share_pct"],
        "be_growth": be_growth,
        "be_growth_str": pct(be_growth, signed=True),
    }

    chart_national_line = charts.line_multi(
        fys,
        [("Budget estimate", [r["total_be_cr"] for r in national]),
         ("Actual spending", [r["total_actual_cr"] for r in national])],
        fmt=rupee_cr, tickfmt=_tick, title="National budget vs actual spending", unit="₹ lakh crore",
    )

    latest_fct = [r for r in fct if r["financial_year"] == latest_fy]
    top_ms = sorted(latest_fct, key=lambda r: r["budget_estimate_cr"], reverse=True)[:8]
    chart_top_ministries = charts.hbar(
        [(r["ministry_name"], r["budget_estimate_cr"]) for r in top_ms],
        fmt=rupee_cr, title="Biggest ministries by budget", unit="₹ crore",
    )
    top_ministries = [
        {"ministry_name": r["ministry_name"], "slug": slug(r["ministry_name"]),
         "be_fmt": indian_group(r["budget_estimate_cr"]),
         "actual_fmt": indian_group(r["actual_expenditure_cr"]) if r["actual_expenditure_cr"] else "—",
         "util": pct(r["utilisation_pct"])}
        for r in top_ms
    ]

    sec_latest = [r for r in sectors if r["financial_year"] == latest_fy]
    chart_sectors = charts.hbar(
        [(r["sector"], r["total_be_cr"]) for r in sec_latest],
        fmt=rupee_cr, title="Budget by sector", unit="₹ crore",
    )

    sch_latest = sorted([s for s in schemes if s["financial_year"] == latest_fy],
                        key=lambda s: s["allocation_cr"], reverse=True)[:6]
    top_schemes = [
        {"scheme_name": s["scheme_name"], "ministry_name": s["ministry_name"],
         "alloc_fmt": indian_group(s["allocation_cr"]),
         "yoy": s["yoy_change_pct"], "yoy_str": pct(s["yoy_change_pct"], signed=True)}
        for s in sch_latest
    ]

    names = sorted({r["ministry_name"] for r in fct})
    all_ministries = [{"ministry_name": n, "slug": slug(n)} for n in names]

    html = env.get_template("index.html").render(
        rel="", k=k, chart_national_line=chart_national_line,
        chart_top_ministries=chart_top_ministries, top_ministries=top_ministries,
        chart_sectors=chart_sectors, top_schemes=top_schemes, all_ministries=all_ministries,
        **common,
    )
    (out / "index.html").write_text(html, encoding="utf-8")


def _write_ministries(env, out, common, fct, latest_fy) -> None:
    ds = get_dataset("ministry_allocations")
    by_name: dict[str, list[dict]] = {}
    for r in fct:
        by_name.setdefault(r["ministry_name"], []).append(r)

    tmpl = env.get_template("ministry.html")
    for name, rows in by_name.items():
        rows = sorted(rows, key=lambda r: r["financial_year"])
        fys = [r["financial_year"] for r in rows]
        latest = next((r for r in rows if r["financial_year"] == latest_fy), rows[-1])
        cap = latest["capital_cr"] or 0
        act = latest["actual_expenditure_cr"] or 0
        m = {
            "ministry_name": name, "sector": latest["sector"],
            "be_human": rupee_human(latest["budget_estimate_cr"]),
            "actual_human": rupee_human(latest["actual_expenditure_cr"]),
            "util": pct(latest["utilisation_pct"]),
            "capital_share": round(100.0 * cap / (act or 1), 1),
            "source_name": ds.source_name, "source_url": ds.source_url,
        }
        chart_be_actual = charts.grouped_vbar(
            fys,
            [("Budget estimate", [r["budget_estimate_cr"] for r in rows]),
             ("Actual spending", [r["actual_expenditure_cr"] or 0 for r in rows])],
            fmt=rupee_cr, tickfmt=_tick, title=f"{name}: budget vs actual", unit="₹ lakh crore",
        )
        chart_cap_rev = charts.stacked_vbar(
            fys,
            [("Capital", [r["capital_cr"] or 0 for r in rows]),
             ("Revenue", [r["revenue_cr"] or 0 for r in rows])],
            fmt=rupee_cr, tickfmt=_tick, title=f"{name}: capital vs revenue", unit="₹ lakh crore",
        )
        table_rows = [
            {"financial_year": r["financial_year"],
             "be_fmt": indian_group(r["budget_estimate_cr"]),
             "re_fmt": indian_group(r["revised_estimate_cr"]) if r["revised_estimate_cr"] else "—",
             "actual_fmt": indian_group(r["actual_expenditure_cr"]) if r["actual_expenditure_cr"] else "—",
             "cap_fmt": indian_group(r["capital_cr"]) if r["capital_cr"] else "—",
             "rev_fmt": indian_group(r["revenue_cr"]) if r["revenue_cr"] else "—",
             "util": pct(r["utilisation_pct"])}
            for r in rows
        ]
        html = tmpl.render(rel="../", m=m, rows=table_rows,
                           chart_be_actual=chart_be_actual, chart_cap_rev=chart_cap_rev, **common)
        (out / "ministries" / f"{slug(name)}.html").write_text(html, encoding="utf-8")


def _write_schemes(env, out, common, schemes, latest_fy) -> None:
    latest = sorted([s for s in schemes if s["financial_year"] == latest_fy],
                    key=lambda s: s["allocation_cr"], reverse=True)
    chart_schemes = charts.hbar(
        [(s["scheme_name"], s["allocation_cr"]) for s in latest],
        fmt=rupee_cr, title="Scheme allocations", unit="₹ crore",
    )
    rows = [
        {"financial_year": s["financial_year"], "scheme_name": s["scheme_name"],
         "scheme_type": s["scheme_type"], "ministry_name": s["ministry_name"],
         "alloc_fmt": indian_group(s["allocation_cr"]),
         "yoy": s["yoy_change_pct"], "yoy_str": pct(s["yoy_change_pct"], signed=True)}
        for s in sorted(schemes, key=lambda s: (s["financial_year"], -s["allocation_cr"]))
    ]
    html = env.get_template("schemes.html").render(
        rel="", chart_schemes=chart_schemes, rows=rows, **common)
    (out / "schemes.html").write_text(html, encoding="utf-8")


def _write_methodology(env, out, common) -> None:
    html = env.get_template("methodology.html").render(
        rel="", provenance=_latest_provenance(), **common)
    (out / "methodology.html").write_text(html, encoding="utf-8")
