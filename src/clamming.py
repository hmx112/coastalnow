"""Oregon clamming tide reference, never a harvest authorization."""
import re
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo
from tide_calendar import read_cache
from negative_tides import daylight_details
from site_generator import _shell
from locations import coverage_disclosure

HUB = "clamming/index.html"
CLOSURES = "https://www.oregon.gov/oda/food-safety/shellfish/Pages/shellfish-closures.aspx"
REGULATIONS = "https://myodfw.com/crabbing-clamming/northwest-zone"
GUIDES = {
    "seaside": ("Clatsop beaches", "Razor clams", True, "The Clatsop beach conservation closure north of Tillamook Head normally runs July 15 through September 30. The daily razor clam limit is the first 15 dug; check current regulations.", "https://myodfw.com/crabbing-clamming/northwest-zone"),
    "cannon-beach": ("Cannon Beach", "Razor clams", True, "ODFW identifies Cannon Beach as razor clam habitat. The North Jetty station is a regional proxy, not a local beach gauge. Check protected areas and current regulations.", "https://myodfw.com/crabbing-clamming/species/razor-clam"),
    "lincoln-city": ("Siletz Bay", "Purple varnish and softshell clams", False, "ODFW maps identify bay clam beds in Siletz Bay. Check species-specific daily limits, approved access and protected areas. Do not enter tidal channels.", "https://myodfw.com/articles/where-crab-clam-siletz-bay"),
}

def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "clamming/index.html"

def inject_link(html, path=None):
    html = re.sub(r"<!-- CLAMMING_LINK_START -->.*?<!-- CLAMMING_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    url = escape("/" + path.removesuffix("index.html"), quote=True)
    return html.replace("</main>", f'<!-- CLAMMING_LINK_START --><section class="section"><a class="info-card activity-parent-card" style="display:block" href="{url}"><h2>Clamming Planner</h2><p>Check shellfish closures, regulations and regional low tide predictions.</p><span class="card-arrow">Check rules and tides →</span></a></section><!-- CLAMMING_LINK_END --></main>', 1)

def safety():
    return f'<article class="info-card"><h2>Check official closures before harvesting</h2><p>Never harvest in closed waters. Tide predictions do not establish food safety, legal access or harvest permission. Marine toxins may be present even when shellfish look normal; cooking does not reliably eliminate them. An Oregon shellfish license is required for ages 12 and older. Verify current species limits, seasonal and conservation closures and exact harvest boundaries.</p><p><strong>Call Oregon shellfish safety hotline: 1-800-448-2474.</strong></p><p><a href="{CLOSURES}">Official ODA biotoxin closures</a> · <a href="{REGULATIONS}">ODFW regulations</a> · <a href="https://www.weather.gov/">Weather alerts</a></p><p>Closure status is not monitored live on CoastalNow. Official notices take priority.</p></article>'

def render_clamming(root, locations):
    pages, cards = {}, []
    for slug, (spot, species, razor, note, source) in GUIDES.items():
        loc = locations.get(slug)
        if not loc or loc["status"] != "Live NOAA":
            continue
        today = datetime.now(ZoneInfo(loc["timezone"])).date()
        data = read_cache(root, loc, today)
        if not data:
            continue
        status = ("ODA notice dated December 24, 2026: statewide razor clam harvest closed due to domoic acid. Do not harvest unless ODA confirms reopening." if razor else "ODA notice dated December 24, 2026: bay clam biotoxin status was open coastwide. This is historical information, not current permission; confirm exact area and species before harvest.")
        rows = []
        # Suppress candidate dates for the known closed razor clam fishery.
        if not razor:
            for e in data["events"]:
                if e["type"] != "L" or e["t"][:10] < today.isoformat():
                    continue
                stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
                daylight, sun = daylight_details(stamp, loc)
                if daylight == "1":
                    rows.append(f'<tr><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{e["v"]:.3f} ft</td><td>{sun}</td></tr>')
        schedule = '<p>Harvest planning dates are withheld because the last reviewed official notice reported a closure. Check the official reopening notice.</p>' if razor else f'<p>Regional daylight low tides through {escape(data["end"])}. Earlier events today may have passed. Times are {escape(loc["time_label"])}. Not verified harvest dates.</p><div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Low tide</th><th>Height (MLLW)</th><th>Estimated sunrise–sunset</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        name, path = escape(loc["name"]), page_path(loc)
        body = f'''<section class="section"><h1>{name} Clamming Planner</h1><article class="info-card"><h2>{escape(spot)} · {escape(species)}</h2><p><strong>{escape(status)}</strong></p><p>{escape(note)}</p><p><a href="{escape(source, quote=True)}">Official location guidance</a></p></article>{safety()}<article class="info-card"><h2>Regional tide reference</h2><p>NOAA station {escape(loc["station_name"])} ({escape(loc["station"])}). {escape(coverage_disclosure(loc))} Local water levels and access may differ. MLLW is a reference datum, not water depth.</p>{schedule}</article><p><a href="/clamming/">All clamming locations</a> · <a href="/{loc["page_path"].removesuffix("index.html")}">Local tide chart</a> · <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(loc["station"])}">NOAA predictions</a></p></section>'''
        pages[path] = _shell(f'{loc["name"]} Clamming – Closures and Low Tides | CoastalNow', f'Check official shellfish closures, species regulations and NOAA tide context near {loc["name"]}.', "/", body, path, [("Home",""),("Clamming",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" style="display:block" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(species)}</p><p>{"Closure reported Dec 24, 2026" if razor else "Check official harvest status"}</p></a>')
    if cards:
        pages[HUB] = _shell("Oregon Clamming Planner – Closures and Low Tides | CoastalNow", "Check Oregon shellfish rules, official biotoxin closures and regional tide context.", "/", '<section class="section"><h1>Clamming Planner</h1>'+safety()+'<div class="directory-grid">'+"".join(cards)+"</div></section>", HUB,[("Home",""),("Clamming",HUB)])
    return pages
