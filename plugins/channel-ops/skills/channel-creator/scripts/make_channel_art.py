#!/usr/bin/env python3
"""Make a YouTube channel avatar (800x800) and banner (2560x1440) in a paper-collage look.

Pillow only, no paid tools. Writes: avatar.png, avatar_preview.png (how it looks at 98/48 px),
banner.png, banner_guide.png (safe area 1546x423 and the TV/desktop/mobile crops drawn on top).

  python scripts/make_channel_art.py --name "My Channel" \
      --tagline "One odd fact per video. It is true." --mark "?!" \
      --bg 1c2c42 --accent ffd600 --out runs/channels/my-channel/art
"""
import argparse, math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = {
    "display": ["C:/Windows/Fonts/impact.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "text": ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


def font(kind, size, override=None):
    for p in ([override] if override else []) + FONT_CANDIDATES[kind]:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    sys.exit(f"No {kind} font found; pass --font.")


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def paper(size, color, seed, grain=7):
    """Flat colour with paper grain and a soft vignette."""
    w, h = size
    r = random.Random(seed)
    noise = Image.effect_noise((w // 4, h // 4), 40).resize((w, h), Image.BILINEAR)
    base = Image.new("RGB", size, color)
    tint = Image.new("RGB", size, shade(color, 1.25))
    base = Image.composite(tint, base, noise.point(lambda v: int(max(0, v - 128) * grain / 10)))
    vig = Image.new("L", size, 0)
    ImageDraw.Draw(vig).ellipse((-w * 0.2, -h * 0.2, w * 1.2, h * 1.2), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(min(w, h) // 6))
    return Image.composite(base, Image.new("RGB", size, shade(color, 0.7)), vig)


def torn_poly(x, y, w, h, angle, seed, step=18, amp=9):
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
    cx, cy, a = w / 2, h / 2, math.radians(angle)
    return [(x + cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a),
             y + cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a)) for px, py in pts]


def paste_torn(img, box, angle, color, seed, amp=9, shadow=True):
    """Draw a torn paper piece with a soft drop shadow onto img (RGB)."""
    x, y, w, h = box
    poly = torn_poly(x, y, w, h, angle, seed, amp=amp)
    if shadow:
        sh = Image.new("L", img.size, 0)
        ImageDraw.Draw(sh).polygon([(px + 10, py + 14) for px, py in poly], fill=110)
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        img.paste(Image.new("RGB", img.size, (0, 0, 0)), (0, 0), sh)
    ImageDraw.Draw(img).polygon(poly, fill=color)


def text_center(d, xy, txt, f, fill, angle_img=None):
    d.text(xy, txt, font=f, fill=fill, anchor="mm")


def fit(kind, txt, max_w, start, override=None):
    s = start
    while s > 10:
        f = font(kind, s, override)
        if f.getbbox(txt)[2] - f.getbbox(txt)[0] <= max_w:
            return f
        s -= 4
    return font(kind, 10, override)


def rotated_text(img, center, txt, f, fill, angle):
    bb = f.getbbox(txt)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((w / 2, h / 2), txt, font=f, fill=fill, anchor="mm")
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.paste(layer, (int(center[0] - layer.width / 2), int(center[1] - layer.height / 2)), layer)


def scraps(img, n, seed, alpha_color):
    r = random.Random(seed)
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    W, H = img.size
    for _ in range(n):
        w, h = r.randint(W // 12, W // 5), r.randint(H // 14, H // 6)
        d.polygon(torn_poly(r.randint(-w // 2, W), r.randint(-h // 2, H), w, h, r.uniform(-20, 20), r.randint(0, 9999)),
                  fill=alpha_color)
    img.paste(over, (0, 0), over)


def avatar(a, out):
    S = 800
    bg, acc, card, ink = rgb(a.bg), rgb(a.accent), rgb(a.card), rgb(a.ink)
    img = paper((S, S), bg, 3)
    scraps(img, 6, 11, (255, 255, 255, 14))
    # torn accent piece, slightly rotated, inside the circle crop
    paste_torn(img, (150, 170, 500, 460), -6, acc, 5, amp=12)
    mark = a.mark or "".join(w[0] for w in a.name.split()[:2]).upper()
    f = fit("display", mark, 400, 330, a.font)
    rotated_text(img, (S / 2, S / 2 + 6), mark, f, ink, 6)
    img.save(out / "avatar.png")
    # preview: circle crop at 98 and 48 px on white and dark
    prev = Image.new("RGB", (360, 150), (255, 255, 255))
    dark = Image.new("RGB", (180, 150), (15, 15, 15))
    prev.paste(dark, (180, 0))
    mask_full = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask_full).ellipse((0, 0, S, S), fill=255)
    for i, (px, x0) in enumerate([(98, 20), (48, 125), (98, 200), (48, 305)]):
        small, m = img.resize((px, px), Image.LANCZOS), mask_full.resize((px, px), Image.LANCZOS)
        prev.paste(small, (x0, (150 - px) // 2), m)
    prev.save(out / "avatar_preview.png")


def banner(a, out):
    W, H = 2560, 1440
    SW, SH = 1546, 423
    sx, sy = (W - SW) // 2, (H - SH) // 2
    bg, acc, card, ink = rgb(a.bg), rgb(a.accent), rgb(a.card), rgb(a.ink)
    img = paper((W, H), bg, 7)
    scraps(img, 26, 21, (255, 255, 255, 12))
    r = random.Random(4)
    # decorative torn pieces outside the safe area (desktop/TV only)
    for i in range(6):
        side = -1 if i % 2 else 1
        x = W / 2 + side * r.randint(SW // 2 + 60, W // 2 - 120) - 130
        paste_torn(img, (x, r.randint(120, H - 380), r.randint(180, 320), r.randint(120, 220)),
                   r.uniform(-15, 15), card if i % 3 else acc, 30 + i, amp=10)
    # main card in the safe area
    paste_torn(img, (sx + 40, sy + 20, SW - 80, SH - 40), -1.5, card, 9, amp=11)
    f_name = fit("display", a.name.upper(), SW - 260, 230, a.font)
    rotated_text(img, (W / 2, sy + 165), a.name.upper(), f_name, ink, 1.5)
    if a.tagline:
        f_tag = fit("text", a.tagline, SW - 380, 62)
        bb = f_tag.getbbox(a.tagline)
        tw = bb[2] - bb[0]
        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hl).polygon(torn_poly(W / 2 - tw / 2 - 30, sy + 268, tw + 60, 84, 0.8, 77, amp=6),
                                   fill=acc + (235,))
        img.paste(hl, (0, 0), hl)
        ImageDraw.Draw(img).text((W / 2, sy + 312), a.tagline, font=f_tag, fill=ink, anchor="mm")
    img.save(out / "banner.png", optimize=True)
    guide = img.copy()
    d = ImageDraw.Draw(guide)
    d.rectangle((sx, sy, sx + SW, sy + SH), outline=(255, 0, 80), width=6)          # all devices
    d.rectangle(((W - 2560) // 2, (H - 423) // 2, W, (H + 423) // 2), outline=(0, 200, 255), width=4)  # desktop max
    d.text((sx + 10, sy - 50), "SAFE AREA 1546x423 (all devices)", font=font("text", 36), fill=(255, 0, 80))
    guide.resize((1280, 720)).save(out / "banner_guide.png")


# ---------------------------------------------------------------- doodle style (cream paper doodle)
DOODLE_FONTS = Path(__file__).resolve().parents[3] / "tools" / "render-poc" / "fato-v2" / "fonts" / "x" / "package" / "files"


def dfont(name, size):
    return ImageFont.truetype(str(DOODLE_FONTS / f"{name}.ttf"), size)


def wobble(pts, seed, amp=3.0, step=14, closed=False):
    """Resample a polyline and jitter it so it looks drawn by hand."""
    r = random.Random(seed)
    src = pts + ([pts[0]] if closed else [])
    out = []
    for (x0, y0), (x1, y1) in zip(src, src[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            u = i / n
            out.append((x0 + (x1 - x0) * u + r.uniform(-amp, amp), y0 + (y1 - y0) * u + r.uniform(-amp, amp)))
    out.append(src[-1])
    return out


def ink_line(d, pts, width, ink, seed, amp=3.0, closed=False, passes=2):
    for k in range(passes):  # two slightly different passes = marker look
        w = wobble(pts, seed + k * 101, amp, closed=closed)
        d.line(w, fill=ink, width=max(1, int(width * (1 if k == 0 else 0.55))), joint="curve")


def blob(cx, cy, rx, ry, seed, n=48, amp=0.05):
    r = random.Random(seed)
    return [(cx + rx * (1 + r.uniform(-amp, amp)) * math.cos(2 * math.pi * i / n),
             cy + ry * (1 + r.uniform(-amp, amp)) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def doodle_bits(d, box, n, seed, ink, acc, scale=1.0):
    """Small hand-drawn marks (?, stars, spirals, arrows, dots) scattered inside box."""
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y, s = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(40, 80) * scale
        kind = i % 5
        col = acc if r.random() < 0.35 else ink
        if kind == 0:
            d.text((x, y), "?", font=dfont("marker", int(s * 1.6)), fill=col, anchor="mm")
        elif kind == 1:  # star
            pts = [(x + s * (1 if j % 2 == 0 else 0.45) * math.cos(math.pi * j / 5 - math.pi / 2),
                    y + s * (1 if j % 2 == 0 else 0.45) * math.sin(math.pi * j / 5 - math.pi / 2)) for j in range(10)]
            ink_line(d, pts, 7 * scale, col, r.randint(0, 999), 2, closed=True)
        elif kind == 2:  # spiral
            pts = [(x + (3 + t * 1.3) * math.cos(t * 0.35), y + (3 + t * 1.3) * math.sin(t * 0.35)) for t in range(0, int(s * 0.9))]
            ink_line(d, pts, 6 * scale, col, r.randint(0, 999), 1, passes=1)
        elif kind == 3:  # arrow
            a = r.uniform(0, 2 * math.pi)
            ex, ey = x + s * math.cos(a), y + s * math.sin(a)
            ink_line(d, [(x, y), (ex, ey)], 7 * scale, col, r.randint(0, 999), 2)
            for da in (2.6, -2.6):
                ink_line(d, [(ex, ey), (ex + 0.4 * s * math.cos(a + da), ey + 0.4 * s * math.sin(a + da))], 7 * scale, col, r.randint(0, 999), 1)
        else:  # dot cluster
            for _ in range(3):
                rx, ry = x + r.uniform(-s / 2, s / 2), y + r.uniform(-s / 2, s / 2)
                d.ellipse((rx - 6 * scale, ry - 6 * scale, rx + 6 * scale, ry + 6 * scale), fill=col)


def avatar_doodle(a, out):
    S = 800
    bg, acc, ink = rgb(a.bg), rgb(a.accent), rgb(a.ink)
    img = paper((S, S), bg, 3, grain=4)
    d = ImageDraw.Draw(img)
    poly = blob(S / 2, S / 2 + 10, 270, 260, 5)
    d.polygon([(x + 12, y + 14) for x, y in poly], fill=shade(bg, 0.8))
    d.polygon(poly, fill=acc)
    ink_line(d, poly, 22, ink, 7, amp=4, closed=True)
    mark = a.mark or "?"
    f = dfont("marker", 470)
    rotated_text(img, (S / 2 + 6, S / 2 + 20), mark, f, ink, -6)
    img.save(out / "avatar.png")
    preview(img, out)


def preview(img, out):
    S = img.width
    prev = Image.new("RGB", (360, 150), (255, 255, 255))
    prev.paste(Image.new("RGB", (180, 150), (15, 15, 15)), (180, 0))
    mask_full = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask_full).ellipse((0, 0, S, S), fill=255)
    for px, x0 in [(98, 20), (48, 125), (98, 200), (48, 305)]:
        small, m = img.resize((px, px), Image.LANCZOS), mask_full.resize((px, px), Image.LANCZOS)
        prev.paste(small, (x0, (150 - px) // 2), m)
    prev.save(out / "avatar_preview.png")


def banner_doodle(a, out):
    W, H = 2560, 1440
    SW, SH = 1546, 423
    sx, sy = (W - SW) // 2, (H - SH) // 2
    bg, acc, ink = rgb(a.bg), rgb(a.accent), rgb(a.ink)
    img = paper((W, H), bg, 7, grain=4)
    d = ImageDraw.Draw(img)
    # faint notebook lines over the whole banner
    for y in range(60, H, 72):
        d.line([(0, y), (W, y)], fill=shade(bg, 0.9), width=3)
    # doodles outside the safe area (desktop/TV only)
    doodle_bits(d, (60, 80, sx - 80, H - 80), 9, 11, ink, acc, 1.3)
    doodle_bits(d, (sx + SW + 80, 80, W - 60, H - 80), 9, 12, ink, acc, 1.3)
    # name with a hand-drawn accent swash behind it
    name = a.name.upper()
    f_name = None
    for s in range(230, 60, -6):
        f_name = dfont("marker", s)
        if f_name.getlength(name) <= SW - 200:
            break
    tw = f_name.getlength(name)
    sw_poly = blob(W / 2, sy + 160, tw / 2 + 70, 120, 9, n=60, amp=0.04)
    d.polygon(sw_poly, fill=acc)
    ink_line(d, sw_poly, 12, ink, 3, amp=3, closed=True)
    rotated_text(img, (W / 2, sy + 160), name, f_name, ink, 1.5)
    if a.tagline:
        f_tag = dfont("patrick", 76)
        d = ImageDraw.Draw(img)
        d.text((W / 2, sy + 345), a.tagline, font=f_tag, fill=ink, anchor="mm")
        tw2 = f_tag.getlength(a.tagline)
        ink_line(d, [(W / 2 - tw2 / 2, sy + 392), (W / 2 + tw2 / 2, sy + 386)], 6, ink, 21, amp=2, passes=1)
    img.save(out / "banner.png", optimize=True)
    guide = img.copy()
    g = ImageDraw.Draw(guide)
    g.rectangle((sx, sy, sx + SW, sy + SH), outline=(255, 0, 80), width=6)
    g.rectangle((0, (H - 423) // 2, W, (H + 423) // 2), outline=(0, 200, 255), width=4)
    g.text((sx + 10, sy - 50), "SAFE AREA 1546x423 (all devices)", font=font("text", 36), fill=(255, 0, 80))
    guide.resize((1280, 720)).save(out / "banner_guide.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--tagline", default="")
    ap.add_argument("--mark", default="", help="avatar text (default: initials)")
    ap.add_argument("--bg", default="1c2c42")
    ap.add_argument("--accent", default="ffd600")
    ap.add_argument("--card", default="f7f2e6")
    ap.add_argument("--ink", default="18181c")
    ap.add_argument("--font", help="path to a display .ttf (default: Impact)")
    ap.add_argument("--style", choices=["collage", "doodle"], default="collage",
                    help="collage = torn paper; doodle = cream paper + hand-drawn ink")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.style == "doodle":
        avatar_doodle(a, out)
        banner_doodle(a, out)
    else:
        avatar(a, out)
        banner(a, out)
    print(f"Wrote avatar.png, avatar_preview.png, banner.png, banner_guide.png to {out}")


if __name__ == "__main__":
    main()
