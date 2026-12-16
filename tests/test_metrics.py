import tempfile
import unittest
from pathlib import Path

from campaignlens.metrics import DataError, Totals, group, insights, load_rows, overall
from campaignlens.report import markdown_report, roas_svg

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "campaigns.csv"


def write_csv(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    return handle.name


class MetricTests(unittest.TestCase):
    def test_ratios(self):
        t = Totals("x", impressions=1000, clicks=50, spend=500, conversions=5, revenue=1500)
        self.assertAlmostEqual(t.ctr, 0.05)
        self.assertAlmostEqual(t.cpc, 10)
        self.assertAlmostEqual(t.cpm, 500)
        self.assertAlmostEqual(t.cvr, 0.1)
        self.assertAlmostEqual(t.cpa, 100)
        self.assertAlmostEqual(t.roas, 3)

    def test_zero_division_gives_none(self):
        t = Totals("x")
        self.assertIsNone(t.ctr)
        self.assertIsNone(t.roas)

    def test_load_and_group(self):
        path = write_csv(
            "Date,Channel,Campaign,Impressions,Clicks,Spend,Conversions,Revenue\n"
            "2026-11-01,Google Ads,a,1000,50,\"1,000\",5,3000\n"
            "2026-11-02,Google Ads,a,1000,50,500,5,1500\n"
            "2026-11-01,Meta Ads,b,2000,20,400,0,0\n"
        )
        rows = load_rows(path)
        self.assertEqual(len(rows), 3)
        channels = {g.name: g for g in group(rows, "channel")}
        self.assertAlmostEqual(channels["Google Ads"].spend, 1500)
        self.assertAlmostEqual(overall(rows).revenue, 4500)

    def test_missing_column(self):
        path = write_csv("channel,campaign,clicks\nx,y,1\n")
        with self.assertRaises(DataError):
            load_rows(path)

    def test_bad_number(self):
        path = write_csv("channel,campaign,impressions,clicks,spend,conversions,revenue\nx,y,10,1,abc,0,0\n")
        with self.assertRaises(DataError):
            load_rows(path)

    def test_insights_flag_losing_campaign(self):
        good = Totals("good", impressions=1000, clicks=50, spend=100, conversions=5, revenue=500)
        bad = Totals("bad", impressions=1000, clicks=150, spend=100, conversions=0, revenue=50)
        notes = insights([good, bad])
        self.assertTrue(any("Losing money: 'bad'" in n for n in notes))
        self.assertTrue(any("No conversions: 'bad'" in n for n in notes))
        self.assertTrue(any("Best return: 'good'" in n for n in notes))

    def test_report_on_sample(self):
        rows = load_rows(str(SAMPLE))
        text = markdown_report(rows, chart_file="chart.svg")
        self.assertIn("# Campaign performance report", text)
        self.assertIn("## By campaign", text)
        svg = roas_svg(group(rows, "channel"))
        self.assertTrue(svg.startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
