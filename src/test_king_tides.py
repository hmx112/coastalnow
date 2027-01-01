import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from locations import LOCATIONS
from king_tides import PROJECTS, HUB, page_path, inject_link, render_king_tides

class KingTideTests(unittest.TestCase):
    def test_project_dates_and_filters(self):
        data = {"end":"2027-03-28","events":[
            {"t":"2027-01-20 12:00","type":"H","v":8.1},
            {"t":"2027-01-21 12:00","type":"H","v":7.2},
            {"t":"2027-01-21 18:00","type":"L","v":-1.0},
            {"t":"2027-01-25 12:00","type":"H","v":9.3},
        ]}
        with patch("king_tides.datetime", wraps=datetime) as clock, patch("king_tides.read_cache", return_value=data):
            clock.now.side_effect = lambda zone: datetime(2027,1,1,12,tzinfo=zone)
            pages = render_king_tides(Path("."), LOCATIONS)
        eligible = [loc for loc in LOCATIONS.values() if loc["state_code"] in PROJECTS and loc["status"]=="Live NOAA"]
        self.assertEqual(set(pages),{HUB, *(page_path(loc) for loc in eligible)})
        for loc in eligible:
            html = pages[page_path(loc)]
            self.assertIn("7.200 ft",html)
            self.assertNotIn("-1.000 ft",html)
            self.assertNotIn("9.300 ft",html)
            self.assertIn("not a certification",html)
            if loc["state_code"]=="OR":
                self.assertIn("8.100 ft",html)
            else:
                self.assertNotIn("8.100 ft",html)
    def test_expired_dates(self):
        data = {"end":"2027-03-28","events":[]}
        with patch("king_tides.datetime", wraps=datetime) as clock, patch("king_tides.read_cache", return_value=data):
            clock.now.side_effect = lambda zone: datetime(2027,2,1,12,tzinfo=zone)
            pages = render_king_tides(Path("."), {"san-diego":LOCATIONS["san-diego"]})
        self.assertIn("No further project dates verified",pages[page_path(LOCATIONS["san-diego"])])
    def test_missing_cache_and_link(self):
        with patch("king_tides.read_cache",return_value=None):
            self.assertEqual(render_king_tides(Path("."),LOCATIONS),{})
        base="<main></main>"
        html=inject_link(base,HUB)
        self.assertIn('href="/king-tides/"',html)
        self.assertEqual(inject_link(html,HUB),html)
        self.assertEqual(inject_link(html),base)
if __name__=="__main__":
    unittest.main()
