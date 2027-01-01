"""Photo-led planner creative. Local approved art only; no runtime image API."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from pinterest.render import _font, _fit_font, BOLD_FONT, REGULAR_FONT, _draw_website_logo_mark

ART_ROOT = Path(__file__).with_name("planner_art")
THEMES = {
    "negative-tides": ("MINUS TIDES", "#087f8c", "#e5f5f5", "VIEW CALENDAR"),
    "tide-pools": ("TIDE POOLS", "#28654d", "#f1f3e9", "PLAN YOUR VISIT"),
    "shelling": ("SHELLING", "#a83f26", "#fbf1df", "SEE LOW TIDE DATES"),
    "clamming": ("CLAMMING", "#405e4d", "#eef1e7", "CHECK RULES"),
    "king-tides": ("KING TIDES", "#254e80", "#e8eff8", "VIEW OFFICIAL DATES"),
}

def art_path(kind, root=ART_ROOT):
    path = root / (kind + ".jpg")
    return path if path.is_file() else None

def render_visual(path, kind, loc, rows, caution, edition, art):
    label, accent, paper, cta = THEMES[kind]
    ink = "#102b3b"
    image = Image.new("RGBA", (1000,1500), paper)
    with Image.open(art) as src:
        photo = ImageOps.fit(src.convert("RGB"), (1000,620), method=Image.Resampling.LANCZOS)
    image.paste(photo,(0,0))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((30,30,445,125), radius=24, fill="#102b3b")
    _draw_website_logo_mark(image,48,45,64)
    def line(value,x,y,size=48,minimum=26,width=900,color=ink,bold=True):
        font=_fit_font(d,value,size,minimum,width,BOLD_FONT if bold else REGULAR_FONT)
        if d.textlength(value,font=font)>width:
            raise ValueError("Text too wide: "+value)
        d.text((x,y),value,font=font,fill=color)
    line("CoastalNow",128,56,42,30,300,"white")
    d.rounded_rectangle((32,535,968,596),radius=18,fill=ink)
    line("Illustrative coastal scene • "+loc["state"],55,548,29,22,885,"white",False)
    d.polygon([(0,620),(240,594),(540,630),(790,605),(1000,590),(1000,658),(0,658)],fill=accent)
    d.polygon([(0,643),(240,617),(540,653),(790,628),(1000,613),(1000,1500),(0,1500)],fill=paper)
    line(loc["name"].upper(),50,665,82,42)
    line(label,50,760,90,42,color=accent)
    if kind in ("negative-tides","shelling"):
        line("LOWEST DAYLIGHT TIDES • "+edition[:7],52,868,35,24,color=accent)
        for i,row in enumerate(rows[:3]):
            y=927+i*100
            d.rounded_rectangle((50,y,950,y+84),radius=20,fill="white")
            d.rectangle((50,y+13,60,y+71),fill=accent)
            parts=row.split("  |  ")
            if len(parts)==3:
                for x,val,w in zip((82,365,690),parts,(260,300,235)):
                    line(val,x,y+20,43,24,w,accent if x==690 else ink)
            else:
                line(row,82,y+20,42,24,835)
    else:
        line({"king-tides":"OFFICIAL REGIONAL DATES","clamming":"RULES & CLOSURES","tide-pools":"PLAN YOUR VISIT"}[kind],52,868,35,24,color=accent)
        for i,row in enumerate(rows[:3]):
            y=927+i*100
            d.rounded_rectangle((50,y,950,y+84),radius=20,fill=accent if i==0 else "white")
            line(row,77,y+20,43,24,840,"white" if i==0 else ink)
    line(caution,50,1240,28,20,900,bold=False)
    line("Regional guidance • Check current conditions",50,1281,27,20,900,bold=False)
    d.rounded_rectangle((50,1340,950,1430),radius=24,fill=accent)
    line(cta+"  →",80,1358,48,27,835,"white")
    line("coastalnowtides.com",50,1450,30,22,900)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    image.convert("RGB").save(tmp,format="PNG",optimize=True)
    tmp.replace(path)
