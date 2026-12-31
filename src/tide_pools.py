"""Place-specific tidepool planning using existing NOAA high/low caches."""
import re
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo
from negative_tides import daylight_details, visit_guidance
from tide_calendar import read_cache
from site_generator import _shell
from locations import coverage_disclosure

HUB = "tide-pools/index.html"
# No invented thresholds. Regional reference stations are not site gauges.
GUIDES = {
    "newport-beach": ("Crystal Cove State Park", "newport-beach", 1.5, "The park tidepool FAQ recommends 1.5 ft or lower and arriving before low tide. Do not remove shells, rocks or organisms or move animals. Check park hours and ocean conditions independently.", "https://www.crystalcovestatepark.org/faq-tidepool/"),
    "santa-barbara": ("Carpinteria State Beach", "santa-barbara", None, "California State Parks identifies tidepool exploration here. Day use is normally sunrise to sunset; dogs are not permitted on the beach. The park is south of Santa Barbara, so reference-station timing is not site-specific. Check current notices.", "https://www.parks.ca.gov/?page_id=599"),
    "dana-point": ("Doheny State Beach", "dana-point", None, "The city identifies low-tide pool exploration at Doheny. Check posted access and marine protected area rules; leave wildlife and natural materials undisturbed.", "https://www.danapoint.org/Community/Beaches"),
    "cannon-beach": ("Haystack Rock", "cannon-beach", None, "The local tourism guide prefers zero or minus tides for viewing, but the configured North Jetty station is a regional proxy, not the Haystack Rock tide chart. Do not treat its height as the local threshold. No collecting within 300 yards of Haystack Rock; do not climb the protected rock or enter nesting areas.", "https://www.cannonbeach.org/things-to-do/beaches-and-parks/haystack-rock/"),
    "lincoln-city": ("NW 15th Street beach access", "lincoln-city", None, "The local visitor guide identifies this access for tidepool viewing. Taft in Siletz Bay is a regional reference, not an ocean-edge gauge. Check local conditions and leave wildlife undisturbed.", "https://www.explorelincolncity.com/things-to-do/beach-water/beach/tide-pools/"),
    "seaside": ("The Cove near Tillamook Head", "seaside", None, "The local visitor guide identifies The Cove for tidepool viewing. North Jetty is a regional reference, not an on-site gauge. Observe wildlife without touching or collecting; check surf and access conditions.", "https://www.seasideor.com/stories/discover-marine-wonders-at-low-tide/"),
    "san-diego": ("Cabrillo National Monument", "la-jolla", 0.7, "National Park Service uses Scripps Pier predictions and identifies 0.7 ft or lower as favorable. The tidepool area closes at 4:30 PM; confirm today's hours and road access.", "https://www.nps.gov/cabr/learn/nature/tidepools.htm"),
    "santa-cruz": ("Natural Bridges State Beach", "santa-cruz", 2.0, "California State Parks recommends tides of 2 ft or lower. Observe without touching or collecting; weekend tours depend on tides and weather.", "https://www.parks.ca.gov/?page_id=541"),
    "half-moon-bay": ("Fitzgerald Marine Reserve, Moss Beach", "half-moon-bay", None, "San Mateo County announced an indefinite ramp closure on August 26, 2026. Check the current notice before visiting; the county provides alternative access information. Respect marine reserve restrictions.", "https://www.smcgov.org/parks/news/fitzgerald-marine-reserve-closures"),
    "bar-harbor": ("Acadia National Park", "bar-harbor", None, "NPS suggests roughly 90 minutes on either side of low tide for observation, subject to local conditions. Do not collect or wade in pools. Bar Harbor predictions are regional context, not valid for every park shoreline.", "https://www.nps.gov/acad/planyourvisit/tidepooling.htm"),
    "monterey": ("Asilomar State Beach, Pacific Grove", "monterey", None, "The marine reserve prohibits fishing and removal of shells, rocks and wildlife. Observe without disturbing natural features.", "https://www.parks.ca.gov/?page_id=25082"),
    "laguna-beach": ("Main Beach, Shaws Cove and Treasure Island", "laguna-beach", None, "The city prohibits collecting shells, rocks and animals from the tide pools. Do not touch animals or turn rocks over.", "https://www.lagunabeachcity.net/government/departments/marine-safety/tide-pools-ocean-wildlife-ecology/tide-pools"),
}

def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "tide-pools/index.html"

def inject_link(html, path=None):
    html = re.sub(r"<!-- TIDEPOOL_LINK_START -->.*?<!-- TIDEPOOL_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    url = escape("/" + path.removesuffix("index.html"), quote=True)
    card = f'<!-- TIDEPOOL_LINK_START --><section class="section"><a class="info-card activity-parent-card" style="display:block" href="{url}"><h2>Tide Pool Explorer</h2><p>Explore official tidepool locations and upcoming daylight low tides.</p><span class="card-arrow">Plan a visit →</span></a></section><!-- TIDEPOOL_LINK_END -->'
    return html.replace("</main>", card + "</main>", 1)

def render_tidepools(root, locations):
    pages, cards = {}, []
    for slug, (spot, reference, limit, note, source) in GUIDES.items():
        loc, station = locations.get(slug), locations.get(reference)
        if not loc or not station or loc["status"] != "Live NOAA" or station["status"] != "Live NOAA":
            continue
        today = datetime.now(ZoneInfo(station["timezone"])).date()
        data = read_cache(root, station, today)
        if not data:
            continue
        rows = []
        for e in data["events"]:
            if e["type"] != "L" or e["t"][:10] < today.isoformat() or (limit is not None and e["v"] > limit):
                continue
            stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
            daylight, sun = daylight_details(stamp, loc)
            # Only daylight low-tide instants; never label them as safe or open.
            if daylight != "1":
                continue
            if slug == "san-diego" and not (9*60 <= stamp.hour*60+stamp.minute < 16*60+30):
                continue
            rows.append(f'<tr><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{e["v"]:.3f} ft</td><td>{sun}</td></tr>')
        path = page_path(loc)
        name = escape(loc["name"])
        target = f'Official viewing-height guidance: {limit:g} ft or lower.' if limit is not None else "No verified numeric viewing-height threshold; all predicted daylight low tides are listed."
        body = f'''<section class="section"><h1>{name} Tide Pool Explorer</h1><article class="info-card"><h2>{escape(spot)}</h2><p>{escape(note)}</p><p>{escape(target)}</p><p><a style="text-decoration:underline" href="{escape(source, quote=True)}">Official visitor guidance and current access</a></p><p>Reference station: {escape(station["station_name"])} ({escape(station["station"])}). {escape(coverage_disclosure(station))} Predictions are regional planning information, not on-site water depth or safe access guarantees.</p></article>
        <article class="info-card"><h2>Upcoming daylight low tides</h2><p>{today.isoformat()} through {escape(data["end"])} · {escape(station["time_label"])} · {len(rows)} matching events. Earlier events today may have passed. Daylight is estimated at the representative local shore point. Park access, waves and weather must be checked independently.</p><div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Low tide</th><th>Height (MLLW)</th><th>Estimated sunrise–sunset</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>{"" if rows else "<p>No matching events in this forecast window.</p>"}</article>
        <p><a href="/tide-pools/">All tidepool locations</a> · <a href="/{loc["page_path"].removesuffix("index.html")}">Local tide chart</a> · <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(station["station"])}">NOAA station predictions</a></p><p>Official visitor information reviewed December 30–31, 2026. Closure status is not monitored live.</p></section>{visit_guidance(loc)}'''
        pages[path] = _shell(f'{loc["name"]} Tide Pools – Low Tide Visit Planner | CoastalNow', f'Plan a tidepool visit near {loc["name"]}: daylight low tides, official location guidance, access restrictions and NOAA tide predictions.', "/", body, path, [("Home",""),("Tide pools",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" style="display:block" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(spot)}</p><p>{len(rows)} matching low-tide events</p></a>')
    if cards:
        pages[HUB] = _shell("Tide Pool Explorer – Daylight Low Tide Planner | CoastalNow", "Find coastal tidepool locations, daylight low tides and official visitor restrictions.", "/", '<section class="section"><h1>Tide Pool Explorer</h1><p>Plan a visit using regional NOAA predictions and official site guidance. Low tide does not guarantee safe access.</p><div class="directory-grid">'+"".join(cards)+"</div></section>"+visit_guidance(), HUB,[("Home",""),("Tide pools",HUB)])
    return pages
