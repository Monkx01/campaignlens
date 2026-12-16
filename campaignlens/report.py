"""Turn campaign metrics into a Markdown report and a simple SVG chart."""

from __future__ import annotations

from html import escape

from .metrics import Totals, group, insights, overall


def _fmt(value, kind: str, currency: str) -> str:
    if value is None:
        return "n/a"
    if kind == "pct":
        return f"{value:.2%}"
    if kind == "money":
        return f"{currency}{value:,.2f}"
    if kind == "x":
        return f"{value:.2f}x"
    return f"{value:,.0f}"


COLUMNS = [
    ("Spend", "spend", "money"), ("Impr.", "impressions", "int"), ("Clicks", "clicks", "int"),
    ("CTR", "ctr", "pct"), ("CPC", "cpc", "money"), ("Conv.", "conversions", "int"),
    ("CVR", "cvr", "pct"), ("CPA", "cpa", "money"), ("Revenue", "revenue", "money"), ("ROAS", "roas", "x"),
]


def _table(title: str, groups: list[Totals], currency: str) -> str:
    header = "| " + title + " | " + " | ".join(c[0] for c in COLUMNS) + " |"
    divider = "|---|" + "|".join("---:" for _ in COLUMNS) + "|"
    lines = [header, divider]
    for g in groups:
        row = g.as_row()
        lines.append("| " + g.name + " | " + " | ".join(_fmt(row[key], kind, currency) for _, key, kind in COLUMNS) + " |")
    return "\n".join(lines)


def markdown_report(rows: list[dict], currency: str = "₹", chart_file: str | None = None) -> str:
    total = overall(rows)
    channels = group(rows, "channel")
    campaigns = group(rows, "campaign")
    dates = sorted(r["date"] for r in rows if r["date"])
    period = f"{dates[0]} to {dates[-1]}" if dates else "all rows"

    summary = "\n".join([
        f"- **Spend:** {_fmt(total.spend, 'money', currency)}",
        f"- **Revenue:** {_fmt(total.revenue, 'money', currency)}",
        f"- **ROAS:** {_fmt(total.roas, 'x', currency)}",
        f"- **Conversions:** {_fmt(total.conversions, 'int', currency)} at {_fmt(total.cpa, 'money', currency)} each",
        f"- **Click-through rate:** {_fmt(total.ctr, 'pct', currency)}",
    ])
    parts = [
        "# Campaign performance report",
        f"Period: {period}. Rows analysed: {len(rows)}.",
        "## Summary",
        summary,
    ]
    notes = insights(campaigns)
    if notes:
        parts += ["## What to act on", "\n".join(f"- {n}" for n in notes)]
    if chart_file:
        parts += ["## Return on ad spend by channel", f"![ROAS by channel]({chart_file})"]
    parts += [
        "## By channel", _table("Channel", channels, currency),
        "## By campaign", _table("Campaign", campaigns, currency),
        "## Glossary",
        "CTR = clicks / impressions. CPC = spend / clicks. CVR = conversions / clicks. "
        "CPA = spend / conversions. ROAS = revenue / spend (above 1.00x means the campaign earns more than it costs).",
    ]
    return "\n\n".join(parts) + "\n"


def roas_svg(groups: list[Totals], title: str = "ROAS by channel") -> str:
    """Horizontal bar chart of ROAS, with a dashed line at break-even (1.0x)."""
    items = [(g.name, g.roas or 0.0) for g in groups]
    width, bar_h, gap, left, top = 640, 28, 12, 150, 50
    height = top + len(items) * (bar_h + gap) + 30
    max_val = max([v for _, v in items] + [1.0]) * 1.1
    scale = (width - left - 60) / max_val

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="20" y="30" font-size="18" font-weight="600" fill="#1f2937">{escape(title)}</text>',
    ]
    for i, (name, value) in enumerate(items):
        y = top + i * (bar_h + gap)
        colour = "#16a34a" if value >= 1 else "#dc2626"
        out.append(f'<text x="{left - 10}" y="{y + bar_h * 0.68}" font-size="13" text-anchor="end" fill="#374151">{escape(name)}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{max(value * scale, 1):.1f}" height="{bar_h}" rx="4" fill="{colour}"/>')
        out.append(f'<text x="{left + value * scale + 6:.1f}" y="{y + bar_h * 0.68}" font-size="13" fill="#111827">{value:.2f}x</text>')
    x1 = left + scale
    out.append(f'<line x1="{x1:.1f}" y1="{top - 8}" x2="{x1:.1f}" y2="{height - 22}" stroke="#6b7280" stroke-dasharray="4 4"/>')
    out.append(f'<text x="{x1:.1f}" y="{height - 8}" font-size="11" text-anchor="middle" fill="#6b7280">break-even 1.0x</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"
