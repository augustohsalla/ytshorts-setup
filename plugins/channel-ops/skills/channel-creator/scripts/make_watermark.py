#!/usr/bin/env python3
"""Make the shared studio mark (a small "A") used on every channel.

The A is drawn as geometry (no font): two strong legs, and a play triangle where the
crossbar would be, so it reads as "A" and as "video" at the same time.

Outputs (transparent PNG) in --out:
  mark_master.png        1024x1024, white A, for future art
  a_white.png / a_black.png          1024x1024, only the A, transparent background
  a_white_150.png / a_black_150.png  150x150, only the A, transparent background
  watermark_150.png      150x150, YouTube channel watermark (Studio > Customization > Branding)
  overlay_white.png      120x120, white A with soft shadow, to burn into Shorts at render time
  overlay_dark.png       120x120, dark A, for very light frames
  preview.png            the mark on dark, light and photo-like backgrounds

  python scripts/make_watermark.py --out brand
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SS = 4  # supersampling


def draw_a(size, color, ring=None, disc=None):
    S = size * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    if disc:
        d.ellipse((S * 0.02, S * 0.02, S * 0.98, S * 0.98), fill=disc)
    if ring:
        w = S * 0.045
        d.ellipse((S * 0.04, S * 0.04, S * 0.96, S * 0.96), outline=ring, width=int(w))
    # geometry of the A (in units of S)
    top_y, base_y = 0.20 * S, 0.80 * S
    half_base = 0.27 * S
    leg = 0.105 * S  # leg thickness, measured along the base
    apex_w = 0.07 * S  # flat top
    outer = [(c - apex_w, top_y), (c + apex_w, top_y), (c + half_base, base_y), (c + half_base - leg, base_y),
             (c, top_y + 0.13 * S), (c - half_base + leg, base_y), (c - half_base, base_y)]
    d.polygon(outer, fill=color)
    # play triangle as the crossbar
    # floats inside the counter with a gap to both legs, so it stays crisp when small
    ty, th, tw = 0.665 * S, 0.135 * S, 0.12 * S
    tx = c - tw / 2 + 0.012 * S  # optical centre of a triangle sits left of its box centre
    d.polygon([(tx, ty - th / 2), (tx, ty + th / 2), (tx + tw, ty)], fill=color)
    return img.resize((size, size), Image.LANCZOS)


def with_shadow(mark, blur=3, alpha=150, offset=2):
    a = mark.split()[3]
    sh = Image.new("RGBA", mark.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: v * alpha // 255).filter(ImageFilter.GaussianBlur(blur)))
    out = Image.new("RGBA", mark.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (offset, offset))
    out.alpha_composite(mark)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="brand")
    ap.add_argument("--ink", default="18181c")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ink = tuple(int(a.ink[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    white = (255, 255, 255, 255)

    draw_a(1024, white).save(out / "mark_master.png")
    # just the A, transparent background, no disc and no shadow
    draw_a(1024, white).save(out / "a_white.png")
    draw_a(1024, ink).save(out / "a_black.png")
    draw_a(150, white).save(out / "a_white_150.png")
    draw_a(150, ink).save(out / "a_black_150.png")
    # YouTube watermark: ink A on a white disc, readable on any video
    draw_a(150, ink, disc=white).save(out / "watermark_150.png")
    # burn-in overlays (no disc): white with shadow, and dark
    with_shadow(draw_a(120, white)).save(out / "overlay_white.png")
    draw_a(120, ink).save(out / "overlay_dark.png")

    # preview
    W, H = 900, 300
    prev = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(prev)
    d.rectangle((0, 0, 300, 300), fill=(28, 44, 66, 255))          # navy sample background
    d.rectangle((300, 0, 600, 300), fill=(240, 240, 236, 255))      # light frame
    for y in range(300):                                            # photo-like gradient
        d.line((600, y, 900, y), fill=(120 + y // 4, 150 - y // 5, 90 + y // 3, 255))
    big = draw_a(200, white)
    prev.alpha_composite(with_shadow(draw_a(200, white), 5, 150, 3), (50, 50))
    prev.alpha_composite(draw_a(200, ink), (350, 50))
    prev.alpha_composite(Image.open(out / "watermark_150.png"), (675, 20))
    prev.alpha_composite(with_shadow(draw_a(60, white)), (720, 200))
    prev.convert("RGB").save(out / "preview.png")
    print(f"Wrote mark_master, watermark_150, overlay_white, overlay_dark, preview to {out}")


if __name__ == "__main__":
    main()
