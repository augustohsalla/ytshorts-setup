"""Long-video thumbnail: a seeded random composition of the episode's title and real frames from its blocks.

  python thumb.py runs/<slug>/<week>/episode.json [--layout GRID|HERO|NUMBER|SPLIT|STICKER_HERO|STICKER_GRID] [--seed N] [--out file.jpg]

- References = frames from the episode's own blocks (wide_file), never anything that isn't in the video.
  STICKER_* layouts (doodle look) use each block's first sticker art instead: it is in the video too, and a
  frame of a doodle block is mostly text cards (its art sits in the 16:9 gutters).
- Layout = weighted random pick from channels/<slug>-thumbs.json, which the trend-scout's thumbnail mode
  updates from what is working now, and never the same layout as the previous episode.
- Output: 3840x2160 JPEG (<= 2 MB) + a 1920x1080 copy. The pick is written back into episode.json
  ("thumb.used"), so the next week can vary from it.
Patterns: skills/trend-scout/references/thumb-playbook.md
"""
import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import FONTS  # noqa: E402
from collage import card_img, CARD, INK  # noqa: E402

REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
TW, TH = 3840, 2160
ANTON = FONTS["anton"]
LAYOUTS = ("GRID", "HERO", "NUMBER", "SPLIT", "STICKER_HERO", "STICKER_GRID")
STICKER_LAYOUTS = ("STICKER_HERO", "STICKER_GRID")  # doodle channels: the block's own sticker art on notebook paper
ACCENTS = [(255, 214, 0), (255, 150, 20), (255, 225, 60)]
BAND = (517, 25, 1403, 915)  # the visual square of a 16:9 block from fato4 (no captions, no lockup)


# ---------------------------------------------------------------- references
def grab(src, t, path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", path], check=True)
    return Image.open(path).convert("RGB")


def duration(src):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                capture_output=True, text=True, check=True).stdout)


def score(im):
    a = np.asarray(im.resize((320, 320)), np.float32)
    rg, yb = a[..., 0] - a[..., 1], 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
    colorful = np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())
    g = a.mean(axis=2)
    sharp = np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()
    return colorful + 0.5 * sharp  # favour strong colour/image over text-heavy cards


def best_frame(src, work, key, at=None):
    d = duration(src)
    cands = []
    for k, f in enumerate([at] if at is not None else (0.3, 0.45, 0.6, 0.75, 0.88)):
        im = grab(src, d * f, os.path.join(work, f"{key}_{k}.png"))
        if im.size == (1920, 1080):
            im = im.crop(BAND)
        elif im.size == (1080, 1920):  # a 9:16 Short: its visual band (fato4 CROP_Y)
            im = im.crop((0, 205, 1080, 1290))
        cands.append((score(im), im))
    return max(cands, key=lambda c: c[0])[1]


# ---------------------------------------------------------------- drawing
def font(size):
    return ImageFont.truetype(ANTON, size)


def fit_text(text, max_w, size):
    f = font(size)
    while f.getlength(text) > max_w and size > 60:
        size -= 8
        f = font(size)
    return f


def punch(img, lines, x, y, max_w, size, accent, align="left"):
    """Big 1-2 line text: line 1 white, line 2 accent, thick black outline + shadow."""
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        f = fit_text(ln, max_w, size)
        col = (255, 255, 255) if (i == 0 and len(lines) > 1) else accent
        anchor = "ls" if align == "left" else "ms"
        h = f.size
        d.text((x + 14, y + h + 16), ln, font=f, fill=(0, 0, 0), anchor=anchor, stroke_width=26, stroke_fill=(0, 0, 0))
        d.text((x, y + h), ln, font=f, fill=col, anchor=anchor, stroke_width=22, stroke_fill=(0, 0, 0))
        y += int(h * 0.98)
    return y


def framed(im, size, angle, border=26):
    im = im.resize((size, size), Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.25)).enhance(1.08).filter(ImageFilter.UnsharpMask(3, 120, 2))
    canvas = Image.new("RGBA", (size + 2 * border, size + 2 * border), (255, 255, 255, 255))
    canvas.paste(im, (border, border))
    return canvas.rotate(angle, resample=Image.BICUBIC, expand=True)


def shadowed(img, layer, xy, blur=30, off=(24, 30)):
    sh = Image.new("RGBA", img.size)
    a = layer.getchannel("A")
    blk = Image.new("RGBA", layer.size, (0, 0, 0, 170))
    blk.putalpha(a.point(lambda v: v * 170 // 255))
    sh.alpha_composite(blk, (xy[0] + off[0], xy[1] + off[1]))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    img.alpha_composite(layer, xy)


def blurred_bg(im, dark=0.55):
    bg = im.resize((TW, TW), Image.LANCZOS).crop((0, (TW - TH) // 2, TW, (TW + TH) // 2))
    bg = bg.filter(ImageFilter.GaussianBlur(40))
    bg = ImageEnhance.Brightness(bg).enhance(dark)
    return bg.convert("RGBA")


def label(img, text, cx, y, size=110, accent=(255, 214, 0)):
    d = ImageDraw.Draw(img)
    f = fit_text(text.upper(), 1150, size)
    d.text((cx, y), text.upper(), font=f, fill=(255, 255, 255), anchor="ms", stroke_width=14, stroke_fill=(0, 0, 0))


def callout(img, pt, r, accent):
    d = ImageDraw.Draw(img)
    x, y = pt
    for w in (34, 22):
        d.ellipse([x - r, y - r, x + r, y + r], outline=(0, 0, 0) if w == 34 else (230, 30, 30), width=w)


def mark(img, dark=False):
    p = os.path.join(REPO, "brand", "overlay_dark.png" if dark else "overlay_white.png")
    if os.path.exists(p):
        m = Image.open(p).convert("RGBA").resize((170, 170), Image.LANCZOS)
        img.alpha_composite(m, (TW - 170 - 60, 50))


# ---------------------------------------------------------------- layouts
def lay_grid(refs, lines, titles, accent, rnd):
    n = 6 if len(refs) >= 6 and rnd.random() < 0.6 else 4
    cols = 3 if n == 6 else 2
    rows = 2
    cw, chh = TW // cols, TH // rows
    img = Image.new("RGBA", (TW, TH), (20, 20, 24, 255))
    for i in range(n):
        im = refs[i].resize((cw, cw), Image.LANCZOS).crop((0, (cw - chh) // 2, cw, (cw + chh) // 2))
        im = ImageEnhance.Color(im).enhance(1.2)
        img.paste(im, ((i % cols) * cw, (i // cols) * chh))
    banner = rnd.random() < 0.6
    for i in range(n):  # labels: bottom row at the bottom, top row at the top when a banner sits in the middle
        top = banner and i // cols == 0
        y = (i // cols) * chh + (170 if top else chh - 50)
        label(img, titles[i], (i % cols) * cw + cw // 2, y, 120 if n == 6 else 150)
    d = ImageDraw.Draw(img)
    for c in range(1, cols):
        d.line([(c * cw, 0), (c * cw, TH)], fill=(0, 0, 0), width=18)
    d.line([(0, chh), (TW, chh)], fill=(0, 0, 0), width=18)
    if banner:  # text banner across the middle
        txt = " ".join(lines)
        f = fit_text(txt, TW - 700, 230)
        w = int(f.getlength(txt) / 2 + 140)
        ban = card_img("thumbban" + txt, w, int(f.size / 2 * 1.5), [(txt, ANTON, int(f.size / 2), INK)], color=accent, seed=rnd.randint(0, 99))
        ban = ban.rotate(rnd.uniform(-4, 4), resample=Image.BICUBIC, expand=True)
        shadowed(img, ban, ((TW - ban.width) // 2, (TH - ban.height) // 2))
    return img


def lay_hero(refs, lines, titles, accent, rnd, cfg):
    img = blurred_bg(refs[0])
    size = 1820
    fr = framed(refs[0], size, rnd.uniform(-5, 5))
    x = TW - fr.width - 90
    shadowed(img, fr, (x, (TH - fr.height) // 2))
    if cfg.get("callout"):
        cx, cy = cfg["callout"]  # relative 0..1 inside the hero frame, set by a human/agent, never random
        callout(img, (int(x + 26 + cx * size), int((TH - fr.height) // 2 + 26 + cy * size)), 210, accent)
    punch(img, lines, 120, 1000 if len(lines) > 1 else 1300, TW - fr.width - 260, 420, accent)
    return img


def lay_number(refs, lines, titles, accent, rnd, n):
    img = blurred_bg(refs[1 % len(refs)], 0.45)
    size = 1700
    fr = framed(refs[0], size, rnd.uniform(-6, 6))
    shadowed(img, fr, (TW - fr.width - 110, (TH - fr.height) // 2))
    d = ImageDraw.Draw(img)
    num = str(n)
    f = font(1250)
    d.text((140 + 18, 1560 + 24), num, font=f, fill=(0, 0, 0), anchor="ls", stroke_width=40, stroke_fill=(0, 0, 0))
    d.text((140, 1560), num, font=f, fill=accent, anchor="ls", stroke_width=34, stroke_fill=(0, 0, 0))
    punch(img, [" ".join(lines)], 150, 1600, TW - fr.width - 300, 300, (255, 255, 255))
    return img


def lay_split(refs, lines, titles, accent, rnd):
    img = Image.new("RGBA", (TW, TH), (0, 0, 0, 255))
    half = TW // 2
    for i in range(2):
        im = refs[i].resize((half + 200, half + 200), Image.LANCZOS)
        im = im.crop((100, (im.height - TH) // 2, 100 + half, (im.height + TH) // 2))
        img.paste(ImageEnhance.Color(im).enhance(1.2), (i * half, 0))
        label(img, titles[i], i * half + half // 2, TH - 90, 160)
    d = ImageDraw.Draw(img)
    sk = rnd.choice([-160, 160])
    d.polygon([(half - 30 + sk, 0), (half + 30 + sk, 0), (half + 30 - sk, TH), (half - 30 - sk, TH)], fill=accent)
    grad = Image.new("L", (1, 900))
    grad.putdata([int(200 * (1 - y / 900)) for y in range(900)])
    shade = Image.new("RGBA", (TW, 900), (0, 0, 0, 255))
    shade.putalpha(grad.resize((TW, 900)))
    img.alpha_composite(shade)
    punch(img, lines, TW // 2, 130, TW - 400, 330, accent, align="center")
    return img


# ---------------------------------------------------------------- doodle (sticker) layouts
def block_art(spec_path):
    """First sticker art of a block (cut-out look), or None."""
    import doodle
    spec = json.load(open(spec_path, encoding="utf-8"))
    for line in spec["lines"]:
        for bt in line["beats"]:
            if bt.get("scene") == "art":
                for root, _, files in os.walk(os.path.join(REPO, "brand", "art")):
                    if bt["art"] + ".png" in files:
                        return doodle.sticker(Image.open(os.path.join(root, bt["art"] + ".png")).convert("RGBA"))
    return None


def sticker_named(name):
    import doodle
    for root, _, files in os.walk(os.path.join(REPO, "brand", "art")):
        if name + ".png" in files:
            return doodle.sticker(Image.open(os.path.join(root, name + ".png")).convert("RGBA"))
    raise SystemExit(f"thumb.stickers: art '{name}' not found in brand/art")


def note_paper(accent, seed):
    """Landscape notebook page: cream, ruled lines, accent margin, faint doodles."""
    import doodle
    rng = np.random.default_rng(seed)
    a = np.ones((TH, TW, 3), np.float32) * np.array(doodle.CREAM, np.float32) + rng.normal(0, 3, (TH, TW, 1))
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(260, TH, 170):
        d.line([(0, y), (TW, y)], fill=(120, 150, 190, 60), width=5)
    d.line([(190, 0), (190, TH)], fill=accent + (110,), width=7)
    return img


def marker_text(img, text, x, y, size, fill, max_w, anchor="ls", stroke=18):
    import doodle
    f = ImageFont.truetype(doodle.MARKER, size)
    while f.getlength(text) > max_w and size > 80:
        size -= 10
        f = ImageFont.truetype(doodle.MARKER, size)
    d = ImageDraw.Draw(img)
    d.text((x + 16, y + 20), text, font=f, fill=(26, 26, 26), anchor=anchor, stroke_width=stroke, stroke_fill=(26, 26, 26))
    d.text((x, y), text, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(26, 26, 26))
    return f.getlength(text)


def swash(img, x0, y0, x1, y1, color, seed):
    import doodle
    d = ImageDraw.Draw(img, "RGBA")
    pts = doodle.wobble(doodle.rrect_pts(x0, y0, x1 - x0, y1 - y0, 40), seed, 10, 60, closed=True)
    d.polygon(pts, fill=color + (255,))
    d.line(pts + [pts[0]], fill=(26, 26, 26), width=16, joint="curve")


def put(img, st, cx, cy, h, angle):
    st = st.resize((int(st.width * h / st.height), h), Image.LANCZOS).rotate(angle, resample=Image.BICUBIC, expand=True)
    shadowed(img, st, (int(cx - st.width / 2), int(cy - st.height / 2)), blur=24, off=(26, 34))


def lay_sticker_hero(stickers, lines, accent, rnd):
    """One huge animal sticker + 1-3 words in marker on a swash (what small channels in the niche use)."""
    img = note_paper(accent, rnd.randint(0, 999))
    put(img, stickers[0], 2700, 1110, 1700, rnd.uniform(-8, 8))
    for k, (cx, cy) in enumerate([(3560, 420), (3500, 1850)]):
        if k + 1 < len(stickers) and stickers[k + 1] is not None:
            st = stickers[k + 1]
            h = min(420, int(860 * st.height / st.width))  # wide cut-outs (a shark) fit by width
            cx = min(cx, TW - 80 - int(h * st.width / st.height) // 2)  # stays inside the frame
            put(img, st, cx, cy, h, rnd.uniform(-14, 14))
    y = 900 if len(lines) > 1 else 1250
    for i, ln in enumerate(lines):
        if i == len(lines) - 1:
            swash(img, 150, y - 470, 1950, y + 110, accent, rnd.randint(0, 99))
        marker_text(img, ln, 260, y, 560, (255, 255, 255) if i < len(lines) - 1 else (26, 26, 26), 1700, stroke=0 if i == len(lines) - 1 else 20)
        y += 640
    return img


def lay_sticker_grid(stickers, lines, accent, rnd):
    """Ranked grid: six numbered animal stickers + the words across the top."""
    img = note_paper(accent, rnd.randint(0, 999))
    swash(img, 330, 70, TW - 330, 600, accent, rnd.randint(0, 99))
    marker_text(img, " ".join(lines), TW // 2, 520, 470, (26, 26, 26), TW - 900, anchor="ms", stroke=0)
    cw = TW // 3
    for i, st in enumerate(stickers[:6]):
        if st is None:
            continue
        cx, cy = cw * (i % 3) + cw // 2, 1100 if i < 3 else 1760
        put(img, st, cx, cy, 560, rnd.uniform(-10, 10))
        marker_text(img, f"#{i + 1}", cx - 380, cy - 150, 190, accent, 400, anchor="ms", stroke=12)
    return img


# ---------------------------------------------------------------- main
def pick_layout(weights, last, rnd):
    opts = [(k, w) for k, w in weights.items() if k in LAYOUTS and k != last and w > 0] or         [(k, w) for k, w in weights.items() if k in LAYOUTS and w > 0]  # one allowed layout: repeat it
    tot = sum(w for _, w in opts)
    u = rnd.random() * tot
    for k, w in opts:
        u -= w
        if u <= 0:
            return k
    return opts[-1][0]


def previous_layout(ep_path, channel):
    base = os.path.join(REPO, "runs", channel)
    me = os.path.basename(os.path.dirname(os.path.abspath(ep_path)))
    prev = sorted(d for d in os.listdir(base) if d < me and os.path.exists(os.path.join(base, d, "episode.json"))) if os.path.isdir(base) else []
    if not prev:
        return None
    try:
        return json.load(open(os.path.join(base, prev[-1], "episode.json"), encoding="utf-8")).get("thumb", {}).get("used", {}).get("layout")
    except Exception:
        return None


def save_jpeg(img, path, max_bytes=2_000_000):
    rgb = img.convert("RGB")
    for q in (92, 88, 84, 80, 75, 70):
        rgb.save(path, quality=q, optimize=True, progressive=True)
        if os.path.getsize(path) <= max_bytes:
            return q
    return q


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode")
    ap.add_argument("--layout", choices=LAYOUTS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    ep = json.load(open(a.episode, encoding="utf-8"))
    cfg = ep.get("thumb", {})
    text = cfg.get("text") or ep.get("intro", {}).get("title_card", "")
    words = text.upper().split()
    if not words or len(words) > 4:
        raise SystemExit("thumb.text: 1 to 4 words")
    cut = math.ceil(len(words) / 2)
    lines = [" ".join(words[:cut]), " ".join(words[cut:])] if len(words) > 1 else words

    seed = a.seed if a.seed is not None else int(hashlib.sha1(f"{ep['channel']}|{ep['week']}".encode()).hexdigest()[:8], 16)
    rnd = random.Random(seed)
    wfile = os.path.join(REPO, "channels", f"{ep['channel']}-thumbs.json")
    tcfg = json.load(open(wfile, encoding="utf-8")) if os.path.exists(wfile) else {}
    weights = tcfg.get("weights") or {k: 1 for k in LAYOUTS}
    last = previous_layout(a.episode, ep["channel"])
    layout = a.layout or cfg.get("layout") or pick_layout(weights, last, rnd)
    accent = tuple(rnd.choice(tcfg.get("accents") or ACCENTS))  # per-channel accents in channels/<slug>-thumbs.json

    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.episode)), f"{ep['channel']}_{ep['week']}_thumb.jpg")
    work = os.path.join(os.path.dirname(os.path.abspath(out)), "_work", "thumb")
    os.makedirs(work, exist_ok=True)
    chapters = ep["chapters"]
    ids = cfg.get("refs") or [c["id"] for c in sorted(chapters, key=lambda c: -int(c.get("strength", 3)))]
    byid = {c["id"]: c for c in chapters}
    if layout in STICKER_LAYOUTS:
        named = cfg.get("stickers")  # optional: art names in order (e.g. the animal, not a prop); else each block's first art
        stickers = [sticker_named(n) for n in named[:6]] if named else             [block_art(os.path.join(REPO, byid[cid]["block_spec"])) for cid in ids[:6]]
        stickers = [st for st in stickers if st is not None]
        if not stickers:
            raise SystemExit("no sticker art in the referenced blocks; use a frame layout")
        while len(stickers) < 6:
            stickers.append(stickers[len(stickers) % len(stickers)])
        img = (lay_sticker_hero if layout == "STICKER_HERO" else lay_sticker_grid)(stickers, lines, accent, rnd)
        return finish(img, a, ep, out, layout, seed, accent, last)
    refs, titles = [], []
    for cid in ids[:6]:
        c = byid[cid]
        refs.append(best_frame(os.path.join(REPO, c["wide_file"]), work, cid, c.get("thumb_at")))  # thumb_at: 0..1 pins the frame
        titles.append(c.get("thumb_label") or c["title"])
    while len(refs) < 6:  # fewer distinct blocks than tiles: reuse
        refs.append(refs[len(refs) % max(1, len(ids))])
        titles.append(titles[len(titles) % max(1, len(ids))])

    if layout == "GRID":
        img = lay_grid(refs, lines, titles, accent, rnd)
    elif layout == "HERO":
        img = lay_hero(refs, lines, titles, accent, rnd, cfg)
    elif layout == "NUMBER":
        img = lay_number(refs, lines, titles, accent, rnd, len(chapters))
    else:
        img = lay_split(refs, lines, titles, accent, rnd)
    finish(img, a, ep, out, layout, seed, accent, last)


def finish(img, a, ep, out, layout, seed, accent, last):
    mark(img, dark=layout in STICKER_LAYOUTS)
    q = save_jpeg(img, out)
    small = out.replace(".jpg", "_1080.jpg")
    img.convert("RGB").resize((1920, 1080), Image.LANCZOS).save(small, quality=90)

    ep.setdefault("thumb", {})["used"] = {"layout": layout, "seed": seed, "accent": list(accent), "file": os.path.relpath(out, REPO).replace(os.sep, "/")}
    if os.path.abspath(a.episode).startswith(os.path.join(REPO, "runs")):
        json.dump(ep, open(a.episode, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{layout} (previous: {last}) seed {seed} -> {out} ({os.path.getsize(out) // 1024} KB, q{q})")


if __name__ == "__main__":
    main()
