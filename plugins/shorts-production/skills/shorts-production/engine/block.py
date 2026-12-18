"""Generic block renderer: one block spec (JSON) -> the Short (9:16) and the long-video block (16:9).

A new Short is a data file, never new render code. The scenes come from the channel's scene library
below (SCENES); a scene that doesn't exist yet is added here ONCE and then serves every later Short.

  python block.py check  runs/<slug>/<week>/blocks/<id>.json [--draft]
  python block.py render runs/<slug>/<week>/blocks/<id>.json [--wide] [--no-cta] [--out file.mp4] [--frames 0.5,4,9]

Spec format and rules: skills/shorts-production/references/block-spec.md
"""
import argparse
import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from collage import *  # noqa: E402,F401  (S, W, H, FPS, SR, BG helpers, card_img, stamp_img, place, ...)
from PIL import ImageChops, ImageFilter  # noqa: E402
import shutil  # noqa: E402

REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
ANTON = FONTS["anton"]
WW, WH = 1920, 1080
CROP_Y = (205, 1290)          # the visual band of the 9:16 frame, reused for 16:9
MAP_BOX = (90, 330, 990, 1230)
GREEN = (30, 110, 70)
WATER = (70, 150, 200)
STONE = (170, 172, 176)
COLORS = {"water": WATER, "red": RED, "green": GREEN, "yellow": YEL}
SLOTS = {"top": 300, "upper": 460, "center": 780, "lower": 1000, "bottom": 1150}
SIZES = {"title": {"XL": 130, "L": 116, "M": 90, "S": 70}, "serif": {"L": 70, "M": 56, "S": 46}}
STYLES = {  # card background, text colour
    "paper": (CARD, INK), "yellow": (YEL, INK), "red": (CARD, RED), "alert": (YEL, RED),
}
FORMS = ("MAP", "BEFORE-AFTER", "QA", "NUMBER", "MYTH-FACT", "STORY")
HOOK_SETTLE = 0.4             # s: the hook's 0-s beats start this far before frame 0, so frame 0 is already full
VOICE = dict(voice="pt-BR-FranciscaNeural", rate="+10%", pitch="-2Hz", volume="-5%")
# Per-channel look and voice. A block spec picks its theme by "theme" (or, if absent, "channel"); "accent" (hex) in the
# spec overrides the theme's accent for one block (doodle look: one accent colour per video), and "lockup" overrides the
# channel tag. "collage" is the default theme. Add your own entry here (look = collage | doodle).
THEMES = {
    "collage": dict(look="collage", lockup="MY CHANNEL", tags=("ANTES", "DEPOIS"),
                           tempo=1.15, max_pause=0.2, hold=1.5, cta_line=True, open_hit=True, first_s=2.2),  # Shorts standard: voice +15%, no long pauses, numbers stay 1.5 s, comment CTA
    "doodle": dict(look="doodle", lockup="MY CHANNEL", accent="ff7a3d", tags=("BEFORE", "AFTER"),
                         voice=dict(voice="en-US-AndrewNeural", rate="+2%", pitch="+0Hz", volume="-5%")),
}
THEME = dict(THEMES["collage"])


def apply_theme(spec):
    """Set the module-level look for this process (render workers call it through Block)."""
    global THEME, VOICE
    THEME = dict(THEMES.get(spec.get("theme") or spec.get("channel"), THEMES["collage"]))
    if THEME.get("voice"):
        VOICE = dict(THEME["voice"])
    if THEME["look"] == "doodle":
        import doodle
        THEME["_d"] = doodle
        THEME["_acc"] = doodle.hexrgb(spec.get("accent") or THEME["accent"])
LOOP_TAIL = 0.45
IN_FORCE_MAX_DAYS = 14        # an "é proibido" verdict must be re-checked within 2 weeks of the render
UF_CODE = {}


# ================================================================ helpers
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def kseed(*parts):
    return int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:6], 16) % 997


def auto_card(text, font="title", size="L", style="paper"):
    sz = SIZES[font].get(size, size if isinstance(size, int) else 90)
    if THEME["look"] == "doodle":
        dm, acc = THEME["_d"], THEME["_acc"]
        bg, fg = {"paper": (dm.CARDW, dm.INKD), "yellow": (acc, dm.INKD), "red": (dm.CARDW, acc),
                  "alert": (dm.INKD, acc)}[style]
        return dm.card(text, font, int(sz * (0.92 if font == "title" else 1.12)), bg, fg, kseed(text, style))
    fp = ANTON if font == "title" else SERIF
    bg, fg = STYLES[style]
    tw = ff(fp, sz).getlength(text) / S
    w, h = int(tw + 90), int(sz * 1.35)
    return card_img(f"{text}|{font}|{sz}|{style}", w, h, [(text, fp, sz, fg)], color=bg, seed=kseed(text, style))


# ================================================================ map data (IBGE via geodata-br, cached in geo/)
def _rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0][:: max(1, len(p[0]) // 400)] for p in polys]


_st = json.load(open(os.path.join(HERE, "geo", "br-states.json"), encoding="utf-8"))
STATES = [(f["properties"]["sigla"], _rings(f["geometry"])) for f in _st["features"]]
UF_CODE = {f["properties"]["sigla"]: f["properties"]["codigo_ibg"] for f in _st["features"]}
_MUN = {}


def municipalities(uf):
    if uf not in _MUN:
        path = os.path.join(HERE, "geo", "sp-mun.json" if uf == "SP" else f"mun-{uf}.json")
        if not os.path.exists(path):
            url = f"https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-{UF_CODE[uf]}-mun.json"
            with urllib.request.urlopen(url, timeout=60) as r, open(path, "wb") as f:
                f.write(r.read())
        d = json.load(open(path, encoding="utf-8"))
        _MUN[uf] = [(f["properties"]["name"], _rings(f["geometry"])) for f in d["features"]]
    return _MUN[uf]


def city_rings(city, uf):
    key = norm(city)
    for n, r in municipalities(uf):
        if norm(n) == key:
            return r
    raise SystemExit(f"city not found in IBGE data: {city}/{uf}")


def bbox(rings):
    xs = [x for r in rings for x, _ in r]
    ys = [y for r in rings for _, y in r]
    return min(xs), max(xs), min(ys), max(ys)


def grow(bb, f, minspan=0.0):
    cx, cy = (bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2
    hw, hh = max((bb[1] - bb[0]) * f, minspan) / 2, max((bb[3] - bb[2]) * f, minspan) / 2
    return cx - hw, cx + hw, cy - hh, cy + hh


VIEW_BR = (-74.5, -34.0, -34.5, 6.0)


def lerp_view(a, b, k):
    k = ease(clamp01(k))
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(4))


def projector(view, box=MAP_BOX):
    x0, y0, x1, y1 = box
    lo0, lo1, la0, la1 = view
    c = math.cos(math.radians((la0 + la1) / 2))
    s = min((x1 - x0) / ((lo1 - lo0) * c), (y1 - y0) / (la1 - la0))
    cx, cy = (lo0 + lo1) / 2, (la0 + la1) / 2
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return lambda lon, lat: ((mx + (lon - cx) * c * s) * S, (my - (lat - cy) * s) * S)


_MASK = {}


def map_card(frame, view, uf, uf_k, mun_k, city, city_k):
    x0, y0, x1, y1 = MAP_BOX
    if "m" not in _MASK:
        poly = [(px * S, py * S) for px, py in torn_rect(x0 - 20, y0 - 20, x1 - x0 + 40, y1 - y0 + 40, 0, 77)]
        m = Image.new("L", (W * S, H * S), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        _MASK["m"], _MASK["poly"] = m, poly
    ImageDraw.Draw(frame, "RGBA").polygon([(px + 10 * S, py + 12 * S) for px, py in _MASK["poly"]], fill=(0, 0, 0, 100))
    layer = Image.new("RGBA", (W * S, H * S), SEA + (255,))
    d = ImageDraw.Draw(layer, "RGBA")
    P = projector(view)
    for sig, rings in STATES:
        for r in rings:
            d.polygon([(px + 8 * S, py + 10 * S) for px, py in (P(x, y) for x, y in r)], fill=(0, 0, 0, 70))
    for sig, rings in STATES:
        col = LAND
        if sig == uf and uf_k > 0:
            col = tuple(int(LAND[i] + (YEL[i] - LAND[i]) * clamp01(uf_k)) for i in range(3))
        for r in rings:
            d.polygon([P(x, y) for x, y in r], fill=col, outline=INK, width=int(3 * S))
    if uf and mun_k > 0:
        a = int(110 * clamp01(mun_k))
        for n, rings in municipalities(uf):
            for r in rings:
                d.line([P(x, y) for x, y in r] + [P(*r[0])], fill=(24, 24, 28, a), width=int(2 * S))
    if city and city_k > 0:
        for r in city:
            d.polygon([P(x, y) for x, y in r], fill=RED + (int(200 * clamp01(city_k)),), outline=INK, width=int(4 * S))
    frame.paste(layer, (0, 0), _MASK["m"])
    return P


# ================================================================ props (drawn, original)
def tomb(d, x, y, k=1.0, txt=True, col=STONE):
    w, h = 120 * k, 160 * k
    d.rounded_rectangle([(x - w / 2) * S, (y - h / 2) * S, (x + w / 2) * S, (y + h / 2) * S], int(w / 2 * S), fill=col, outline=INK, width=int(4 * S))
    d.rectangle([(x - w / 2) * S, (y + h / 4) * S, (x + w / 2) * S, (y + h / 2) * S], fill=col, outline=INK, width=int(4 * S))
    if txt:
        d.text((x * S, (y - h * 0.08) * S), "RIP", font=ff(ANTON, 40 * k), fill=INK, anchor="mm")
    d.rectangle([(x - w * 0.7) * S, (y + h / 2) * S, (x + w * 0.7) * S, (y + h / 2 + 12 * k) * S], fill=(90, 130, 70))


def no_sign(d, x, y, r, k):
    if k <= 0:
        return
    r = r * (0.5 + 0.5 * ease_out(clamp01(k)))
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=RED, width=int(r * 0.16 * S))
    a = math.radians(45)
    d.line([((x - r * math.cos(a)) * S, (y - r * math.sin(a)) * S), ((x + r * math.cos(a)) * S, (y + r * math.sin(a)) * S)], fill=RED, width=int(r * 0.16 * S))


def pin(d, x, y, k):
    if k <= 0:
        return
    y = y - (1 - ease_out(clamp01(k))) * 120
    d.ellipse([(x - 30) * S, (y - 110) * S, (x + 30) * S, (y - 50) * S], fill=RED, outline=INK, width=int(4 * S))
    d.polygon([((x - 26) * S, (y - 70) * S), ((x + 26) * S, (y - 70) * S), (x * S, y * S)], fill=RED, outline=INK)
    d.ellipse([(x - 11) * S, (y - 91) * S, (x + 11) * S, (y - 69) * S], fill=CARD)


def doc(d, x, y, lt, title, sub):
    w, h = 560, 640
    d.polygon([(px * S, py * S) for px, py in torn_rect(x - w / 2 + 10, y - h / 2 + 12, w, h, 2, 5)], fill=(0, 0, 0, 90))
    d.polygon([(px * S, py * S) for px, py in torn_rect(x - w / 2, y - h / 2, w, h, 2, 5)], fill=CARD)
    d.text((x * S, (y - 240) * S), title, font=ff(ANTON, 64), fill=INK, anchor="mm")
    if sub:
        d.text((x * S, (y - 170) * S), sub, font=ff(SERIF, 32), fill=INK, anchor="mm")
    for k in range(7):
        f = clamp01(lt * 3 - k * 0.4)
        if f > 0:
            d.line([((x - 220) * S, (y - 100 + k * 42) * S), ((x - 220 + 440 * f * (0.7 + 0.3 * ((k * 7) % 3) / 2)) * S, (y - 100 + k * 42) * S)], fill=(120, 120, 130), width=6 * S)
    sig = [(x + 40 + i * 6, y + 240 + 18 * math.sin(i * 0.7)) for i in range(30)]
    draw_stroke(d, partial(sig, clamp01(lt - 0.8)), 4, (30, 50, 140), S)


def road_sign(d, x, y, k, top, main):
    if k <= 0:
        return
    sc = 0.6 + 0.4 * ease_out(clamp01(k))
    f = ff(ANTON, 110 * sc)
    w, h = max(820 * sc, f.getlength(main) / S + 120), 330 * sc
    d.rectangle([(x - 12) * S, (y + h / 2) * S, (x + 12) * S, (y + h / 2 + 300) * S], fill=(120, 120, 120))
    d.rounded_rectangle([(x - w / 2) * S, (y - h / 2) * S, (x + w / 2) * S, (y + h / 2) * S], int(24 * S), fill=GREEN, outline=(255, 255, 255), width=int(10 * S))
    d.text((x * S, (y - 70 * sc) * S), top, font=ff(ANTON, 56 * sc), fill=(255, 255, 255), anchor="mm")
    d.text((x * S, (y + 40 * sc) * S), main, font=f, fill=(255, 255, 255), anchor="mm")


def gate(d, x, y, k):
    if k <= 0:
        return
    sc = 0.6 + 0.4 * ease_out(clamp01(k))
    w, h = 640 * sc, 460 * sc
    for sx in (-1, 1):
        px = x + sx * w / 2
        d.rectangle([(px - 45 * sc) * S, (y - h / 2) * S, (px + 45 * sc) * S, (y + h / 2) * S], fill=CARD, outline=INK, width=int(5 * S))
    d.arc([(x - w / 2) * S, (y - h / 2 - 160 * sc) * S, (x + w / 2) * S, (y - h / 2 + 160 * sc) * S], 180, 360, fill=INK, width=int(14 * S))
    for i in range(9):
        bx = x - w / 2 + 70 * sc + i * (w - 140 * sc) / 8
        d.line([(bx * S, (y - h / 2 + 40 * sc) * S), (bx * S, (y + h / 2) * S)], fill=INK, width=int(8 * S))
    d.rectangle([(x - w / 2 - 80) * S, (y + h / 2) * S, (x + w / 2 + 80) * S, (y + h / 2 + 18) * S], fill=(90, 130, 70))


# ================================================================ scene library
# Each scene: fn(frame, d, el, lt, ctx). lt = seconds since the element appeared (>= 0).
def pos(el):
    return el.get("x", 540 + el.get("dx", 0)), SLOTS[el.get("slot", "center")] + el.get("dy", 0)


def sc_card(frame, d, el, lt, ctx):
    x, y = pos(el)
    im = auto_card(el["text"], el.get("font", "title"), el.get("size", "L" if el.get("font", "title") == "title" else "M"), el.get("style", "paper"))
    place(frame, im, x, y, el.get("tilt", ctx["tilt"]), lt / 0.2)


def sc_stamp(frame, d, el, lt, ctx):
    x, y = pos(el)
    if THEME["look"] == "doodle":
        im = THEME["_d"].stamp(el["text"], int(el.get("size", 120) * 0.8), THEME["_acc"], kseed(el["text"]))
        place(frame, im, x, y, el.get("tilt", -4), 0.6 + lt / 0.25 if el.get("instant") else lt / 0.2)
        return
    place(frame, stamp_img(el["text"] + str(el.get("size", 120)), el["text"], el.get("size", 120)), x, y, el.get("tilt", -6), 0.6 + lt / 0.25 if el.get("instant") else lt / 0.2)


def sc_icon(frame, d, el, lt, ctx):
    x, y = pos(el)
    name, k = el["icon"], lt / 0.3
    if name == "tomb":
        sc = el.get("scale", 1.8)
        tomb(d, x, y, sc, txt=el.get("label", "RIP") is not None and not el.get("no"))
        if el.get("no"):
            no_sign(d, x, y - 20, el.get("r", 125 * sc), 1 if el.get("instant") else (lt - el.get("no_delay", 0)) / 0.2)
            d.text((x * S, (y - 160 * sc * 0.08) * S), "RIP", font=ff(ANTON, 40 * sc), fill=INK, anchor="mm", stroke_width=int(7 * S), stroke_fill=STONE)
    elif name == "gate":
        gate(d, x, y, k)
    elif name == "road_sign":
        road_sign(d, x, y, lt / 0.25, el.get("top", "BEM-VINDO A"), el["text"].upper())
    elif name == "doc":
        doc(d, x, y, lt, el.get("text", "PROJETO DE LEI"), el.get("sub", ""))
    else:
        raise SystemExit(f"unknown icon: {name} (add it to the scene library once)")


def sc_no(frame, d, el, lt, ctx):
    x, y = pos(el)
    no_sign(d, x, y, el.get("r", 230), lt / 0.2)


def sc_count(frame, d, el, lt, ctx):
    n_total, cols = el.get("n", 15), el.get("cols", 5)
    n = int(clamp01(lt / el.get("dur", 0.9)) * n_total)
    rows = math.ceil(n_total / cols)
    _, cy = pos(el)
    for k in range(n):
        r, c = divmod(k, cols)
        x = 540 + (c - (cols - 1) / 2) * 185
        y = cy + (r - (rows - 1) / 2) * 240
        if el.get("icon", "tomb") == "tomb":
            tomb(d, x, y, 0.95, txt=False, col=(150 + (k * 13) % 40,) * 3)


def sc_number(frame, d, el, lt, ctx):
    x, y = pos(el)
    v = float(el["value"])
    cur = v * ease_out(clamp01(lt / el.get("dur", 0.6)))
    txt = el.get("prefix", "") + (f"{cur:,.0f}".replace(",", ".") if v >= 10 else f"{cur:.0f}") + el.get("suffix", "")
    if THEME["look"] == "doodle":
        txt = txt.replace(".", ",") if v >= 10 else txt  # English thousands separator
        f = ff(THEME["_d"].MARKER, el.get("size", 220) * 0.85)
        d.text(((x + 8) * S, (y + 10) * S), txt, font=f, fill=INK + (200,), anchor="mm")
        d.text((x * S, y * S), txt, font=f, fill=THEME["_acc"], anchor="mm", stroke_width=int(8 * S), stroke_fill=INK)
        return
    f = ff(ANTON, el.get("size", 220))
    d.text((x * S, y * S), txt, font=f, fill=YEL, anchor="mm", stroke_width=int(10 * S), stroke_fill=INK)


def sc_before_after(frame, d, el, lt, ctx):
    _, y = pos(el)
    for i, (tag, key) in enumerate(zip(THEME["tags"], ("before", "after"))):
        k = (lt - el.get("gap", 0.35) * i) / 0.2  # gap: seconds until the "after" side lands
        x = 290 + 500 * i
        place(frame, auto_card(el[key], "title", "M", "paper"), x, y, [-3, 3][i], k)
        place(frame, auto_card(el.get(f"{key}_tag", tag), "title", "S", "yellow"), x, y - 120, [2, -2][i], k)


STRATA_COLORS = {"sand": (226, 196, 140), "clay": (128, 112, 96), "rock": (92, 92, 100), "water": WATER, "mud": (110, 90, 70),
                 "soil": (150, 110, 70), "grass": GREEN}


def sc_strata(frame, d, el, lt, ctx):
    """Cross-section diagram (G4): stacked layers with depth marks, revealed top-down.
    el["layers"] = [{"label": "AREIA", "to": 10, "color": "sand"}, ...] (depth in m, cumulative), "unit": "m",
    optional "top_art" (sticker on the surface, e.g. office_building). Box: x0..x1 / y0..y1 (frame px)."""
    x0, x1 = el.get("x0", 170), el.get("x1", 820)
    y0, y1 = el.get("y0", 520), el.get("y1", 1180)
    layers = el["layers"]
    deep = layers[-1]["to"]
    Y = lambda m: y0 + (y1 - y0) * m / deep
    step = el.get("step", 0.45)
    d.rectangle([x0 * S - 6 * S, y0 * S - 6 * S, x1 * S + 6 * S, y1 * S + 6 * S], fill=(250, 246, 236, 235), outline=INK, width=int(4 * S))
    top = 0
    f_lab = ff(ANTON, 52)
    f_tick = ff(ANTON, 44)
    for i, ly in enumerate(layers):
        k = clamp01((lt - i * step) / 0.3)
        if k <= 0:
            break
        ya, yb = Y(top), Y(top) + (Y(ly["to"]) - Y(top)) * ease_out(k)
        col = STRATA_COLORS.get(ly.get("color", "sand"), (200, 200, 200))
        d.rectangle([x0 * S, ya * S, x1 * S, yb * S], fill=col + (255,))
        if k >= 1:
            lab_col = INK if sum(col) > 450 else (255, 255, 255)
            d.text(((x0 + x1) / 2 * S, (ya + yb) / 2 * S), ly["label"], font=f_lab, fill=lab_col, anchor="mm")
            if ly.get("mark") == "":  # bottom layer with no depth tick
                top = ly["to"]
                continue
            d.line([(x1 * S, yb * S), (x1 * S + 30 * S, yb * S)], fill=INK, width=int(4 * S))
            d.text((x1 * S + 40 * S, yb * S), f'{ly.get("mark", "~" + str(ly["to"]))} {el.get("unit", "m")}', font=f_tick,
                   fill=(255, 255, 255), anchor="lm", stroke_width=int(5 * S), stroke_fill=INK)
        top = ly["to"]
    d.text((x1 * S + 40 * S, y0 * S), f'0 {el.get("unit", "m")}', font=f_tick, fill=(255, 255, 255), anchor="lm",
           stroke_width=int(5 * S), stroke_fill=INK)
    if el.get("top_art"):
        place(frame, art_img(el["top_art"], el.get("art_size", 200)), (x0 + x1) / 2, y0 - el.get("art_size", 200) * 0.45, 0, lt / 0.25)


def sc_city_shape(frame, d, el, lt, ctx):
    rings = city_rings(el["city"], el["uf"])
    P = projector(grow(bbox(rings), 1.15))
    col = COLORS.get(el.get("fill", "water"), WATER)
    a = int(210 * clamp01(lt / el.get("dur", 0.8)))
    for r in rings:
        pts = [P(x, y) for x, y in r]
        d.polygon([(px + 8 * S, py + 10 * S) for px, py in pts], fill=(0, 0, 0, 70))
        d.polygon(pts, fill=LAND, outline=INK, width=int(5 * S))
        d.polygon(pts, fill=col + (a,))


def sc_map(frame, d, el, lt, ctx):
    """Zoom through stops: BR -> state -> city. Stops were resolved to absolute times in ctx."""
    t = ctx["t"]
    stops = el["_stops"]
    cur = 0
    for i, s in enumerate(stops):
        if t >= s["_t"]:
            cur = i
    s = stops[cur]
    prev_view = stops[cur - 1]["_view"] if cur else s["_view"]
    since = t - s["_t"]
    view = lerp_view(prev_view, s["_view"], since / 0.6) if cur else s["_view"]
    uf = next((x.get("uf") for x in stops[: cur + 1][::-1] if x.get("uf")), None)
    first_uf_t = next((x["_t"] for x in stops if x.get("uf")), 1e9)
    uf_k = (t - first_uf_t) / 0.4 if not stops[0].get("uf") else 1
    city = s.get("_city")
    mun_k = (since - 0.1) / 0.4 if city else 0
    city_k = (since - 0.3) / 0.3 if city else 0
    P = map_card(frame, view, uf, uf_k, mun_k, city, city_k)
    if city:
        bb = bbox(city)
        px, py = P((bb[0] + bb[1]) / 2, (bb[2] + bb[3]) / 2)
        pin(d, px / S, py / S, (since - 0.45) / 0.3)
    if s.get("label"):
        place(frame, auto_card(s["label"], "title", "L", "paper" if cur % 2 == 0 else "yellow"), 540, SLOTS["top"], [-2, 2][cur % 2], since / 0.2)
    if s.get("sub"):
        place(frame, auto_card(s["sub"], "serif", "S", "yellow"), 600, SLOTS["top"] + 130, 3, (since - 0.25) / 0.2)
    d.text((W / 2 * S, 1262 * S), "mapa: IBGE (geodata-br)", font=ff(SANSB, 22), fill=(255, 255, 255, 110), anchor="mm")


def sc_dim(frame, d, el, lt, ctx):
    col = (244, 236, 216) if THEME["look"] == "doodle" else (10, 16, 26)  # doodle: fade back to the paper
    d.rectangle([0, 0, W * S, H * S], fill=col + (el.get("alpha", 170) if THEME["look"] != "doodle" else el.get("alpha", 200),))


ART_DIRS = [os.path.join(REPO, "brand", "art", "fluent-emoji")]  # free licenses only, see brand/art/README.md
_ART = {}


def art_img(name, size):
    key = (name, int(size))
    if key not in _ART:
        for base in ART_DIRS:
            p = os.path.join(base, name + ".png")
            if os.path.exists(p):
                im = Image.open(p).convert("RGBA")
                break
        else:
            raise SystemExit(f"art '{name}' not found in brand/art (see brand/art/README.md)")
        im = im.resize((int(size * S), int(size * S)), Image.LANCZOS)
        if THEME["look"] == "doodle":
            im = THEME["_d"].sticker(im)
        sh = Image.new("RGBA", (im.width + 40 * S, im.height + 40 * S), (0, 0, 0, 0))  # soft shadow so it sits on the paper
        sh.paste((0, 0, 0, 110), (int(22 * S), int(28 * S)), im.getchannel("A"))
        sh = sh.filter(ImageFilter.GaussianBlur(9 * S))
        sh.alpha_composite(im, (int(10 * S), int(10 * S)))
        _ART[key] = sh
    return _ART[key]


def sc_art(frame, d, el, lt, ctx):
    """Illustration sticker: pops (or flies) in, then floats and wobbles a little so the frame never sits still."""
    x, y = pos(el)
    ph = sum(map(ord, el["art"])) % 628 / 100  # stable across worker processes (str hash() is not)
    y += 10 * math.sin(ctx["t"] * 2.4 + ph)
    ang = int(round(el.get("tilt", 0) + 3 * math.sin(ctx["t"] * 1.7 + ph)))
    k = lt / el.get("pop", 0.25)
    src = el.get("from")
    if src:
        f = 1 - ease_out(clamp01(lt / 0.35))
        dx, dy = {"left": (-700, 0), "right": (700, 0), "top": (0, -900), "bottom": (0, 900)}[src]
        x, y, k = x + dx * f, y + dy * f, 1
    place(frame, art_img(el["art"], el.get("size", 240)), x, y, ang, k)


FOOTAGE = os.path.join(REPO, "brand", "footage")  # free-licence real footage, see brand/footage/README.md
_CLIPS, _CLIP_LAST = {}, {}


def footage_manifest():
    p = os.path.join(FOOTAGE, "manifest.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def clip_frames(name, w, h):
    """Decode a clip once into JPEG frames of w x h (cover + centre crop), cached on disk and shared by the workers."""
    key = (name, w, h)
    if key not in _CLIPS:
        src = os.path.join(FOOTAGE, name + ".mp4")
        if not os.path.exists(src):
            raise SystemExit(f"clip '{name}' not found in brand/footage (add it with footage.py)")
        cache = os.path.join(FOOTAGE, "_cache", f"{name}_{w}x{h}_{int(os.path.getmtime(src))}")
        if not os.path.isdir(cache):
            tmp = f"{cache}.tmp{os.getpid()}"
            os.makedirs(tmp, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf",
                            f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={FPS}",
                            "-q:v", "3", os.path.join(tmp, "%05d.jpg")], check=True)
            try:
                os.replace(tmp, cache)
            except OSError:  # another process finished first
                shutil.rmtree(tmp, ignore_errors=True)
        _CLIPS[key] = sorted(os.path.join(cache, f) for f in os.listdir(cache))
    return _CLIPS[key]


def clip_layer(el, lt, w, h, fade=True):
    """The clip frame at local time lt, tinted so cards stay readable, faded in over 0.3 s (alpha)."""
    files = clip_frames(el["clip"], w, h)
    i = int((el.get("start", 0) + max(0.0, lt)) * el.get("rate", 1.0) * FPS) % len(files)
    key = (el["clip"], w, h)
    if _CLIP_LAST.get(key, (None,))[0] != i:
        _CLIP_LAST[key] = (i, Image.open(files[i]).convert("RGBA"))
    im = _CLIP_LAST[key][1].copy()
    tint = el.get("dark", 120 if el.get("mode", "full") == "full" else 0)
    if tint:
        im.alpha_composite(Image.new("RGBA", im.size, (10, 16, 26, tint)))
    a = clamp01(lt / 0.3) if fade else 1
    if a < 1:
        im.putalpha(int(255 * a))
    return im


def sc_clip(frame, d, el, lt, ctx):
    """Real footage. mode 'full' (default): fills the frame behind the cards (put it FIRST in the line's beats).
    mode 'frame': a tilted photo-frame window (w = width, 16:9) that pops in like a card."""
    if el.get("mode", "full") == "full" and el.get("fit"):
        # fit: the whole 16:9 shot, uncropped, across the frame (the subject stays recognizable), over a blurred,
        # darkened copy of itself that fills the 9:16 frame
        bg = clip_layer(dict(el, dark=150), lt, W * S, H * S)
        small = bg.resize((bg.width // 12, bg.height // 12), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
        frame.alpha_composite(small.resize(bg.size, Image.BILINEAR))
        fw = W * S
        fh = int(fw * 9 / 16) // 2 * 2
        fg = clip_layer(dict(el, dark=el.get("fg_dark", 25)), lt, fw, fh)
        frame.alpha_composite(fg, (0, int((el.get("y", 960)) * S - fh / 2)))
        return
    if el.get("mode", "full") == "full":
        frame.alpha_composite(clip_layer(el, lt, W * S, H * S))
        return
    w = int(el.get("w", 860) * S)
    h = int(w * 9 / 16) // 2 * 2
    im = clip_layer(el, lt, w, h, fade=False)  # no fade: the frame pops instead
    b = int(14 * S)
    card = Image.new("RGBA", (w + 2 * b, h + 2 * b), (250, 246, 236, 255))
    card.alpha_composite(im, (b, b))
    k = clamp01(lt / el.get("pop", 0.25))
    if k <= 0:
        return
    sc = 0.4 + 0.6 * ease_out(k) + 0.06 * math.sin(k * math.pi)
    rot = card.rotate(el.get("tilt", ctx["tilt"]), resample=Image.BICUBIC, expand=True)
    if abs(sc - 1) > 0.01:
        rot = rot.resize((max(1, int(rot.width * sc)), max(1, int(rot.height * sc))), Image.BILINEAR)
    sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), (0, 0), rot.getchannel("A"))
    x, y = pos(el)
    frame.alpha_composite(sh, (int(x * S - rot.width / 2 + 10 * S), int(y * S - rot.height / 2 + 14 * S)))
    frame.alpha_composite(rot, (int(x * S - rot.width / 2), int(y * S - rot.height / 2)))


_POL = {}


def polaroid_img(el, size):
    """A real photo (a brand/footage clip frame) as a taped polaroid: white border, thick bottom, tape strip.
    No text on it, so it adds no claim (the fact-check hash only covers what the block says)."""
    key = (el["photo"], el.get("frame", 0.5), int(size))
    if key not in _POL:
        files = clip_frames(el["photo"], 480, 400)
        ph = Image.open(files[min(len(files) - 1, int(len(files) * el.get("frame", 0.5)))]).convert("RGB")
        w = int(size * S)
        b = int(w * 0.05)
        pw = w - 2 * b
        ph = ph.resize((pw, int(pw * 400 / 480)), Image.LANCZOS)
        card = Image.new("RGBA", (w, ph.height + b + int(w * 0.16)), (252, 250, 244, 255))
        card.paste(ph, (b, b))
        d = ImageDraw.Draw(card)
        d.rectangle([0, 0, card.width - 1, card.height - 1], outline=(200, 194, 180), width=max(1, int(S)))
        out = Image.new("RGBA", (card.width + int(60 * S), card.height + int(80 * S)), (0, 0, 0, 0))
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 120), (int(38 * S), int(48 * S)), card.getchannel("A"))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8 * S)))
        out.alpha_composite(card, (int(30 * S), int(36 * S)))
        tw, th = int(w * 0.36), int(w * 0.09)                 # translucent tape across the top edge
        tape = Image.new("RGBA", (tw, th), (246, 232, 170, 170)).rotate(-4, expand=True, resample=Image.BICUBIC)
        out.alpha_composite(tape, (int(30 * S + (w - tape.width) / 2), int(36 * S - th * 0.55)))
        _POL[key] = out
    return _POL[key]


def sc_polaroid(frame, d, el, lt, ctx):
    x, y = pos(el)
    ph = sum(map(ord, el["photo"])) % 628 / 100
    ang = int(round(el.get("tilt", 4) + 2 * math.sin(ctx["t"] * 1.3 + ph)))
    place(frame, polaroid_img(el, el.get("size", 300)), x, y + 6 * math.sin(ctx["t"] * 1.9 + ph), ang, lt / 0.3)


_PROOF = {}
HL = (255, 226, 60)


def proof_base(el):
    """A real document as evidence: a screenshot of the official source (e.g. the law on planalto.gov.br) cropped
    to the passage, optional header strip (coat of arms + law number) above it, white paper, source tag below.
    Paths are repo-relative (runs/<slug>/<week>/proof/...). The text on it is the source itself, not our claim."""
    key = ("base", el["img"], tuple(el.get("crop", ())), str(el.get("strips")), el.get("header"), el.get("w", 940))
    if key in _PROOF:
        return _PROOF[key]
    w = int(el.get("w", 940) * S)
    pad = int(26 * S)
    full = Image.open(os.path.join(REPO, el["img"])).convert("RGB")
    if el.get("strips"):  # one long line of the source re-wrapped: crops stacked in order (same text, bigger)
        strips = [full.crop(tuple(c)) for c in el["strips"]]
        sw = max(s.width for s in strips)
        src = Image.new("RGB", (sw, sum(s.height for s in strips)), (255, 255, 255))
        yy = 0
        for s in strips:
            src.paste(s, (0, yy))
            yy += s.height
    else:
        src = full.crop(tuple(el["crop"])) if el.get("crop") else full
    k = (w - 2 * pad) / src.width
    body = src.resize((w - 2 * pad, int(src.height * k)), Image.LANCZOS)
    parts, y = [], pad
    if el.get("header"):
        hd = Image.open(os.path.join(REPO, el["header"])).convert("RGB")
        if el.get("header_crop"):
            hd = hd.crop(tuple(el["header_crop"]))
        hk = (w - 2 * pad) * 0.78 / hd.width
        hd = hd.resize((int(hd.width * hk), int(hd.height * hk)), Image.LANCZOS)
        parts.append((hd, ((w - hd.width) // 2, y)))
        y += hd.height + int(10 * S)
        parts.append(("rule", y))
        y += int(16 * S)
    by = y
    parts.append((body, (pad, y)))
    y += body.height + pad
    src_tag = el.get("source")
    th = int(64 * S) if src_tag else 0
    card = Image.new("RGBA", (w, y + th), (255, 255, 255, 255))
    d = ImageDraw.Draw(card)
    for im, p in parts:
        if im == "rule":
            d.line([(pad, p), (w - pad, p)], fill=(190, 190, 190), width=max(1, int(2 * S)))
        else:
            card.paste(im, p)
    if src_tag:
        d.rectangle([0, y, w, y + th], fill=(28, 44, 66))
        d.text((w // 2, y + th // 2), src_tag, font=ff(SANSB, 34), fill=(255, 255, 255), anchor="mm")
    d.rectangle([0, 0, w - 1, card.height - 1], outline=(170, 170, 170), width=max(1, int(2 * S)))
    _PROOF[key] = (card, k, (pad, by))
    return _PROOF[key]


def proof_img(el, step):
    """The proof card with the highlighter swept `step`/12 of the way over each "hl" rect (source pixels)."""
    key = ("hl", el["img"], tuple(el.get("crop", ())), str(el.get("strips")), el.get("header"), el.get("w", 940), step)
    if key in _PROOF:
        return _PROOF[key]
    card, k, (ox, oy) = proof_base(el)
    im = card.copy()
    if step:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if el.get("strips"):  # "hl": list of [x0, x1] text spans per strip (source px), swept one after another
            rects, yy = [], 0
            for (sx0, sy0, sx1, sy1), span in zip(el["strips"], el.get("hl", [])):
                if span:
                    rects.append((ox + (span[0] - sx0) * k, oy + yy * k, ox + (span[1] - sx0) * k, oy + (yy + sy1 - sy0) * k))
                yy += sy1 - sy0
        else:
            cx, cy = (el.get("crop") or (0, 0))[:2]
            rects = [(ox + (x0 - cx) * k, oy + (y0 - cy) * k, ox + (x1 - cx) * k, oy + (y1 - cy) * k)
                     for (x0, y0, x1, y1) in el.get("hl", [])]
        total = sum(r[2] - r[0] for r in rects) or 1
        left = total * step / 12
        for X0, Y0, X1, Y1 in rects:
            seg = min(X1 - X0, max(0, left))
            if seg > 0:
                d.rectangle([X0, Y0, X0 + seg, Y1], fill=HL + (125,))
            left -= X1 - X0
        im = Image.alpha_composite(im, lay)
    sh = Image.new("RGBA", (im.width + int(50 * S), im.height + int(60 * S)), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 130), (int(30 * S), int(38 * S)), im.getchannel("A"))
    sh = sh.filter(ImageFilter.GaussianBlur(10 * S))
    sh.alpha_composite(im, (int(18 * S), int(18 * S)))
    _PROOF[key] = sh
    return sh


def sc_proof(frame, d, el, lt, ctx):
    x, y = pos(el)
    step = int(12 * clamp01((lt - el.get("hl_delay", 0.35)) / el.get("hl_dur", 0.6)))
    place(frame, proof_img(el, step), x, y, el.get("tilt", -1.5), 1 if el.get("instant") else lt / 0.25)


def sc_verdict(frame, d, el, lt, ctx):
    """Fixed closing mechanic: the three verdicts as chips ('chuta antes do carimbo'), then the stamp lands on the
    answer after `wait` s. The answer must match the block's fact-check verdict/status."""
    opts = el.get("options", ["VERDADE", "MITO", "REVOGADA"])
    ans = el["answer"]
    _, y = pos(el)
    cols = {"VERDADE": (30, 140, 80), "AINDA VALE": (30, 140, 80), "MITO": RED, "REVOGADA": (90, 90, 100)}
    gap = 1000 / max(3, len(opts))  # chip slot width: 3 chips -> 333 px, 2 chips sit closer to the centre
    cw = int(min(gap - 30, 300))
    fs = 58 if max(len(o) for o in opts) <= 8 else 46  # "AINDA VALE" needs the smaller size to fit its chip
    for i, o in enumerate(opts):
        k = 1 if el.get("instant") else clamp01((lt - 0.12 * i) / 0.2)
        cx = 540 + (i - (len(opts) - 1) / 2) * gap
        im = card_img(("vchip", o, cw, fs), cw, 100, [(o, ANTON, fs, INK)], color=CARD, seed=7 + i)
        place(frame, im, cx, y, [-3, 2, -2][i % 3], k)
    wait = el.get("wait", 1.4)
    if lt >= wait:
        i = opts.index(ans)
        cx = 540 + (i - (len(opts) - 1) / 2) * gap
        col = cols.get(ans, RED)
        st = stamp_img("verdict" + ans, ans, el.get("size", 150), color=col)
        place(frame, st, el.get("stamp_x", 540), y + el.get("stamp_dy", 230), -8, 0.6 + (lt - wait) / 0.25)
        r = cw / 2 + 20
        d.ellipse([(cx - r) * S, (y - 75) * S, (cx + r) * S, (y + 75) * S], outline=col, width=int(10 * S))


SCENES = {"polaroid": sc_polaroid, "card": sc_card, "stamp": sc_stamp, "icon": sc_icon, "no": sc_no, "count": sc_count,
          "number": sc_number, "before_after": sc_before_after, "strata": sc_strata, "city_shape": sc_city_shape,
          "map": sc_map, "dim": sc_dim, "art": sc_art, "clip": sc_clip, "proof": sc_proof, "verdict": sc_verdict}


def credits(spec):
    """Description credit lines for the footage a block uses (CC BY requires them)."""
    m = footage_manifest()
    names = sorted({b.get("clip") or b.get("photo") for l in spec["lines"] for b in l.get("beats", [])
                    if b.get("scene") in ("clip", "polaroid")})
    out = [m[n]["credit"] for n in names if n in m]
    if (spec.get("theme") or spec.get("channel")) == "doodle":   # EN theme: the example manifest stores credits in Portuguese
        tr = [("Imagem:", "Image:"), ("Vídeo:", "Video:"), ("Foto:", "Photo:"), ("domínio público", "public domain")]
        out = [__import__("functools").reduce(lambda a, kv: a.replace(*kv), tr, c) for c in out]
    return out


# ================================================================ spec -> timeline
def load(path):
    spec = json.load(open(path, encoding="utf-8"))
    spec["_path"] = os.path.abspath(path)
    return spec


# --- fact-check gate -------------------------------------------------------------------------------
# The fact-checker skill (a different model/thread from the writer) records its verdict per block in
# runs/<slug>/<week>/fact-check.json, together with a hash of everything the block SAYS (narration and
# on-screen text). The spec can't declare itself verified, and any wording change after the check
# changes the hash, so the block goes back to the checker before it can render.
CLAIM_KEYS = ("text", "say", "label", "sub", "top", "before", "after", "before_tag", "after_tag",
              "value", "prefix", "suffix", "city", "uf")


def claims_hash(spec):
    out = []

    def walk(o):
        if isinstance(o, dict):
            for k in sorted(o):
                if k in CLAIM_KEYS and isinstance(o[k], (str, int, float)):
                    out.append(f"{k}={o[k]}")
                walk(o[k])
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(spec["lines"])
    return hashlib.sha1("\n".join(out).encode("utf-8")).hexdigest()[:12]


def fact_file(spec):
    return os.path.join(os.path.dirname(os.path.dirname(spec["_path"])), "fact-check.json")


def fact_entry(spec):
    p = fact_file(spec)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8")).get("blocks", {}).get(spec["id"])


def line_voice(voice, line):
    """Per-line delivery: a line may set "rate" (e.g. "-6%") and/or "pitch" (e.g. "+3Hz") so the read isn't flat
    (question up, reveal slower and lower). Delivery only, not a claim."""
    return dict(voice, **{k: line[k] for k in ("rate", "pitch") if line.get(k)})


CLONE_PY = os.environ.get("CHATTERBOX_PY", "python")  # optional local-clone engine: python of a venv with chatterbox-tts


def clone_batch(texts, voice, cache):
    """Chatterbox voice clone (voiceclone.py in its own venv): one model load for all missing lines."""
    os.makedirs(cache, exist_ok=True)
    out, jobs = [], []
    for text in texts:
        key = hashlib.sha1(json.dumps([voice, text], ensure_ascii=False).encode()).hexdigest()[:16]
        p = os.path.join(cache, key + ".wav")
        out.append(p)
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            jobs.append(dict(text=text, out=p, ref=os.path.join(REPO, voice["ref"]), lang=voice.get("lang", "pt"),
                             exaggeration=voice.get("exaggeration", 0.5), cfg=voice.get("cfg", 0.5), seed=voice.get("seed", 7)))
    if jobs:
        jf = os.path.join(cache, "clone_jobs.json")
        json.dump(jobs, open(jf, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([CLONE_PY, os.path.join(HERE, "voiceclone.py"), jf], check=True)
    return out


def el_batch(texts, voice, cache):
    """ElevenLabs clone of the owner's voice (elevenlabs.py, paid credits): only lines missing from the cache are sent,
    each with its neighbours as previous/next text so the intonation flows across lines."""
    import elevenlabs
    os.makedirs(cache, exist_ok=True)
    out, jobs = [], []
    for i, text in enumerate(texts):
        key = hashlib.sha1(json.dumps([voice, text], ensure_ascii=False).encode()).hexdigest()[:16]
        p = os.path.join(cache, key + ".mp3")
        out.append(p)
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            jobs.append(dict(text=text, out=p, voice_id=voice.get("voice_id", "owner"), model=voice.get("model", elevenlabs.DEFAULT_MODEL),
                             lang=voice.get("lang", "pt"), settings=voice.get("settings", {}), seed=voice.get("seed"),
                             previous_text=texts[i - 1] if i else None, next_text=texts[i + 1] if i + 1 < len(texts) else None))
    if jobs:
        elevenlabs.tts(jobs)
    return out


def tts(text, voice, cache):
    if voice.get("engine") == "chatterbox":
        return clone_batch([text], voice, cache)[0]
    if voice.get("engine") == "elevenlabs":
        return el_batch([text], voice, cache)[0]
    key = hashlib.sha1(json.dumps([voice, text], ensure_ascii=False).encode()).hexdigest()[:16]
    p = os.path.join(cache, key + ".mp3")
    if os.path.exists(p) and os.path.getsize(p) == 0:
        os.remove(p)  # an interrupted Edge TTS call can leave an empty file; never reuse it
    if not os.path.exists(p):
        import edge_tts
        import time
        os.makedirs(cache, exist_ok=True)
        tmp = p + ".part"
        for attempt in range(3):
            try:
                asyncio.run(edge_tts.Communicate(text, voice["voice"], rate=voice["rate"], pitch=voice["pitch"], volume=voice["volume"]).save(tmp))
                if os.path.getsize(tmp) > 0:
                    os.replace(tmp, p)
                    break
            except Exception as e:  # network hiccup: retry, then fail loudly
                if attempt == 2:
                    raise SystemExit(f"TTS failed for: {text[:60]}... ({e})")
            time.sleep(2 * (attempt + 1))
        else:
            raise SystemExit(f"TTS returned no audio for: {text[:60]}...")
    return p


def word_at(line, t0, t1, word):
    for w, a, b in word_timings(line["text"], t0, t1):
        if norm(word) and norm(word) in norm(w):
            return a
    raise SystemExit(f"word '{word}' not found in line: {line['text']}")


def resolve(at, line, t0, t1):
    if at is None or at == 0:
        return t0 - 0.1
    if isinstance(at, (int, float)):
        return t0 + at
    if isinstance(at, str) and at.endswith("%"):
        return t0 + (t1 - t0) * float(at[:-1]) / 100
    return word_at(line, t0, t1, at)


def build(spec, times):
    """Flatten lines/beats into shots: [(t_start, [elements with _t])]."""
    shots = []
    for i, line in enumerate(spec["lines"]):
        t0, t1 = times[i]
        for j, b in enumerate(line.get("beats", [])):
            el = dict(b)
            el["_t"] = resolve(b.get("at"), line, t0, t1) + b.get("delay", 0)
            if i == 0 and el["_t"] <= t0:  # frame 0 is the swipe decision: the hook's opening visuals are already fully in
                el["_t"] = min(el["_t"], -HOOK_SETTLE)
            if el["scene"] == "map":
                for s in el["stops"]:
                    s["_t"] = resolve(s.get("at"), line, t0, t1)
                    if s.get("city"):
                        s["_city"] = city_rings(s["city"], s["uf"])
                        s["_view"] = grow(bbox(s["_city"]), s.get("zoom", 4.5), 0.6)
                    elif s.get("uf"):
                        s["_view"] = grow(bbox([r for sig, rr in STATES if sig == s["uf"] for r in rr]), 1.12)
                    else:
                        s["_view"] = VIEW_BR
                el["_stops"] = el["stops"]
            new_shot = (j == 0 and not line.get("keep")) or b.get("cut")
            hold = spec.get("hold", THEME.get("hold", 0))
            if hold and new_shot and j == 0 and i > 0 and shots:  # a number/card that just landed stays readable
                rev = [e["_t"] for e in shots[-1][1] if e["scene"] in ("number", "card", "stamp", "before_after", "count")]
                if rev and el["_t"] < max(rev) + hold:
                    el["_t"] = min(max(rev) + hold, t0 + 1.2)
            if j == 0:
                line_clip = el if el["scene"] == "clip" and el.get("mode", "full") == "full" else None
            if j > 0 and b.get("cut") and line_clip:  # footage runs under the whole line, across its cuts
                shots.append((el["_t"], [line_clip, el]))
            elif j == 0 and line.get("keep") == "dim":
                prev = [dict(e, _frozen=True) for e in shots[-1][1]]
                shots.append((el["_t"], prev + [{"scene": "dim", "_t": el["_t"], "_frozen": True}, el]))
            elif new_shot or not shots:
                shots.append((el["_t"], [el]))
            else:
                shots[-1][1].append(el)
    return shots


# ================================================================ check (rules before any render)
def check(spec, draft=False, total=None):
    err, warn = [], []
    soft = warn if draft else err
    if spec.get("form") not in FORMS:
        err.append(f"form must be one of {FORMS} (the long video needs >= 3 forms per episode)")
    fc = fact_entry(spec) or {}
    if not fc:
        soft.append(f"no fact-check for '{spec['id']}' in {os.path.relpath(fact_file(spec))} (run the fact-checker skill)")
    elif fc.get("verdict") != "VERIFIED":
        soft.append(f"fact-check verdict is {fc.get('verdict')}, must be VERIFIED")
    elif fc.get("hash") != claims_hash(spec):
        soft.append("the block's text changed after the fact-check: send the changed lines back to the fact-checker")
    # a ban "in force" can change: the check behind an "é" block expires (re-check "still in force?")
    if fc.get("verdict") == "VERIFIED" and fc.get("in_force"):
        import datetime
        age = (datetime.date.today() - datetime.date.fromisoformat(fc.get("date", "2000-01-01"))).days
        if age > IN_FORCE_MAX_DAYS:
            soft.append(f"in-force check is {age} days old (max {IN_FORCE_MAX_DAYS}): re-check 'still in force?' and record again")
    if fc and len(fc.get("sources", [])) < 2:
        soft.append("fact-check has fewer than 2 sources")
    texts = [l["text"] for l in spec["lines"]] + [b.get("text", "") for l in spec["lines"] for b in l.get("beats", [])]
    # true tense (red line): a present-tense claim needs the fact-check's "in_force"; a question is not a claim
    sentences = [x.strip() for t in texts for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]
    bad = [x for x in sentences if re.search(r"(^|\s)é\s+proibid", x, re.I) and not x.rstrip(" .!").endswith("?")]
    if bad and not fc.get("in_force"):
        soft.append(f"present-tense claim {bad[0]!r} needs \"in_force\": true (fact-check); else use 'era' / 'já foi' or ask it as a question")
    if not any(l.get("take") for l in spec["lines"]) and not spec.get("take_in_episode"):
        warn.append("no opinion line (mark one line with \"take\": true, or set take_in_episode)")
    first = spec["lines"][0].get("beats", [])
    if not first or first[0].get("at") not in (None, 0):
        err.append("the hook needs a visual at 0 s (first beat of line 1 without 'at')")
    at0 = [b for b in first if b.get("at") in (None, 0) and not b.get("delay")]
    if at0 and all(b.get("scene") == "card" for b in at0):
        warn.append("frame 0 shows only text cards: add the fact's picture at 0 s (icon/art/stamp/clip/map), like the top Shorts")
    for i, l in enumerate(spec["lines"]):
        for b in l.get("beats", []):
            if b.get("scene") not in SCENES:
                err.append(f"line {i + 1}: unknown scene '{b.get('scene')}' (add it to the scene library once)")
            if b.get("scene") == "clip":
                fm = footage_manifest().get(b.get("clip"))
                if not fm:
                    err.append(f"line {i + 1}: clip '{b.get('clip')}' is not in brand/footage/manifest.json (add it with footage.py)")
                if b.get("mode", "full") == "full" and l["beats"].index(b) != 0:
                    warn.append(f"line {i + 1}: a full-frame clip should be the line's first beat (it covers earlier beats)")
            a = b.get("at")
            if isinstance(a, str) and not a.endswith("%") and not any(norm(a) in norm(w) for w in l["text"].split()):
                err.append(f"line {i + 1}: word '{a}' not in the line")
    if total is not None:
        lo, hi = spec.get("target_s", [25, 45])  # "target_s": [55, 70] for the long Shorts of the week-2 test
        if not lo <= total <= hi:
            warn.append(f"duration {total:.1f}s, target {lo} to {hi} s (Short, without the wide lines)")
    return err, warn


def change_times(blk):
    """Moments something new happens on screen. Moving footage counts as change for as long as its shot lasts."""
    out = []
    ends = [st for st, _ in blk.shots[1:]] + [blk.times[-1][1]]
    for (_, els), end in zip(blk.shots, ends):
        for el in els:
            out += [el["_t"], el["_t"] + el.get("gap", 0)] + [s["_t"] for s in el.get("_stops", [])]
            if el["scene"] == "clip":
                out += [x / 2 for x in range(int(el["_t"] * 2), int(end * 2) + 1)]
    return out


def gaps(shots_times, lines_end):
    starts = sorted(set(round(t, 2) for t in shots_times))
    out = []
    for a, b in zip(starts, starts[1:] + [lines_end]):
        if b - a > 2.5:
            out.append((a, b - a))
    return out


def _sfx_whoosh(sec=0.45, seed=1):
    n = int(sec * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / sec, 0, 1)) ** 2
    x, y, acc = np.random.default_rng(seed).standard_normal(n), np.empty(n), 0.0
    for i, a in enumerate(0.02 + 0.25 * env):  # sweeping low-pass: the "air" opens and closes
        acc += a * (x[i] - acc)
        y[i] = acc
    return (y * env * 3.0).astype(np.float32)


def _sfx_pop(f=850, sec=0.09):
    t = np.arange(int(sec * SR)) / SR
    return (np.sin(2 * np.pi * (f + 600 * np.exp(-t * 60)) * t) * np.exp(-t * 45)).astype(np.float32)


def sfx_track(shots, n, open_hit=False):
    """Synthetic SFX on visual changes, peak 1.0: whoosh into each new shot, short pop on each new element/map stop.
    open_hit: a whoosh right at 0 s (G10 first second)."""
    ev = []
    if open_hit:
        a = _sfx_whoosh(seed=99)
        pre = np.zeros(n, np.float32)
        pre[: min(n, len(a))] = a[: min(n, len(a))]
    else:
        pre = None
    for k, (st, els) in enumerate(shots):
        if k and st > 0.1:
            ev.append((st, "w"))
        for el in els:
            if el.get("_frozen") or el["scene"] in ("dim",):
                continue
            ev += [(el["_t"], "p")] + [(s["_t"], "p") for s in el.get("_stops", [])[1:]]
    track, last = np.zeros(n, np.float32), {}
    for k, (t, kind) in enumerate(sorted(ev, key=lambda e: (e[0], e[1] != "w"))):
        if t < 0.1 or t - max(last.values(), default=-9) < 0.3:  # frame 0 stays clean; one sound per burst
            continue
        a, g, lead = (_sfx_whoosh(seed=k + 1), 1.0, 0.12) if kind == "w" else (_sfx_pop(700 + 150 * (k % 3)), 0.7, 0.0)
        i = max(0, int((t - lead) * SR))
        j = min(n, i + len(a))
        track[i:j] += a[: j - i] * g
        last[kind] = t
    if pre is not None:
        track = track / max(1e-6, float(np.abs(track).max())) + pre / max(1e-6, float(np.abs(pre).max()))
    return track / max(1e-6, float(np.abs(track).max()))


def first_second(spec, blk):
    """G10 (review of 4 Shorts: 2/3 of viewers swipe at the start): frame 0 moves and carries a big text hook; voice at <=0.1 s;
    first sentence short; no context opener."""
    w, l0 = [], spec["lines"][0]
    beats = l0.get("beats", [])
    if not beats or beats[0]["scene"] != "clip":
        w.append("G10 frame 0 has no moving footage (first beat of line 1 should be a clip)")
    if not any(b["scene"] in ("card", "stamp") and b.get("at") in (None, 0) for b in beats):
        w.append("G10 no big text hook at frame 0 (card/stamp without 'at' in line 1)")
    if blk.times[0][0] > 0.12:
        w.append(f"G10 voice starts at {blk.times[0][0]:.2f}s (max 0.1)")
    first = re.split(r"(?<=[.!?])\s", l0["text"])[0]
    dur = (blk.times[0][1] - blk.times[0][0]) * len(first) / max(1, len(l0["text"]))
    if dur > THEME.get("first_s", 99):
        w.append(f"G10 first sentence ~{dur:.1f}s (max {THEME['first_s']}): {first}")
    if re.match(r"(?i)(em \d{4}|nessa cidade|nesta cidade|no ano de|era uma vez)", l0["text"]):
        w.append("G10 opens with context")
    return w


CTA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cta.json")


def cta_line(spec):
    """Closing comment/like ask (owner review). Variants per voice in cta.json, picked by block id, so each
    variant is synthesized once and then comes from the voice cache (0 credits) in every later Short."""
    opts = json.load(open(CTA_FILE, encoding="utf-8"))
    vid = spec.get("voice", {}).get("voice_id", "")
    vs = opts.get(vid) or opts["default"]
    v = vs[int(hashlib.sha1(spec["id"].encode()).hexdigest(), 16) % len(vs)]
    first = next((b for b in spec["lines"][0].get("beats", []) if b["scene"] == "clip"), None)
    beats = ([dict(first, dark=65)] if first else []) + [
        dict(scene="card", text=v.get("card", "E VOCÊ?"), size="L", style="yellow", slot="upper", dy=-40, tilt=-2),
        dict(scene="art", art="speech_balloon", x=400, dy=0, size=220),
        dict(scene="art", art="thumbs_up", x=680, dy=0, size=220, at=v.get("like_at", "like"))]
    return {"text": v["text"], "say": v["say"], "beats": beats, "_cta": True}


_QSPLIT = re.compile(r"(?<![.])[.!:](?![.])\s+")  # sentence end, not an ellipsis "..."


def _tail_question(t):
    """Split 'Body. Question?' -> ('Body.', 'Question?'); (t, None) when the line doesn't end with a question."""
    t = t.rstrip()
    if not re.search(r"\?!?$", t):
        return t, None
    cuts = [m.end() for m in _QSPLIT.finditer(t)]
    k = cuts[-1] if cuts else 0
    return t[:k].rstrip(), t[k:].strip()


def with_cta(spec):
    """Lines + closing CTA. G11: viewers left at the closing question, before the CTA, so a final
    question becomes the CTA's first sentence (one TTS line, no gap) followed by cta.json 'tail'; beats cued on the
    question's words move with it, and the CTA keeps the last line's footage (no cut at the question)."""
    lines = [dict(l) for l in spec["lines"]]
    cta = cta_line(spec)
    last = lines[-1]
    body, q = _tail_question(last["text"])
    sbody, sq = _tail_question(last.get("say", last["text"]))
    if not (q and sq):
        return lines + [cta]
    opts = json.load(open(CTA_FILE, encoding="utf-8"))
    tail = opts.get("tail_" + spec.get("voice", {}).get("lang", "pt")) or opts["tail"]
    moved = [b for b in last.get("beats", []) if b.get("at") and norm(str(b["at"])) in norm(q)]
    keep = [b for b in last.get("beats", []) if b not in moved]
    clip0 = next((b for b in last.get("beats", []) if b["scene"] == "clip"), None)
    cbeats = [b for b in cta["beats"] if b["scene"] != "clip"]
    for b in cbeats:
        if b["scene"] == "card":
            b.update(text=tail.get("card", "COMENTA AQUI"), at=tail.get("comment_at", "comentários"))
        if b["scene"] == "art" and b.get("art") == "speech_balloon":
            b["at"] = tail.get("comment_at", "comentários")
        if b["scene"] == "art" and moved:  # the question's own card sits mid-frame: icons go below it
            b["dy"] = 300
    merged = dict(cta, text=q + " " + tail["text"], say=sq + " " + tail["say"],
                  beats=([dict(clip0, at=None)] if clip0 else []) + moved + cbeats)
    merged["beats"] = [{k: v for k, v in b.items() if not (k == "at" and v is None)} for b in merged["beats"]]
    if body:
        last.update(text=body, say=sbody, beats=keep, pause=0)
        return lines + [merged]
    merged["beats"] = keep + merged["beats"]
    return lines[:-1] + [merged]


# ================================================================ render
class Block:
    def __init__(self, spec, wide=False, times=None):
        apply_theme(spec)
        if not wide and not spec.get("_depth"):  # lines marked "wide": true are long-video depth: the Short skips them (TikTok long cut keeps them)
            spec = dict(spec, lines=[l for l in spec["lines"] if not l.get("wide")])
        if not wide and spec.get("cta_line", THEME.get("cta_line")) and spec.get("voice", {}).get("engine") == "elevenlabs" \
                and not any(l.get("_cta") for l in spec["lines"]):  # render workers get the parent's spec, CTA already in
            spec = dict(spec, lines=with_cta(spec))  # outside the fact hash (claims_hash reads the file)
        self.spec, self.wide = spec, wide
        base = os.path.dirname(spec["_path"])
        self.work = os.path.join(base, "_work", "block_" + spec["id"])
        os.makedirs(self.work, exist_ok=True)
        if times is None:
            voice = dict(VOICE, **spec.get("voice", {}))
            vdir = os.path.join(self.work, "voice")
            if voice.get("engine") == "chatterbox":  # one model load for the whole block
                files = clone_batch([l.get("say", l["text"]) for l in spec["lines"]], voice, vdir)
            elif voice.get("engine") == "elevenlabs":  # one batch: credit check once, neighbours give continuous intonation
                files = el_batch([l.get("say", l["text"]) for l in spec["lines"]], voice, vdir)
            else:
                files = [tts(l.get("say", l["text"]), line_voice(voice, l), vdir) for l in spec["lines"]]
            self.voice, self.times = voice_from_files(files, lead=0.10, gap=[spec.get("line_gap", 0.22) + l.get("pause", 0) for l in spec["lines"]],
                                                      speed=spec.get("tempo", THEME.get("tempo", 1.0)), max_pause=spec.get("max_pause", THEME.get("max_pause")))  # "pause": extra silence after a line (e.g. before the verdict stamp)
        else:  # render worker: timings come from the parent, no audio work
            self.voice, self.times = None, times
        self.loop = spec.get("loop", True) and not wide
        self.total = self.times[-1][1] + (LOOP_TAIL if self.loop else 0.25)
        self.shots = build(spec, self.times)
        self.caps = [caption_chunks(l["text"], *self.times[i], maxw=3) for i, l in enumerate(spec["lines"])]
        self.bg = (THEME["_d"].doodle_paper(THEME["_acc"]) if THEME["look"] == "doodle" else navy_paper()).convert("RGBA")
        self.f_cap = ImageFont.truetype(SANSB, 76)
        self.mark = None
        self.wbg = None

    def audio(self):
        m = self.spec.get("music", {})
        n = int(self.total * SR)
        v = np.pad(self.voice, (0, max(0, n - len(self.voice))))[:n]
        mus = music_bed(self.total + 0.5, m.get("chords", [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]),
                        bpm=m.get("bpm", 110), beat=True, seed=m.get("seed", 21))[:n]
        out = mix(v, mus, music_gain=0.30, duck=0.6)
        if self.spec.get("sfx", not self.wide):  # Shorts: whoosh on each new shot, pop on each new element; "sfx": false turns it off
            out = out + sfx_track(self.shots, n, THEME.get("open_hit", False)) * (0.12 * float(np.abs(out).max()))
        write_wav(self.work + "/mix_raw.wav", out)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", self.work + "/mix_raw.wav",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", str(SR), self.work + "/mix.wav"], check=True)
        return self.work + "/mix.wav"

    def compose(self, t):
        self._gutter = []
        frame = self.bg.copy()
        if self.wide and THEME["look"] == "doodle":  # doodle 16:9: the band is transparent over the full ruled page (no seam)
            frame = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(frame, "RGBA")
        if self.loop and t >= self.times[-1][1]:  # loop tail: the opening shot, settled
            shot_t, els = self.shots[0]
            t_eff, settled = 1e6, True
        else:
            idx = 0
            for i, (st, _) in enumerate(self.shots):
                if t >= st:
                    idx = i
            shot_t, els = self.shots[idx]
            t_eff, settled = t, False
        # 16:9 with a full-frame clip: the clip fills the whole wide frame (overlay_wide), the 9:16 layer stays transparent
        self._wclip = None
        if self.wide:
            fc = next((e for e in els if e["scene"] == "clip" and e.get("mode", "full") == "full" and (settled or e["_t"] <= t)), None)
            if fc:
                self._wclip = (fc, 1e6 if settled else t - fc["_t"])
                frame = Image.new("RGBA", frame.size, (0, 0, 0, 0))
                d = ImageDraw.Draw(frame, "RGBA")
        last = shot_t
        for n, el in enumerate(els):
            if not settled and el["_t"] > t:
                continue
            lt = 1e6 if (settled or (el.get("_frozen") and el["scene"] != "clip")) else t - el["_t"]  # footage keeps playing under a dim
            if not settled and not el.get("_frozen"):
                last = max(last, el["_t"])
            ctx = {"t": t_eff if el["scene"] != "map" or not settled else el["_stops"][-1]["_t"] + 5, "tilt": [-3, 3, -2, 2][n % 4]}
            if el["scene"] == "map" and el.get("_frozen"):
                ctx["t"] = el["_stops"][-1]["_t"] + 5
            if el["scene"] in ("art", "polaroid") and self.wide:  # 16:9: art goes to the empty side gutters (overlay_wide)
                self._gutter.append((el, lt, ctx["t"]))
                continue
            if self._wclip and el is self._wclip[0]:
                continue
            if self._wclip and el["scene"] == "dim":  # dim the whole wide frame (overlay_wide) and darken what's drawn so far
                al = el.get("alpha", 170)
                self._wclip = self._wclip + (al,)
                px = np.asarray(frame).copy()
                px[..., :3] = (px[..., :3] * (1 - al / 255)).astype(np.uint8)
                frame = Image.fromarray(px, "RGBA")
                d = ImageDraw.Draw(frame, "RGBA")
                continue
            SCENES[el["scene"]](frame, d, el, lt, ctx)
        return frame, last

    def render(self, t):
        frame, shot = self.compose(t)
        z = 1 + 0.035 * clamp01((t - shot) / 2.0) + 0.02 * max(0, 1 - (t - shot) / 0.12)
        if z > 1.001:
            cw, ch = int(W * S / z), int(H * S / z)
            x0, y0 = (W * S - cw) // 2, (H * S - ch) // 2
            frame = frame.crop((x0, y0, x0 + cw, y0 + ch))
        frame = frame.resize((W, H), Image.LANCZOS)
        return self.overlay_wide(frame, t) if self.wide else self.overlay(frame, t)

    def _mark(self):
        if self.mark is None:
            self.mark = Image.open(os.path.join(REPO, "brand", "overlay_dark.png" if THEME["look"] == "doodle" else "overlay_white.png")).convert("RGBA").resize((64, 64), Image.LANCZOS)
            self.mark.putalpha(self.mark.getchannel("A").point(lambda v: v * 75 // 100))
        return self.mark

    def _lockup(self, img, d, x, y):
        txt = self.spec.get("lockup", THEME["lockup"])
        if THEME["look"] == "doodle":  # ink on a cream pill: readable over paper and over footage
            f = ImageFont.truetype(THEME["_d"].MARKER, 32)
            w = 64 + 14 + int(f.getlength(txt)) + 22
            d.rounded_rectangle([x - 10, y - 6, x + w, y + 70], radius=36, fill=(244, 236, 216, 215))
            img.alpha_composite(self._mark(), (x, y))
            d.text((x + 64 + 14, y + 34), txt, font=f, fill=(26, 26, 26, 235), anchor="lm")
            return
        img.alpha_composite(self._mark(), (x, y))
        d.text((x + 64 + 14, y + 34), txt, font=ImageFont.truetype(ANTON, 36), fill=(255, 255, 255, 190), anchor="lm")

    def _hi(self):
        return THEME["_acc"] if THEME["look"] == "doodle" else YEL

    def _caption(self, t):
        for k in range(len(self.caps)):
            for g, a, b in self.caps[k]:
                if a <= t < b:
                    return g
        return None

    def overlay(self, img, t):
        d = ImageDraw.Draw(img, "RGBA")
        g = self._caption(t)
        if g:
            txt = " ".join(w for w, _, _ in g)
            fnt = self.f_cap if self.f_cap.getlength(txt) <= 980 else ImageFont.truetype(SANSB, int(76 * 980 / self.f_cap.getlength(txt)))
            draw_caption(d, [(g, g[0][1], g[-1][2])], t, 1350, fnt, (255, 255, 255), self._hi(), (0, 0, 0), 6, 1)
        self._lockup(img, d, 48, 96)
        if self.spec.get("badge"):
            self._badge(d, self.spec["badge"], W - 40, 96)
        if self.spec.get("cta"):
            self._cta(img, t)
        return img

    def _badge(self, d, txt, xr, y):
        """Series badge ("VALE OU NÃO VALE? #3"): small, fixed, top-right, every frame (top-level spec key 'badge',
        outside the fact-check hash). Kept small so it never covers the frame-0 object."""
        f = ImageFont.truetype(ANTON, 34)
        tw = f.getlength(txt.upper())
        d.rounded_rectangle([xr - tw - 36, y - 28, xr, y + 28], radius=10, fill=YEL + (235,), outline=(0, 0, 0, 255), width=3)
        d.text((xr - 18, y), txt.upper(), font=f, fill=INK, anchor="rm")

    def _cta(self, img, t):
        """Short -> long video: a pill over the last line (and the loop tail) pointing down at the 'related video'
        link that YouTube shows under the Short. Top-level spec key 'cta', outside the fact-check hash."""
        t0 = self.times[-1][0]
        if t < t0:
            return
        k = ease_out(clamp01((t - t0) / 0.3))
        f = ImageFont.truetype(ANTON, 54)
        txt = self.spec["cta"].upper()
        w = int(f.getlength(txt)) + 150
        y = int(1500 + 160 * (1 - k)) + int(6 * math.sin(t * 6))
        d = ImageDraw.Draw(img, "RGBA")
        x0 = (W - w) // 2
        d.rounded_rectangle([x0, y - 50, x0 + w, y + 50], radius=50, fill=self._hi() + (int(240 * k),), outline=(0, 0, 0, int(255 * k)), width=5)
        d.text((x0 + 50, y), txt, font=f, fill=(0, 0, 0, int(255 * k)), anchor="lm")
        ax = x0 + w - 60  # arrow down
        d.polygon([(ax - 24, y - 12), (ax + 24, y - 12), (ax, y + 22)], fill=(0, 0, 0, int(255 * k)))
        return img

    def overlay_wide(self, tall, t):
        if self.wbg is None:
            self.wbg = self.bg.crop((0, 300 * S, W * S, int(300 * S + W * S * 9 / 16))).resize((WW, WH), Image.LANCZOS)
        img = self.wbg.copy()
        if self._wclip:
            img.alpha_composite(clip_layer(self._wclip[0], self._wclip[1], WW, WH))
            if len(self._wclip) > 2:
                img.alpha_composite(Image.new("RGBA", img.size, (10, 16, 26, self._wclip[2])))
        cy0 = 110 if THEME["look"] == "doodle" else CROP_Y[0]  # doodle: keep "top"-slot stamps whole (no frame chrome up there)
        band = tall.crop((0, cy0, W, CROP_Y[1]))
        band = band.resize((int(band.width * 890 / band.height), 890), Image.LANCZOS)
        band.putalpha(ImageChops.multiply(band.getchannel("A"), feather(band.size)))
        img.alpha_composite(band, ((WW - band.width) // 2, 25))
        for el, lt, tt in self._gutter:
            gutter_art(img, el, lt, tt, band.width)
        d = ImageDraw.Draw(img, "RGBA")
        g = self._caption(t)
        if g:
            txt = " ".join(w for w, _, _ in g)
            f = ImageFont.truetype(SANSB, 64)
            if f.getlength(txt) > 1500:
                f = ImageFont.truetype(SANSB, int(64 * 1500 / f.getlength(txt)))
            x = (WW - f.getlength(txt)) / 2
            for w, wa, wb in g:
                d.text((x, 990), w, font=f, fill=self._hi() if wa <= t < wb else (255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0), anchor="lm")
                x += f.getlength(w + " ")
        self._lockup(img, d, 48, 48)
        if self.spec.get("chapter"):
            if THEME["look"] == "doodle":
                f = ImageFont.truetype(THEME["_d"].MARKER, 38)
                tw = f.getlength(self.spec["chapter"])
                d.rounded_rectangle([WW - 48 - tw - 26, 80 - 34, WW - 30, 80 + 34], radius=34, fill=THEME["_acc"] + (235,), outline=(26, 26, 26, 255), width=4)
                d.text((WW - 48 - 4, 80), self.spec["chapter"], font=f, fill=(26, 26, 26), anchor="rm")
            else:
                d.text((WW - 48, 80), self.spec["chapter"], font=ImageFont.truetype(ANTON, 40), fill=(255, 214, 0, 230), anchor="rm")
        return img


def gutter_art(img, el, lt, tt, band_w):
    """16:9 only: an art sticker in the side gutter next to the 9:16 band (left if it sat left of centre, else right)."""
    x, y = pos(el)
    left = el["side"] == "left" if el.get("side") else x < W / 2
    gx = (WW - band_w) / 4 if left else WW - (WW - band_w) / 4
    gy = el.get("gy") or min(max(25 + (y - CROP_Y[0]) * 890 / (CROP_Y[1] - CROP_Y[0]), 250), 860)
    ph = sum(map(ord, el.get("art") or el["photo"])) % 628 / 100
    gy += 12 * math.sin(tt * 2.4 + ph)
    ang = int(round(el.get("tilt", 0) + 3 * math.sin(tt * 1.7 + ph)))
    k = lt / el.get("pop", 0.25)
    if el.get("from"):
        f = 1 - ease_out(clamp01(lt / 0.35))
        dx, dy = {"left": (-700, 0), "right": (700, 0), "top": (0, -900), "bottom": (0, 900)}[el["from"]]
        gx, gy, k = gx + dx * f, gy + dy * f, 1
    if el["scene"] == "polaroid":  # tilt a bit more, sway a bit less: it's taped down
        size = min(el.get("size", 300), (WW - band_w) / 2 - 70)
        ang = int(round(el.get("tilt", 4) + 2 * math.sin(tt * 1.3 + ph)))
        place(img, polaroid_img(el, size / S), gx / S, gy / S, ang, lt / 0.3)
        return
    size = min(el.get("size", 240) * 1.45, (WW - band_w) / 2 - 40)
    place(img, art_img(el["art"], size / S), gx / S, gy / S, ang, k)


_FEATHER = {}


def feather(size, edge=70):
    if size not in _FEATHER:
        w, h = size
        x = np.minimum(np.arange(w), np.arange(w)[::-1]) / edge
        y = np.minimum(np.arange(h), np.arange(h)[::-1]) / edge
        _FEATHER[size] = Image.fromarray((np.clip(np.minimum.outer(np.clip(y, 0, 1), np.clip(x, 0, 1)), 0, 1) * 255).astype(np.uint8))
    return _FEATHER[size]


_WB = None


def _winit(spec, wide, times):
    global _WB
    _WB = Block(spec, wide=wide, times=times)


def _wframe(fi):
    return _WB.render(fi / FPS).convert("RGB").tobytes()


def write(block, out, jobs=None):
    """Frames are drawn in parallel (one Block per worker process, same seeds = identical frames), piped in order."""
    w, h = (WW, WH) if block.wide else (W, H)
    jobs = jobs or max(1, (os.cpu_count() or 2) - 2)
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    n = int(block.total * FPS)
    if jobs == 1:
        for fi in range(n):
            p.stdin.write(block.render(fi / FPS).convert("RGB").tobytes())
    else:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(jobs, _winit, (block.spec, block.wide, block.times)) as pool:
            for buf in pool.imap(_wframe, range(n), chunksize=4):
                p.stdin.write(buf)
    p.stdin.close()
    p.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", block.audio(), "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(tmp)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("spec")
    c.add_argument("--draft", action="store_true")
    r = sub.add_parser("render")
    r.add_argument("spec")
    r.add_argument("--wide", action="store_true")
    r.add_argument("--out")
    r.add_argument("--frames", help="comma-separated seconds: save preview PNGs instead of the video")
    r.add_argument("--draft", action="store_true", help="render even if fact-check/sources are pending (tests)")
    r.add_argument("--jobs", type=int, help="worker processes for frames (default: CPU cores - 2; 1 = serial)")
    r.add_argument("--no-cta", action="store_true", help="drop the Short->long pill (TikTok cut: no YouTube link there)")
    r.add_argument("--depth", action="store_true", help="9:16 with the checked depth lines (TikTok 61+ s cut)")
    r.add_argument("--no-loop", action="store_true", help="no loop tail (first half of a TikTok pair)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    spec = load(a.spec)
    err, warn = check(spec, a.draft)
    if a.cmd == "check" or err:
        blk = Block(spec) if not err else None
        if blk:
            e2, w2 = check(spec, a.draft, blk.total)
            err, warn = e2, w2
            for st, ln in gaps(change_times(blk), blk.times[-1][1]):
                warn.append(f"no visual change for {ln:.1f}s from {st:.1f}s (target: every 1 to 2 s)")
            warn += first_second(spec, blk)
            if any(l.get("wide") for l in spec["lines"]):
                wb = Block(spec, wide=True)
                print(f"long-video cut: {wb.total:.1f}s with the depth lines")
                for st, ln in gaps(change_times(wb), wb.times[-1][1]):
                    warn.append(f"16:9: no visual change for {ln:.1f}s from {st:.1f}s")
            print(f"{spec['id']}: {blk.total:.1f}s, {len(blk.shots)} shots, form {spec.get('form')}")
            for c in credits(spec):
                print("CREDIT", c)
        for m in warn:
            print("WARN ", m)
        for m in err:
            print("ERROR", m)
        if err:
            sys.exit(1)
        if a.cmd == "check":
            return
    if a.no_cta:
        spec.pop("cta", None)
    if a.depth:
        spec["_depth"] = True
    if a.no_loop:
        spec["loop"] = False
    blk = Block(spec, wide=a.wide)
    base = os.path.splitext(spec["_path"])[0]
    out = a.out or base + ("_16x9.mp4" if a.wide else "_9x16.mp4")
    if a.frames:
        for t in [float(x) for x in a.frames.split(",")]:
            im = blk.render(t).convert("RGB")
            p = f"{os.path.splitext(out)[0]}_{t:05.1f}.png"
            im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(p)
            print("frame", p)
        return
    write(blk, out, a.jobs)
    print(f"wrote {out} ({blk.total:.1f}s)")
    if not a.wide:  # layout QA on every Short render (overlap.py): report only, the video is already written
        import overlap
        probs = overlap.check(a.spec, 0.5, 0.04)
        for (k, x, y), ts in probs.items():
            print(f"LAYOUT {k:8} {x} {y} t={overlap.spans(ts, 0.5)}")
        print("LAYOUT OK" if not probs else f"LAYOUT {len(probs)} problem(s)")
        if json.load(open(a.spec, encoding="utf-8")).get("voice", {}).get("engine") == "elevenlabs":  # one consistent voice per Short
            import voice_consistency
            fl = voice_consistency.check(a.spec)
            print("VOICE OK" if not fl else f"VOICE {len(fl)} outlier line(s): {fl} (regenerate them before delivery)")


if __name__ == "__main__":
    main()
