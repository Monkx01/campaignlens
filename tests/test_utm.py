import csv
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from campaignlens.utm import UtmError, build_from_csv, build_utm_url, clean_value


class UtmTests(unittest.TestCase):
    def test_basic_link(self):
        url, warnings = build_utm_url("https://example.com/page", "instagram", "paid_social", "diwali_sale")
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["utm_source"], ["instagram"])
        self.assertEqual(query["utm_medium"], ["paid_social"])
        self.assertEqual(query["utm_campaign"], ["diwali_sale"])
        self.assertEqual(warnings, [])

    def test_values_are_cleaned_with_warning(self):
        url, warnings = build_utm_url("https://example.com", "Instagram", "paid_social", "Diwali Sale")
        self.assertIn("utm_campaign=diwali_sale", url)
        self.assertTrue(any("changed" in w for w in warnings))

    def test_keeps_other_params_and_replaces_old_utm(self):
        url, warnings = build_utm_url("https://example.com/?ref=abc&utm_source=old", "google", "cpc", "x")
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["ref"], ["abc"])
        self.assertEqual(query["utm_source"], ["google"])
        self.assertTrue(any("replaced" in w for w in warnings))

    def test_unusual_medium_warns(self):
        _, warnings = build_utm_url("https://example.com", "x", "e-mail", "y")
        self.assertTrue(any("not a common value" in w for w in warnings))

    def test_errors(self):
        with self.assertRaises(UtmError):
            build_utm_url("example.com", "a", "cpc", "c")
        with self.assertRaises(UtmError):
            build_utm_url("https://example.com", "", "cpc", "c")

    def test_clean_value(self):
        self.assertEqual(clean_value("  Summer Sale!! "), "summer_sale")

    def test_csv_batch(self):
        sample = Path(__file__).resolve().parent.parent / "samples" / "links_to_tag.csv"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.csv"
            self.assertEqual(build_from_csv(str(sample), str(out)), 3)
            with open(out, newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertTrue(all(r["tagged_url"].startswith("https://") for r in rows))


if __name__ == "__main__":
    unittest.main()
