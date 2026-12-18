"""Doodle look for block.py (The Why Pile): cream notebook paper, thick wobbly ink outlines, one accent colour.

block.py picks it through THEMES[<channel>]["look"] == "doodle". Same element API as the collage look
(card, stamp, number, sticker art), so a block spec renders in either look without changes.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lib import FONTS, SS, W, H, paper

S = SS
CREAM = (244, 236, 216)
CARDW = (255, 251, 240)
INKD = (26, 26, 26)
HAND = FONTS["hand"]      # Patrick Hand (OFL)
MARKER = FONTS["marker"]  # Permanent Marker (OFL)
MAXW = 940                # widest card/stamp (9:16 frame is 1080 wide; keeps the hand-drawn shadow inside)


def glyphs(text):
    """The hand fonts have no arrow glyph: draw it as a hand-written '->'."""
    return text.replace("→", "->").replace("←", "<-")


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ff(path, size):
    return ImageFont.truetype(path, int(size * S))


def wobble(pts, seed, amp=2.5, step=12, closed=False):
    r = random.Random(seed)
    src = list(pts) + ([pts[0]] if closed else [])
    out = []
    for (x0, y0), (x1, y1) in zip(src, src[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            u = i / n
            out.append((x0 + (x1 - x0) * u + r.uniform(-amp, amp), y0 + (y1 - y0) * u + r.uniform(-amp, amp)))
    out.append(src[-1])
    return out


def ink(d, pts, width, col, seed, amp=2.5, closed=False, passes=2):
    for k in range(passes):  # two slightly different passes = marker stroke
        w = wobble(pts, seed + 101 * k, amp, closed=closed)
        d.line([(x * S, y * S) for x, y in w], fill=col, width=max(1, int(width * S * (1 if k == 0 else 0.5))), joint="curve")


def rrect_pts(x, y, w, h, r=18, n=6):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- background
def doodle_paper(accent, seed=9):
    """Cream notebook paper with faint ruled lines, a margin line and a few very faint doodles."""
    base = paper(CREAM, seed=seed, grain=4).convert("RGBA")
    d = ImageDraw.Draw(base, "RGBA")
    for y in range(140, H, 86):
        d.line([(0, y * S), (W * S, y * S)], fill=(120, 150, 190, 38), width=2 * S)
    d.line([(96 * S, 0), (96 * S, H * S)], fill=accent + (55,), width=3 * S)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))  # doodles drawn opaque on their own layer, then faded:
    d = ImageDraw.Draw(layer, "RGBA")                     # overlapping stroke joints must not stack alpha
    r = random.Random(seed)
    for i in range(16):
        x, y, s = r.uniform(40, W - 40), r.uniform(60, H - 60), r.uniform(26, 50)
        col = (INKD if i % 3 else accent) + (255,)
        if i % 4 == 0:
            d.text((x * S, y * S), "?", font=ff(MARKER, s * 1.6), fill=col, anchor="mm")
        elif i % 4 == 1:
            pts = [(x + s * (1 if j % 2 == 0 else 0.45) * math.cos(math.pi * j / 5 - math.pi / 2),
                    y + s * (1 if j % 2 == 0 else 0.45) * math.sin(math.pi * j / 5 - math.pi / 2)) for j in range(10)]
            ink(d, pts, 4, col, i, 1.5, closed=True, passes=1)
        elif i % 4 == 2:
            pts = [(x + (2 + t * 0.9) * math.cos(t * 0.35), y + (2 + t * 0.9) * math.sin(t * 0.35)) for t in range(int(s))]
            ink(d, pts, 4, col, i, 0.8, passes=1)
        else:
            ink(d, [(x - s, y), (x + s, y - s * 0.3)], 4, col, i, 1.5, passes=1)
    layer.putalpha(layer.getchannel("A").point(lambda v: v * 30 // 255))
    base.alpha_composite(layer)
    return base


def plain_paper(seed=9):
    return paper(CREAM, seed=seed, grain=4).convert("RGBA")


# ---------------------------------------------------------------- elements
_cache = {}


def card(text, font, size, bg, fg, seed):
    """Hand-drawn card: off-white (or accent) box, wobbly double ink outline, hard offset shadow."""
    key = ("card", text, font, size, bg, fg, seed)
    if key in _cache:
        return _cache[key]
    text = glyphs(text)
    fp = MARKER if font == "title" else HAND
    f = ff(fp, size)
    tw = f.getlength(text) / S
    while tw + 80 > MAXW and size > 30:  # long text: shrink to fit the frame instead of running off the edges
        size = int(size * 0.94)
        f = ff(fp, size)
        tw = f.getlength(text) / S
    w, h = int(tw + 80), int(size * (1.45 if font == "title" else 1.35))
    pad = 24
    im = Image.new("RGBA", ((w + 2 * pad + 12) * S, (h + 2 * pad + 12) * S))
    d = ImageDraw.Draw(im, "RGBA")
    poly = wobble(rrect_pts(pad, pad, w, h, 16), seed, 1.6, 20, closed=True)
    d.polygon([((x + 9) * S, (y + 11) * S) for x, y in poly], fill=INKD + (235,))
    d.polygon([(x * S, y * S) for x, y in poly], fill=bg)
    ink(d, rrect_pts(pad, pad, w, h, 16), 6, INKD, seed, 1.8, closed=True)
    d.text(((pad + w / 2) * S, (pad + h / 2 + size * 0.04) * S), text, font=f, fill=fg, anchor="mm")
    _cache[key] = im
    return im


def stamp(text, size, accent, seed):
    """'Circled in marker' callout: accent text with a loose hand-drawn loop around it."""
    key = ("stamp", text, size, accent)
    if key in _cache:
        return _cache[key]
    text = glyphs(text)
    f = ff(MARKER, size)
    tw = f.getlength(text) / S
    while tw + 110 > MAXW and size > 30:
        size = int(size * 0.94)
        f = ff(MARKER, size)
        tw = f.getlength(text) / S
    w, h = int(tw + 110), int(size * 1.75)
    im = Image.new("RGBA", ((w + 40) * S, (h + 40) * S))
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = (w + 40) / 2, (h + 40) / 2
    loop = [(cx + (w / 2) * math.cos(a), cy + (h / 2) * math.sin(a)) for a in np.linspace(-2.9, 3.5, 70)]  # overshoots
    d.text((cx * S + 5 * S, cy * S + 6 * S), text, font=f, fill=INKD + (120,), anchor="mm")
    d.text((cx * S, cy * S), text, font=f, fill=accent, anchor="mm", stroke_width=int(3 * S), stroke_fill=INKD)
    ink(d, loop, 7, accent, seed, 3.0, passes=2)
    _cache[key] = im
    return im


def sticker(im):
    """Cut-out sticker look for art: white border + thin ink outline around the alpha shape."""
    r = max(3, im.width // 40)
    pad = r + 4
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(im, (pad, pad))
    im = big
    a = im.getchannel("A")
    border = a.filter(ImageFilter.MaxFilter(2 * r + 1))
    outline = border.filter(ImageFilter.MaxFilter(5))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(INKD + (255,), (0, 0), outline)
    out.paste((255, 255, 255, 255), (0, 0), border)
    out.alpha_composite(im)
    return out


def strip(w, h, color, seed):
    """Big wipe strip for the kit's sting: flat colour with a wobbly double ink edge (2x RGBA)."""
    im = Image.new("RGBA", ((w + 40) * S, (h + 40) * S))
    d = ImageDraw.Draw(im, "RGBA")
    pts = rrect_pts(20, 20, w, h, 30)
    d.polygon([(x * S, y * S) for x, y in wobble(pts, seed, 4, 40, closed=True)], fill=color)
    ink(d, pts, 14, INKD, seed, 4, closed=True)
    return im
