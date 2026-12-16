"""Command line interface for CampaignLens."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .metrics import DataError, group, insights, load_rows, overall
from .report import markdown_report, roas_svg
from .utm import UtmError, build_from_csv, build_utm_url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campaignlens", description="UTM link builder and campaign performance reports.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    utm = sub.add_parser("utm", help="build a UTM-tagged link")
    utm.add_argument("url", nargs="?", help="landing page URL")
    utm.add_argument("--source", default="", help="where the traffic comes from, e.g. instagram")
    utm.add_argument("--medium", default="", help="marketing medium, e.g. paid_social")
    utm.add_argument("--campaign", default="", help="campaign name, e.g. diwali_sale")
    utm.add_argument("--term", default="", help="paid keyword (optional)")
    utm.add_argument("--content", default="", help="ad or link variant (optional)")
    utm.add_argument("--csv", help="build links for every row of this CSV")
    utm.add_argument("--out", default="tagged_links.csv", help="output file for --csv")

    rep = sub.add_parser("report", help="analyse a campaign CSV")
    rep.add_argument("csv", help="campaign data CSV")
    rep.add_argument("--out", default="report", help="output folder (default: report)")
    rep.add_argument("--currency", default="₹", help="currency symbol for the report")
    rep.add_argument("--json", action="store_true", help="print metrics as JSON instead of writing files")

    args = parser.parse_args(argv)

    if args.command == "utm":
        if args.csv:
            count = build_from_csv(args.csv, args.out)
            print(f"Wrote {count} tagged links to {args.out}")
            return 0
        if not args.url:
            parser.error("give a URL or --csv")
        try:
            tagged, warnings = build_utm_url(args.url, args.source, args.medium, args.campaign, args.term, args.content)
        except UtmError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(tagged)
        for w in warnings:
            print(f"note: {w}", file=sys.stderr)
        return 0

    try:
        rows = load_rows(args.csv)
    except (DataError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        campaigns = group(rows, "campaign")
        print(json.dumps({
            "overall": overall(rows).as_row(),
            "channels": [g.as_row() for g in group(rows, "channel")],
            "campaigns": [g.as_row() for g in campaigns],
            "insights": insights(campaigns),
        }, indent=2))
        return 0

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "roas_by_channel.svg").write_text(roas_svg(group(rows, "channel")), encoding="utf-8")
    (out_dir / "report.md").write_text(markdown_report(rows, args.currency, "roas_by_channel.svg"), encoding="utf-8")
    print(f"Report written to {out_dir / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
