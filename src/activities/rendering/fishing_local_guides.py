"""Site-specific official fishing/access context for the four new locations.

These editorial notes are not catch forecasts and cannot replace active alerts.
Only current NOAA/NWS forecast inputs feed CoastalNow numerical Fishing Scores.
"""
from __future__ import annotations

from html import escape


NEW_FISHING_GUIDES = {
    "jacksonville-beach": {
        "place": "Jacksonville Beach Fishing Pier and Atlantic beach access",
        "summary": (
            "Jacksonville Beach has a public oceanfront fishing pier and beach access "
            "points. The tide data shown by CoastalNow are predictions from the nearby "
            "Mayport (Bar Pilots Dock) NOAA station, not a sensor on the pier. "
            "The St. Johns River entrance and oceanfront may differ in tide height "
            "and exact turning-point time."
        ),
        "caution": (
            "Use official city access notices, current pier rules and lifeguard "
            "information. A favorable Fishing Score is not a catch prediction or "
            "evidence that wave, rip-current or pier conditions are safe."
        ),
        "source": "City of Jacksonville Beach – Beach Rules",
        "url": "https://www.jacksonvillebeach.org/202/Beach-Rules",
    },
    "sebastian-inlet": {
        "place": "Sebastian Inlet State Park north and south jetties",
        "summary": (
            "Florida State Parks identifies the inlet's two fishing jetties as "
            "shore-fishing destinations. NOAA 8722004 is the Sebastian Inlet bridge "
            "high/low tide station; its predicted water heights are not a "
            "measurement of current speed between the jetties or in the Atlantic surf."
        ),
        "caution": (
            "The inlet can have strong flowing water, surf and slippery rocks. "
            "Check official park advisories and NWS marine and safety alerts before "
            "visiting. The curve displayed between NOAA high/low events is a "
            "derived visualization, not a separate NOAA interval forecast."
        ),
        "source": "Florida State Parks – Beach at Sebastian Inlet",
        "url": "https://www.floridastateparks.org/learn/beach-sebastian-inlet",
    },
    "galveston": {
        "place": "Galveston Gulf shore and Galveston Island State Park fishing",
        "summary": (
            "Texas Parks and Wildlife describes both Gulf beach-side and bay-side "
            "fishing at Galveston Island State Park. CoastalNow uses NOAA Galveston "
            "Pleasure Pier station 8771510 on the Gulf side; predictions at this "
            "station should not be taken as identical at every park bay shoreline."
        ),
        "caution": (
            "Check current park rules, fishing license requirements where applicable "
            "and official marine alerts. Wind, waves and tidal currents can change "
            "conditions separately from the NOAA high/low heights. "
            "The Fishing Score does not predict fish catches or safe wading."
        ),
        "source": "Texas Parks and Wildlife – Galveston Island State Park",
        "url": "https://tpwd.texas.gov/state-parks/galveston-island",
    },
    "port-aransas": {
        "place": "Port Aransas Gulf-side jetty",
        "summary": (
            "Port Aransas has Gulf-facing jetties and shore-fishing access. NOAA "
            "station 8775237 supplies its high/low tide predictions. "
            "Predicted heights at the station are not observed jetty currents, "
            "water depths or wave measurements beside the rocks."
        ),
        "caution": (
            "Rock jetties can be hazardous in surf or strong currents. Verify local "
            "public-access restrictions, current NWS warnings and Texas fishing "
            "regulations. CoastalNow's general score is neither a real-time "
            "fishing report nor a safety guarantee."
        ),
        "source": "Texas Parks and Wildlife – Coastal Jetties",
        "url": "https://tpwd.texas.gov/fishing/sea-center-texas/flora-fauna-guide/jetties",
    },
}


# December 2026 CTR pilot: only these five fishing child pages change.
CTR_FISHING_GUIDES = {
    "seal-beach": {
        "place": "Seal Beach Pier and city beach",
        "summary": "The city identifies the pier as a fishing and walking destination. The tide forecast here uses Long Beach Fire Boat Pier NOAA station 9410678, not a gauge at Seal Beach Pier. Compare predicted tide turning points with the wind and wave forecast for the intended outing.",
        "caution": "Check city pier notices, posted restrictions and lifeguard guidance. Conditions on the deck and in the beach surf can differ.",
        "source": "City of Seal Beach – Main Street Specific Plan",
        "url": "https://www.sealbeachca.gov/Portals/0/Main%20Street%20Specific%20Plan_HE%20Update%20.pdf?ver=2025-10-02-102351-823",
    },
    "malibu": {
        "place": "Malibu Pier at Malibu Lagoon State Beach",
        "summary": "California State Parks lists fishing among the pier activities. CoastalNow uses Santa Monica NOAA station 9410840 for Malibu, so the predictions are reference-station heights rather than conditions measured at Malibu Pier.",
        "caution": "Parts of the pier have been subject to repair closures. Check the State Parks closure update and use only designated open areas; a favorable score cannot establish pier access or safe surf conditions.",
        "source": "California State Parks – Malibu Pier closure updates",
        "url": "https://www.parks.ca.gov/?page_id=31818",
    },
    "pompano-beach": {
        "place": "Fisher Family Pier",
        "summary": "The city provides fishing access information for Fisher Family Pier on the Atlantic waterfront. CoastalNow uses Hillsboro Inlet, Inside NOAA station 8722861. Inlet predictions can differ from the open-ocean pier and do not describe current speed.",
        "caution": "Consult the city's pier information for opening times, fishing fees and restrictions; wind and waves may change conditions independently of predicted tides.",
        "source": "Pompano Beach Parks – Pier Information",
        "url": "https://parks.pompanobeachfl.gov/fisher-family-pier/pier-information",
    },
    "oceanside": {
        "place": "Oceanside Pier",
        "summary": "The city identifies Oceanside Pier as a fishing destination. The tide forecast uses La Jolla NOAA station 9410230, about 24 miles away, as regional reference coverage rather than an Oceanside pier measurement.",
        "caution": "Pier access may change during repairs and weather events. Consult current city information and compare local wind and wave conditions separately from the reference-station tides.",
        "source": "City of Oceanside – Oceanside Pier",
        "url": "https://www.ci.oceanside.ca.us/government/public-works/beaches-pier/pier",
    },
    "holden-beach": {
        "place": "Holden Beach oceanfront and public beach access",
        "summary": "The town identifies marked public beach access points and provides guidance for coastal fishing. CoastalNow uses Bowen Point, Shallotte Inlet NOAA station 8659665; inlet water levels are not necessarily the same as those along the ocean beach or Intracoastal Waterway.",
        "caution": "Verify public access, fishing rules and any pier closures with the town. The page does not measure inlet current speed or guarantee access at low tide.",
        "source": "Town of Holden Beach – Renters’ Information",
        "url": "https://hbtownhall.com/renters-information",
    },
}


def fishing_page_title(location: dict) -> str:
    return f'{location["name"]} Fishing Forecast & Tides Today | CoastalNow'


def fishing_location_guide_html(location: dict) -> str:
    """Return attributable local utility for selected Fishing pages."""
    guide = CTR_FISHING_GUIDES.get(location.get("slug")) or NEW_FISHING_GUIDES.get(location.get("slug"))
    if guide is None:
        if not location.get("station") or not location.get("station_name"):
            return ""
        from locations import coverage_disclosure
        source = coverage_disclosure(location) or f'NOAA tide predictions use {location["station_name"]}.'
        station_url = f'https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={location["station"]}'
        return (
            '<section class="section activity-panel fishing-station-guide">'
            f'<h2>Fishing tide coverage for {escape(location["name"])}</h2>'
            f'<p>{escape(source)}</p>'
            '<p>Compare tide movement with the local wind, waves and official alerts shown above. '
            'The score is not a fish-bite forecast or a safety guarantee. Verify access and local fishing rules separately.</p>'
            f'<p><a href="{escape(station_url, quote=True)}" rel="noopener noreferrer">Official NOAA station predictions</a></p></section>'
        )
    return (
        '<section class="section activity-panel fishing-local-guide" aria-label="Local fishing context">'
        '<div class="section-head"><div><p class="eyebrow">LOCAL FISHING CONTEXT</p>'
        f'<h2>Fishing locations near {escape(location["name"])}</h2></div></div>'
        f'<h3>{escape(guide["place"])}</h3>'
        f'<p>{escape(guide["summary"])}</p>'
        f'<p>{escape(guide["caution"])}</p>'
        '<p><strong>Planning data:</strong> NOAA tide predictions and NWS forecast and '
        'alert information. The numerical Fishing Score is a CoastalNow '
        'rule-based indicator, not a fish-bite forecast and not a safety guarantee.</p>'
        '<p><strong>Local access reference:</strong> '
        f'<a href="{escape(guide["url"], quote=True)}" target="_blank" '
        'rel="noopener noreferrer">'
        f'{escape(guide["source"])}</a> (external official information; '
        'not used as the numerical scoring data source).</p></section>'
    )


def fishing_meta_description(location: dict) -> str:
    local = ", local access information" if (
        location.get("slug") in CTR_FISHING_GUIDES or location.get("slug") in NEW_FISHING_GUIDES
    ) else ""
    return (
        f'{location["name"]}, {location["state"]} fishing forecast for today and tomorrow: '
        f'NOAA tide times, wind, waves, planning scores{local} and marine alerts.'
    )
