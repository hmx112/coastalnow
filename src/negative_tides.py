"""Static negative-tide planner built from validated NOAA high/low events."""
import re
import math
from functools import lru_cache
from datetime import datetime, date, timedelta, timezone
from html import escape
from zoneinfo import ZoneInfo
from tide_calendar import read_cache
from site_generator import _shell
from locations import coverage_disclosure

HUB = "negative-tides/index.html"

@lru_cache(maxsize=8192)
def solar_times(day, latitude, longitude, zone):
    """Approximate sunrise/sunset via NOAA solar equations, in local civil time."""
    n = day.timetuple().tm_yday
    gamma = 2 * math.pi / (366 if day.replace(month=12, day=31).timetuple().tm_yday == 366 else 365) * (n - 1)
    eq = 229.18 * (0.000075 + 0.001868*math.cos(gamma) - 0.032077*math.sin(gamma) - 0.014615*math.cos(2*gamma) - 0.040849*math.sin(2*gamma))
    dec = (0.006918 - 0.399912*math.cos(gamma) + 0.070257*math.sin(gamma) - 0.006758*math.cos(2*gamma) + 0.000907*math.sin(2*gamma) - 0.002697*math.cos(3*gamma) + 0.00148*math.sin(3*gamma))
    lat = math.radians(latitude)
    c = (math.cos(math.radians(90.833)) - math.sin(lat)*math.sin(dec))/(math.cos(lat)*math.cos(dec))
    if not -1 <= c <= 1:
        return None
    angle = math.degrees(math.acos(c))
    noon = 720 - 4*longitude - eq
    base = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    return tuple((base + timedelta(minutes=noon + delta)).astimezone(ZoneInfo(zone)).replace(tzinfo=None) for delta in (-4*angle, 4*angle))


def daylight_details(stamp, loc):
    point = loc["activity"]["shore_point"]
    bounds = solar_times(stamp.date(), point["latitude"], point["longitude"], loc["timezone"])
    if bounds is None:
        return "unknown", "Unavailable"
    rise, setting = bounds
    return ("1" if rise <= stamp <= setting else "0", f"{rise:%I:%M %p} – {setting:%I:%M %p}")




# Official reference pages reviewed 2026-12-29. These are not live closure feeds.
STATE_RULES = {
    "CA": [("California marine protected areas", "https://wildlife.ca.gov/Conservation/Marine/MPAs", "Collection rules depend on the protected area's boundaries and designation. State marine reserves generally prohibit taking marine resources.")],
    "FL": [("Florida FWC shell collecting rules", "https://myfwc.com/fishing/saltwater/recreational/sea-shells/", "Collecting shells occupied by live animals generally requires a saltwater fishing license and may be prohibited locally."), ("Florida FDACS harvest status", "https://www.fdacs.gov/Agriculture-Industry/Aquaculture/Shellfish-Harvesting-Area-Classification/Shellfish-Harvesting-Area-Information", "Check whether the exact shellfish harvesting area is approved and currently open.")],
    "OR": [("Oregon shellfish regulations", "https://myodfw.com/articles/oregon-shellfish-regulations", "Shellfish harvesting requires a license for ages 12 and older; protected areas have additional restrictions."), ("Oregon current marine report", "https://myodfw.com/recreation-report/crabbing-clamming-report/marine-zone", "Check current biotoxin closures before harvesting; shellfish safety hotline: 1-800-448-2474.")],
    "NC": [("North Carolina shellfish sanitation", "https://www.deq.nc.gov/about/divisions/marine-fisheries/shellfish-sanitation-and-recreational-water-quality", "Consult current temporary and permanent harvest closures for the exact waters.")],
    "SC": [("South Carolina recreational shellfish maps", "https://www.dnr.sc.gov/marine/shellfish/shellfishmaps.html", "Harvest seasons and approved public grounds apply; storms and pollution can trigger temporary closures.")],
    "TX": [("Texas recreational oyster regulations", "https://tpwd.texas.gov/regulations/outdoor-annual/fishing/shellfish-regulations/oyster-regulations", "Oyster harvest is subject to season, time, size, possession and approved-water restrictions. Check current closures.")],
    "VA": [("Virginia shellfish closures", "https://www.vdh.virginia.gov/environmental-health/shellfish-safety/shellfish-closures/", "Check local health closures before harvesting.")],
    "ME": [("Maine shellfish closure notices", "https://www.maine.gov/dmr/fisheries/shellfish/closures", "Review current legal notices, species restrictions and municipal rules.")],
    "NJ": [("New Jersey shellfish water classification", "https://dep.nj.gov/aquaculture/shellfish-growing-water-classification/", "Check water classifications and temporary suspensions before harvesting.")],
    "MD": [("Maryland shellfish advisory and maps", "https://mde.maryland.gov/programs/marylander/fishandshellfish/pages/shellfishadvisory.aspx", "Check current harvest closures and approved waters."), ("Maryland hard-shell clam regulations", "https://regs.maryland.gov/us/md/exec/comar/08.02.07/index.full.html", "Species-specific size, gear, catch and area restrictions apply.")],
}

LOCAL_RULES = {
    "san-diego": [("Cabrillo National Monument visitor rules", "https://www.nps.gov/thingstodo/visit-the-cabrillo-tidepools.htm", "At Cabrillo specifically, tidepool access normally runs from 9 AM to 4:30 PM; seasonal exceptions and group reservation rules apply."), ("Cabrillo resource protection", "https://www.nps.gov/places/tidepools-rocky-intertidal.htm", "At Cabrillo, leave rocks, shells and animals in place. Pets are not allowed in the tidepools.")],
    "sanibel-island": [("Lee County live shell restrictions", "https://myfwc.com/fishing/saltwater/recreational/sea-shells/", "Lee County prohibits collecting or possessing most shells occupied by living organisms; specified species exceptions have separate rules.")],
    "fort-myers-beach": [("Lee County live shell restrictions", "https://myfwc.com/fishing/saltwater/recreational/sea-shells/", "Lee County prohibits collecting or possessing most shells occupied by living organisms; specified species exceptions have separate rules.")],
}

def visit_guidance(loc=None):
    loc = loc or {}
    rules = STATE_RULES.get(loc.get("state_code"), []) + LOCAL_RULES.get(loc.get("slug"), [])
    items = "".join(f'<li><strong><a style="text-decoration:underline" href="{escape(url, quote=True)}">{escape(label)}</a></strong> — {escape(note)}</li>' for label, url, note in rules)
    local = f'<h3>Official regional rules and closure checks</h3><ul>{items}</ul>' if items else ""
    return (
        '<section class="section"><article class="info-card" aria-labelledby="visit-guidance">'
        '<h2 id="visit-guidance">Before you go: safety and access</h2>'
        '<p><strong>What is a minus tide?</strong> A predicted low tide below zero feet relative to mean lower low water (MLLW). It is not negative water depth or permission to enter an exposed area.</p>'
        '<ul><li>Check official weather, wave and coastal hazard alerts before leaving. Keep away from incoming waves and slippery rocks; leave a clear return route before the tide rises.</li>'
        '<li>Daylight does not establish park opening hours, legal harvest times or safe access. Follow signs, closures and ranger instructions.</li>'
        '<li>Observe wildlife without disturbing it. Empty-shell collecting and harvesting living shellfish are different activities with different rules. Check licenses, protected areas, species limits and local permissions.</li>'
        '<li>For food harvesting, confirm the exact area and species are currently open under official health notices. A tide prediction cannot establish food safety.</li></ul>'
        '<p><a style="text-decoration:underline" href="https://www.weather.gov/safety/sneaker-waves">NWS coastal wave safety</a> · <a style="text-decoration:underline" href="https://www.weather.gov/">Current weather alerts</a></p>'
        + local +
        '<p><small>Official rule references reviewed December 29, 2026. Closure status and access hours are not monitored live here; verify directly before each visit. These examples are not a complete legal guide.</small></p>'
        '</article></section>'
    )


def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "negative-tides/index.html"

def inject_calendar_link(html, path=None):
    """Replace the generated CTA; a direct anchor must be a block on Tide pages."""
    html = re.sub(r"<!-- NEGATIVE_TIDE_LINK_START -->.*?<!-- NEGATIVE_TIDE_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    link = escape("/" + path.removesuffix("index.html"), quote=True)
    description = ("Find upcoming minus tides by location, daylight and weekend." if path == HUB else
                   "Find upcoming predicted minus tides and filter by daylight or weekend.")
    card = (
        '<!-- NEGATIVE_TIDE_LINK_START -->'
        '<section class="section negative-tide-section">'
        f'<a class="info-card activity-parent-card negative-tide-card" style="display:block" href="{link}">'
        '<h2>Negative &amp; Minus Tide Calendar</h2>'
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
            daylight, sun = daylight_details(stamp, loc)
            rows.append(f'<tr data-daylight="{daylight}" data-height="{e["v"]}" data-weekend="{int(stamp.weekday() >= 5)}"><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{e["v"]:.3f} ft</td><td>{"Daylight" if daylight == "1" else "Night" if daylight == "0" else "Unknown"}<br><small>{sun}</small></td></tr>')
        path = page_path(loc)
        parent = "/" + loc["page_path"].removesuffix("index.html")
        coverage = coverage_disclosure(loc) or f'NOAA station: {loc["station_name"]}.'
        body = f'''<section class="section"><h1>{name} Negative &amp; Minus Tide Calendar</h1>
        <p>Find predicted minus tides from {today.isoformat()} through {escape(data["end"])}. Times are in {escape(loc["time_label"])}.</p>
        <p>{escape(coverage)} Station {escape(loc["station"])}. Heights are relative to MLLW, not water depth.</p>
        <p><a href="{parent}">Today's tide chart</a> · <a href="/negative-tides/">Compare other locations</a></p>
        <article class="info-card"><h2>Upcoming predicted negative low tides</h2>
        <p>{len(events)} negative low-tide events in this forecast window. Earlier events today may already have passed.</p>
        <label for="threshold">Maximum height</label> <select id="threshold"><option value="0">Below 0 ft</option><option value="-0.5">−0.5 ft or lower</option><option value="-1">−1 ft or lower</option></select>
        <label><input type="checkbox" id="weekend"> Weekends only</label>
        <label><input type="checkbox" id="daylight"> Daylight only</label>
        <p>Daylight is estimated at the representative local shore point using solar geometry and local time (approximate, not observed sunrise or sunset). It describes the low-tide instant, not a safe access window or park opening hours.</p>
        <p id="count" role="status"></p><div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Local time</th><th>Predicted height</th><th>Daylight / sunrise–sunset</th></tr></thead><tbody id="events">{"".join(rows)}</tbody></table></div>
        <p id="empty" {"hidden" if events else ""}>No matching negative tides in this forecast window.</p></article>
        <p>These are astronomical predictions, not observed levels. Wind, waves and weather can change actual conditions. Negative tides do not guarantee safe access, exposed tide pools or successful shelling. Check local rules and official alerts.</p>
        <p>Source: <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(loc["station"])}">NOAA tide predictions</a>. Forecast retrieved {escape(data["fetched_at"])}.</p></section>
        {visit_guidance(loc)}<script src="/assets/negative-tides.js?v=20261229-daylight" defer></script>'''
        pages[path] = _shell(f'{loc["name"]} Minus Tide Calendar – Negative Low Tides | CoastalNow',
            f'Find upcoming minus tides in {loc["name"]}, {loc["state"]}. Filter NOAA predicted negative low tides by height, daylight and weekends.',
            "/", body, path, [("Home",""),("Negative tides",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(loc["state"])} · {len(events)} negative tides</p></a>')
    if cards:
        pages[HUB] = _shell("U.S. Minus Tide Calendar – Negative Low Tides | CoastalNow",
            "Find upcoming negative low tides by coastal location, height, daylight and weekend using NOAA predictions.", "/",
            '<section class="section"><h1>Negative &amp; Minus Tide Calendar</h1><p>Find predicted low tides below zero feet relative to NOAA MLLW. Select a location to compare dates and times and filter by daylight, height or weekend. Predictions are not safety guarantees.</p><div class="directory-grid">'+"".join(cards)+"</div></section>"+visit_guidance(),
            HUB,[("Home",""),("Negative tides",HUB)])
    return pages
