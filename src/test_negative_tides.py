"""Offline calendar provenance, filtering and publication checks."""
import unittest
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from unittest.mock import patch
from locations import LOCATIONS
from tide_calendar import valid_cache, refresh, read_cache
from negative_tides import visit_guidance, STATE_RULES, daylight_details, solar_times, render_calendars, inject_calendar_link, page_path, HUB
from seo import build_sitemap

class NegativeTidesTests(unittest.TestCase):
    def test_cache_and_publication(self):
        loc = LOCATIONS["san-diego"]
        today = datetime.now(ZoneInfo(loc["timezone"])).date()
        events = []
        for i in range(90):
            day = today + timedelta(days=i)
            events.extend([{"t":f"{day} 09:00","v":"-0.65","type":"L"},
                           {"t":f"{day} 15:00","v":"4.2","type":"H"}])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("tide_calendar.api_get", return_value={"predictions":events}) as api:
                self.assertEqual(refresh(root, {loc["slug"]:loc}), [])
                self.assertEqual(refresh(root, {loc["slug"]:loc}), [])
                self.assertEqual(api.call_count, 1)
            data = read_cache(root, loc, today)
            self.assertTrue(valid_cache(data, loc, today))
            self.assertFalse(valid_cache({**data,"station":"wrong"}, loc, today))
            self.assertFalse(valid_cache({**data,"events":data["events"][2:]}, loc, today))
            self.assertFalse(valid_cache(data, loc, today+timedelta(days=90)))
            with patch("tide_calendar.api_get", side_effect=RuntimeError("offline")):
                self.assertTrue(refresh(root, {loc["slug"]:loc}, force=True))
            self.assertEqual(read_cache(root, loc, today), data)
            pages = render_calendars(root, {loc["slug"]:loc})
            self.assertEqual(set(pages), {HUB,page_path(loc)})
            html = pages[page_path(loc)]
            self.assertIn("-0.650 ft", html)
            self.assertIn('id="daylight"', html)
            self.assertIn('data-daylight="1"', html)
            self.assertIn("Minus Tide Calendar", html)
            self.assertNotIn("4.200 ft", html)
            self.assertIn("not observed levels", html)
            self.assertIn("Before you go: safety and access", html)
            self.assertIn("Before you go: safety and access", pages[HUB])
            self.assertIn("negative-tides/", build_sitemap({loc["slug"]:loc}, extra_paths=pages))
    def test_calendar_link_is_block_and_idempotent(self):
        base = '<main><section class="section">Existing content</section></main>'
        for path in (HUB, page_path(LOCATIONS["san-diego"])):
            with self.subTest(path=path):
                result = inject_calendar_link(base, path)
                self.assertIn('class="info-card activity-parent-card negative-tide-card" style="display:block"', result)
                self.assertIn('href="/' + path.removesuffix("index.html") + '"', result)
                self.assertIn('View calendar →</span></a></section>', result)
                self.assertEqual(inject_calendar_link(result, path), result)
                self.assertEqual(inject_calendar_link(result), base)
                self.assertEqual(result.count("NEGATIVE_TIDE_LINK_START"), 1)

    def test_daylight_and_dst(self):
        loc = LOCATIONS["san-diego"]
        for month in (1, 7):
            noon = datetime(2027, month, 15, 12)
            midnight = noon.replace(hour=0)
            self.assertEqual(daylight_details(noon, loc)[0], "1")
            self.assertEqual(daylight_details(midnight, loc)[0], "0")
        loc = LOCATIONS["san-diego"]
        point = loc["activity"]["shore_point"]
        rise, setting = solar_times(datetime(2027, 7, 15).date(), point["latitude"], point["longitude"], loc["timezone"])
        self.assertTrue(5 <= rise.hour <= 6)
        self.assertTrue(19 <= setting.hour <= 20)

    def test_visit_guidance(self):
        for loc in LOCATIONS.values():
            if loc["status"] != "Live NOAA":
                continue
            self.assertIn(loc["state_code"], STATE_RULES)
            html = visit_guidance(loc)
            self.assertIn("not monitored live", html)
            self.assertIn("weather.gov", html)
            self.assertIn("Official regional rules", html)
        self.assertIn("Cabrillo", visit_guidance(LOCATIONS["san-diego"]))
        self.assertIn("Lee County", visit_guidance(LOCATIONS["sanibel-island"]))
        self.assertNotIn("Lee County", visit_guidance(LOCATIONS["san-diego"]))
        self.assertNotIn("Official regional rules", visit_guidance())

    def test_missing_cache_never_publishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(render_calendars(Path(tmp), LOCATIONS), {})

if __name__ == "__main__":
    unittest.main()
