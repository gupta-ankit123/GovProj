"""Formatting helpers: Indian-style money and slugs."""

from __future__ import annotations

import re


def indian_group(n: float | int) -> str:
    """Group an integer Indian-style: 2260312 -> '22,60,312'."""
    neg = n < 0
    s = str(int(round(abs(n))))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if neg else "") + s


def rupee_cr(n: float | int | None) -> str:
    """Format a value already expressed in ₹ crore."""
    if n is None:
        return "—"
    return f"₹{indian_group(n)} cr"


def rupee_human(cr: float | int | None) -> str:
    """Human headline: ₹ crore -> lakh crore when large. 2260312 -> '₹22.6 lakh crore'."""
    if cr is None:
        return "—"
    if abs(cr) >= 100_000:
        return f"₹{cr / 100_000:.1f} lakh crore"
    if abs(cr) >= 1000:
        return f"₹{cr / 1000:.1f} thousand crore"
    return f"₹{indian_group(cr)} cr"


def pct(n: float | int | None, signed: bool = False) -> str:
    if n is None:
        return "—"
    sign = "+" if (signed and n > 0) else ""
    return f"{sign}{n:.1f}%"


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "x"
