import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from locations import LOCATIONS
from clamming import GUIDES, HUB, page_path, inject_link, render_clamming, CLOSURES

class ClammingTests(unittest.TestCase):
    def test_closure_and_reference(self):
        day = (datetime.now(ZoneInfo("America/Los_Angeles")).date()+timedelta(days=1)).isoformat()
        data = {"end":day,"events":[{"t":day+" 12:00","type":"L","v":-0.6},{"t":day+" 02:00","type":"L","v":-9.0},{"t":day+" 13:00","type":"H","v":8.0}]}
        with patch("clamming.read_cache", return_value=data):
            pages = render_clamming(Path("."), LOCATIONS)
        self.assertEqual(set(pages), {HUB, *(page_path(LOCATIONS[s]) for s in GUIDES)})
        for slug in ("seaside","cannon-beach"):
            html = pages[page_path(LOCATIONS[slug])]
            self.assertIn("statewide razor clam harvest closed",html)
            self.assertIn("dates are withheld",html)
            self.assertNotIn("-0.600 ft",html)
        html = pages[page_path(LOCATIONS["lincoln-city"])]
        self.assertIn("not current permission",html)
        self.assertIn("-0.600 ft",html)
        self.assertNotIn("-9.000 ft",html)
        self.assertNotIn("8.000 ft",html)
        for html in pages.values():
            self.assertIn(CLOSURES,html)
            self.assertIn("1-800-448-2474",html)
            self.assertIn("not monitored live",html)

    def test_missing_cache_and_link(self):
        with patch("clamming.read_cache",return_value=None):
            self.assertEqual(render_clamming(Path("."),LOCATIONS),{})
        base = "<main></main>"
        html = inject_link(base,HUB)
        self.assertIn('href="/clamming/"',html)
        self.assertEqual(inject_link(html,HUB),html)
        self.assertEqual(inject_link(html),base)

if __name__ == "__main__":
    unittest.main()
