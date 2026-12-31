import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from unittest.mock import patch

from locations import LOCATIONS
from shelling import GUIDES, HUB, page_path, inject_link, render_shelling

class ShellingTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(set(GUIDES), {"sanibel-island", "marco-island", "fort-myers-beach", "naples", "clearwater-beach", "st-pete-beach", "cape-hatteras", "ocracoke", "port-aransas"})
        for slug in GUIDES:
            self.assertEqual(LOCATIONS[slug]["status"], "Live NOAA")
            self.assertTrue(all(url.startswith("https://") for _, url in GUIDES[slug][2]))

    def test_daylight_sorting_and_restrictions(self):
        loc = LOCATIONS["sanibel-island"]
        day = (datetime.now(ZoneInfo(loc["timezone"])).date() + timedelta(days=1)).isoformat()
        data = {"end":day, "events":[
            {"t":day+" 12:00","type":"L","v":0.5},
            {"t":day+" 13:00","type":"L","v":-0.2},
            {"t":day+" 02:00","type":"L","v":-3.0},
            {"t":day+" 14:00","type":"H","v":9.0},
            {"t":"2000-01-01 12:00","type":"L","v":-9.0},
        ]}
        with patch("shelling.read_cache", return_value=data) as read:
            pages = render_shelling(Path("."), {"sanibel-island":loc})
        self.assertEqual(set(pages), {HUB,page_path(loc)})
        self.assertEqual(read.call_args.args[1]["station"], loc["station"])
        html = pages[page_path(loc)]
        self.assertLess(html.index("-0.200 ft"), html.index("0.500 ft"))
        for value in ("-3.000 ft", "9.000 ft", "-9.000 ft"):
            self.assertNotIn(value, html)
        self.assertIn("not necessarily an on-site beach gauge", html)
        self.assertIn("Ding Darling", html)
        self.assertIn("not predictions of shell abundance", html)
        self.assertIn("https://mysanibel.com/489/Shelling-Regulations", html)

    def test_missing_cache_and_link(self):
        with patch("shelling.read_cache", return_value=None):
            self.assertEqual(render_shelling(Path("."), LOCATIONS), {})
        base = "<main></main>"
        html = inject_link(base, HUB)
        self.assertIn('href="/shelling/"', html)
        self.assertEqual(inject_link(html, HUB), html)
        self.assertEqual(inject_link(html), base)

if __name__ == "__main__":
    unittest.main()
