"""Search indexing policy and static SEO artifact helpers for CoastalNow."""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from html import escape

from activities.paths import activity_page_path
from activities.registry import ACTIVITIES, activity_enabled_for_location
from weekly_tide_comparison import render_weekly_tide_comparison
from low_tide_finder import ASSET_VERSION as LOW_TIDE_FINDER_VERSION, render_low_tide_finder

SITE_ORIGIN = "https://coastalnowtides.com"
TRUST_PAGE_PATHS = (
    "about/index.html",
    "privacy/index.html",
    "contact/index.html",
)
SEARCH_CONTEXT_PATTERN = re.compile(
    r"<!-- SEARCH_CONTEXT_START -->.*?<!-- SEARCH_CONTEXT_END -->",
    re.DOTALL,
)
WEEKLY_TIDE_COMPARE_PATTERN = re.compile(
    r"<!-- WEEKLY_TIDE_COMPARE_START -->.*?<!-- WEEKLY_TIDE_COMPARE_END -->",
    re.DOTALL,
)
LOW_TIDE_FINDER_PATTERN = re.compile(
    r"<!-- LOW_TIDE_FINDER_START -->.*?<!-- LOW_TIDE_FINDER_END -->",
    re.DOTALL,
)


def canonical_url(path: str) -> str:
    clean = (path or "").strip().lstrip("/")
    if clean in {"", "index.html"}:
        return SITE_ORIGIN + "/"
    if clean.endswith("index.html"):
        clean = clean[: -len("index.html")]
    if not clean.endswith("/") and "." not in clean.rsplit("/", 1)[-1]:
        clean += "/"
    return f"{SITE_ORIGIN}/{clean}"


def robots_directive(location: dict) -> str:
    return "index,follow" if location.get("status") == "Live NOAA" else "noindex,follow"


def activity_robots_directive(result: dict | None) -> str:
    """Keep useful generated Activity pages indexable without masking true data failure.

    Limited days remain indexable because the page still carries useful tide, wind,
    wave, weather, attribution and methodology content. A page stays noindex only
    when no Activity result exists or both Today and Tomorrow are unavailable.
    """
    if not result:
        return "noindex,follow"
    for day_key in ("today", "tomorrow"):
        day = result.get(day_key)
        if isinstance(day, dict) and day.get("status") not in {None, "", "Unavailable"}:
            return "index,follow"
    return "noindex,follow"


def breadcrumb_json_ld(items: list[tuple[str, str]]) -> str:
    payload = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "name": name,
                "item": canonical_url(path),
            }
            for index, (name, path) in enumerate(items, 1)
        ],
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )


def activity_breadcrumbs(location: dict, activity_slug: str, activity_label: str) -> list[tuple[str, str]]:
    return [
        ("Home", ""),
        (location["state"], f'tides/{location["state_slug"]}/index.html'),
        (location["name"], location["page_path"]),
        (activity_label, activity_page_path(location, activity_slug)),
    ]


def activity_seo_tags(location: dict, activity_slug: str, result: dict, activity_label: str | None = None) -> str:
    label = activity_label or activity_slug.replace("-", " ").title()
    path = activity_page_path(location, activity_slug)
    return (
        f'<meta name="robots" content="{activity_robots_directive(result)}">\n'
        f'<link rel="canonical" href="{canonical_url(path)}">\n'
        + breadcrumb_json_ld(activity_breadcrumbs(location, activity_slug, label))
        + "\n"
    )


def activity_hub_seo_tags(activity_slug: str, activity_label: str | None = None) -> str:
    label = activity_label or activity_slug.replace("-", " ").title()
    path = f"{activity_slug}/index.html"
    return (
        '<meta name="robots" content="index,follow">\n'
        f'<link rel="canonical" href="{canonical_url(path)}">\n'
        + breadcrumb_json_ld([("Home", ""), (label, path)])
        + "\n"
    )


def build_sitemap(
    locations: dict[str, dict],
    activity_inventory: dict[str, dict[str, dict]] | None = None,
    *, extra_paths=(),
) -> str:
    urls = {
        canonical_url(""),
        canonical_url("methodology/index.html"),
        *(canonical_url(path) for path in TRUST_PAGE_PATHS),
    }
    for location in locations.values():
        urls.add(canonical_url(f'tides/{location["state_slug"]}/index.html'))
        if location.get("status") == "Live NOAA":
            urls.add(canonical_url(location["page_path"]))

    if activity_inventory is not None:
        for activity_slug, results in activity_inventory.items():
            activity = ACTIVITIES.get(activity_slug)
            if not activity or not activity.get("enabled"):
                continue
            urls.add(canonical_url(f"{activity_slug}/index.html"))
            for location_slug, result in results.items():
                location = locations.get(location_slug)
                if (
                    location
                    and activity_enabled_for_location(activity, location_slug)
                    and activity_robots_directive(result) == "index,follow"
                ):
                    urls.add(canonical_url(activity_page_path(location, activity_slug)))

    urls.update(canonical_url(path) for path in extra_paths)
    rows = "\n".join(f"  <url><loc>{escape(url)}</loc></url>" for url in sorted(urls))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{rows}\n"
        "</urlset>\n"
    )


def build_robots_txt() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {SITE_ORIGIN}/sitemap.xml\n"
    )


def location_breadcrumbs(location: dict) -> list[tuple[str, str]]:
    return [
        ("Home", ""),
        (location["state"], f'tides/{location["state_slug"]}/index.html'),
        (location["name"], location["page_path"]),
    ]


def _format_tide_time(raw: str) -> str:
    value = datetime.strptime(raw, "%Y-%m-%d %H:%M").strftime("%I:%M %p")
    return value[1:] if value.startswith("0") else value


def _format_tide_height(value) -> str:
    return f"{0.0 if round(float(value), 2) == 0 else float(value):.2f}".rstrip("0").rstrip(".")


def _today_tide_summary(location: dict, tide_data: dict | None) -> str:
    context = location.get("search_context") or {}
    if not context.get("today_summary") or not tide_data:
        return ""
    generated_at_local = tide_data.get("generated_at_local") or ""
    local_day = generated_at_local[:10]
    if not local_day:
        return ""
    events = [
        item
        for item in (tide_data.get("hilo") or [])
        if isinstance(item, dict) and str(item.get("t", "")).startswith(local_day)
    ]
    highs = [item for item in events if item.get("type") == "H"]
    lows = [item for item in events if item.get("type") == "L"]
    if not highs or not lows:
        return ""
    high = max(highs, key=lambda item: float(item["v"]))
    low = min(lows, key=lambda item: float(item["v"]))
    return (
        f'{location["name"]} tides today reach a predicted high of {_format_tide_height(high["v"])} ft '
        f'at {_format_tide_time(high["t"])} and a predicted low of {_format_tide_height(low["v"])} ft '
        f'at {_format_tide_time(low["t"])}, {location.get("time_label", "local time")}.'
    )


CTR_TIDE_ANSWER_PATTERN = re.compile(
    r"<!-- CTR_TIDE_ANSWER_START -->.*?<!-- CTR_TIDE_ANSWER_END -->", re.DOTALL
)


def _ctr_tide_answer(location: dict, tide_data: dict | None) -> str:
    """Dated, visible answers from the same verified prediction data as the chart."""
    if location.get("status") != "Live NOAA" or not tide_data:
        return ""
    if tide_data.get("mode") != "live" or tide_data.get("source") != "NOAA/NOS/CO-OPS":
        return ""
    if str((tide_data.get("station") or {}).get("id")) != str(location.get("station")):
        return ""
    if tide_data.get("units") != "feet":
        return ""
    try:
        start = date.fromisoformat(tide_data["range"]["start"])
        if datetime.fromisoformat(tide_data["generated_at_local"]).date() != start:
            return ""
    except (KeyError, ValueError, TypeError):
        return ""
    sections = []
    for offset, day_label in enumerate(("Today", "Tomorrow")):
        day = start + timedelta(days=offset)
        events = [
            event for event in tide_data.get("hilo", [])
            if str(event.get("t", "")).startswith(day.isoformat() + " ")
        ]
        if not events:
            continue
        lines = []
        for code, name in (("H", "High"), ("L", "Low")):
            times = [
                f'{_format_tide_time(item["t"])} ({_format_tide_height(item["v"])} ft)'
                for item in sorted(events, key=lambda item: item["t"])
                if item.get("type") == code
            ]
            text = ", ".join(times) + "." if times else "no prediction available for this date."
            lines.append(f'<p><strong>{name} tide:</strong> {escape(text)}</p>')
        display_date = f'{day:%B} {day.day}, {day.year}'
        sections.append(f'<h3>{day_label} · {display_date}</h3>' + "".join(lines))
    if not sections:
        return ""
    return (
        '<!-- CTR_TIDE_ANSWER_START -->'
        '<section class="section local-search-context"><article class="info-card">'
        f'<h2>What time are high and low tides in {escape(location["name"])}?</h2>'
        + "".join(sections)
        + f'<p>NOAA predictions for {escape(location["station_name"])} '
        f'(station {escape(str(location["station"]))}), {escape(location["time_label"])}. '
        'Dates refer to the forecast snapshot, not observed water levels.</p>'
        '</article></section><!-- CTR_TIDE_ANSWER_END -->'
    )


def _search_context_html(location: dict, tide_data: dict | None = None) -> str:
    context = location.get("search_context")
    if not context:
        if location.get("status") != "Live NOAA" or not location.get("station"):
            return ""
        from locations import coverage_disclosure
        station = str(location["station"])
        source = coverage_disclosure(location) or (
            f'{location["name"]} uses NOAA station {location["station_name"]} ({station}).'
        )
        prediction = (
            "NOAA supplies high and low events; the curve between them is a derived illustration."
            if location.get("prediction_mode") == "hilo-derived" else
            "The chart uses NOAA interval predictions in addition to high and low tide events."
        )
        context = {
            "title": f'{location["name"]} tide station and forecast coverage',
            "paragraphs": [source, prediction,
                f'Times are shown in {location["time_label"]}; predicted heights use the configured {location.get("datum", "MLLW")} datum, not measured water depth.'],
        }
    title = escape(context.get("title") or "Local tide context")
    paragraph_values = []
    today_summary = _today_tide_summary(location, tide_data)
    if today_summary:
        paragraph_values.append(today_summary)
    paragraph_values.extend(
        paragraph for paragraph in (context.get("paragraphs") or []) if paragraph
    )
    paragraphs = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraph_values)
    if not paragraphs:
        return ""
    related_links = context.get("related_links") or []
    related_html = ""
    if related_links:
        links = " · ".join(
            f'<a href="{escape(link.get("href", ""), quote=True)}"><strong>{escape(link.get("label", "Nearby tides"))}</strong></a>'
            for link in related_links
            if link.get("href")
        )
        if links:
            related_html = f'<p class="local-search-links">Compare nearby tides: {links}</p>'
    return (
        '<!-- SEARCH_CONTEXT_START -->'
        '<section class="section local-search-context"><article class="info-card">'
        '<p class="eyebrow">LOCAL TIDE CONTEXT</p>'
        f"<h2>{title}</h2>{paragraphs}{related_html}"
        '</article></section>'
        '<!-- SEARCH_CONTEXT_END -->'
    )


C2_TIDE_ASSET_VERSION = "20261012-value-1"

C2_FLORIDA_ATLANTIC = {
    "miami-beach",
    "fort-lauderdale",
    "daytona-beach",
    "cocoa-beach",
    "key-biscayne",
    "west-palm-beach",
    "pompano-beach",
    "jacksonville-beach",
    "sebastian-inlet",
}
C2_FLORIDA_KEYS = {"key-west"}
C2_OUTER_BANKS = {
    "nags-head",
    "kitty-hawk",
    "kill-devil-hills",
    "cape-hatteras",
    "ocracoke",
    "corolla",
}


def _c2_region_key(location: dict) -> str:
    state_slug = location["state_slug"]
    slug = location["slug"]
    if state_slug == "california":
        return "california"
    if state_slug == "florida":
        if slug in C2_FLORIDA_KEYS:
            return "florida-keys"
        if slug in C2_FLORIDA_ATLANTIC:
            return "florida-atlantic"
        return "florida-gulf"
    if state_slug == "north-carolina":
        return "outer-banks" if slug in C2_OUTER_BANKS else "carolinas"
    if state_slug == "south-carolina":
        return "carolinas"
    if state_slug == "oregon":
        return "oregon"
    if state_slug == "texas":
        # Reuse the established Gulf shoreline illustration without changing
        # shared CSS or its cache URL for any existing indexed Tide page.
        return "florida-gulf"
    return "northeast"
C2_TIDE_STYLESHEET = (
    f'<link rel="stylesheet" href="/assets/malibu-c2.css?v={C2_TIDE_ASSET_VERSION}" '
    'data-coastalnow-design="tide-c2">\n'
)


def _c2_section_tabs(location: dict) -> str:
    """Render C2 navigation only for activities that are public at this location."""
    state_slug = location["state_slug"]
    slug = location["slug"]
    base = f"/tides/{state_slug}/{slug}"
    items = [
        '<a href="#overview">Overview</a>',
        '<a href="#tide-chart">Tide chart</a>',
    ]
    for activity_slug in ("fishing", "surfing"):
        activity = ACTIVITIES.get(activity_slug)
        if activity and activity_enabled_for_location(activity, slug):
            items.append(
                f'<a href="{base}/{activity_slug}/">{escape(activity["label"])}</a>'
            )
    items.append('<a href="#data">Data</a>')
    label = escape(f'{location["name"]} page sections', quote=True)
    return f'<nav class="c2-section-tabs" aria-label="{label}">' + "".join(items) + "</nav>"


def _apply_tide_c2_design(html: str, location: dict) -> str:
    """Apply the production C2 visual system to every Tide location."""
    slug = location["slug"]
    region = _c2_region_key(location)

    if 'data-coastalnow-design="tide-c2"' not in html:
        html = re.sub(
            r"</head>",
            C2_TIDE_STYLESHEET + "</head>",
            html,
            count=1,
            flags=re.IGNORECASE,
        )

    body_class = f'c2-tide c2-region-{region} c2-{slug}'
    if f'class="{body_class}"' not in html:
        html = re.sub(
            r"<body>",
            f'<body class="{body_class}">',
            html,
            count=1,
            flags=re.IGNORECASE,
        )

    if 'class="c2-section-tabs"' not in html:
        hero = re.search(r'<section class="hero">.*?</section>', html, flags=re.IGNORECASE | re.DOTALL)
        if not hero:
            raise ValueError(f"{slug} C2 design requires the Tide hero section")
        html = html[: hero.end()] + "\n" + _c2_section_tabs(location) + html[hero.end() :]

    if 'id="overview"' not in html:
        html = re.sub(
            r'<section class="section">\s*<div class="section-head">',
            '<section class="section" id="overview"><div class="section-head">',
            html,
            count=1,
            flags=re.IGNORECASE,
        )

    if 'id="tide-chart"' not in html:
        html = html.replace(
            '<section class="section chart-card">',
            '<section class="section chart-card" id="tide-chart">',
            1,
        )
    return html


def _enrich_location_body(html: str, location: dict, tide_data: dict | None = None) -> str:
    """Keep editorial context and trust navigation stable across Tide refreshes."""
    html = re.sub(
        r'\s*<div class="ad-slot">\s*<div><span>ADVERTISEMENT</span>AdSense placement after core tide information</div>\s*</div>',
        "",
        html,
        count=1,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r'\s*<div class="ad-slot">\s*<div><span>ADVERTISEMENT</span>Second AdSense placement</div>\s*</div>',
        "",
        html,
        count=1,
        flags=re.IGNORECASE,
    )

    answer = "" if 'class="data-notice error"' in html or 'Technical preview:' in html else _ctr_tide_answer(location, tide_data)
    if CTR_TIDE_ANSWER_PATTERN.search(html):
        html = CTR_TIDE_ANSWER_PATTERN.sub(lambda _: answer, html, count=1)
    elif answer:
        chart = re.search(r'<section class="section chart-card"(?: id="tide-chart")?>', html)
        if not chart:
            raise ValueError(f'Missing chart insertion point: {location["slug"]}')
        html = html[:chart.start()] + answer + "\n" + html[chart.start():]

    weekly_comparison = render_weekly_tide_comparison(tide_data)
    if WEEKLY_TIDE_COMPARE_PATTERN.search(html):
        html = WEEKLY_TIDE_COMPARE_PATTERN.sub(weekly_comparison, html, count=1)
    elif weekly_comparison:
        marker = '<section class="section lower-grid">'
        if marker not in html:
            raise ValueError(f'Missing weekly tide comparison insertion point: {location.get("slug", "unknown")}')
        html = html.replace(marker, weekly_comparison + "\n\n  " + marker, 1)

    # Optional visitor tool: use existing verified NOAA data without changing SEO
    # metadata, Tide values, URLs or the published forecast data.
    low_tide_finder = render_low_tide_finder(tide_data, location)
    if LOW_TIDE_FINDER_PATTERN.search(html):
        html = LOW_TIDE_FINDER_PATTERN.sub(low_tide_finder, html, count=1)
    elif low_tide_finder:
        insert_before = (
            "<!-- WEEKLY_TIDE_COMPARE_START -->"
            if "<!-- WEEKLY_TIDE_COMPARE_START -->" in html
            else '<section class="section lower-grid">'
        )
        if insert_before not in html:
            raise ValueError(f'Missing Tide tool insertion point: {location.get("slug", "unknown")}')
        html = html.replace(insert_before, low_tide_finder + "\n\n  " + insert_before, 1)

    # Feature assets are scoped to pilot pages so the other 58 Tide pages
    # retain their existing stylesheet URL and HTML structure.
    pilot_style = (
        f'<link rel="stylesheet" href="/assets/low-tide-finder.css?v={LOW_TIDE_FINDER_VERSION}" '
        'data-coastalnow-low-tide-finder="style">\n'
    )
    if low_tide_finder:
        if pilot_style not in html and "</head>" in html.lower():
            html = re.sub(r"</head>", pilot_style + "</head>", html, count=1, flags=re.IGNORECASE)
    else:
        html = html.replace(pilot_style, "")

    context_block = _search_context_html(location, tide_data)
    if SEARCH_CONTEXT_PATTERN.search(html):
        html = SEARCH_CONTEXT_PATTERN.sub(context_block, html, count=1)
    elif context_block:
        marker = '<section class="section lower-grid">'
        if marker in html:
            html = html.replace(marker, context_block + "\n\n  " + marker, 1)
        else:
            raise ValueError(f'Location page has no local-guide insertion point: {location.get("slug", "unknown")}')

    if "Methodology" not in html:
        footer_marker = '<div class="footer-links">'
        if footer_marker in html:
            html = html.replace(
                footer_marker,
                footer_marker + '<a href="../../../methodology/index.html">Methodology</a>',
                1,
            )
    return html


def normalize_location_html(
    html: str,
    location: dict,
    tide_data: dict | None = None,
    *,
    apply_c2: bool = True,
) -> str:
    """Apply current content, title, description, indexing, canonical, and breadcrumb policy."""
    html = _enrich_location_body(html, location, tide_data)
    if apply_c2:
        html = _apply_tide_c2_design(html, location)
    canonical = canonical_url(location["page_path"])
    title = escape(location["page_title"])
    description = escape(location["meta_description"], quote=True)

    if not re.search(r"<title[^>]*>.*?</title>", html, flags=re.IGNORECASE | re.DOTALL):
        raise ValueError(f'Location page has no title: {location.get("slug", "unknown")}')
    html = re.sub(
        r"<title[^>]*>.*?</title>",
        f"<title>{title}</title>",
        html,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )
    html = re.sub(
        r'<meta\s+name=["\']description["\'][^>]*>\s*',
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r'<link\s+rel=["\']canonical["\'][^>]*>\s*',
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r'<meta\s+name=["\']robots["\'][^>]*>\s*',
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r'<script\s+type=["\']application/ld\+json["\'][^>]*>.*?BreadcrumbList.*?</script>\s*',
        "",
        html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    tags = (
        f'<meta name="description" content="{description}">\n'
        f'<meta name="robots" content="{robots_directive(location)}">\n'
        f'<link rel="canonical" href="{canonical}">\n'
        + breadcrumb_json_ld(location_breadcrumbs(location))
        + "\n"
    )
    if "</head>" not in html.lower():
        raise ValueError(f'Location page has no </head>: {location.get("slug", "unknown")}')
    return re.sub(r"</head>", tags + "</head>", html, count=1, flags=re.IGNORECASE)


def normalize_preview_html(html: str, location: dict) -> str:
    """Backward-compatible Preview normalizer used by tests and migration code."""
    if location.get("status") == "Live NOAA":
        raise ValueError("normalize_preview_html requires a Preview location")
    return normalize_location_html(html, location, apply_c2=False)
