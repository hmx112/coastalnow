"""Full site SEO coverage and canonical link regression tests."""
import unittest
import tempfile
from pathlib import Path
from datetime import date
from locations import LOCATIONS
from activities.registry import ACTIVITIES, activity_enabled_for_location
from activities.rendering.fishing_local_guides import fishing_page_title, fishing_meta_description, fishing_location_guide_html
from activities.rendering.surf_spot_guides import surf_spot_guide_html, surfing_meta_description
from generate_tides import build_preview
from seo import _ctr_tide_answer, _search_context_html
from build_site import normalize_internal_page_links

class FullSeoRolloutTests(unittest.TestCase):
    def test_all_live_location_metadata_and_coverage(self):
        live = [loc for loc in LOCATIONS.values() if loc["status"] == "Live NOAA"]
        self.assertEqual(len(live), 67)
        for loc in live:
            with self.subTest(slug=loc["slug"]):
                self.assertIn(loc["name"], loc["page_title"])
                self.assertIn(loc["name"], _search_context_html(loc))
                data, _ = build_preview(loc, date(2026, 12, 28))
                self.assertEqual(_ctr_tide_answer(loc, data), "")
                data.update(mode="live", source="NOAA/NOS/CO-OPS")
                answer = _ctr_tide_answer(loc, data)
                self.assertIn("Today", answer)
                self.assertIn("Tomorrow", answer)
                self.assertIn(str(loc["station"]), answer)
                self.assertEqual(_ctr_tide_answer(loc, {**data, "station": {"id": "wrong"}}), "")
                self.assertIn("Fishing Forecast", fishing_page_title(loc))
                self.assertIn("tomorrow", fishing_meta_description(loc))
                self.assertTrue(fishing_location_guide_html(loc))
                if activity_enabled_for_location(ACTIVITIES["surfing"], loc["slug"]):
                    self.assertIn("regional surf forecast", surfing_meta_description(loc))
                    self.assertTrue(surf_spot_guide_html(loc))
        self.assertEqual(sum(activity_enabled_for_location(ACTIVITIES["surfing"], loc["slug"]) for loc in live), 16)

    def test_only_existing_internal_html_links_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tides/california").mkdir(parents=True)
            (root / "tides/california/index.html").touch()
            (root / "index.html").touch()
            html = '<a href="../index.html">state</a><a href="../../../index.html#search">home</a><a href="https://example.com/index.html">external</a><a href="../missing/index.html">missing</a>'
            output = normalize_internal_page_links(html, "tides/california/san-diego/index.html", root)
            self.assertIn('href="/tides/california/"', output)
            self.assertIn('href="/#search"', output)
            self.assertIn('href="https://example.com/index.html"', output)
            self.assertIn('href="../missing/index.html"', output)
            self.assertEqual(normalize_internal_page_links(output, "tides/california/san-diego/index.html", root), output)

if __name__ == "__main__":
    unittest.main()
