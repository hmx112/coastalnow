"""Generate V2 planner pins for all published, data-eligible destinations."""
from datetime import date, datetime, timezone
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from pathlib import Path
from locations import LOCATIONS
from pinterest.rss import BASE_URL, MEDIA_NS
from pinterest.planner_pins import LABELS, content
from pinterest.planner_visual_v2 import art_path, render_visual

def generate_visual_planners(root, as_of, art_root=None):
    root=Path(root)
    sitemap=root/"sitemap.xml"
    if not sitemap.exists() or as_of < date(2027,1,1):
        return []
    urls={e.text for e in ET.parse(sitemap).getroot().iter() if e.tag.endswith("}loc")}
    feeds=[]
    for kind in LABELS:
        art=art_path(kind) if art_root is None else art_path(kind,art_root)
        if art is None:
            print("V2 skipped: approved background missing for "+kind)
            continue
        rss=ET.Element("rss",version="2.0")
        channel=ET.SubElement(rss,"channel")
        ET.SubElement(channel,"title").text="CoastalNow "+LABELS[kind].title()+" Visual Guides"
        ET.SubElement(channel,"description").text="Illustrated coastal guides with official regional planning information."
        ET.SubElement(channel,"link").text=BASE_URL+"/"+kind+"/"
        for slug,loc in sorted(LOCATIONS.items()):
            relative=loc["page_path"].removesuffix("index.html")+kind+"/"
            dest=BASE_URL+"/"+relative
            if dest not in urls or not (root/relative/"index.html").is_file():
                continue
            if kind in {"negative-tides","shelling"} and as_of.day>7:
                continue
            info=content(kind,loc,root,as_of)
            if info is None:
                continue
            rows,caution=info
            if kind=="king-tides":
                from king_tides import PROJECTS
                window=next(((a,b) for a,b in PROJECTS[loc["state_code"]][2] if b>=as_of.isoformat()),None)
                if window is None:
                    continue
                edition=window[0]+"-v2"
            elif kind in {"negative-tides","shelling"}:
                edition=as_of.strftime("%Y-%m")+"-v2"
            else:
                edition="guide-v2"
            filename=f"{slug}-{kind}-{edition}.png"
            path=root/"pinterest"/"images"/filename
            if not path.exists():
                render_visual(path,kind,loc,rows,caution,edition,art)
            item=ET.SubElement(channel,"item")
            ET.SubElement(item,"title").text=f"{loc['name']} | {LABELS[kind].title()} | {edition}"
            ET.SubElement(item,"description").text=f"Illustrative coastal image. Official regional guidance and tide context on CoastalNow. {caution}"
            ET.SubElement(item,"link").text=dest+"?"+urlencode({"utm_source":"pinterest","utm_medium":"organic","utm_campaign":"coastalnow_planners_visual_v2","utm_content":f"{slug}_{kind}_{edition}"})
            ET.SubElement(item,"guid",isPermaLink="false").text=f"coastalnow:planner:{slug}:{kind}:{edition}"
            # Stable issue date, not the daily regeneration time.
            release=as_of.replace(day=1) if edition!="guide-v2" else date(2027,1,1)
            if kind=="king-tides":
                release=date.fromisoformat(window[0]).replace(day=1)
            ET.SubElement(item,"pubDate").text=datetime.combine(release,datetime.min.time(),tzinfo=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
            ET.SubElement(item,f"{{{MEDIA_NS}}}content",url=BASE_URL+"/pinterest/images/"+filename,medium="image",type="image/png",width="1000",height="1500")
        feed=root/"pinterest"/"rss"/(kind+"-v2.xml")
        feed.parent.mkdir(parents=True,exist_ok=True)
        tmp=feed.with_suffix(".tmp")
        tmp.write_bytes(ET.tostring(rss,encoding="utf-8",xml_declaration=True))
        tmp.replace(feed)
        feeds.append(feed)
    return feeds
