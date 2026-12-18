"""Game-show stage for the rounds format: the block plays a bit smaller, framed by a constant HUD.

  +------------+-------------------------------------+
  | ROUND n/6  |                                     |
  +------------+        block (16:9, ~69 %)          |
  | TRUMP CARD |                                     |
  |  photo     |                                     |
  |  stats     +-----------+-------------------------+
  |  (numbers) |  ARENA    |  scoreboard (12 tiles)  |
  +------------+-----------+-------------------------+

Nothing on the HUD covers the block, so it stays on screen the whole time. The arena zooms over the block's
centre for the game's big moments (game.big, e.g. the thaw countdown + the win) and goes back to its slot.

Trump-card stats are real numbers (size, weight, lifespan, record) from the fact-check, never invented
"strength / intelligence" scores. A card marked "draft" shows a DRAFT tag until its numbers are checked.

  python stage.py sample --episode runs/<channel>/<week>/episode.json --chapter c01 \
      --block runs/<channel>/<week>/blocks/<id>_16x9.mp4 --out preview_stage.mp4
"""
import argparse
import json
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import doodle  # noqa: E402
import pixelfight as pf  # noqa: E402
from lib import FONTS  # noqa: E402

FPS = 30
W, H = 1920, 1080
COL_X, COL_W = 16, 544                       # left column: round badge + trump card
MX, MY, MW, MH = 576, 16, 1328, 747          # the block
SY = MY + MH + 18                            # bottom strip top
AX, AY = MX, SY                              # arena slot (inner 480x270)
RX0, RX1 = MX + 500, MX + MW                 # scoreboard ribbon
INK = (26, 26, 26)
PAPER = (255, 251, 240)
PEACH = (255, 226, 205)
ACC = (255, 122, 61)
DESK = (36, 39, 48)
ROUND_NAMES = ["THE BIG FREEZE", "THE AIR RUNS OUT", "LEAVE THE PLANET", "THE LONG WAIT", "TORN APART"]
NR = len(ROUND_NAMES)
_fonts = {}


def F(name, size):
    if (name, size) not in _fonts:
        _fonts[name, size] = ImageFont.truetype(FONTS[name], size)
    return _fonts[name, size]


def ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def box(d, x0, y0, x1, y1, fill, seed=1, shadow=True, width=5, r=14):
    """Hand-drawn panel: offset ink shadow, fill, wobbly ink outline (doodle look, 1x)."""
    if shadow:
        d.rounded_rectangle([x0 + 8, y0 + 10, x1 + 8, y1 + 10], r, fill=INK)
    d.rounded_rectangle([x0, y0, x1, y1], r, fill=fill)
    for k in range(2):  # doodle.ink works on 2x canvases; same two-pass marker stroke at 1x
        w = doodle.wobble(doodle.rrect_pts(x0, y0, x1 - x0, y1 - y0, r), seed + 101 * k, 1.2, closed=True)
        d.line(w, fill=INK, width=width if k == 0 else max(1, width // 2), joint="curve")


def photo(work, b, w, h):
    """Rectangular photo for the trump card: the contestant's footage frame, framed like its board tile."""
    im = Image.open(os.path.join(work, f"tile_{b['id']}.png")).convert("RGB")
    z = float(b.get("zoom", 1.0))
    cw = min(im.width, im.height * w / h) / max(z, 0.4)
    ch = cw * h / w
    cx, cy = im.width * float(b.get("cx", 0.5)), im.height * float(b.get("cy", 0.5))
    x0 = min(max(cx - cw / 2, 0), max(0, im.width - cw))
    y0 = min(max(cy - ch / 2, 0), max(0, im.height - ch))
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.LANCZOS)


class Stage:
    def __init__(self, ep, chapter, seconds, game, round_no, work):
        import kit
        import rounds
        self.T, self.game, self.rn, self.work = seconds, game, round_no, work
        self.board = ep["board"]
        self.cid = chapter
        self.me = next(b for b in self.board if b["id"] == chapter)
        self.card = self.me.get("card", {})
        self.result_at = seconds * game.result_frac       # when the +1 / KO lands
        kit.set_style("doodle")
        self.tiles = rounds.Board(self.board, work).tiles   # ringed round tiles (2x: 392 px + pad)
        # running score before this segment: every card played earlier (lower code, "1A" < "1B" < "2A") counts
        # its "points" (default 1; the lobster myth scores 0, the nematode 2), unless "score_before" is given
        mine = self.card.get("code", "")
        self.score = {b["id"]: b.get("score_before", b.get("points", 1) if b.get("card", {}).get("code", "~") < mine else 0)
                      + (1 if b.get("bonus_from") and b["bonus_from"] <= mine else 0)   # a later extra point
                      for b in self.board}
        self.static = self._static()

    # ------------------------------------------------------------ static layer (drawn once)
    def _static(self):
        img = Image.new("RGBA", (W, H), DESK + (255,))
        d = ImageDraw.Draw(img, "RGBA")
        for y in range(20, H, 40):                         # faint dot grid on the desk
            for x in range(20, W, 40):
                d.point((x, y), fill=(255, 255, 255, 28))
        d.rectangle([MX + 10, MY + 12, MX + MW + 10, MY + MH + 12], fill=(0, 0, 0, 200))
        x0, x1 = COL_X, COL_X + COL_W
        # ROUND badge
        box(d, x0, 16, x1, 150, ACC, seed=3)
        d.text((x0 + 22, 8), f"ROUND {self.rn}", font=F("anton", 84), fill=INK)
        d.text((x1 - 22, 26), f"OF {NR}", font=F("anton", 38), fill=INK, anchor="ra")
        for i in range(NR):                                  # pips: done / now / to come
            cx, cy, r = x1 - 140 + i * 22, 88, (10 if i == self.rn - 1 else 7)
            fill = INK if i < self.rn - 1 else (PAPER if i == self.rn - 1 else None)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=INK, width=3)
        d.text((x0 + 24, 126), ROUND_NAMES[self.rn - 1], font=F("marker", 28), fill=INK, anchor="lm")
        # trump card
        c = self.card
        y0, y1 = 168, 1062
        box(d, x0, y0, x1, y1, PAPER, seed=5, r=22)
        d.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y0 + 82], 10, fill=ACC, outline=INK, width=4)
        d.text(((x0 + x1) / 2, y0 + 48), self.me["name"].upper(), font=F("anton", 54), fill=INK, anchor="mm")
        py = y0 + 96
        img.paste(photo(self.work, self.me, COL_W - 28, 300), (x0 + 14, py))
        d.rectangle([x0 + 14, py, x1 - 14, py + 300], outline=INK, width=4)
        code = c.get("code", "")
        if code:  # card code tag, top-left of the photo
            d.rectangle([x0 + 14, py, x0 + 96, py + 50], fill=PAPER, outline=INK, width=4)
            d.text((x0 + 55, py + 25), code, font=F("anton", 36), fill=INK, anchor="mm")
        if c.get("from"):
            d.text((x1 - 24, py + 284), c["from"], font=F("hand", 30), fill=PAPER, anchor="rd",
                   stroke_width=3, stroke_fill=INK)
        self.stat_y = py + 318
        if c.get("power"):
            yy = self.stat_y + (len(c.get("stats", [])) + 1) * 58 + 18
            d.text((x0 + 26, yy), "SUPERPOWER", font=F("anton", 24), fill=ACC)
            d.text((x0 + 26, yy + 30), c["power"], font=F("hand", 38), fill=INK)
        if c.get("draft"):
            d.text((x1 - 24, y1 - 18), "DRAFT: numbers pending fact-check", font=F("hand", 20),
                   fill=(200, 40, 40), anchor="rd")
        # scoreboard ribbon
        box(d, RX0, SY, RX1, SY + 272, PAPER, seed=9)
        d.text((RX1 - 20, SY + 10), "SCOREBOARD", font=F("anton", 24), fill=INK, anchor="ra")
        return img

    # ------------------------------------------------------------ dynamic parts
    def _stats(self, d, t):
        rows = [tuple(r) + ("",) * (3 - len(r)) for r in self.card.get("stats", [])]   # label, US value, metric
        won = self.score[self.cid] + (1 if self.game.won and t >= self.result_at else 0)
        rows.append(("ROUNDS WON", str(won), ""))
        x0, x1 = COL_X + 14, COL_X + COL_W - 14
        for i, (label, value, metric) in enumerate(rows):
            y = self.stat_y + i * 58
            tested = label == self.card.get("tested") and t < self.result_at + 2
            fill = PEACH if i % 2 == 0 else PAPER
            if tested:
                fill = ACC if int(t * 2) % 2 == 0 else PEACH
            if label == "ROUNDS WON" and self.result_at <= t < self.result_at + 2:
                fill = ACC
            d.rectangle([x0, y, x1, y + 52], fill=fill)
            d.text((x0 + 14, y + 26), label, font=F("anton", 28), fill=INK, anchor="lm")
            d.text((x1 - 14, y + 26), value, font=F("anton", 34), fill=INK, anchor="rm")
            if metric:  # metric in small, left of the US value
                vx = x1 - 14 - F("anton", 34).getlength(value) - 14
                d.text((vx, y + 30), metric, font=F("hand", 26), fill=(110, 100, 90), anchor="rm")
            if tested:
                d.polygon([(x0 - 12, y + 12), (x0 + 2, y + 26), (x0 - 12, y + 40)], fill=ACC, outline=INK)

    def _ribbon(self, img, d, t, pop=None):
        """pop = (t0, t1): pre-roll, tiles pop in one by one between t0 and t1 (t = pre-roll time)."""
        others = [b for b in self.board if b["id"] != self.cid]
        cur_w, step = 150, (RX1 - RX0 - 30 - 150) / len(others)
        x = RX0 + 15
        cy = SY + 118
        for n, b in enumerate(self.board):
            me = b["id"] == self.cid
            k_pop = 1.0
            if pop:
                k_pop = ease((t - pop[0] - n * (pop[1] - pop[0]) / len(self.board)) / 0.25)
                if k_pop <= 0.01:
                    x += cur_w if me else step
                    continue
            r = (62 if me else 27) * k_pop
            w = cur_w if me else step
            cx = x + w / 2
            x += w
            if me:
                pulse = 5 + 3 * math.sin(t * 5)
                d.ellipse([cx - r - pulse, cy - r - pulse, cx + r + pulse, cy + r + pulse], fill=ACC)
            tl = self.tiles.get(b["id"])
            if pop and k_pop < 1:
                if tl:
                    tt = tl.resize((max(1, int(tl.width * r / 196)), max(1, int(tl.height * r / 196))), Image.LANCZOS)
                    img.alpha_composite(tt, (int(cx - tt.width / 2), int(cy - tt.height / 2)))
                continue
            if pop:  # pre-roll: no scores yet
                if tl:
                    tt = tl.resize((int(tl.width * r / 196), int(tl.height * r / 196)), Image.LANCZOS)
                    img.alpha_composite(tt, (int(cx - tt.width / 2), int(cy - tt.height / 2)))
                ny = cy + r + (24 if me else (18 if n % 2 else 44))
                d.text((cx, ny), b["name"], font=F("hand", 30 if me else 21), fill=INK, anchor="mm")
                continue
            if tl:
                tt = tl.resize((int(tl.width * r / 196), int(tl.height * r / 196)), Image.LANCZOS)
                img.alpha_composite(tt, (int(cx - tt.width / 2), int(cy - tt.height / 2)))
            ny = cy + r + (24 if me else (18 if n % 2 else 44))   # staggered names: no overlaps
            d.text((cx, ny), b["name"], font=F("hand", 30 if me else 21), fill=INK, anchor="mm")
            pts = self.score[b["id"]] + (1 if me and self.game.won and t >= self.result_at else 0)
            for j in range(pts):
                px = cx + (j - (pts - 1) / 2) * 20
                k = ease((t - self.result_at) / 0.3) if me and j == pts - 1 else 1
                rr = 8 * k
                d.ellipse([px - rr, ny + 30 - rr, px + rr, ny + 30 + rr], fill=ACC, outline=INK, width=3)
            if me and self.game.won and self.result_at <= t < self.result_at + 2.5:
                d.text((cx, cy - r - 10), "+1", font=F("marker", 40), fill=ACC, stroke_width=3, stroke_fill=INK,
                       anchor="mb")

    def _swap(self, t):
        """0 = normal (block big, arena in its slot), 1 = swapped (arena big, block in the slot)."""
        g = 0.0
        for a, b in self.game.big:
            a, b = a * self.T, b * self.T
            g = max(g, ease((t - a) / 0.45) * (1 - ease((t - b) / 0.45)))
        return g

    @staticmethod
    def _rect(g, small, big):
        return tuple(int(s + (b - s) * g) for s, b in zip(small, big))

    def _framed(self, img, im, x, y):
        d = ImageDraw.Draw(img)
        d.rectangle([x + 10, y + 12, x + im.width + 10, y + im.height + 12], fill=INK)
        img.paste(im, (x, y))
        d.rectangle([x - 4, y - 4, x + im.width + 3, y + im.height + 3], outline=INK, width=6)

    def pre_frame(self, tp, main_rgb, P, tiles, card_at, badge_at):
        """Pre-roll before the block (long-video opening): the HUD builds while the narrator gives the rules -
        scoreboard tiles pop in (tiles = (t0, t1)), the trump card appears (card_at), the ROUND badge lands
        (badge_at, same moment the narrator says "Round one"). Arena on the big screen, block waiting in the slot;
        the last 0.45 s swap back so the block starts in its normal place (no jump)."""
        if not hasattr(self, "_desk"):
            desk = Image.new("RGBA", (W, H), DESK + (255,))
            dd = ImageDraw.Draw(desk, "RGBA")
            for y in range(20, H, 40):
                for x in range(20, W, 40):
                    dd.point((x, y), fill=(255, 255, 255, 28))
            self._desk = desk
        img = self.static.copy()
        if tp < card_at:
            img.paste(self._desk.crop((0, 160, MX - 4, H)), (0, 160))
        if tp < badge_at:
            img.paste(self._desk.crop((0, 0, MX - 4, 160)), (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        if tp >= card_at:
            self._stats(d, 0.0)
        self._ribbon(img, d, tp, pop=tiles)
        if badge_at <= tp < badge_at + 0.6:  # the badge lands: a quick flash ring
            k = (tp - badge_at) / 0.6
            d.rounded_rectangle([COL_X - 8 * k, 16 - 8 * k, COL_X + COL_W + 8 * k, 150 + 8 * k], 18,
                                outline=PAPER + (int(255 * (1 - k)),), width=6)
        g = 1 - ease((tp - (P - 0.45)) / 0.45)
        slot = (AX, AY, 480, 270)
        stage = (MX + (MW - 1120) // 2, MY + (MH - 630) // 2 + 20, 1120, 630)
        main_r = self._rect(g, (MX, MY, MW, MH), slot)
        arena_r = self._rect(g, slot, stage)
        arena = self.game.frame(0.0).resize(arena_r[2:], Image.NEAREST)
        main = main_rgb.resize(main_r[2:], Image.BILINEAR)
        layers = [(main, main_r), (arena, arena_r)] if g < 0.5 else [(arena, arena_r), (main, main_r)]
        for im, r in layers:
            self._framed(img, im, r[0], r[1])
        if g > 0.5 and tp >= badge_at:
            x, y = arena_r[0], arena_r[1]
            d = ImageDraw.Draw(img)
            d.rectangle([x - 4, y - 46, x + 214, y - 4], fill=ACC, outline=INK, width=4)
            d.ellipse([x + 10, y - 32, x + 24, y - 18], fill=(230, 40, 40))
            d.text((x + 34, y - 25), f"LIVE: ROUND {self.rn}", font=F("anton", 26), fill=INK, anchor="lm")
        return img.convert("RGB")

    def frame(self, t, main_rgb):
        img = self.static.copy()
        d = ImageDraw.Draw(img, "RGBA")
        self._stats(d, t)
        self._ribbon(img, d, t)
        g = self._swap(t)
        slot = (AX, AY, 480, 270)
        stage = (MX + (MW - 1120) // 2, MY + (MH - 630) // 2 + 20, 1120, 630)   # 7x the 160x90 arena: crisp pixels
        main_r = self._rect(g, (MX, MY, MW, MH), slot)
        arena_r = self._rect(g, slot, stage)
        logical = self.game.frame(t)
        arena = logical.resize(arena_r[2:], Image.NEAREST)
        main = main_rgb if g <= 0.001 else main_rgb.resize(main_r[2:], Image.BILINEAR)
        layers = [(main, main_r), (arena, arena_r)] if g < 0.5 else [(arena, arena_r), (main, main_r)]
        if g >= 0.5:  # big arena underneath, the small block on top in the slot
            layers = [(arena, arena_r), (main, main_r)]
        for im, r in layers:
            self._framed(img, im, r[0], r[1])
        if g > 0.5:  # LIVE tag while the arena has the big screen
            x, y = arena_r[0], arena_r[1]
            d = ImageDraw.Draw(img)
            d.rectangle([x - 4, y - 46, x + 214, y - 4], fill=ACC, outline=INK, width=4)
            d.ellipse([x + 10, y - 32, x + 24, y - 18], fill=(230, 40, 40))
            d.text((x + 34, y - 25), f"LIVE: ROUND {self.rn}", font=F("anton", 26), fill=INK, anchor="lm")
        return img.convert("RGB")


def _setup(ep_path, chapter, block_mp4, round_no):
    ep = json.load(open(ep_path, encoding="utf-8"))
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    block_mp4], capture_output=True, text=True).stdout)
    work = os.path.join(os.path.dirname(ep_path), "_work", "long_preview_v2_opening")
    import block
    spec = block.load(block_mp4.replace("_16x9.mp4", ".json"))
    times = block.Block(spec, wide=True).times
    game = pf.GAMES[spec["id"]](seconds, times)
    if round_no is None:
        code = next(b for b in ep["board"] if b["id"] == chapter).get("card", {}).get("code", "1")
        round_no = int(code[0])
    return Stage(ep, chapter, seconds, game, round_no, work), seconds, times


def render_pre(ep_path, chapter, block_mp4, out, P, tiles, card_at, badge_at, round_no=None):
    """Silent pre-roll video (P s) for the opening: see Stage.pre_frame. assemble.py lays voice + captions on it."""
    st, _, _ = _setup(ep_path, chapter, block_mp4, round_no)
    first = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", block_mp4, "-frames:v", "1", "-vf", f"scale={MW}:{MH}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    main = Image.frombytes("RGB", (MW, MH), first)
    wr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                           "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(P * FPS))):
        wr.stdin.write(st.pre_frame(i / FPS, main, P, tiles, card_at, badge_at).tobytes())
    wr.stdin.close()
    wr.wait()
    return out


def big_window(ep_path, chapter, block_mp4):
    """(start, end) in seconds of the stage segment's first arena big-screen moment (teaser source)."""
    st, seconds, _ = _setup(ep_path, chapter, block_mp4, None)
    a, b = st.game.big[0]
    return a * seconds, b * seconds


def render(ep_path, chapter, block_mp4, out, round_no):
    ep = json.load(open(ep_path, encoding="utf-8"))
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    block_mp4], capture_output=True, text=True).stdout)
    work = os.path.join(os.path.dirname(ep_path), "_work", "long_preview_v2_opening")
    import block
    spec = block.load(block_mp4.replace("_16x9.mp4", ".json"))         # the block's spec: picks the arena game
    times = block.Block(spec, wide=True).times                          # line timings (game syncs to the narration)
    game = pf.GAMES[spec["id"]](seconds, times)
    if round_no is None:                                                # card code "1B" -> round 1
        code = next(b for b in ep["board"] if b["id"] == chapter).get("card", {}).get("code", "1")
        round_no = int(code[0])
    st = Stage(ep, chapter, seconds, game, round_no, work)
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", block_mp4, "-vf", f"scale={MW}:{MH}:flags=lanczos",
                           "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", block_mp4, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                           "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", out],
                          stdin=subprocess.PIPE)
    n = MW * MH * 3
    i = 0
    while True:
        buf = rd.stdout.read(n)
        if len(buf) < n:
            break
        wr.stdin.write(st.frame(i / FPS, Image.frombytes("RGB", (MW, MH), buf)).tobytes())
        i += 1
    wr.stdin.close()
    wr.wait()
    rd.wait()
    print("wrote", out, f"({i / FPS:.1f}s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample"])
    ap.add_argument("--episode", required=True)
    ap.add_argument("--chapter", required=True)
    ap.add_argument("--block", required=True)
    ap.add_argument("--round", type=int, help="default: from the card code")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    render(a.episode, a.chapter, a.block, a.out, a.round)


if __name__ == "__main__":
    main()
