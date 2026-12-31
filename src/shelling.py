"""Beach shelling observation planner using existing validated NOAA caches."""
import re
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

from locations import coverage_disclosure
from negative_tides import daylight_details
from tide_calendar import read_cache
from site_generator import _shell

HUB = "shelling/index.html"
FWC = "https://myfwc.com/fishing/saltwater/recreational/sea-shells/"
GUIDES = {
    "clearwater-beach": ("Honeymoon Island State Park, near Clearwater", "VISIT FLORIDA identifies the island as a shelling destination. This is a regional Clearwater tide reference, not a prediction for the park beach. Confirm park access and collecting rules.", (("State tourism guide", "https://www.visitflorida.com/places-to-go/central-west/honeymoon-island/"), ("State park access", "https://www.floridastateparks.org/parks-and-trails/honeymoon-island-state-park"))),
    "st-pete-beach": ("Pass-a-Grille and Upham Beach", "The state tourism guide identifies shelling and shells along this coastline. Stay off dunes and respect wildlife closures. Confirm permission before collecting.", (("State tourism beach guide", "https://www.visitflorida.com/travel-ideas/articles/beach-guide-st-pete-beach/"),)),
    "cape-hatteras": ("Cape Hatteras National Seashore", "The NPS superintendent's compendium allows limited noncommercial collection of uninhabited seashells (one 5-gallon bucket). Check current compendium and beach closures; leave occupied shells alone.", (("NPS laws and policies", "https://home.nps.gov/caha/learn/management/lawsandpolicies.htm"),)),
    "ocracoke": ("Ocracoke beaches, Cape Hatteras National Seashore", "The NPS compendium applies within the national seashore: limited noncommercial collection of uninhabited shells (one 5-gallon bucket). The reference station is in Pamlico Sound, not on the ocean beach. Check current closures and rules.", (("NPS laws and policies", "https://home.nps.gov/caha/learn/management/lawsandpolicies.htm"),)),
    "port-aransas": ("Port Aransas Gulf beaches", "The local tourism guide describes shelling along the Gulf shore and recommends low-tide observation. Leave living animals undisturbed; confirm local collecting rules and avoid jetties and channels.", (("Local tourism shelling guide", "https://www.portaransas.org/blog/stories/post/gone-shelling/"),)),

    "sanibel-island": (
        "Blind Pass Beach Park",
        "City guidance identifies Blind Pass as a shelling destination but prohibits swimming because of strong currents. Sanibel prohibits live shelling; all shelling is prohibited in Ding Darling refuge waters.",
        (("City shelling rules", "https://mysanibel.com/489/Shelling-Regulations"),
         ("Blind Pass access and warnings", "https://mysanibel.com/547/Blind-Pass-Beach-Park-Information")),
    ),
    "marco-island": (
        "Tigertail Beach Park",
        "Collier County identifies shelling at Tigertail. The park lists hours from 6 AM to sunset; confirm access, posted restrictions and hours before visiting. Do not cross tidal channels or wade through the lagoon to reach shells.",
        (("Collier County beach guide", "https://www.collierparks.com/Parks-and-Beaches/Beaches"),
         ("Tigertail visitor information", "https://www.collierparks.com/Parks-and-Beaches/Beaches/Tigertail-Beach%C2%A0Park")),
    ),
    "fort-myers-beach": (
        "Estero Island public beach accesses",
        "The town lists public access points, including Newton Beach Park. Lee County restricts collecting or possessing shells with living organisms. Respect posted wildlife nesting closures and private property boundaries.",
        (("Town beach access information", "https://www.fortmyersbeachfl.gov/102/Beaches"),
         ("Town beach rules", "https://www.fortmyersbeachfl.gov/DocumentCenter/View/24697/Visitors-Guide---Rules-and-Regulations-October-2025")),
    ),
    "naples": (
        "Naples Gulf beach accesses",
        "The city distinguishes resident-only parking from metered visitor access. Specific permission to collect shells at every access has not been verified; observe and photograph unless the responsible authority confirms collection is permitted.",
        (("City visitor parking and beach rules", "https://www.naplesgov.com/finance/page/beach-parking-information"),),
    ),
}

def page_path(loc):
    return loc["page_path"].removesuffix("index.html") + "shelling/index.html"

def inject_link(html, path=None):
    html = re.sub(r"<!-- SHELLING_LINK_START -->.*?<!-- SHELLING_LINK_END -->", "", html, flags=re.DOTALL)
    if not path:
        return html
    url = escape("/" + path.removesuffix("index.html"), quote=True)
    card = f'<!-- SHELLING_LINK_START --><section class="section"><a class="info-card activity-parent-card" style="display:block" href="{url}"><h2>Shelling Planner</h2><p>Compare daylight low tides and check local beach and shell collecting rules.</p><span class="card-arrow">Plan a beach visit →</span></a></section><!-- SHELLING_LINK_END -->'
    return html.replace("</main>", card + "</main>", 1)

def guidance(loc=None):
    florida = f'<a href="{FWC}">Florida FWC shell collecting rules</a> · ' if loc and loc.get("state_code") == "FL" else ""
    return f'''<article class="info-card"><h2>Shelling rules and beach safety</h2><p>This planner is for observing and, only where explicitly permitted, collecting empty shells. Leave living or occupied shells, sand dollars, sea stars and other wildlife undisturbed. Protected areas may prohibit even empty-shell collecting. Check posted rules, current beach closures, waves, weather and the incoming tide; never cross channels or enter exposed shoals based on these predictions.</p><p>{florida}<a href="https://www.weather.gov/">Current official weather alerts</a></p><p><small>Official references reviewed December 30–31, 2026. Beach access and closures are not monitored live. This is not a shellfish food-harvesting guide.</small></p></article>'''

def render_shelling(root, locations):
    pages, cards = {}, []
    for slug, (spot, note, sources) in GUIDES.items():
        loc = locations.get(slug)
        if not loc or loc["status"] != "Live NOAA":
            continue
        now = datetime.now(ZoneInfo(loc["timezone"])).replace(tzinfo=None)
        today = now.date()
        data = read_cache(root, loc, today)
        if not data:
            continue
        events = []
        for e in data["events"]:
            if e["type"] != "L":
                continue
            stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
            if stamp < now:
                continue
            daylight, sun = daylight_details(stamp, loc)
            if daylight == "1":
                events.append((stamp, e["v"], sun))
        events.sort(key=lambda r: r[0])
        lowest = sorted((r for r in events if r[0].date() < today + timedelta(days=30)), key=lambda r: (r[1], r[0]))[:5]

        def table(rows):
            if not rows:
                return "<p>No upcoming daylight low tides in this window.</p>"
            body = "".join(f'<tr><td>{stamp:%a, %b %d, %Y}</td><td>{stamp:%I:%M %p}</td><td>{height:.3f} ft</td><td>{escape(sun)}</td></tr>' for stamp, height, sun in rows)
            return f'<div style="overflow-x:auto"><table style="width:100%;text-align:left"><thead><tr><th>Date</th><th>Low tide</th><th>Height (MLLW)</th><th>Estimated sunrise–sunset</th></tr></thead><tbody>{body}</tbody></table></div>'

        path = page_path(loc)
        name = escape(loc["name"])
        links = " · ".join(f'<a style="text-decoration:underline" href="{escape(url, quote=True)}">{escape(label)}</a>' for label, url in sources)
        coverage = escape(coverage_disclosure(loc) or "")
        parent = "/" + loc["page_path"].removesuffix("index.html")
        body = f'''<section class="section"><h1>{name} Shelling Planner</h1>
        <article class="info-card"><h2>{escape(spot)}</h2><p>{escape(note)}</p><p>{links}</p>
        <p><strong>Regional NOAA reference:</strong> {escape(loc["station_name"])} ({escape(loc["station"])}). {coverage} This reference is not necessarily an on-site beach gauge: local tide timing and height may differ. Heights are relative to MLLW, not beach water depth.</p></article>
        <article class="info-card"><h2>Lowest predicted daylight tides in the next 30 days</h2><p>Up to five events ranked solely by station tide height. These are not predictions of shell abundance, safe access or permission to collect. No verified shelling-height threshold is available.</p>{table(lowest)}</article>
        <article class="info-card"><h2>Upcoming daylight low tide calendar</h2><p>{today.isoformat()} through {escape(data["end"])} · {escape(loc["time_label"])} · {len(events)} events. Daylight is estimated at the representative shore point, not verified access hours. Events earlier than generation time are omitted.</p>{table(events)}</article>
        <p><a href="/shelling/">All shelling locations</a> · <a href="{parent}">Local tide chart</a> · <a href="https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={escape(loc["station"])}">NOAA predictions</a></p>{guidance(loc)}</section>'''
        pages[path] = _shell(f'{loc["name"]} Shelling – Low Tide Calendar | CoastalNow', f'Compare upcoming daylight low tides near {loc["name"]}, regional NOAA tide predictions, beach access and official shell collecting restrictions.', "/", body, path, [("Home",""),("Shelling",HUB),(loc["name"],path)])
        cards.append(f'<a class="info-card" style="display:block" href="/{path.removesuffix("index.html")}"><h3>{name}</h3><p>{escape(spot)}</p><p>{len(events)} upcoming daylight low tides</p></a>')
    if cards:
        pages[HUB] = _shell("U.S. Shelling Planner – Daylight Low Tide Calendar | CoastalNow", "Compare U.S. shelling locations, upcoming NOAA daylight low tides and local beach access and collecting rules.", "/", '<section class="section"><h1>Shelling Planner</h1><p>Compare coastal beach locations using regional NOAA tide predictions and official visitor guidance. Low tide does not guarantee shell abundance or safe access.</p><div class="directory-grid">'+"".join(cards)+"</div>"+guidance()+"</section>", HUB, [("Home",""),("Shelling",HUB)])
    return pages
