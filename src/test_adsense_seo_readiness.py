import unittest
from pathlib import Path

from locations import LOCATIONS
from seo import build_sitemap, canonical_url
from site_generator import build_directory_pages
from state_landing import state_landing_config

REPO_ROOT = Path(__file__).resolve().parents[1]
ROOT = REPO_ROOT / "public"
ADSENSE_ACCOUNT_META = '<meta name="google-adsense-account" content="ca-pub-1296444525711781">'
ADS_TXT_RECORD = "google.com, pub-1296444525711781, DIRECT, f08c47fec0942fa0"
SITE_WRITE_WORKFLOWS = (
    REPO_ROOT / ".github" / "workflows" / "update-san-diego.yml",
    REPO_ROOT / ".github" / "workflows" / "update-activities.yml",
    REPO_ROOT / ".github" / "workflows" / "update-activity-alerts.yml",
    REPO_ROOT / ".github" / "workflows" / "promote-location.yml",
)
PRIORITY_LOCATIONS = (
    "oceanside",
    "huntington-beach",
    "miami-beach",
    "clearwater-beach",
    "long-beach",
    "dana-point",
    "key-biscayne",
    "west-palm-beach",
)


class AdsenseSeoReadinessTests(unittest.TestCase):
    def _read(self, relative: str) -> str:
        return (ROOT / relative).read_text(encoding="utf-8")

    def test_adsense_account_meta_is_present_once_on_every_public_html(self):
        html_paths = sorted(ROOT.rglob("*.html"))
        self.assertTrue(html_paths)
        for path in html_paths:
            with self.subTest(page=str(path.relative_to(ROOT))):
                html = path.read_text(encoding="utf-8")
                self.assertEqual(html.count(ADSENSE_ACCOUNT_META), 1)
                head_end = html.lower().find("</head>")
                self.assertGreaterEqual(head_end, 0)
                self.assertLess(html.index(ADSENSE_ACCOUNT_META), head_end)

    def test_existing_adsense_verification_is_byte_stable_on_root_404(self):
        # Previously, build_site.py moved the verification tag on every run.
        # The tracked 404.html was not in the publisher's explicit git-add list,
        # so its unstaged rewrite caused all NOAA/alert commits to fail on rebase.
        from build_site import inject_adsense_account_meta
        source = self._read("404.html")
        self.assertEqual(source.count(ADSENSE_ACCOUNT_META), 1)
        self.assertEqual(inject_adsense_account_meta(source), source)
        self.assertEqual(inject_adsense_account_meta(inject_adsense_account_meta(source)), source)
        self.assertIn('<meta name="robots" content="noindex,follow">', source)

    def test_adsense_verification_repairs_missing_and_duplicate_tags(self):
        from build_site import inject_adsense_account_meta
        base = '<html><head><title>Test</title></head><body></body></html>'
        repaired = inject_adsense_account_meta(base)
        self.assertEqual(repaired.count(ADSENSE_ACCOUNT_META), 1)
        self.assertEqual(inject_adsense_account_meta(repaired), repaired)
        duplicated = repaired.replace('</head>', ADSENSE_ACCOUNT_META + '</head>')
        fixed = inject_adsense_account_meta(duplicated)
        self.assertEqual(fixed.count(ADSENSE_ACCOUNT_META), 1)
        self.assertEqual(inject_adsense_account_meta(fixed), fixed)

    def test_ads_txt_contains_authorized_publisher_record(self):
        ads_txt = ROOT / "ads.txt"
        self.assertTrue(ads_txt.exists())
        lines = [line.strip() for line in ads_txt.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertIn(ADS_TXT_RECORD, lines)

    def test_site_writing_workflows_stage_ads_txt(self):
        for workflow in SITE_WRITE_WORKFLOWS:
            with self.subTest(workflow=workflow.name):
                text = workflow.read_text(encoding="utf-8")
                self.assertIn("python src/build_site.py", text)
                self.assertIn("public/ads.txt", text)

    def test_trust_pages_are_production_ready(self):
        blocked_markers = (
            "Prototype static coastal-information directory",
            "Replace this prototype page",
            "Add a real contact method before production launch",
            "https://example.com/",
        )
        for slug in ("about", "privacy", "contact"):
            with self.subTest(page=slug):
                html = self._read(f"{slug}/index.html")
                for marker in blocked_markers:
                    self.assertNotIn(marker, html)
                self.assertIn(f'<link rel="canonical" href="{canonical_url(f"{slug}/index.html")}">', html)
                self.assertIn('<meta name="robots" content="index,follow">', html)

    def test_about_page_explains_service_and_sources(self):
        html = self._read("about/index.html")
        self.assertIn("NOAA", html)
        self.assertIn("tide", html.lower())
        self.assertIn("methodology", html.lower())
        self.assertGreaterEqual(html.count("<p>"), 3)

    def test_privacy_page_discloses_google_advertising_cookies(self):
        html = self._read("privacy/index.html")
        self.assertIn("Google", html)
        self.assertIn("cookies", html.lower())
        self.assertIn("prior visits", html.lower())
        self.assertIn("Ads Settings", html)
        self.assertIn("https://adssettings.google.com/", html)
        self.assertIn("personalized advertising", html.lower())

    def test_contact_page_has_working_public_contact_route(self):
        html = self._read("contact/index.html")
        self.assertIn("https://github.com/hmx112/coastalnow/issues", html)
        self.assertIn("data correction", html.lower())
        self.assertIn("privacy", html.lower())

    def test_sitemap_includes_trust_pages(self):
        xml = build_sitemap(LOCATIONS, {})
        for slug in ("about", "privacy", "contact"):
            self.assertIn(f"<loc>{canonical_url(f'{slug}/index.html')}</loc>", xml)

    def test_directory_footer_exposes_methodology_and_trust_pages(self):
        pages = build_directory_pages()
        from build_site import normalize_internal_page_links
        for relative, html in pages.items():
            with self.subTest(page=relative):
                normalized = normalize_internal_page_links(html, relative, ROOT)
                for slug in ("methodology", "about", "privacy", "contact"):
                    self.assertIn(f'href="/{slug}/"', normalized)
                    self.assertIn(f'href="/{slug}/"', self._read(relative))

    def test_tide_and_activity_footers_expose_methodology(self):
        tide_html = self._read(LOCATIONS["oceanside"]["page_path"])
        fishing_hub = self._read("fishing/index.html")
        fishing_location = self._read("tides/california/oceanside/fishing/index.html")
        self.assertIn("methodology", tide_html.lower())
        self.assertIn('/methodology/', fishing_hub)
        self.assertIn('/methodology/', fishing_location)

    def test_preapproval_pages_do_not_expose_empty_ad_placeholders(self):
        pages = [
            self._read("index.html"),
            self._read(LOCATIONS["oceanside"]["page_path"]),
            self._read("fishing/index.html"),
            self._read("methodology/index.html"),
        ]
        if (ROOT / "surfing" / "index.html").exists():
            pages.append(self._read("surfing/index.html"))
        for html in pages:
            self.assertNotIn("AdSense placement", html)
            self.assertNotIn("Second AdSense placement", html)
            self.assertNotIn(">ADVERTISEMENT<", html)

    def test_priority_locations_have_unique_search_context(self):
        bodies = []
        for slug in PRIORITY_LOCATIONS:
            with self.subTest(location=slug):
                context = LOCATIONS[slug].get("search_context")
                self.assertIsInstance(context, dict)
                self.assertTrue(context.get("title"))
                paragraphs = context.get("paragraphs") or []
                self.assertGreaterEqual(len(paragraphs), 2)
                body = " ".join(paragraphs)
                self.assertIn(LOCATIONS[slug]["name"], body)
                bodies.append(body)
        self.assertEqual(len(bodies), len(set(bodies)))

    def test_priority_tide_pages_render_search_context(self):
        for slug in PRIORITY_LOCATIONS:
            location = LOCATIONS[slug]
            with self.subTest(location=slug):
                html = self._read(location["page_path"])
                self.assertIn("LOCAL TIDE CONTEXT", html)
                self.assertIn(location["search_context"]["title"], html)
                self.assertIn(location["search_context"]["paragraphs"][0], html)

    def test_california_and_florida_featured_lists_match_search_priorities(self):
        california = state_landing_config("california")["featured"]
        florida = state_landing_config("florida")["featured"]
        for slug in ("oceanside", "huntington-beach", "long-beach", "dana-point"):
            self.assertIn(slug, california)
        for slug in ("miami-beach", "clearwater-beach", "key-biscayne", "west-palm-beach"):
            self.assertIn(slug, florida)


if __name__ == "__main__":
    unittest.main()
