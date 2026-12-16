"""Build clean, consistent UTM-tagged links for campaign tracking."""

from __future__ import annotations

import csv
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REQUIRED = ("source", "medium", "campaign")
OPTIONAL = ("term", "content")

# Common mediums, so typos such as "e-mail" or "Social" are caught early.
STANDARD_MEDIUMS = {
    "cpc", "ppc", "paid_social", "social", "email", "organic", "referral",
    "display", "affiliate", "video", "sms", "push", "qr",
}


class UtmError(ValueError):
    """Raised when a UTM value or URL is not valid."""


def clean_value(value: str) -> str:
    """Lowercase, trim and replace spaces so reports do not split one campaign into many."""
    value = value.strip().lower()
    value = re.sub(r"\s+", "_", value)
    value = re.sub(r"[^a-z0-9_\-.]", "", value)
    return value


def build_utm_url(url: str, source: str, medium: str, campaign: str,
                  term: str = "", content: str = "") -> tuple[str, list[str]]:
    """Return the tagged URL and a list of warnings."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise UtmError(f"Not a full http(s) URL: {url!r}")

    values = {"source": source, "medium": medium, "campaign": campaign, "term": term, "content": content}
    warnings = []
    cleaned = {}
    for key, raw in values.items():
        if key in REQUIRED and not raw.strip():
            raise UtmError(f"utm_{key} is required")
        if not raw.strip():
            continue
        value = clean_value(raw)
        if value != raw:
            warnings.append(f"utm_{key} changed from {raw!r} to {value!r}")
        cleaned[f"utm_{key}"] = value

    if cleaned["utm_medium"] not in STANDARD_MEDIUMS:
        warnings.append(f"utm_medium {cleaned['utm_medium']!r} is not a common value; check it is spelled the way your team uses it")

    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.startswith("utm_")]
    if len(query) != len(parse_qsl(parts.query, keep_blank_values=True)):
        warnings.append("existing utm_ parameters were replaced")
    query += list(cleaned.items())
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)), warnings


def build_from_csv(in_path: str, out_path: str) -> int:
    """Read rows with url,source,medium,campaign[,term,content] and write a tagged_url column."""
    with open(in_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        return 0
    fieldnames = list(rows[0].keys()) + ["tagged_url", "warnings"]
    with open(out_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            try:
                tagged, warns = build_utm_url(
                    row.get("url", ""), row.get("source", ""), row.get("medium", ""),
                    row.get("campaign", ""), row.get("term", ""), row.get("content", ""),
                )
            except UtmError as exc:
                tagged, warns = "", [f"error: {exc}"]
            writer.writerow({**row, "tagged_url": tagged, "warnings": "; ".join(warns)})
    return len(rows)
