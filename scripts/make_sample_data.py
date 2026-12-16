"""Generate a made-up campaign dataset so the project can be tried without real ad accounts."""

import csv
import random
import sys
from datetime import date, timedelta

CAMPAIGNS = [
    # channel, campaign, daily impressions, CTR, CPC, conversion rate, order value
    ("Google Ads", "search_brand", 4000, 0.065, 9.0, 0.09, 1400),
    ("Google Ads", "search_generic", 9000, 0.028, 28.0, 0.03, 1300),
    ("Meta Ads", "insta_reels_festive", 25000, 0.012, 6.5, 0.02, 1100),
    ("Meta Ads", "fb_retargeting", 7000, 0.022, 7.0, 0.06, 1250),
    ("YouTube", "preroll_awareness", 30000, 0.004, 5.0, 0.003, 1000),
    ("Email", "newsletter_weekly", 3000, 0.045, 2.5, 0.05, 1200),
]


def main(path="samples/campaigns.csv", days=30, seed=42):
    rng = random.Random(seed)
    start = date(2026, 11, 1)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "channel", "campaign", "impressions", "clicks", "spend", "conversions", "revenue"])
        for d in range(days):
            day = start + timedelta(days=d)
            for channel, name, impr, ctr, cpc, cvr, aov in CAMPAIGNS:
                impressions = int(impr * rng.uniform(0.8, 1.2))
                clicks = int(impressions * ctr * rng.uniform(0.85, 1.15))
                spend = round(clicks * cpc * rng.uniform(0.9, 1.1), 2)
                conversions = sum(1 for _ in range(clicks) if rng.random() < cvr)
                revenue = round(conversions * aov * rng.uniform(0.85, 1.15), 2)
                writer.writerow([day.isoformat(), channel, name, impressions, clicks, spend, conversions, revenue])
    print(f"Wrote {days * len(CAMPAIGNS)} rows to {path}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
