"""Inline-SVG chart builders.

Design follows the data-viz method: thin marks anchored to the baseline, 4px
rounded data-ends, ~2px surface gaps between fills, recessive grid/axes,
selective direct labels, a legend for >=2 series, and native hover via <title>.
Colours are referenced as CSS custom properties (--series-1..8, --text-*,
--gridline, --baseline) so light/dark swap in one place. Each page also ships a
data table, so identity never depends on colour alone.
"""

from __future__ import annotations

from html import escape

SERIES_VARS = [f"var(--series-{i})" for i in range(1, 9)]


def _nice_max(v: float) -> float:
    """Round an axis maximum up to a clean value."""
    if v <= 0:
        return 1.0
    import math

    mag = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * mag:
            return m * mag
    return 10 * mag


def _txt(x, y, s, *, anchor="start", ink="var(--text-secondary)", size=12, weight=400, tabular=False):
    extra = ' style="font-variant-numeric:tabular-nums"' if tabular else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'fill="{ink}" font-size="{size}" font-weight="{weight}"{extra}>{escape(str(s))}</text>'
    )


def _svg_open(w, h, title, desc):
    return (
        f'<svg viewBox="0 0 {w} {h}" width="100%" height="auto" role="img" '
        f'preserveAspectRatio="xMinYMin meet" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>"
    )


def legend(series: list[tuple[str, str]]) -> str:
    """series = [(label, color_var)]. Returns an HTML legend row."""
    items = "".join(
        f'<span class="lg-item"><span class="lg-swatch" style="background:{c}"></span>'
        f"{escape(name)}</span>"
        for name, c in series
    )
    return f'<div class="legend">{items}</div>'


def hbar(rows: list[tuple[str, float]], *, fmt, title: str, unit: str = "") -> str:
    """Horizontal bars, single series (slot 1). rows = [(label, value)]."""
    n = len(rows)
    W, rh, bh = 720, 34, 18
    lw, vw, top, bot = 230, 110, 10, 10
    pw = W - lw - vw
    H = top + n * rh + bot
    vmax = _nice_max(max((v for _, v in rows), default=1))

    parts = [_svg_open(W, H, title, f"Horizontal bar chart, {n} rows, in {unit or 'value'}.")]
    # baseline
    parts.append(f'<line x1="{lw}" y1="{top}" x2="{lw}" y2="{H - bot}" stroke="var(--baseline)" stroke-width="1"/>')
    for i, (label, v) in enumerate(rows):
        y = top + i * rh
        cy = y + rh / 2
        bw = (v / vmax) * pw if vmax else 0
        parts.append(_txt(lw - 10, cy + 4, label, anchor="end", ink="var(--text-primary)", size=12.5))
        parts.append(
            f'<rect x="{lw}" y="{cy - bh/2:.1f}" width="{max(bw,0):.1f}" height="{bh}" rx="4" '
            f'fill="var(--series-1)"><title>{escape(label)}: {escape(fmt(v))}</title></rect>'
        )
        parts.append(_txt(lw + bw + 8, cy + 4, fmt(v), ink="var(--text-primary)", size=12, tabular=True))
    parts.append("</svg>")
    return "".join(parts)


def grouped_vbar(categories: list[str], series: list[tuple[str, list[float]]], *, fmt, title: str, unit: str, tickfmt=None) -> str:
    """Vertical grouped bars for a few series across categories."""
    tickfmt = tickfmt or fmt
    W, H = 720, 320
    left, right, top, bot = 64, 16, 40, 44
    pw, ph = W - left - right, H - top - bot
    ns = len(series)
    allv = [v for _, vals in series for v in vals]
    vmax = _nice_max(max(allv, default=1))
    gap_group = 24
    gw = (pw - gap_group * (len(categories))) / max(len(categories), 1)
    bar_gap = 2
    bw = max((gw - bar_gap * (ns - 1)) / ns, 2)

    parts = [_svg_open(W, H, title, f"Grouped bar chart over {len(categories)} periods, {unit}.")]
    # gridlines + y ticks
    for t in range(5):
        gy = top + ph - (t / 4) * ph
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{W - right}" y2="{gy:.1f}" stroke="var(--gridline)" stroke-width="1"/>')
        parts.append(_txt(left - 8, gy + 4, tickfmt(vmax * t / 4), anchor="end", size=11, tabular=True))
    parts.append(f'<line x1="{left}" y1="{top + ph}" x2="{W - right}" y2="{top + ph}" stroke="var(--baseline)" stroke-width="1"/>')
    for ci, cat in enumerate(categories):
        gx = left + gap_group / 2 + ci * (gw + gap_group)
        for si, (sname, vals) in enumerate(series):
            v = vals[ci]
            bx = gx + si * (bw + bar_gap)
            bh = (v / vmax) * ph if vmax else 0
            parts.append(
                f'<rect x="{bx:.1f}" y="{top + ph - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" '
                f'fill="{SERIES_VARS[si]}"><title>{escape(cat)} · {escape(sname)}: {escape(fmt(v))}</title></rect>'
            )
        parts.append(_txt(gx + gw / 2, top + ph + 18, cat, anchor="middle", size=11.5, ink="var(--text-primary)"))
    parts.append("</svg>")
    return "".join(parts)


def stacked_vbar(categories: list[str], segments: list[tuple[str, list[float]]], *, fmt, title: str, unit: str, tickfmt=None) -> str:
    """Stacked bars (e.g. capital vs revenue) with a 2px surface gap per segment."""
    tickfmt = tickfmt or fmt
    W, H = 720, 320
    left, right, top, bot = 64, 16, 40, 44
    pw, ph = W - left - right, H - top - bot
    totals = [sum(seg[1][i] for seg in segments) for i in range(len(categories))]
    vmax = _nice_max(max(totals, default=1))
    bw = min(56, (pw / max(len(categories), 1)) * 0.5)
    step = pw / max(len(categories), 1)

    parts = [_svg_open(W, H, title, f"Stacked bar chart over {len(categories)} periods, {unit}.")]
    for t in range(5):
        gy = top + ph - (t / 4) * ph
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{W - right}" y2="{gy:.1f}" stroke="var(--gridline)" stroke-width="1"/>')
        parts.append(_txt(left - 8, gy + 4, tickfmt(vmax * t / 4), anchor="end", size=11, tabular=True))
    parts.append(f'<line x1="{left}" y1="{top + ph}" x2="{W - right}" y2="{top + ph}" stroke="var(--baseline)" stroke-width="1"/>')
    for ci, cat in enumerate(categories):
        cx = left + step * ci + step / 2
        y_cursor = top + ph
        for si, (sname, vals) in enumerate(segments):
            v = vals[ci]
            seg_h = (v / vmax) * ph if vmax else 0
            y0 = y_cursor - seg_h
            parts.append(
                f'<rect x="{cx - bw/2:.1f}" y="{y0 + (2 if si>0 else 0):.1f}" width="{bw:.1f}" '
                f'height="{max(seg_h - (2 if si>0 else 0),0):.1f}" rx="3" fill="{SERIES_VARS[si]}">'
                f"<title>{escape(cat)} · {escape(sname)}: {escape(fmt(v))}</title></rect>"
            )
            y_cursor = y0
        parts.append(_txt(cx, top + ph + 18, cat, anchor="middle", size=11.5, ink="var(--text-primary)"))
    parts.append("</svg>")
    return "".join(parts)


def line_multi(categories: list[str], series: list[tuple[str, list[float]]], *, fmt, title: str, unit: str, tickfmt=None) -> str:
    """Multi-series line chart with direct end labels (no legend needed)."""
    tickfmt = tickfmt or fmt
    W, H = 720, 320
    left, right, top, bot = 64, 120, 24, 44
    pw, ph = W - left - right, H - top - bot
    allv = [v for _, vals in series for v in vals]
    vmax = _nice_max(max(allv, default=1))
    n = len(categories)
    xs = [left + (pw * i / (n - 1) if n > 1 else 0) for i in range(n)]

    def y(v):
        return top + ph - (v / vmax) * ph if vmax else top + ph

    parts = [_svg_open(W, H, title, f"Line chart over {n} periods, {unit}.")]
    for t in range(5):
        gy = top + ph - (t / 4) * ph
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{W - right}" y2="{gy:.1f}" stroke="var(--gridline)" stroke-width="1"/>')
        parts.append(_txt(left - 8, gy + 4, tickfmt(vmax * t / 4), anchor="end", size=11, tabular=True))
    for i, cat in enumerate(categories):
        parts.append(_txt(xs[i], top + ph + 18, cat, anchor="middle", size=11.5, ink="var(--text-primary)"))
    for si, (sname, vals) in enumerate(series):
        color = SERIES_VARS[si]
        pts = " ".join(f"{xs[i]:.1f},{y(v):.1f}" for i, v in enumerate(vals))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        for i, v in enumerate(vals):
            parts.append(
                f'<circle cx="{xs[i]:.1f}" cy="{y(v):.1f}" r="4.5" fill="var(--surface-1)" stroke="{color}" stroke-width="2">'
                f"<title>{escape(cat_label(categories,i))} · {escape(sname)}: {escape(fmt(v))}</title></circle>"
            )
        # direct end label
        parts.append(_txt(xs[-1] + 10, y(vals[-1]) + 4, sname, ink=color, size=12, weight=600))
    parts.append("</svg>")
    return "".join(parts)


def cat_label(categories: list[str], i: int) -> str:
    return categories[i] if 0 <= i < len(categories) else ""
