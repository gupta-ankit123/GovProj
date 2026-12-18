"""Unit tests for site formatting and SVG chart builders (no DB needed)."""

from __future__ import annotations

from govproj.site import charts
from govproj.site.format import indian_group, pct, rupee_cr, rupee_human, slug


def test_indian_group() -> None:
    assert indian_group(2260312) == "22,60,312"
    assert indian_group(471378) == "4,71,378"
    assert indian_group(999) == "999"
    assert indian_group(-12345) == "-12,345"


def test_rupee_helpers() -> None:
    assert rupee_cr(471378) == "₹4,71,378 cr"
    assert rupee_cr(None) == "—"
    assert rupee_human(2260312) == "₹22.6 lakh crore"
    assert pct(4.2, signed=True) == "+4.2%"
    assert pct(None) == "—"


def test_slug() -> None:
    assert slug("Ministry of Road Transport and Highways") == "ministry-of-road-transport-and-highways"
    assert slug("PM-KISAN!!") == "pm-kisan"


def test_hbar_is_valid_svg() -> None:
    svg = charts.hbar([("Defence", 611282), ("Railways", 160000)], fmt=rupee_cr, title="t", unit="₹ crore")
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert "NaN" not in svg
    assert 'width="-' not in svg
    assert "Defence" in svg and "₹6,11,282 cr" in svg


def test_line_multi_has_direct_labels_and_no_nan() -> None:
    svg = charts.line_multi(
        ["2019-20", "2020-21"],
        [("Budget estimate", [100.0, 120.0]), ("Actual spending", [90.0, 110.0])],
        fmt=rupee_cr, tickfmt=lambda v: f"{v:.0f}", title="t", unit="x",
    )
    assert "Budget estimate" in svg and "Actual spending" in svg  # direct end labels
    assert "NaN" not in svg
    assert "<polyline" in svg


def test_grouped_and_stacked_render() -> None:
    cats = ["2019-20", "2020-21", "2021-22"]
    g = charts.grouped_vbar(cats, [("BE", [1, 2, 3]), ("Act", [1, 1, 2])], fmt=rupee_cr, tickfmt=str, title="t", unit="x")
    s = charts.stacked_vbar(cats, [("Cap", [1, 2, 3]), ("Rev", [2, 2, 2])], fmt=rupee_cr, tickfmt=str, title="t", unit="x")
    for svg in (g, s):
        assert svg.startswith("<svg") and "NaN" not in svg and "<rect" in svg
