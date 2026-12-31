import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from unittest.mock import patch
from locations import LOCATIONS
from tide_pools import render_tidepools, inject_link, page_path, GUIDES, HUB

class TidePoolTests(unittest.TestCase):
    def test_catalog_and_reference_station(self):
        for slug, (_, reference, _, _, source) in GUIDES.items():
            self.assertIn(slug, LOCATIONS)
            self.assertIn(reference, LOCATIONS)
            self.assertTrue(source.startswith("https://"))
        self.assertEqual(GUIDES["san-diego"][1:3], ("la-jolla", 0.7))
        self.assertEqual(GUIDES["santa-cruz"][2], 2.0)

    def test_expanded_guides(self):
        self.assertTrue({"newport-beach", "santa-barbara", "dana-point", "cannon-beach", "lincoln-city", "seaside"}.issubset(GUIDES))
        self.assertNotIn("malibu", GUIDES)
        self.assertEqual(GUIDES["newport-beach"][2], 1.5)
        for slug in ("cannon-beach", "lincoln-city", "seaside"):
            self.assertIsNone(GUIDES[slug][2])
        # Verify that all twelve locations publish with validated-cache fixtures.
        day = (datetime.now(ZoneInfo("America/Los_Angeles")).date() + __import__("datetime").timedelta(days=2)).isoformat()
        data = {"end":day, "events":[{"t":day+" 12:00","type":"L","v":0.5}]}
        with patch("tide_pools.read_cache", return_value=data):
            pages = render_tidepools(Path("."), LOCATIONS)
        self.assertEqual(set(pages), {HUB, *(page_path(LOCATIONS[slug]) for slug in GUIDES)})

    def test_daylight_and_height_and_missing_cache(self):
        loc = LOCATIONS["san-diego"]
        day = datetime.now(ZoneInfo(loc["timezone"])).date().isoformat()
        data = {"end":day, "events":[{"t":day+" 12:00","type":"L","v":0.5},
                 {"t":day+" 13:00","type":"L","v":1.0},
                 {"t":day+" 02:00","type":"L","v":-1.0},
                 {"t":day+" 14:00","type":"H","v":0.3}]}
        with patch("tide_pools.read_cache", return_value=data) as read:
            pages = render_tidepools(Path("."), {"san-diego":loc,"la-jolla":LOCATIONS["la-jolla"]})
            self.assertEqual(set(pages), {HUB,page_path(loc)})
            self.assertEqual(read.call_args.args[1]["station"], "9410230")
            html = pages[page_path(loc)]
            self.assertIn("0.500 ft", html)
            self.assertNotIn("1.000 ft", html)
            self.assertNotIn("-1.000 ft", html)
            self.assertIn("not on-site water depth", html)
        with patch("tide_pools.read_cache", return_value=None):
            self.assertEqual(render_tidepools(Path("."), LOCATIONS), {})

    def test_link(self):
        base = "<main></main>"
        html = inject_link(base,HUB)
        self.assertIn('href="/tide-pools/"',html)
        self.assertEqual(inject_link(html,HUB),html)
        self.assertEqual(inject_link(html),base)

if __name__ == "__main__":
    unittest.main()
