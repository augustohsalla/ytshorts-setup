"""Rounds format for long videos ("12 animals, 5 rounds, only proof scores"): scoreboard + per-sentence visuals.

Used by assemble.py when episode.json has "format": "rounds". Spine pieces there are lists of lines:

  {"text": "Twelve animals.", "show": "wp_woodfrog"}                         # real footage (brand/footage)
  {"text": "...", "show": {"board": {"pop": "lineup"}}}                     # contestants pop in one by one
  {"text": "...", "show": {"board": {"plus": ["c01", "c02"]}}}              # +1 for these (scores so far kept)
  {"text": "...", "show": {"board": {"zero": "c08"}}}                       # big "0" on one contestant

episode.json "board": [{"id": "c01", "name": "Wood frog", "footage": "wp_woodfrog", "at": 0.4}, ...]
Scores accumulate in reading order across the whole episode, so each board shows the running total.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import doodle
import kit
from kit import WW, WH, STYLE, clamp01, ease_out
from lib import FPS, SR, mix, write_wav

REPO = kit.REPO
TILE = 196           # tile diameter (px)
COLS = 6
XS = [WW / 2 + (i - (COLS - 1) / 2) * 282 for i in range(COLS)]
YS = [330, 650]


def ff(*args, cwd=None):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True, cwd=cwd)


def _probe(path):
    import subprocess
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


class Board:
    def __init__(self, contestants, work):
        self.c = contestants
        self.ids = [x["id"] for x in contestants]
        self.score = {i: 0 for i in self.ids}
        self.work = work
        self.tiles = {x["id"]: self._tile(x) for x in contestants}
        self.f_name = ImageFont.truetype(doodle.HAND, 38)
        self.head = kit.text_card("board", "SCOREBOARD", kit.ANTON, 74, STYLE["ink"], STYLE["accent"], seed=7)
        self.n = 0

    def _tile(self, x):
        """Round photo from the contestant's footage, thick wobbly ink ring (2x RGBA, like kit cards)."""
        src = os.path.join(REPO, "brand", "footage", x["footage"] + ".mp4")
        png = os.path.join(self.work, f"tile_{x['id']}.png")
        if not os.path.exists(png):
            ff("-ss", f"{_probe(src) * x.get('at', 0.4):.2f}", "-i", src, "-frames:v", "1", png)
        im = Image.open(png).convert("RGBA")
        # framing per contestant: centre (cx, cy as 0..1 of the frame) and zoom (<1 shows more, padded)
        side = int(min(im.size) / float(x.get("zoom", 1.0)))
        cx, cy = im.width * float(x.get("cx", 0.5)), im.height * float(x.get("cy", 0.5))
        x0 = int(min(max(cx - side / 2, 0), max(0, im.width - side))) if side <= im.width else int((im.width - side) / 2)
        y0 = int(min(max(cy - side / 2, 0), max(0, im.height - side))) if side <= im.height else int((im.height - side) / 2)
        sq = Image.new("RGBA", (side, side), im.getpixel((2, 2)))
        sq.alpha_composite(im, (max(0, -x0), max(0, -y0)), (max(0, x0), max(0, y0)))
        im = sq
        d2 = TILE * 2
        im = im.resize((d2, d2), Image.LANCZOS)
        pad = 28
        out = Image.new("RGBA", (d2 + 2 * pad, d2 + 2 * pad))
        m = Image.new("L", (d2, d2))
        ImageDraw.Draw(m).ellipse([0, 0, d2 - 1, d2 - 1], fill=255)
        sh = Image.new("RGBA", (d2, d2), doodle.INKD + (235,))
        out.paste(sh, (pad + 14, pad + 16), m)
        out.paste(im, (pad, pad), m)
        d = ImageDraw.Draw(out, "RGBA")
        ring = [(pad + d2 / 2 + (d2 / 2) * math.cos(a), pad + d2 / 2 + (d2 / 2) * math.sin(a))
                for a in np.linspace(0, 2 * math.pi, 60)]
        doodle.ink(d, [(x_ / 2, y_ / 2) for x_, y_ in ring], 6, doodle.INKD, sum(map(ord, x["id"])), 1.6, closed=True)
        return out

    def _pos(self, i):
        return XS[i % COLS], YS[i // COLS]

    def frame(self, t, pop=None, plus=(), zero=None, plus_at=0.35):
        img = kit.background()
        kit.lockup(img)
        kit.paste(img, self.head, WW / 2, 120, -2, 1.0)
        d = ImageDraw.Draw(img, "RGBA")
        for i, cid in enumerate(self.ids):
            x, y = self._pos(i)
            if pop == "lineup":
                k = (t - 0.15 - 0.17 * i) / 0.22
            else:
                k = 1.0
            if k <= 0:
                continue
            hot = cid in plus and t >= plus_at
            if hot:  # orange halo behind the tile
                r = TILE / 2 + 16 + 4 * math.sin(t * 6)
                d.ellipse([x - r, y - r, x + r, y + r], fill=STYLE["accent"] + (200,))
            kit.paste(img, self.tiles[cid], x, y, [-3, 2, -1, 3][i % 4], k)
            name = self.c[i]["name"]
            d.text((x, y + TILE / 2 + 34), name, font=self.f_name, fill=(26, 26, 26, int(235 * clamp01(k))), anchor="mm")
            pts = self.score[cid] + (1 if hot else 0)
            for j in range(pts):  # points = orange dots with ink outline; the new one pops
                cx = x + (j - (pts - 1) / 2) * 40
                rr = 14 * (ease_out(clamp01((t - plus_at) / 0.25)) if hot and j == pts - 1 else 1)
                d.ellipse([cx - rr, y + TILE / 2 + 78 - rr, cx + rr, y + TILE / 2 + 78 + rr], fill=STYLE["accent"],
                          outline=(26, 26, 26), width=4)
            if hot:
                st = doodle.stamp("+1", 64, STYLE["accent"], 3)
                kit.paste(img, st, x + TILE / 2 - 10, y - TILE / 2 + 10, -8, (t - plus_at) / 0.22)
            if cid == zero and t >= plus_at:
                st = doodle.stamp("0", 120, STYLE["accent"], 5)
                kit.paste(img, st, x, y, 8, (t - plus_at) / 0.22)
        return img

    def clip(self, path, seconds, state):
        pop, plus, zero = state.get("pop"), list(state.get("plus", [])), state.get("zero")
        kit.write_clip(path, lambda t: self.frame(t, pop, plus, zero), seconds)
        for cid in plus:  # the running total moves on after this board
            self.score[cid] += 1

    def sfx_times(self, state):
        """Where the board makes a sound (s from the start of its clip)."""
        if state.get("pop") == "lineup":
            return [0.15 + 0.17 * i for i in range(len(self.ids))]
        if state.get("plus") or state.get("zero"):
            return [0.35]
        return []


def narrated_lines(asm, lines, name, board):
    """One spine piece: voice per line, a visual per line (footage or board), captions at the bottom."""
    lines = [l for l in lines if l.get("text", "").strip()]
    texts, voice, times = asm.voiced([l["text"] for l in lines])
    dur = len(voice) / SR
    starts = [0.0] + [times[i][0] for i in range(1, len(lines))]
    ends = starts[1:] + [dur]
    vids, sfx = [], []
    for i, (l, a, b) in enumerate(zip(lines, starts, ends)):
        seg = b - a
        out = asm.path(f"{name}_v{i}.mp4")
        show = l.get("show")
        if isinstance(show, dict) and "board" in show:
            tmp = out + ".board.mp4"
            board.clip(tmp, seg, show["board"])
            ff("-i", tmp, "-an", "-vf", "fps=30,setsar=1", "-r", "30", "-c:v", "libx264", "-preset", "medium",
               "-crf", "19", "-pix_fmt", "yuv420p", out)
            os.remove(tmp)
            sfx += [a + s for s in board.sfx_times(show["board"])]
        else:
            src = os.path.join(REPO, "brand", "footage", show + ".mp4")
            if not os.path.exists(src):
                raise SystemExit(f"footage '{show}' missing (footage.py restore)")
            vf = ("scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30,"
                  f"eq=brightness=-0.08:saturation=1.05,vignette=PI/5,zoompan=z='min(1+0.0007*in,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30")
            ff("-stream_loop", "-1", "-i", src, "-an", "-vf", vf, "-t", f"{seg:.3f}", "-r", "30",
               "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out)
        vids.append(out)
    lst = asm.path(f"{name}_list.txt")
    open(lst, "w", encoding="utf-8").write("".join(f"file '{v.replace(os.sep, '/')}'\n" for v in vids))
    silent = asm.path(f"{name}_silent.mp4")
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent)
    a = mix(voice, asm.music(dur), music_gain=0.30, duck=0.6)
    for s in sfx:
        k = kit.thump(0.3) * 0.35
        i0 = int(s * SR)
        a[i0:i0 + len(k)] += k[: max(0, len(a) - i0)]
    wav = os.path.join(asm.work, f"{name}_{asm.n + 1:03d}.wav")
    write_wav(wav, a)
    ass = f"{name}_{asm.n + 1:03d}.ass"
    asm.write_ass(texts, times, os.path.join(asm.work, ass), size=74, align=2, margin_v=46)
    out = asm.path(name + ".mp4")
    from assemble import SPEC
    ff("-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", f"subtitles={ass}:fontsdir=fonts",
       "-t", f"{dur:.3f}", *SPEC, out, cwd=asm.work)
    return out
