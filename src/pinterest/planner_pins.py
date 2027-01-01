"""Independent, immutable monthly planner pins; no network calls or fake data."""
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
from locations import LOCATIONS
from tide_calendar import read_cache
from negative_tides import daylight_details
from king_tides import PROJECTS
from pinterest.render import _font, _fit_font, BOLD_FONT, REGULAR_FONT, _draw_website_logo_mark
from pinterest.rss import BASE_URL, MEDIA_NS

# Two distinct locations per service initially, not a bulk duplicate-pin release.
PILOTS = {
    "negative-tides": ("san-diego", "oceanside"),
    "tide-pools": ("san-diego", "santa-cruz"),
    "shelling": ("sanibel-island", "marco-island"),
    "clamming": ("seaside", "lincoln-city"),
    "king-tides": ("san-diego", "cannon-beach"),
}
LABELS = {"negative-tides":"MINUS TIDES","tide-pools":"TIDE POOL GUIDE","shelling":"SHELLING PLANNER","clamming":"CLAMMING RULES","king-tides":"KING TIDES"}
COLORS = {"negative-tides":"#087f8c","tide-pools":"#246e62","shelling":"#a65d31","clamming":"#476653","king-tides":"#345c91"}

def content(kind, loc, root, as_of):
    """Return durable copy, or month-specific official/predicted dates."""
    if kind == "clamming":
        return ["CHECK HARVEST STATUS", "License and species limits", "Official closure notices"], "Check current official closures before harvesting."
    if kind == "tide-pools":
        return ["DAYLIGHT LOW TIDES", "Official visitor guidance", "Check access and wave alerts"], "Low tide is not a safe-access guarantee."
    if kind == "king-tides":
        project = PROJECTS.get(loc["state_code"])
        if not project:
            return None
        windows = [(a,b) for a,b in project[2] if b >= as_of.isoformat()]
        if not windows:
            return None
        a,b = windows[0]
        start,end = date.fromisoformat(a),date.fromisoformat(b)
        return [f"{start:%b %d} – {end:%b %d, %Y}", "Official regional dates", "See local high tide times"], "Stay above the surf and floodwater."
    data = read_cache(root, loc, as_of) or read_cache(root, loc, as_of-timedelta(days=1))
    if not data:
        return None
    end = min(as_of+timedelta(days=29),date.fromisoformat(data["end"]))
    events = []
    for e in data["events"]:
        stamp = datetime.strptime(e["t"], "%Y-%m-%d %H:%M")
        if e["type"] != "L" or not as_of.replace(day=1)+timedelta(days=7) <= stamp.date() <= end:
            continue
        if daylight_details(stamp, loc)[0] != "1" or (kind=="negative-tides" and e["v"]>=0):
            continue
        events.append((e["v"],stamp))
    if not events:
        return None
    rows = [f"{t:%b %d}  |  {t:%I:%M %p}  |  {v:.2f} ft" for v,t in sorted(events)[:3]]
    return rows, "NOAA station predictions; local conditions vary."

def render(path, kind, loc, rows, caution, edition):
    image = Image.new("RGBA",(1000,1500),"#f4f5f0")
    d = ImageDraw.Draw(image)
    accent=COLORS[kind]
    d.rectangle((0,0,1000,490),fill="#102b3b")
    d.rectangle((0,0,1000,18),fill=accent)
    _draw_website_logo_mark(image,64,56,70)
    d.text((154,66),"CoastalNow",font=_font(BOLD_FONT,44),fill="white")
    def line(text,x,y,maxsize=60,minsize=25,width=864,color="#102b3b",bold=True):
        font=_fit_font(d,text,maxsize,minsize,width,BOLD_FONT if bold else REGULAR_FONT)
        d.text((x,y),text,font=font,fill=color)
    line(LABELS[kind],64,180,64,35,color="#b7e8e6")
    line(loc["name"],64,270,104,40,color="white")
    line(loc["state"],64,390,42,28,color="white",bold=False)
    line("PLAN YOUR VISIT",64,550,42,30,color=accent)
    for i,row in enumerate(rows):
        y=630+i*150
        d.rounded_rectangle((64,y,936,y+126),radius=22,fill="white")
        d.rectangle((64,y+18,74,y+108),fill=accent)
        line(row,100,y+36,45,24,width=810)
    line(caution,64,1130,29,19,bold=False)
    line("Check the latest official information",64,1190,30,22,bold=False)
    d.rounded_rectangle((64,1290,936,1400),radius=24,fill=accent)
    line("VIEW CALENDAR  •  coastalnowtides.com",100,1325,36,24,width=790,color="white")
    line("NOAA / official local guidance  |  "+edition,64,1440,23,17,bold=False)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    image.convert("RGB").save(tmp,format="PNG",optimize=True)
    tmp.replace(path)

def generate_planners(root, as_of):
    root=Path(root)
    sitemap=root/"sitemap.xml"
    if as_of < date(2027,1,1) or not sitemap.exists():
        return []
    urls={e.text for e in ET.parse(sitemap).getroot().iter() if e.tag.endswith("}loc")}
    outputs=[]
    for kind, slugs in PILOTS.items():
        rss=ET.Element("rss",version="2.0")
        channel=ET.SubElement(rss,"channel")
        ET.SubElement(channel,"title").text="CoastalNow "+LABELS[kind].title()
        ET.SubElement(channel,"description").text="Coastal planning information and official guidance."
        ET.SubElement(channel,"link").text=BASE_URL+"/"+kind+"/"
        for slug in slugs:
            loc=LOCATIONS[slug]
            relative=loc["page_path"].removesuffix("index.html")+kind+"/"
            dest=BASE_URL+"/"+relative
            if dest not in urls or not (root/relative/"index.html").is_file():
                continue
            # Monthly dated editions; evergreen safety/guide pins retain identity.
            edition=as_of.strftime("%Y-%m") if kind in {"negative-tides","shelling"} else ("2027-01" if kind=="king-tides" else "guide-v1")
            filename=f"{slug}-{kind}-{edition}.png"
            path=root/"pinterest"/"images"/filename
            info=content(kind,loc,root,as_of)
            if info is None:
                continue
            rows,caution=info
            # Existing monthly image must not carry stale dates: only create dated
            # tide rows at month start, retire after 7 days, retain PNG forever.
            if kind in {"negative-tides","shelling"} and as_of.day>7:
                continue
            if not path.exists():
                render(path,kind,loc,rows,caution,edition)
            item=ET.SubElement(channel,"item")
            ET.SubElement(item,"title").text=f"{loc['name']} | {LABELS[kind].title()} | {edition}"
            ET.SubElement(item,"description").text=f"Visit CoastalNow for updated regional tide predictions and official access guidance. {caution}"
            ET.SubElement(item,"link").text=dest+"?"+urlencode({"utm_source":"pinterest","utm_medium":"organic","utm_campaign":"coastalnow_planners","utm_content":f"{slug}_{kind}_{edition}"})
            ET.SubElement(item,"guid",isPermaLink="false").text=f"coastalnow:planner:{slug}:{kind}:{edition}"
            release=as_of.replace(day=1) if edition!="guide-v1" else date(2027,1,1)
            ET.SubElement(item,"pubDate").text=format_datetime(datetime.combine(release,datetime.min.time(),tzinfo=timezone.utc))
            ET.SubElement(item,f"{{{MEDIA_NS}}}content",url=BASE_URL+"/pinterest/images/"+filename,medium="image",type="image/png",width="1000",height="1500")
        feed=root/"pinterest"/"rss"/(kind+".xml")
        feed.parent.mkdir(parents=True,exist_ok=True)
        tmp=feed.with_suffix(".tmp")
        tmp.write_bytes(ET.tostring(rss,encoding="utf-8",xml_declaration=True))
        tmp.replace(feed)
        outputs.append(feed)
    return outputs
