import unittest
from planner_navigation import inject_navigation

class PlannerNavigationTests(unittest.TestCase):
    def test_home_grid_and_idempotence(self):
        base='<main><section class="section" id="activities"><div class="directory-grid"><a href="/fishing/">Fishing</a></div></section><section id="states"></section></main>'
        pages={"negative-tides/index.html":"","king-tides/index.html":""}
        html=inject_navigation(base,pages)
        self.assertLess(html.index('href="/king-tides/"'),html.index('id="states"'))
        self.assertIn('href="/fishing/"',html)
        self.assertNotIn('href="/shelling/"',html)
        self.assertEqual(inject_navigation(html,pages),html)
        self.assertEqual(inject_navigation(html,{}),base)
    def test_region_and_cross_links(self):
        loc={"page_path":"tides/california/san-diego/index.html"}
        prefix="tides/california/san-diego/"
        pages={prefix+"tide-pools/index.html":"",prefix+"king-tides/index.html":"","shelling/index.html":""}
        base='<main><!-- ACTIVITY_PRIMARY_END --><section id="chart"></section></main>'
        html=inject_navigation(base,pages,loc)
        self.assertLess(html.index("Explore coastal planners"),html.index('id="chart"'))
        self.assertNotIn('href="/shelling/"',html)
        current=prefix+"tide-pools/index.html"
        related=inject_navigation(base,pages,loc,current=current)
        self.assertNotIn('href="/'+prefix+'tide-pools/"',related)
        self.assertIn('href="/'+prefix+'king-tides/"',related)
    def test_old_card_removed(self):
        base='<main><!-- NEGATIVE_TIDE_LINK_START --><a>old</a><!-- NEGATIVE_TIDE_LINK_END --></main>'
        self.assertEqual(inject_navigation(base,{}),'<main></main>')

if __name__=="__main__":
    unittest.main()
