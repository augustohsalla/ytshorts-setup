#!/usr/bin/env python3
"""Build a labelled contact sheet from rendered key frames.

Usage:
  python contact_sheet.py --out sheet.jpg "label=glob_of_pngs" ["label2=glob2" ...]
One row per label, one column per frame (frames sorted by name). Needs Pillow.
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def load_font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell-height", type=int, default=480, help="height of each frame in the sheet (default 480)")
    ap.add_argument("rows", nargs="+", help='"label=glob" (quote it)')
    a = ap.parse_args()

    rows = []
    for item in a.rows:
        if "=" not in item:
            sys.exit(f"bad row {item!r}: use label=glob")
        label, pattern = item.split("=", 1)
        files = sorted(glob.glob(pattern))
        if not files:
            sys.exit(f"no frames match {pattern!r} for {label!r}")
        rows.append((label, files))

    ch = a.cell_height
    cells = []
    for label, files in rows:
        ims = []
        for f in files:
            im = Image.open(f).convert("RGB")
            w = max(1, round(im.width * ch / im.height))
            ims.append(im.resize((w, ch)))
        cells.append((label, ims))

    font = load_font(26)
    label_w = 190
    gap = 8
    width = label_w + max(sum(i.width + gap for i in ims) for _, ims in cells)
    height = len(cells) * (ch + gap) + gap
    sheet = Image.new("RGB", (width, height), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    y = gap
    for label, ims in cells:
        d.text((10, y + ch // 2 - 14), label, fill=(240, 240, 240), font=font)
        x = label_w
        for im in ims:
            sheet.paste(im, (x, y))
            x += im.width + gap
        y += ch + gap
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out, quality=88)
    print(f"wrote {a.out} ({width}x{height}, {len(cells)} rows)")


if __name__ == "__main__":
    main()
