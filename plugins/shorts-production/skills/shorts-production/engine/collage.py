"""Paper-collage look (cards, stamps, torn paper, cut-out photos) used by the default "collage" theme."""
import sys, os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lib import *

from lib import *
S = SS
NAVY = (28, 44, 66)
CARD = (247, 242, 230)
INK = (24, 24, 28)
YEL = (255, 214, 0)
RED = (214, 48, 40)
SEA = (126, 176, 196)
LAND = (226, 208, 168)
_FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "dejavu")
SERIF = os.path.join(_FD, "DejaVuSerif-Bold.ttf")
SANSB = os.path.join(_FD, "DejaVuSans-Bold.ttf")

def ff(path, size):
    return ImageFont.truetype(path, int(size * S))


# ---------------- paper background
def navy_paper():
    base = paper(NAVY, seed=9, grain=5)
    d = ImageDraw.Draw(base, "RGBA")
    r = random.Random(2)
    for _ in range(14):  # faint torn scraps in the background
        x, y = r.randint(-100, 1000), r.randint(-100, 1900)
        w, h = r.randint(150, 420), r.randint(80, 260)
        d.polygon([(p[0] * S, p[1] * S) for p in torn_rect(x, y, w, h, r.random() * 30 - 15, r.randint(0, 999))], fill=(255, 255, 255, 10))
    return base


def torn_rect(x, y, w, h, angle, seed, step=14, amp=7):
    r = random.Random(seed)
    pts = []
    for sx, sy, ex, ey in [(0, 0, w, 0), (w, 0, w, h), (w, h, 0, h), (0, h, 0, 0)]:
        n = max(2, int(math.hypot(ex - sx, ey - sy) / step))
        for i in range(n):
            u = i / n
            px, py = sx + (ex - sx) * u, sy + (ey - sy) * u
            nx, ny = (ey - sy), -(ex - sx)
            L = math.hypot(nx, ny) or 1
            o = r.random() * amp
            pts.append((px - nx / L * o, py - ny / L * o))
    cx, cy = w / 2, h / 2
    a = math.radians(angle)
    return [(x + cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a),
             y + cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a)) for px, py in pts]


_card_cache = {}


def card_img(key, w, h, lines, color=CARD, seed=1, hl=None):
    """Torn paper card as RGBA (2x). lines = [(text, fontpath, size, color)]; hl = words to highlight."""
    if key in _card_cache:
        return _card_cache[key]
    pad = 30
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S))
    d = ImageDraw.Draw(im, "RGBA")
    poly = torn_rect(pad, pad, w, h, 0, seed)
    d.polygon([((px + 8) * S, (py + 10) * S) for px, py in poly], fill=(0, 0, 0, 90))
    d.polygon([(px * S, py * S) for px, py in poly], fill=color)
    # paper fibres
    rr = np.random.default_rng(seed)
    for _ in range(60):
        fx, fy = rr.uniform(pad, pad + w), rr.uniform(pad, pad + h)
        d.line([(fx * S, fy * S), ((fx + rr.uniform(-12, 12)) * S, (fy + rr.uniform(-3, 3)) * S)], fill=(0, 0, 0, 14), width=S)
    total_h = sum(sz * 1.25 for _, _, sz, _ in lines)
    y = pad + (h - total_h) / 2
    for txt, fp, sz, col in lines:
        f = ff(fp, sz)
        tw = f.getlength(txt) / S
        x = pad + (w - tw) / 2
        if hl and txt in hl:
            d.rectangle([(x - 10) * S, (y + sz * 0.25) * S, (x + tw + 10) * S, (y + sz * 1.12) * S], fill=YEL + (230,))
        d.text((x * S, (y + sz * 0.65) * S), txt, font=f, fill=col, anchor="lm")
        y += sz * 1.25
    _card_cache[key] = im
    return im


def place(frame, im, cx, cy, angle, k):
    """Paste RGBA image centred at (cx, cy) with rotation and pop scale k (0..1)."""
    if k <= 0:
        return
    sc = 0.4 + 0.6 * ease_out(k) + 0.06 * math.sin(clamp01(k) * math.pi)
    key = (id(im), angle)
    rot = _card_cache.get(key)
    if rot is None:
        rot = im.rotate(angle, resample=Image.BICUBIC, expand=True)
        _card_cache[key] = rot
    if abs(sc - 1) > 0.01:
        rot = rot.resize((max(1, int(rot.width * sc)), max(1, int(rot.height * sc))), Image.BILINEAR)
    frame.alpha_composite(rot, (int(cx * S - rot.width / 2), int(cy * S - rot.height / 2)))


def stamp_img(key, txt, size, color=RED, angle=-8):
    if key in _card_cache:
        return _card_cache[key]
    f = ff(font_path("anton"), size)
    tw = f.getlength(txt) / S
    w, h = int(tw + 60), int(size * 1.5)
    im = Image.new("RGBA", (w * S, h * S))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6 * S, 6 * S, (w - 6) * S, (h - 6) * S], 10 * S, outline=color, width=8 * S)
    d.text((w / 2 * S, h / 2 * S), txt, font=f, fill=color, anchor="mm")
    # grunge: knock out random specks
    a = np.array(im)
    rr = np.random.default_rng(len(txt))
    mask = rr.random(a.shape[:2]) < 0.10
    a[mask, 3] = (a[mask, 3] * 0.3).astype(np.uint8)
    im = Image.fromarray(a)
    _card_cache[key] = im
    return im


def font_path(name):
    return FONTS[name]

def arrow(d, x0, y0, x1, y1, frac, col=RED, w=14):
    if frac <= 0:
        return
    x1b, y1b = x0 + (x1 - x0) * clamp01(frac), y0 + (y1 - y0) * clamp01(frac)
    d.line([(x0 * S, y0 * S), (x1b * S, y1b * S)], fill=col, width=w * S)
    a = math.atan2(y1b - y0, x1b - x0)
    for da in (2.6, -2.6):
        d.line([(x1b * S, y1b * S), ((x1b + 40 * math.cos(a + da)) * S, (y1b + 40 * math.sin(a + da)) * S)], fill=col, width=w * S)


