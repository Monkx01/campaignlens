"""Campaign performance metrics from a CSV export.

Expected columns (names are case-insensitive):
    date, channel, campaign, impressions, clicks, spend, conversions, revenue
"""

from __future__ import annotations

import csv
import statistics
from collections import defaultdict
from dataclasses import dataclass

REQUIRED_COLUMNS = ("channel", "campaign", "impressions", "clicks", "spend", "conversions", "revenue")


@dataclass
class Totals:
    name: str
    impressions: float = 0
    clicks: float = 0
    spend: float = 0
    conversions: float = 0
    revenue: float = 0

    def add(self, row: dict) -> None:
        self.impressions += row["impressions"]
        self.clicks += row["clicks"]
        self.spend += row["spend"]
        self.conversions += row["conversions"]
        self.revenue += row["revenue"]

    @staticmethod
    def _ratio(a: float, b: float) -> float | None:
        return a / b if b else None

    @property
    def ctr(self):  # click-through rate
        return self._ratio(self.clicks, self.impressions)

    @property
    def cpc(self):  # cost per click
        return self._ratio(self.spend, self.clicks)

    @property
    def cpm(self):  # cost per 1,000 impressions
        value = self._ratio(self.spend, self.impressions)
        return value * 1000 if value is not None else None

    @property
    def cvr(self):  # conversion rate (conversions per click)
        return self._ratio(self.conversions, self.clicks)

    @property
    def cpa(self):  # cost per acquisition
        return self._ratio(self.spend, self.conversions)

    @property
    def roas(self):  # return on ad spend
        return self._ratio(self.revenue, self.spend)

    def as_row(self) -> dict:
        return {
            "name": self.name, "impressions": self.impressions, "clicks": self.clicks,
            "spend": self.spend, "conversions": self.conversions, "revenue": self.revenue,
            "ctr": self.ctr, "cpc": self.cpc, "cpm": self.cpm, "cvr": self.cvr,
            "cpa": self.cpa, "roas": self.roas,
        }


class DataError(ValueError):
    """Raised when the input file is missing columns or has bad numbers."""


def _number(value: str, column: str, line: int) -> float:
    cleaned = (value or "0").replace(",", "").replace("₹", "").replace("$", "").strip()
    try:
        number = float(cleaned or 0)
    except ValueError as exc:
        raise DataError(f"line {line}: {column} is not a number: {value!r}") from exc
    if number < 0:
        raise DataError(f"line {line}: {column} is negative")
    return number


def load_rows(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DataError("file is empty")
        mapping = {name.strip().lower(): name for name in reader.fieldnames}
        missing = [c for c in REQUIRED_COLUMNS if c not in mapping]
        if missing:
            raise DataError("missing columns: " + ", ".join(missing))
        rows = []
        for line, raw in enumerate(reader, start=2):
            row = {
                "date": (raw.get(mapping.get("date", ""), "") or "").strip(),
                "channel": raw[mapping["channel"]].strip() or "(none)",
                "campaign": raw[mapping["campaign"]].strip() or "(none)",
            }
            for column in ("impressions", "clicks", "spend", "conversions", "revenue"):
                row[column] = _number(raw[mapping[column]], column, line)
            if row["clicks"] > row["impressions"] > 0:
                raise DataError(f"line {line}: more clicks than impressions")
            rows.append(row)
    return rows


def group(rows: list[dict], key: str) -> list[Totals]:
    groups: dict[str, Totals] = defaultdict(lambda: Totals(""))
    for row in rows:
        totals = groups[row[key]]
        totals.name = row[key]
        totals.add(row)
    return sorted(groups.values(), key=lambda t: t.spend, reverse=True)


def overall(rows: list[dict]) -> Totals:
    totals = Totals("All campaigns")
    for row in rows:
        totals.add(row)
    return totals


def insights(campaigns: list[Totals], min_spend: float = 0) -> list[str]:
    """Plain-language notes on what to scale, fix or pause."""
    notes = []
    eligible = [c for c in campaigns if c.spend > min_spend]
    if not eligible:
        return notes

    with_roas = [c for c in eligible if c.roas is not None]
    if with_roas:
        best = max(with_roas, key=lambda c: c.roas)
        notes.append(f"Best return: '{best.name}' earns {best.roas:.2f}x its spend. Consider moving budget here.")
        for c in with_roas:
            if c.roas < 1:
                notes.append(f"Losing money: '{c.name}' returns {c.roas:.2f}x, so every 1 spent brings back less than 1.")

    ctrs = [c.ctr for c in eligible if c.ctr is not None]
    if len(ctrs) >= 3:
        median_ctr = statistics.median(ctrs)
        for c in eligible:
            if c.ctr is not None and c.ctr < median_ctr / 2:
                notes.append(f"Low click-through: '{c.name}' gets {c.ctr:.2%} against a median of {median_ctr:.2%}. Test new creative or targeting.")

    for c in eligible:
        if c.clicks >= 100 and c.conversions == 0:
            notes.append(f"No conversions: '{c.name}' had {int(c.clicks)} clicks and 0 conversions. Check the landing page and tracking.")
    return notes
