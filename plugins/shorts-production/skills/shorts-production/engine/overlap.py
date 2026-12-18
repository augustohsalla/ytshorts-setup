"""Layout QA for block Shorts (9:16): do on-screen layers collide or leave the safe area?

Usage:  python -X utf8 overlap.py <spec.json> [<spec.json> ...] [--step 0.5] [--json out.json]

Re-runs the block composer (block.py) at every --step seconds WITHOUT rendering video and WITHOUT new voice
(it needs the block's cached voice files, i.e. run it after `block.py check/render`; 0 credits). It wraps
collage.place() so every card / stamp / sticker (art) / polaroid / number is captured as its real alpha mask,
then reports:
  OVERLAP   two layers of different beats cover each other by more than --tol of the smaller one's pixels
  CAPTION   a layer covers the caption band (the burned-in subtitles at y=1350)
  UNSAFE    a layer reaches into the bottom 20% of the frame, or into the right-hand Shorts buttons column
Background footage (clip), dims and the fixed lockup/badge are not layers here (the badge/lockup are checked
as fixed boxes: a layer must not cover them either).
A beat may opt out of one rule on purpose with "qa_ok": ["overlap"] / ["caption"] / ["unsafe"]
(e.g. a card deliberately pinned on a polaroid). Exit code 1 if any problem is found.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import block  # noqa: E402
import collage  # noqa: E402

W, H, S = block.W, block.H, block.S
DS = 4                                   # mask resolution: 1080x1920 / 4
CAP_Y, CAP_HALF = 1350, 48               # caption centre and half-height (76 px font + stroke)
BOTTOM = int(H * 0.80)                   # bottom 20% = Shorts title / channel / description
RIGHT = (W - 130, int(H * 0.50))         # right buttons column (like/comment/share): x > 950 from mid-height down
FIXED = {"lockup": (40, 90, 420, 170), "badge": (W - 380, 80, W - 30, 120)}
LAYER_SCENES = {"card", "stamp", "art", "polaroid", "number", "before_after", "count", "icon", "no", "verdict",
                "proof", "map", "city_shape"}


class Recorder:
    def __init__(self):
        self.cur = None
        self.items = []

    def place(self, frame, im, cx, cy, angle, k):
        if k <= 0 or self.cur is None:
            return
        sc = 0.4 + 0.6 * block.ease_out(k) + 0.06 * math.sin(block.clamp01(k) * math.pi)
        rot = im.rotate(angle, resample=0, expand=True)
        a = np.asarray(rot.getchannel("A"))[:: S * DS, :: S * DS] > 80
        hh, ww = a.shape
        hh2, ww2 = max(1, int(hh * sc)), max(1, int(ww * sc))
        if (hh2, ww2) != (hh, ww):
            yi = (np.arange(hh2) * hh / hh2).astype(int)
            xi = (np.arange(ww2) * ww / ww2).astype(int)
            a = a[yi][:, xi]
        x0, y0 = int((cx - ww2 * DS / 2) / DS), int((cy - hh2 * DS / 2) / DS)
        self.items.append((self.cur, x0, y0, a))


def canvas(items):
    """One boolean mask per beat id on the DS grid (several place() calls of one beat merge)."""
    gw, gh = W // DS, H // DS
    out = {}
    for key, x0, y0, a in items:
        m = out.setdefault(key, np.zeros((gh, gw), bool))
        ys, xs = slice(max(0, y0), min(gh, y0 + a.shape[0])), slice(max(0, x0), min(gw, x0 + a.shape[1]))
        if ys.start >= ys.stop or xs.start >= xs.stop:
            continue
        m[ys, xs] |= a[ys.start - y0: ys.stop - y0, xs.start - x0: xs.stop - x0]
    return out


def box_mask(x0, y0, x1, y1):
    m = np.zeros((H // DS, W // DS), bool)
    m[max(0, y0 // DS): y1 // DS, max(0, x0 // DS): x1 // DS] = True
    return m


def label(el):
    s = el["scene"]
    return f'{s}:{el.get("text") or el.get("art") or el.get("photo") or el.get("value") or el.get("before") or ""}'[:40]


def check(path, step, tol):
    spec = block.load(path)
    blk = block.Block(spec)
    rec = Recorder()
    orig_place = block.place
    block.place = rec.place
    wrapped = {}
    for name, fn in block.SCENES.items():
        def w(frame, d, el, lt, ctx, _fn=fn, _name=name):
            rec.cur = id(el) if _name in LAYER_SCENES else None
            _fn(frame, d, el, lt, ctx)
            rec.cur = None
        wrapped[name] = w
    saved = dict(block.SCENES)
    block.SCENES.update(wrapped)
    els = {id(e): e for _, shot in blk.shots for e in shot}
    cap_font = blk.f_cap
    unsafe = box_mask(0, BOTTOM, W, H) | box_mask(RIGHT[0], RIGHT[1], W, H)
    fixed = {k: box_mask(*v) for k, v in FIXED.items()}
    problems = {}
    t = 0.0
    try:
        while t < blk.total:
            rec.items = []
            blk.compose(t)
            masks = canvas(rec.items)
            g = blk._caption(t)
            cap = None
            if g:
                txt = " ".join(w for w, _, _ in g)
                tw = min(980, cap_font.getlength(txt))
                cap = box_mask(int((W - tw) / 2), CAP_Y - CAP_HALF, int((W + tw) / 2), CAP_Y + CAP_HALF)
            keys = list(masks)
            for i, a in enumerate(keys):
                ea, ma = els.get(a, {}), masks[a]
                na = ma.sum()
                if not na:
                    continue
                oka = set(ea.get("qa_ok", []))
                for b in keys[i + 1:]:
                    eb, mb = els.get(b, {}), masks[b]
                    if "overlap" in oka or "overlap" in eb.get("qa_ok", []):
                        continue
                    inter = (ma & mb).sum()
                    if inter > tol * min(na, mb.sum()):
                        problems.setdefault(("OVERLAP", label(ea), label(eb)), []).append(t)
                if cap is not None and "caption" not in oka and (ma & cap).sum() > tol * min(na, cap.sum()):
                    problems.setdefault(("CAPTION", label(ea), ""), []).append(t)
                if "unsafe" not in oka and (ma & unsafe).sum() > 0.03 * na:
                    problems.setdefault(("UNSAFE", label(ea), ""), []).append(t)
                for fk, fm in fixed.items():
                    if (ma & fm).sum() > 0.02 * fm.sum():
                        problems.setdefault(("COVERS", label(ea), fk), []).append(t)
            t = round(t + step, 3)
    finally:
        block.place = orig_place
        block.SCENES.update(saved)
    return problems


def spans(ts, step):
    out, a = [], ts[0]
    for p, q in zip(ts, ts[1:] + [None]):
        if q is None or q - p > step * 1.5:
            out.append(f"{a:.1f}" if a == p else f"{a:.1f}-{p:.1f}")
            a = q
    return ",".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--tol", type=float, default=0.04, help="overlap share of the smaller layer that counts as a hit")
    ap.add_argument("--json")
    a = ap.parse_args()
    report, bad = {}, 0
    for p in a.specs:
        probs = check(p, a.step, a.tol)
        name = os.path.splitext(os.path.basename(p))[0]
        report[name] = [dict(kind=k, a=x, b=y, at=spans(ts, a.step)) for (k, x, y), ts in probs.items()]
        print(f"{name}: {'OK' if not probs else str(len(probs)) + ' problem(s)'}")
        for r in report[name]:
            print(f"  {r['kind']:8} {r['a']:42} {r['b']:42} t={r['at']}")
        bad += bool(probs)
    if a.json:
        json.dump(report, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
