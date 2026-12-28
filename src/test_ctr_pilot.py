"""Offline regression checks for the December 2026 search pilot."""
import tempfile
import unittest
from datetime import date
from pathlib import Path

from activities.rendering.fishing_local_guides import fishing_location_guide_html, fishing_meta_description, fishing_page_title
from activities.rendering.location_page import render_fishing_location
from generate_tides import build_preview, render_location
from locations import LOCATIONS
from seo import normalize_location_html

FISHING = {"seal-beach", "malibu", "pompano-beach", "oceanside", "holden-beach"}
TIDES = {"fort-lauderdale", "los-angeles"}


class CtrPilotTests(unittest.TestCase):
    def test_fishing_scope_and_guide(self):
        for slug in FISHING:
            with self.subTest(slug=slug):
                loc = LOCATIONS[slug]
                self.assertIn("Fishing Forecast", fishing_page_title(loc))
                self.assertIn("tomorrow", fishing_meta_description(loc))
                html = render_fishing_location(loc, {}, {})
                self.assertIn('class="section activity-panel fishing-local-guide"', html)
                self.assertIn("Fishing Forecast", html.split("<h1>")[1].split("</h1>")[0])
                self.assertIn("not a fish-bite forecast", html)
                self.assertIn("https://", fishing_location_guide_html(loc))
        control = LOCATIONS["los-angeles"]
        self.assertEqual(fishing_page_title(control), "Los Angeles Fishing Forecast & Tides Today | CoastalNow")
        self.assertIn("Official NOAA station predictions", fishing_location_guide_html(control))
        self.assertIn("today and tomorrow", fishing_meta_description(control))

    def render_tide(self, slug, *, live=True):
        loc = LOCATIONS[slug]
        data, now = build_preview(loc, date(2026, 12, 28))
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "index.html"
            render_location(loc, data, file, mode="live" if live else "preview", now=now)
            raw = file.read_text()
        if live:
            data.update(mode="live", source="NOAA/NOS/CO-OPS")
        return loc, data, raw

    def test_tide_scope_and_idempotent_answers(self):
        for slug in TIDES:
            loc, data, raw = self.render_tide(slug)
            self.assertIn("Tide Chart", loc["page_title"])
            self.assertIn("tomorrow", loc["meta_description"])
            html = normalize_location_html(raw, loc, data)
            self.assertEqual(html.count("<!-- CTR_TIDE_ANSWER_START -->"), 1)
            self.assertIn("9:13 AM (3.9 ft)", html)
            self.assertIn("9:42 AM (4.1 ft)", html)
            self.assertIn("December 29, 2026", html)
            self.assertLess(html.index("CTR_TIDE_ANSWER_START"), html.index('id="tide-chart"'))
            self.assertEqual(normalize_location_html(html, loc, data).count("<!-- CTR_TIDE_ANSWER_START -->"), 1)
            self.assertNotIn("CTR_TIDE_ANSWER_START", normalize_location_html(html, loc, None))
        loc, data, raw = self.render_tide("san-diego")
        self.assertIn("CTR_TIDE_ANSWER_START", normalize_location_html(raw, loc, data))

    def test_preview_and_missing_events(self):
        loc, data, raw = self.render_tide("fort-lauderdale", live=False)
        self.assertNotIn("CTR_TIDE_ANSWER_START", normalize_location_html(raw, loc, data))
        loc, data, raw = self.render_tide("fort-lauderdale")
        data["hilo"] = [item for item in data["hilo"] if item["type"] == "L"]
        html = normalize_location_html(raw, loc, data)
        self.assertIn("High tide:</strong> no prediction available for this date.", html)
        self.assertNotIn("9:13 AM (3.9 ft)", html.split("<!-- CTR_TIDE_ANSWER_START -->")[1].split("<!-- CTR_TIDE_ANSWER_END -->")[0])


if __name__ == "__main__":
    unittest.main()
