"""Navigation derived only from successfully generated planner pages."""
import re
from html import escape

PLANNERS = (
    ("negative-tides", "Negative & Minus Tide Calendar", "Find unusually low tides by date, height and daylight."),
    ("tide-pools", "Tide Pool Explorer", "Find tidepool destinations and daylight low tides."),
    ("shelling", "Shelling Planner", "Compare low tides and beach collecting rules."),
    ("clamming", "Clamming Planner", "Check shellfish closures, regulations and regional tides."),
    ("king-tides", "King Tide Calendar", "Find official regional dates and high tide predictions."),
)
MARKERS = ("NEGATIVE_TIDE", "TIDEPOOL", "SHELLING", "CLAMMING", "KING_TIDE")

def clean(html):
    for marker in MARKERS:
        html = re.sub(r"<!-- " + marker + r"_LINK_START -->.*?<!-- " + marker + r"_LINK_END -->", "", html, flags=re.DOTALL)
    return re.sub(r"<!-- PLANNER_NAV_START -->.*?<!-- PLANNER_NAV_END -->", "", html, flags=re.DOTALL)

def card(path, label, desc):
    return f'<a class="info-card activity-directory-card" style="display:block;min-width:0;overflow-wrap:anywhere" href="/{escape(path.removesuffix("index.html"), quote=True)}"><span class="state-code">PLANNER</span><h3>{escape(label)}</h3><p>{escape(desc)}</p><span class="card-arrow">Explore →</span></a>'

def inject_navigation(html, generated, location=None, current=None):
    html = clean(html)
    cards = []
    for slug, label, desc in PLANNERS:
        hub = slug + "/index.html"
        target = location["page_path"].removesuffix("index.html") + hub if location else hub
        if target == current or target not in generated:
            continue
        cards.append(card(target, label, desc))
    if not cards:
        return html
    if not location and current is None:
        # Insert within the existing home activity grid, rather than after all cities.
        pattern = r'(<section class="section" id="activities">.*?<div class="directory-grid">)(.*?)(</div></section>)'
        match = re.search(pattern, html, flags=re.DOTALL)
        if match:
            return html[:match.start(3)] + '<!-- PLANNER_NAV_START -->' + "".join(cards) + '<!-- PLANNER_NAV_END -->' + html[match.start(3):]
    block = '<!-- PLANNER_NAV_START --><section class="section" aria-label="Coastal planners"><div class="section-head"><h2>Explore coastal planners</h2><p>Plan by tide, location and official guidance.</p></div><div class="directory-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px">' + "".join(cards) + '</div></section><!-- PLANNER_NAV_END -->'
    if location and current is None:
        match = re.search(r'<!-- ACTIVITY_PRIMARY_END -->|</section>\s*(?=<nav class="c2-section-tabs")', html)
        if match:
            return html[:match.end()] + block + html[match.end():]
    return html.replace("</main>", block + "</main>", 1)
