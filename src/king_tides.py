"""Official regional king tide project windows with NOAA station context."""
import re
from datetime import date, datetime
from html import escape
from zoneinfo import ZoneInfo
from tide_calendar import read_cache
from locations import coverage_disclosure
from site_generator import _shell

HUB = "king-tides/index.html"
PROJECTS = {
    "CA": ("California King Tides Project", "https://coastal.ca.gov/kingtides/", (("2026-11-24","2026-11-26"),("2026-12-23","2026-12-25"),("2027-01-21","2027-01-22"))),
    "OR": ("Oregon King Tides Project", "https://experience.arcgis.com/experience/53b554eaecdf40e6a7a3bed75e30a01c", (("2026-11-23","2026-11-27"),("2026-12-22","2026-12-26"),("2027-01-20","2027-01-24"))),
}

def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "king-tides/index.html"

def inject_link(html, path=None):
    html = re.sub(r"<!-- KING_TIDE_LINK_START -->.*?<!-- KING_TIDE_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    url = escape("/" + path.removesuffix("index.html"), quote=True)
    return html.replace("</main>", f'<!-- KING_TIDE_LINK_START --><section class="section"><a class="info-card activity-parent-card" style="display:block" href="{url}"><h2>King Tide Calendar</h2><p>Official regional king tide dates and NOAA high tide predictions.</p><span class="card-arrow">View dates →</span></a></section><!-- KING_TIDE_LINK_END --></main>', 1)

def safety():
    return '<article class="info-card"><h2>Coastal flooding and wave safety</h2><p>King tides are unusually high astronomical tides, not necessarily large waves. NOAA predictions exclude storm surge and wave runup. Actual water levels can be higher. Stay on dry elevated public viewpoints away from the surf, rocks, logs and flooded roads. Respect all closures; never enter floodwater. These dates are not flood forecasts or safety guarantees.</p><p><a href="https://oceanservice.noaa.gov/facts/kingtide.html">NOAA: What is a king tide?</a> · <a href="https://www.weather.gov/">National Weather Service alerts</a></p></article>'

def render_king_tides(root, locations):
    pages, cards = {}, []
    for loc in locations.values():
        project = PROJECTS.get(loc["state_code"])
        if not project or loc["status"] != "Live NOAA":
            continue
        label, source, windows = project
        today = datetime.now(ZoneInfo(loc["timezone"])).date()
        data = read_cache(root, loc, today)
        if not data:
            continue
        active = [(a,b) for a,b in windows if b >= today.isoformat()]
        dates = " · ".join(f"{a} to {b}" for a,b in windows)
        upcoming = " · ".join(f"{a} to {b}" for a,b in active) or "No further project dates verified for this season. Check the official project for new dates."
        rows = []
        for e in data["events"]:
            day = e["t"][:10]
            if e["type"] != "H" or day < today.isoformat() or not any(a <= day <= b for a,b in active):
                continue
            stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
            rows.append(f'<tr><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{e["v"]:.3f} ft</td></tr>')
        local_note = "Some northern California sites also include January 20 or 23, 2027; consult the official local tide map. This page lists statewide windows only." if loc["state_code"] == "CA" else "The Oregon project publishes coastwide observation windows; exact local high tides vary."
        table = '<div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Local high tide</th><th>Height (MLLW)</th></tr></thead><tbody>'+"".join(rows)+"</tbody></table></div>" if rows else "<p>No upcoming high tide events in the verified project windows within the current NOAA cache.</p>"
        name, path = escape(loc["name"]), page_path(loc)
        body = f'''<section class="section"><h1>{name} King Tide Calendar</h1><article class="info-card"><h2>2026–2027 official project dates</h2><p>{dates}</p><p><strong>Remaining dates:</strong> {upcoming}</p><p>{local_note}</p><p><a href="{escape(source, quote=True)}">{escape(label)} – official dates and local map</a></p><p>Project dates reviewed January 1, 2027. They are regional observation windows, not a certification of every listed tide as a king tide.</p></article>{safety()}<article class="info-card"><h2>NOAA high tides during upcoming project dates</h2><p>Station: {escape(loc["station_name"])} ({escape(loc["station"])}). {escape(coverage_disclosure(loc))} Regional prediction timing and height may differ at individual beaches. Heights are relative to MLLW, not flood depth. Times are {escape(loc["time_label"])}; earlier events today may have passed. Cache ends {escape(data["end"])}.</p>{table}</article><p><a href="/king-tides/">All king tide locations</a> · <a href="/{loc["page_path"].removesuffix("index.html")}">Local tide chart</a> · <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(loc["station"])}">NOAA tide predictions</a></p></section>'''
        pages[path] = _shell(f'{loc["name"]} King Tide Calendar | CoastalNow', f'Official regional king tide dates and NOAA high tide predictions near {loc["name"]}, with coastal flood safety guidance.', "/", body, path, [("Home",""),("King tides",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" style="display:block" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(loc["state"])} · {len(rows)} upcoming high tide events</p></a>')
    if cards:
        projects = "".join(f'<p><a href="{escape(source, quote=True)}">{escape(label)}</a>: '+ " · ".join(f"{a} to {b}" for a,b in windows)+"</p>" for label,source,windows in PROJECTS.values())
        pages[HUB] = _shell("King Tide Calendar – California and Oregon | CoastalNow", "Official California and Oregon king tide project dates, regional NOAA high tide predictions and coastal safety guidance.", "/", '<section class="section"><h1>King Tide Calendar</h1><p>Official 2026–2027 project windows, reviewed January 1, 2027. Check official projects for updates and local dates. No universal tide-height threshold is assumed.</p>'+projects+safety()+'<div class="directory-grid">'+"".join(cards)+"</div></section>", HUB,[("Home",""),("King tides",HUB)])
    return pages
