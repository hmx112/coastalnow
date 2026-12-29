"""Static negative-tide planner built from validated NOAA high/low events."""
import re
from datetime import datetime, date
from html import escape
from zoneinfo import ZoneInfo
from tide_calendar import read_cache
from site_generator import _shell
from locations import coverage_disclosure

HUB = "negative-tides/index.html"

def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "negative-tides/index.html"

def inject_calendar_link(html, path=None):
    """Replace the generated CTA; a direct anchor must be a block on Tide pages."""
    html = re.sub(r"<!-- NEGATIVE_TIDE_LINK_START -->.*?<!-- NEGATIVE_TIDE_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    link = escape("/" + path.removesuffix("index.html"), quote=True)
    description = ("Find upcoming minus tides by location and weekend." if path == HUB else
                   "Find upcoming predicted minus tides beyond the seven-day forecast.")
    card = (
        '<!-- NEGATIVE_TIDE_LINK_START -->'
        '<section class="section negative-tide-section">'
        f'<a class="info-card activity-parent-card negative-tide-card" style="display:block" href="{link}">'
        '<h2>Negative Tide Calendar</h2>'
        f'<p>{description}</p><span class="card-arrow">View calendar →</span>'
        '</a></section><!-- NEGATIVE_TIDE_LINK_END -->'
    )
    return html.replace("</main>", card + "</main>", 1)


def render_calendars(root, locations):
    pages = {}
    cards = []
    for loc in locations.values():
        if loc["status"] != "Live NOAA":
            continue
        today = datetime.now(ZoneInfo(loc["timezone"])).date()
        data = read_cache(root, loc, today)
        if not data:
            continue
        name = escape(loc["name"])
        events = [e for e in data["events"] if e["type"] == "L" and e["v"] < 0 and e["t"][:10] >= today.isoformat()]
        rows = []
        for e in events:
            stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
            rows.append(f'<tr data-height="{e["v"]}" data-weekend="{int(stamp.weekday() >= 5)}"><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{e["v"]:.3f} ft</td></tr>')
        path = page_path(loc)
        parent = "/" + loc["page_path"].removesuffix("index.html")
        coverage = coverage_disclosure(loc) or f'NOAA station: {loc["station_name"]}.'
        body = f'''<section class="section"><h1>{name} Negative Tide Calendar</h1>
        <p>Find predicted minus tides from {today.isoformat()} through {escape(data["end"])}. Times are in {escape(loc["time_label"])}.</p>
        <p>{escape(coverage)} Station {escape(loc["station"])}. Heights are relative to MLLW, not water depth.</p>
        <p><a href="{parent}">Today's tide chart</a> · <a href="/negative-tides/">Compare other locations</a></p>
        <article class="info-card"><h2>Upcoming predicted negative low tides</h2>
        <p>{len(events)} negative low-tide events in this forecast window. Earlier events today may already have passed.</p>
        <label for="threshold">Maximum height</label> <select id="threshold"><option value="0">Below 0 ft</option><option value="-0.5">−0.5 ft or lower</option><option value="-1">−1 ft or lower</option></select>
        <label><input type="checkbox" id="weekend"> Weekends only</label>
        <p id="count" role="status"></p><div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Local time</th><th>Predicted height</th></tr></thead><tbody id="events">{"".join(rows)}</tbody></table></div>
        <p id="empty" {"hidden" if events else ""}>No matching negative tides in this forecast window.</p></article>
        <p>These are astronomical predictions, not observed levels. Wind, waves and weather can change actual conditions. Negative tides do not guarantee safe access, exposed tide pools or successful shelling. Check local rules and official alerts.</p>
        <p>Source: <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(loc["station"])}">NOAA tide predictions</a>. Forecast retrieved {escape(data["fetched_at"])}.</p></section>
        <script src="/assets/negative-tides.js" defer></script>'''
        pages[path] = _shell(f'{loc["name"]} Negative Tide Calendar | CoastalNow',
            f'Find upcoming minus tides in {loc["name"]}, {loc["state"]}. Filter NOAA predicted negative low tides by height and weekends.',
            "/", body, path, [("Home",""),("Negative tides",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(loc["state"])} · {len(events)} negative tides</p></a>')
    if cards:
        pages[HUB] = _shell("Negative Tide Calendar – U.S. Minus Tides | CoastalNow",
            "Find upcoming negative low tides by coastal location, height and weekend using NOAA predictions.", "/",
            '<section class="section"><h1>Negative Tide Calendar</h1><p>Find predicted low tides below zero feet relative to NOAA MLLW. Select a location to compare dates and times. Predictions are not safety guarantees.</p><div class="directory-grid">'+"".join(cards)+"</div></section>",
            HUB,[("Home",""),("Negative tides",HUB)])
    return pages
