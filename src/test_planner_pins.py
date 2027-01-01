import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET
from PIL import Image
from locations import LOCATIONS
from pinterest.planner_pins import generate_planners, content
from generate_pinterest import _validate_feed_images

class PlannerPinTests(unittest.TestCase):
    def test_published_destination_and_immutable_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            relative=LOCATIONS["san-diego"]["page_path"].removesuffix("index.html")+"king-tides/"
            (root/relative).mkdir(parents=True)
            (root/relative/"index.html").write_text("fixture")
            (root/"sitemap.xml").write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://coastalnowtides.com/'+relative+'</loc></url></urlset>')
            feeds=generate_planners(root,date(2027,1,1))
            self.assertEqual(len(feeds),5)
            for feed in feeds:
                _validate_feed_images(feed,root)
            king=root/"pinterest/rss/king-tides.xml"
            items=ET.parse(king).findall("./channel/item")
            self.assertEqual(len(items),1)
            self.assertIn("utm_source=pinterest",items[0].findtext("link"))
            image=root/"pinterest/images/san-diego-king-tides-2027-01.png"
            with Image.open(image) as im:
                self.assertEqual(im.size,(1000,1500))
            before=image.read_bytes()
            generate_planners(root,date(2027,1,2))
            self.assertEqual(image.read_bytes(),before)
            generate_planners(root,date(2027,1,25))
            self.assertEqual(ET.parse(king).findall("./channel/item"),[])
    def test_dated_rows_are_real_and_after_release_week(self):
        data={"end":"2027-03-28","events":[
            {"t":"2027-01-03 12:00","v":-9,"type":"L"},
            {"t":"2027-01-10 12:00","v":-0.5,"type":"L"},
            {"t":"2027-01-11 12:00","v":1,"type":"L"},
            {"t":"2027-01-12 12:00","v":-8,"type":"H"},
        ]}
        with patch("pinterest.planner_pins.read_cache",return_value=data):
            rows,_=content("negative-tides",LOCATIONS["san-diego"],Path("."),date(2027,1,1))
        self.assertEqual(len(rows),1)
        self.assertIn("Jan 10",rows[0])
        self.assertIn("-0.50 ft",rows[0])
    def test_missing_sitemap(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(generate_planners(Path(tmp),date(2027,1,1)),[])
if __name__=="__main__":
    unittest.main()
