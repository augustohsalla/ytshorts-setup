"""9:16 game-show stage for the rounds-format Shorts: same HUD language as the long video (stage.py), stacked.

  +----------------------------------+  y  96  BANNER  "WOOD FROG vs BLIZZARD" + ROUND n OF 5 + round name
  |  BANNER                          |
  +----------------------------------+  y 240  CARD    photo + real stats (fact-checked) + ROUNDS WON
  |  CARD: photo | stats             |
  +----------------------------------+  y 494  METER   the tension bar (ICE 62%, DAY 8/10...)
  |  METER                           |
  +----------------------------------+  y 558  ARENA   the pixel game, 5x (crisp), the hook
  |  ARENA                           |
  +----------------------------------+  y 1022 STRIP   the block itself (16:9: footage, cards, captions)
  |  STRIP (block 16:9 + captions)   |
  +----------------------------------+  y 1517 - below: the Shorts UI (title, channel) -> nothing drawn there

Fixed zones that never intersect; everything drawn is registered with its box and checked on every sampled frame
(check_frame): zones pairwise disjoint, each element inside its zone, everything inside the Shorts safe area
(no bottom ~20 %, nothing under the right-hand buttons). A failing check stops the render.

Retention cut (vshorts.json in the run dir, per block id): frame 0 = the arena already mid-fight; the first line is
the stakes question; "insert" adds a short re-hook (no claim) at ~50-60 %; "drop" cuts lines that drag; the Short
ends hard ~1.4 s after the SURVIVED / BUSTED result (no outro, loops).

  python vstage.py render runs/<channel>/<week>/blocks/<id>.json \
      --episode runs/<channel>/<week>/episode.json --out .../<id>_vstage.mp4
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402

import block  # noqa: E402
import pixelfight as pf  # noqa: E402
from stage import ACC, DESK, F, INK, NR, PAPER, PEACH, ROUND_NAMES, box, ease, photo  # noqa: E402

FPS = 30
W, H = 1080, 1920
SAFE = (40, 90, 1040, 1536)          # x0, y0, x1, y1: below 1536 = Shorts title/channel UI
RIGHT_UI = (960, 1000)               # below y 1000 the like/comment/share column covers x > 960
Z = {"banner": (40, 96, 1040, 226), "card": (40, 240, 1040, 480), "meter": (40, 494, 1040, 544),
     "arena": (80, 558, 880, 1008), "strip": (40, 1022, 920, 1517)}


# ------------------------------------------------------------------ overlap / safe-area check
def _inter(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _inside(a, b):
    return a[0] >= b[0] and a[1] >= b[1] and a[2] <= b[2] and a[3] <= b[3]


def check_frame(boxes):
    """boxes = [(zone, name, (x0, y0, x1, y1))]; zone == name marks the zone itself. Returns a list of errors."""
    err = []
    zones = [(n, b) for z, n, b in boxes if z == n]
    for i, (n1, b1) in enumerate(zones):
        for n2, b2 in zones[i + 1:]:
            if _inter(b1, b2):
                err.append(f"zones {n1} and {n2} intersect")
    zb = dict(zones)
    for z, n, b in boxes:
        if not _inside(b, SAFE):
            err.append(f"{n} {b} outside the safe area {SAFE}")
        if b[3] > RIGHT_UI[1] and b[2] > RIGHT_UI[0]:
            err.append(f"{n} {b} under the right-hand Shorts buttons")
        if z != n and not _inside(b, zb[z]):
            err.append(f"{n} {b} spills out of zone {z} {zb[z]}")
    return err


# ------------------------------------------------------------------ the cut
def short_lines(spec, plan):
    """Short lines (no long-video depth lines), minus plan["drop"] (indices in the full spec), plus plan["insert"]
    ({"4": "text"}: before full-spec line 4). Returns (lines, full_idx) where full_idx[i] = full-spec index or None."""
    ins = {int(k): v for k, v in plan.get("insert", {}).items()}
    out, idx = [], []
    for i, l in enumerate(spec["lines"]):
        if i in ins:
            out.append({"text": ins[i]})
            idx.append(None)
        if l.get("wide") or i in plan.get("drop", []):
            continue
        out.append(l)
        idx.append(i)
    return out, idx


def full_times(times, idx, n_full):
    """Line timings in full-spec numbering (games index lines that way); cut lines collapse to the next kept start."""
    by = {fi: t for fi, t in zip(idx, times) if fi is not None}
    res, nxt = [None] * n_full, times[-1][1]
    for i in range(n_full - 1, -1, -1):
        if i in by:
            res[i] = by[i]
            nxt = by[i][0]
        else:
            res[i] = (nxt, nxt)
    return res


class Warp:
    """Game clock for fraction-based games (FrogBlizzard): piecewise-linear t -> game fraction u, from anchors."""

    def __init__(self, anchors, T):
        self.a, self.T = sorted(anchors), T

    def __call__(self, t):
        a = self.a
        if t <= a[0][0]:
            return a[0][1] * self.T
        for (t0, u0), (t1, u1) in zip(a, a[1:]):
            if t <= t1:
                return (u0 + (u1 - u0) * (t - t0) / max(1e-6, t1 - t0)) * self.T
        return a[-1][1] * self.T

    def inverse(self, u):
        for (t0, u0), (t1, u1) in zip(self.a, self.a[1:]):
            if u0 <= u <= u1:
                return t0 + (t1 - t0) * (u - u0) / max(1e-6, u1 - u0)
        return self.a[-1][0]


# ------------------------------------------------------------------ the stage
class VStage:
    def __init__(self, ep, spec, game, clock, result_at, round_no, work):
        import kit
        kit.set_style("doodle")
        self.game, self.clock, self.result_at, self.rn, self.work = game, clock, result_at, round_no, work
        cid = next(c["id"] for c in ep["chapters"] if c["block_spec"].endswith("/" + spec["id"] + ".json"))
        self.me = next(b for b in ep["board"] if b["id"] == cid)
        self.card = self.me.get("card", {})
        mine = self.card.get("code", "")
        self.score0 = self.me.get("score_before", 0) + (1 if self.me.get("bonus_from") and self.me["bonus_from"] <= mine else 0)
        self.static, self.sboxes = self._static()

    def _fit(self, text, font, size, maxw):
        while size > 20 and F(font, size).getlength(text) > maxw:
            size -= 2
        return F(font, size)

    def _static(self):
        img = Image.new("RGBA", (W, H), DESK + (255,))
        d = ImageDraw.Draw(img, "RGBA")
        for y in range(20, H, 40):
            for x in range(20, W, 40):
                d.point((x, y), fill=(255, 255, 255, 28))
        bx = [(z, z, r) for z, r in Z.items()]
        # BANNER: the matchup + round
        x0, y0, x1, y1 = Z["banner"]
        box(d, x0, y0, x1 - 8, y1 - 10, ACC, seed=3)
        title = f"{self.game.title} vs {self.game.foe}"
        f = self._fit(title, "anton", 66, x1 - x0 - 60)
        d.text((x0 + 24, y0 + 6), title, font=f, fill=INK)
        bx.append(("banner", "title", (x0 + 24, y0 + 6, int(x0 + 24 + f.getlength(title)), y0 + 6 + 80)))
        sub = f"ROUND {self.rn} OF {NR}  ·  {ROUND_NAMES[self.rn - 1]}"
        d.text((x0 + 26, y1 - 30), sub, font=F("marker", 28), fill=INK, anchor="lm")
        bx.append(("banner", "round", (x0 + 26, y1 - 48, int(x0 + 26 + F("marker", 28).getlength(sub)), y1 - 12)))
        for i in range(NR):
            cx, cy, r = x1 - 150 + i * 24, y1 - 32, (10 if i == self.rn - 1 else 7)
            fill = INK if i < self.rn - 1 else (PAPER if i == self.rn - 1 else None)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=INK, width=3)
        # CARD: photo + code + origin
        x0, y0, x1, y1 = Z["card"]
        box(d, x0, y0, x1 - 8, y1 - 10, PAPER, seed=5, r=18)
        pw, ph = 300, 206
        img.paste(photo(self.work, self.me, pw, ph), (x0 + 12, y0 + 12))
        d.rectangle([x0 + 12, y0 + 12, x0 + 12 + pw, y0 + 12 + ph], outline=INK, width=4)
        code = self.card.get("code", "")
        if code:
            d.rectangle([x0 + 12, y0 + 12, x0 + 82, y0 + 56], fill=PAPER, outline=INK, width=4)
            d.text((x0 + 47, y0 + 34), code, font=F("anton", 32), fill=INK, anchor="mm")
        if self.card.get("from"):
            d.text((x0 + 12 + pw - 10, y0 + 12 + ph - 8), self.card["from"], font=F("hand", 26), fill=PAPER, anchor="rd",
                   stroke_width=3, stroke_fill=INK)
        bx.append(("card", "photo", (x0 + 12, y0 + 12, x0 + 12 + pw, y0 + 12 + ph)))
        if self.card.get("draft"):
            raise SystemExit("card is DRAFT: numbers pending fact-check")
        return img, bx

    def _stats(self, d, t, bx):
        x0, y0, x1, y1 = Z["card"]
        rows = [tuple(r) + ("",) * (3 - len(r)) for r in self.card.get("stats", [])]
        won = self.score0 + (1 if self.game.won and t >= self.result_at else 0)
        rows.append(("ROUNDS WON", str(won), ""))
        sx0, sx1, top = x0 + 330, x1 - 22, y0 + 12
        rh = min(54, (y1 - 10 - 12 - top) // len(rows))
        for i, (label, value, metric) in enumerate(rows):
            y = top + i * rh
            fill = PEACH if i % 2 == 0 else PAPER
            if label == "ROUNDS WON" and self.result_at <= t < self.result_at + 2:
                fill = ACC
            d.rectangle([sx0, y, sx1, y + rh - 4], fill=fill)
            fl, fv = F("anton", 26), F("anton", 32)
            d.text((sx0 + 12, y + rh / 2 - 2), label, font=fl, fill=INK, anchor="lm")
            d.text((sx1 - 12, y + rh / 2 - 2), value, font=fv, fill=INK, anchor="rm")
            lw = sx0 + 12 + fl.getlength(label)
            vx = sx1 - 12 - fv.getlength(value) - 12
            if metric:
                fm = F("hand", 24)
                d.text((vx, y + rh / 2), metric, font=fm, fill=(110, 100, 90), anchor="rm")
                vx -= fm.getlength(metric)
            if vx < lw + 6:
                bx.append(("card", f"stat '{label}' text collides", (int(vx), y, int(lw), y + rh)))  # forces a failure
            bx.append(("card", f"stat {label}", (sx0, y, sx1, y + rh - 4)))

    def _meter(self, d, t, bx):
        x0, y0, x1, y1 = Z["meter"]
        m = self.game.meter(self.clock(t)) if hasattr(self.game, "meter") else None
        if not m:
            return
        label, frac, value, state = m
        d.rounded_rectangle([x0, y0, x1 - 8, y1], 10, fill=PAPER, outline=INK, width=4)
        fl = F("anton", 28)
        d.text((x0 + 16, (y0 + y1) / 2), label, font=fl, fill=INK, anchor="lm")
        bx0 = x0 + 32 + int(fl.getlength(label))
        bx1 = x1 - 300
        d.rectangle([bx0, y0 + 12, bx1, y1 - 12], fill=(220, 214, 200), outline=INK, width=3)
        d.rectangle([bx0 + 3, y0 + 15, bx0 + 3 + int((bx1 - bx0 - 6) * max(0, min(1, frac))), y1 - 15], fill=ACC)
        d.text((bx1 + 14, (y0 + y1) / 2), value, font=F("anton", 32), fill=INK, anchor="lm")
        d.text((x1 - 24, (y0 + y1) / 2), state, font=F("anton", 26), fill=(200, 40, 40) if state != "BEATING" else INK,
               anchor="rm")
        bx.append(("meter", "meter bar", (x0, y0, x1 - 8, y1)))

    def frame(self, t, strip_rgb):
        img = self.static.copy()
        bx = list(self.sboxes)
        d = ImageDraw.Draw(img, "RGBA")
        self._stats(d, t, bx)
        self._meter(d, t, bx)
        x0, y0, x1, y1 = Z["arena"]
        arena = self.game.frame(self.clock(t)).convert("RGB").resize((x1 - x0, y1 - y0), Image.NEAREST)
        d.rectangle([x0 + 8, y0 + 10, x1 + 8, y1 + 10], fill=INK)
        img.paste(arena, (x0, y0))
        d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=INK, width=5)
        # no LIVE tag / extra stamp here: the game draws its own title bar + SURVIVED/KNOCKED OUT (no doubles)
        bx.append(("arena", "game", (x0, y0, x1, y1)))
        sx0, sy0, sx1, sy1 = Z["strip"]
        d.rectangle([sx0 + 8, sy0 + 10, sx1 + 8, sy1 + 10], fill=INK)
        img.paste(strip_rgb, (sx0, sy0))
        d.rectangle([sx0, sy0, sx1 - 1, sy1 - 1], outline=INK, width=5)
        return img.convert("RGB"), bx


# ------------------------------------------------------------------ games: meters + clocks per block
def frog_meter(game):
    def meter(tg):
        storm, ice, heart_on, sun, won = game.phase(tg)
        return "BODY ICE", ice / 0.65, f"{int(round(ice * 100))}%", "BEATING" if heart_on else "HEART STOPPED"
    return meter


def setup_game(spec, times, idx, total_lines):
    """Returns (game, clock, result_at) for the cut."""
    gid = spec["id"]
    if gid == "woodfrog":
        Tg = 100.0
        g = pf.FrogBlizzard(Tg)
        ft = full_times(times, idx, total_lines)
        # frame 0 already in the storm; heart stops on line 1; ice peaks by the end of line 2 (two-thirds);
        # thaw on line 9; SURVIVED lands on "the heart starts again" (~55 % into line 9)
        mid = ft[9][0] + 0.55 * (ft[9][1] - ft[9][0])
        clock = Warp([(0.0, 0.13), (ft[1][0], 0.15), (ft[2][1], 0.37), (ft[9][0], 0.785), (mid, 0.905),
                      (ft[9][1] + 3.0, 0.97)], Tg)
        g.meter = frog_meter(g)
        return g, clock, clock.inverse(0.90)
    raise SystemExit(f"no 9:16 game clock for {gid} yet (prototype: woodfrog)")


def render(spec_path, ep_path, out, check_every=0.5, jobs=1):
    spec = block.load(spec_path)
    err, _ = block.check(spec)                      # fact gate on the checked spec, before anything is drawn
    if err:
        raise SystemExit("block check failed: " + "; ".join(err))
    run_dir = os.path.dirname(os.path.dirname(spec_path))
    plan = json.load(open(os.path.join(run_dir, "vshorts.json"), encoding="utf-8")).get(spec["id"], {})
    lines, idx = short_lines(spec, plan)
    vs = dict(spec, lines=lines, sfx=True, loop=False)
    vs.pop("cta", None)
    blk = block.Block(vs, wide=True)
    game, clock, result_at = setup_game(spec, blk.times, idx, len(spec["lines"]))
    cut = max(result_at + 1.4, blk.times[-1][1] + 0.3)   # stamp on screen >= 1.4 s, and the last line not clipped
    strip = out + ".strip.mp4"
    if not (os.path.exists(strip) and os.path.getmtime(strip) > os.path.getmtime(spec_path)):
        block.write(blk, strip, jobs)
    ep = json.load(open(ep_path, encoding="utf-8"))
    code = next(b for b in ep["board"] if b["id"] == next(c["id"] for c in ep["chapters"]
                                                           if c["block_spec"].endswith(spec["id"] + ".json")))["card"]["code"]
    work = os.path.join(os.path.dirname(ep_path), "_work", "long_preview_v2_opening")
    st = VStage(ep, spec, game, clock, result_at, int(code[0]), work)
    sw, sh = Z["strip"][2] - Z["strip"][0], Z["strip"][3] - Z["strip"][1]
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", strip, "-vf",
                           f"scale={sw}:{sh}:flags=lanczos,tpad=stop_mode=clone:stop_duration=2", "-r", str(FPS),
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", strip, "-map", "0:v", "-map", "1:a", "-t", f"{cut:.3f}",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
                           "-b:a", "192k", "-af", f"apad=pad_dur=2,afade=t=out:st={cut - 0.3:.3f}:d=0.3", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    n, i, checked, every = sw * sh * 3, 0, 0, max(1, int(check_every * FPS))
    while i < int(cut * FPS):
        buf = rd.stdout.read(n)
        if len(buf) < n:
            break
        im, bx = st.frame(i / FPS, Image.frombytes("RGB", (sw, sh), buf))
        if i % every == 0 or abs(i / FPS - result_at) < 0.6:
            e = check_frame(bx)
            checked += 1
            if e:
                wr.stdin.close()
                raise SystemExit(f"overlap check FAILED at {i / FPS:.2f}s: " + "; ".join(e))
        wr.stdin.write(im.tobytes())
        i += 1
    wr.stdin.close()
    wr.wait()
    rd.kill()
    rd.wait()  # the strip is kept next to the output as a cache (re-runs only redo the composite)
    print(f"wrote {out} ({i / FPS:.1f}s); overlap/safe-area check: PASS on {checked} sampled frames; "
          f"result at {result_at:.1f}s; lines: " + " | ".join(l["text"][:40] for l in lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render"])
    ap.add_argument("spec")
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    render(a.spec, a.episode, a.out, jobs=a.jobs)


if __name__ == "__main__":
    main()
