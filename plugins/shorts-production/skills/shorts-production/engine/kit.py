"""Spine kit for a channel: the reusable pieces of every long video (16:9, 1920x1080, 30 fps).

Spec: skills/shorts-production/references/spine-kit.md

  python kit.py build [--out brand/kits/<channel>]       # fixed pieces (once) + samples of the param pieces
  python kit.py card   --n 3 --title "Barra do Garças" --label MT --out card.mp4
  python kit.py title  --text "LEIS ABSURDAS DO BRASIL" --out title.mp4
  python kit.py rehook --frame later_block.png --out rehook.mp4

Fixed pieces are rendered once. Param pieces are short (1.5 to 3 s) and render in seconds.
The style values are in STYLE; a new channel copies this file and changes STYLE only.
"""
import argparse
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import FPS, SR, FONTS, clamp01, ease_out, music_bed, write_wav  # noqa: E402
from collage import CARD, INK, NAVY, RED, SANSB, SERIF, YEL, card_img, navy_paper, torn_rect  # noqa: E402

REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
WW, WH = 1920, 1080
ANTON = FONTS["anton"]

STYLE = dict(
    channel="MY CHANNEL",   # text of the channel tag; override per channel with a new STYLES entry
    mark=os.path.join(REPO, "brand", "overlay_white.png"),
    bg=NAVY, card=CARD, ink=INK, accent=YEL, alert=RED,
    title_font=ANTON, label_font=SERIF,
    sting_colors=[YEL, CARD, RED],
    beds=[  # (chords as MIDI, bpm, seed): original music generated in code
        ([[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]], 110, 21),
        ([[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]], 96, 7),
        ([[62, 65, 69], [58, 62, 65], [60, 64, 67], [57, 61, 64]], 120, 33),
    ],
    end_label="MORE FACTS",
    rehook_label="STILL TO COME...",
    look="collage",
)
STYLES = {
    "collage": dict(STYLE),
    "doodle": dict(STYLE, channel="MY CHANNEL", mark=os.path.join(REPO, "brand", "overlay_dark.png"),
                         bg=(244, 236, 216), card=(255, 251, 240), ink=(26, 26, 26), accent=(255, 122, 61),
                         alert=(26, 26, 26), sting_colors=[(255, 122, 61), (255, 251, 240), (26, 26, 26)],
                         beds=[([[60, 64, 67], [65, 69, 72], [62, 65, 69], [67, 71, 74]], 104, 5),
                               ([[57, 60, 64], [62, 65, 69], [64, 67, 71], [60, 64, 67]], 92, 13),
                               ([[64, 67, 71], [60, 64, 67], [62, 66, 69], [59, 62, 66]], 116, 29)],
                         end_label="MORE WHYS", rehook_label="STILL TO COME...", look="doodle"),
}


def set_style(channel):
    """Pick the channel's look (kit.py build --channel, and assemble.py from episode.json)."""
    global _BG, _MARK
    STYLE.clear()
    STYLE.update(STYLES[channel])
    _BG, _MARK = None, None


# ---------------------------------------------------------------- drawing helpers
_BG = None
_MARK = None


def background():
    global _BG
    if _BG is None:
        if STYLE["look"] == "doodle":
            import doodle
            tall = doodle.doodle_paper(STYLE["accent"])
        else:
            tall = navy_paper().convert("RGBA")  # 2x portrait
        s = tall.width / 1080
        _BG = tall.crop((0, int(300 * s), tall.width, int(300 * s + tall.width * 9 / 16))).resize((WW, WH), Image.LANCZOS)
    return _BG.copy()


def mark(size, alpha=0.75):
    m = Image.open(STYLE["mark"]).convert("RGBA").resize((size, size), Image.LANCZOS)
    m.putalpha(m.getchannel("A").point(lambda v: int(v * alpha)))
    return m


def lockup(img):
    global _MARK
    if _MARK is None:
        _MARK = mark(64)
    if STYLE["look"] == "doodle":  # same pill as block.py's doodle lockup
        import doodle
        f = ImageFont.truetype(doodle.MARKER, 32)
        w = 64 + 14 + int(f.getlength(STYLE["channel"])) + 22
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([38, 42, 48 + w, 118], radius=36, fill=(244, 236, 216, 215))
        img.alpha_composite(_MARK, (48, 48))
        d.text((48 + 64 + 14, 48 + 34), STYLE["channel"], font=f, fill=(26, 26, 26, 235), anchor="lm")
        return img
    img.alpha_composite(_MARK, (48, 48))
    ImageDraw.Draw(img, "RGBA").text((48 + 64 + 14, 48 + 34), STYLE["channel"],
                                     font=ImageFont.truetype(ANTON, 36), fill=(255, 255, 255, 190), anchor="lm")
    return img


def paste(img, im2x, cx, cy, angle=0.0, k=1.0):
    """Paste a 2x RGBA card centred at (cx, cy), rotated, with a pop-in scale from k (0..1)."""
    if k <= 0:
        return
    sc = (0.4 + 0.6 * ease_out(clamp01(k)) + 0.06 * math.sin(clamp01(k) * math.pi)) * 0.5
    im = im2x.resize((max(1, int(im2x.width * sc)), max(1, int(im2x.height * sc))), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_card(key, text, font, size, color, bg, pad_w=80, h=None, seed=1):
    if STYLE["look"] == "doodle":
        import doodle
        return doodle.card(text, "title" if font == ANTON else "serif", int(size * (0.92 if font == ANTON else 1.1)), bg, color, seed)
    f = ImageFont.truetype(font, size * 2)
    w = int(f.getlength(text) / 2 + pad_w)
    return card_img(key, w, h or int(size * 1.45), [(text, font, size, color)], color=bg, seed=seed)


class Scraps:
    """Faint torn scraps drifting on a closed path, so a clip of `period` s loops seamlessly."""

    def __init__(self, n=9, seed=4, period=12.0):
        r = random.Random(seed)
        self.period = period
        self.items = [(r.uniform(0, WW), r.uniform(0, WH), r.uniform(120, 380), r.uniform(70, 220),
                       r.uniform(-20, 20), r.randint(0, 999), r.uniform(20, 60), r.uniform(0, 2 * math.pi),
                       r.choice([1, 2])) for _ in range(n)]

    def draw(self, img, t):
        layer = Image.new("RGBA", img.size)
        d = ImageDraw.Draw(layer)
        if STYLE["look"] == "doodle":  # faint drifting question marks instead of paper scraps
            import doodle
            for x, y, w, h, a, sd, amp, ph, cyc in self.items:
                u = 2 * math.pi * cyc * t / self.period + ph
                d.text((x + amp * math.cos(u), y + amp * 0.6 * math.sin(u)), "?", font=ImageFont.truetype(doodle.MARKER, int(h * 0.8)),
                       fill=(26, 26, 26, 22), anchor="mm")
            img.alpha_composite(layer)
            return
        for x, y, w, h, a, sd, amp, ph, cyc in self.items:
            u = 2 * math.pi * cyc * t / self.period + ph
            poly = torn_rect(x + amp * math.cos(u), y + amp * 0.6 * math.sin(u), w, h, a + 4 * math.sin(u), sd)
            d.polygon(poly, fill=(255, 255, 255, 14))
        img.alpha_composite(layer)


# ---------------------------------------------------------------- audio
def _noise(n, seed):
    return np.random.default_rng(seed).normal(0, 1, n).astype(np.float32)


def _lowpass(x, cut):  # cut: per-sample 0..1 smoothing coefficient
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += cut[i] * (x[i] - acc)
        y[i] = acc
    return y


def whoosh(seconds=0.55, seed=1):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / seconds, 0, 1)) ** 2
    cut = 0.02 + 0.25 * env
    return (_lowpass(_noise(n, seed), cut) * env * 3.0).astype(np.float32)


def rip(seconds=0.28, seed=2):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = _noise(n, seed)
    crackle = (np.random.default_rng(seed + 1).random(n) < 0.02).astype(np.float32)
    crackle = np.convolve(crackle, np.ones(60) / 60, mode="same") * 30
    hp = x - _lowpass(x, np.full(n, 0.15, np.float32))
    env = np.exp(-t * 7) * np.minimum(1, t / 0.01)
    return (hp * (0.4 + crackle) * env * 0.7).astype(np.float32)


def thump(seconds=0.35):
    t = np.arange(int(seconds * SR)) / SR
    return (0.9 * np.exp(-t * 14) * np.sin(2 * np.pi * (45 + 80 * np.exp(-t * 25)) * t)).astype(np.float32)


def place_audio(total_s, parts):
    out = np.zeros(int(total_s * SR) + 1, np.float32)
    for at, a, gain in parts:
        i = int(at * SR)
        j = min(len(out), i + len(a))
        out[i:j] += a[: j - i] * gain
    peak = np.abs(out).max()
    return out / peak * 0.5 if peak > 0.5 else out  # about -6 dBFS peak


def sting_audio(seed):
    return place_audio(1.0, [(0.0, whoosh(0.6, seed), 0.6), (0.18, rip(0.3, seed + 5), 0.9)])


# ---------------------------------------------------------------- writer
def write_clip(path, frames_fn, seconds, audio=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp_v = path + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{WW}x{WH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "19", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
    for fi in range(int(round(seconds * FPS))):
        p.stdin.write(frames_fn(fi / FPS).convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    wav = path + ".a.wav"
    if audio is None:
        audio = np.zeros(int(seconds * SR), np.float32)
    write_wav(wav, np.pad(audio, (0, max(0, int(seconds * SR) - len(audio))))[: int(seconds * SR)])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", str(SR), "-ac", "1", "-shortest", "-movflags", "+faststart", path], check=True)
    os.remove(tmp_v)
    os.remove(wav)
    print("wrote", os.path.relpath(path, REPO), f"{seconds:.1f}s")


# ---------------------------------------------------------------- pieces
def k_sting(path, variant=0):
    """1 s wipe: a torn strip sweeps across the frame (block -> chapter card)."""
    col = STYLE["sting_colors"][variant % len(STYLE["sting_colors"])]
    if STYLE["look"] == "doodle":
        import doodle
        strip = doodle.strip(2800, 1500, col, 40 + variant)
    else:
        strip = card_img(f"sting{variant}", 2800, 1500, [("", ANTON, 10, INK)], color=col, seed=40 + variant)
    sc = Scraps(seed=10 + variant)
    ang = [-12, 10, -6][variant % 3]

    def fr(t):
        img = background()
        sc.draw(img, t)
        lockup(img)
        u = ease_out(clamp01(t / 0.9))
        cx = -1500 + u * (WW + 3000)
        paste(img, strip, cx, WH / 2, ang, 1.0)
        return img

    write_clip(path, fr, 1.0, sting_audio(variant + 1))


def k_card(path, n, title, label):
    """1.5 s chapter card: "#n" tape, title on torn paper, label on yellow tape."""
    num = text_card(f"n{n}", f"#{n}", ANTON, 110, STYLE["ink"], STYLE["accent"], pad_w=70, seed=50 + n)
    tl = text_card(f"t{title}", title.upper(), ANTON, 120, STYLE["ink"], STYLE["card"], pad_w=120, seed=60)
    lb = text_card(f"l{label}", label, SERIF, 64, STYLE["ink"], STYLE["accent"], pad_w=60, seed=70) if label else None
    sc = Scraps(seed=n)
    audio = place_audio(1.5, [(0.0, rip(0.3, n), 0.8), (0.18, thump(), 0.5), (0.36, rip(0.25, n + 9), 0.5)])

    def fr(t):
        img = background()
        sc.draw(img, t)
        lockup(img)
        drift = 1 + 0.02 * t
        paste(img, tl, WW / 2, 560, -2, (t - 0.12) / 0.22 * drift)
        paste(img, num, WW / 2 - 40, 360, 4, t / 0.2)
        if lb:
            paste(img, lb, WW / 2 + 80, 740, -3, (t - 0.3) / 0.2)
        return img

    write_clip(path, fr, 1.5, audio)


def k_title(path, text):
    """2 s title card: up to 5 words, split into 2 lines, each pops in on torn paper."""
    words = text.upper().split()
    if len(words) > 5:
        raise SystemExit("title card: at most 5 words")
    cut = math.ceil(len(words) / 2)
    lines = [" ".join(words[:cut]), " ".join(words[cut:])] if len(words) > 2 else [" ".join(words)]
    cards = [text_card(f"T{i}{l}", l, ANTON, 150, STYLE["ink"], STYLE["card"] if i == 0 else STYLE["accent"],
                       pad_w=120, seed=80 + i) for i, l in enumerate(lines)]
    sc = Scraps(seed=3)
    audio = place_audio(2.0, [(0.0, whoosh(0.5, 3), 0.6), (0.15, thump(), 0.8), (0.45, thump(), 0.6)])
    ys = [440, 680] if len(cards) == 2 else [540]

    def fr(t):
        img = background()
        sc.draw(img, t)
        lockup(img)
        for i, c in enumerate(cards):
            paste(img, c, WW / 2, ys[i], [-2, 2][i % 2], (t - 0.12 - 0.3 * i) / 0.22)
        return img

    write_clip(path, fr, 2.0, audio)


def k_rehook(path, frame_png, seconds=3.0):
    """3 s "AINDA VEM": a blurred, darkened frame of a later block + the label on tape."""
    fr0 = Image.open(frame_png).convert("RGBA").resize((WW, WH), Image.LANCZOS)
    fr0 = fr0.filter(ImageFilter.GaussianBlur(18))
    fr0 = Image.alpha_composite(fr0, Image.new("RGBA", (WW, WH), (10, 16, 28, 120)))
    tag = text_card("rehook", STYLE["rehook_label"], ANTON, 150, STYLE["ink"], STYLE["accent"], pad_w=140, seed=90)
    audio = place_audio(seconds, [(0.0, whoosh(0.6, 9), 0.6), (0.2, thump(), 0.8)])

    def fr(t):
        z = 1.0 + 0.03 * t / seconds
        w, h = int(WW / z), int(WH / z)
        img = fr0.crop(((WW - w) // 2, (WH - h) // 2, (WW + w) // 2, (WH + h) // 2)).resize((WW, WH), Image.LANCZOS)
        lockup(img)
        paste(img, tag, WW / 2, 470, -3, (t - 0.15) / 0.25)
        return img

    write_clip(path, fr, seconds, audio)


def k_loop(path, seconds=12.0, big_mark=False, seed=4):
    """Seamless background loop under voice + kinetic captions (promise, bridge, outro)."""
    sc = Scraps(seed=seed, period=seconds)
    m = mark(620, 0.06) if big_mark else None

    def fr(t):
        img = background()
        sc.draw(img, t)
        if m:
            img.alpha_composite(m, (WW - 620 - 120, (WH - 620) // 2))
        return lockup(img)

    write_clip(path, fr, seconds)


def k_end(path, bed):
    """20 s end screen: 2 empty areas for the Studio elements (video left, subscribe right)."""
    sc = Scraps(seed=8, period=20.0)
    label = text_card("endlbl", STYLE["end_label"], ANTON, 70, STYLE["ink"], STYLE["accent"], pad_w=80, seed=95)
    big = mark(150, 0.9)
    music = bed[: int(20 * SR)].copy()
    fade = np.minimum(1, np.minimum(np.arange(len(music)) / SR / 0.5, (20 - np.arange(len(music)) / SR) / 2.0))
    music *= fade * 0.6

    def fr(t):
        img = background()
        sc.draw(img, t)
        layer = Image.new("RGBA", img.size)
        ld = ImageDraw.Draw(layer)
        # safe areas: video element ~ 640x360 left, subscribe circle ~ 260 right (YouTube end-screen grid)
        ld.rounded_rectangle([200, 380, 840, 740], 18, fill=(0, 0, 0, 70))
        ld.ellipse([1300, 430, 1560, 690], fill=(0, 0, 0, 70))
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        paste(img, label, 520, 300, -2, (t - 0.2) / 0.3)
        img.alpha_composite(big, (1430 - 75, 230 - 75))
        d.text((1430, 790), STYLE["channel"], font=ImageFont.truetype(ANTON, 48),
               fill=(26, 26, 26, 230) if STYLE["look"] == "doodle" else (255, 255, 255, 220), anchor="mm")
        return img

    write_clip(path, fr, 20.0, music)


# ---------------------------------------------------------------- build
def build(out):
    os.makedirs(out, exist_ok=True)
    aud = os.path.join(out, "audio")
    os.makedirs(aud, exist_ok=True)
    beds = []
    for i, (ch, bpm, seed) in enumerate(STYLE["beds"]):
        b = music_bed(30.0, ch, bpm=bpm, beat=True, seed=seed)
        beds.append(b)
        write_wav(os.path.join(aud, f"bed_{i + 1}.wav"), b)
    for i in range(3):
        write_wav(os.path.join(aud, f"sting_{i + 1}.wav"), sting_audio(i + 1))
    write_wav(os.path.join(aud, "whoosh.wav"), whoosh())
    write_wav(os.path.join(aud, "rip.wav"), rip())
    write_wav(os.path.join(aud, "thump.wav"), thump())
    for i in range(3):
        k_sting(os.path.join(out, f"K-STING_{i + 1}.mp4"), i)
    k_loop(os.path.join(out, "K-BG.mp4"), 12.0, False, 4)        # promise + narrated bridges
    k_loop(os.path.join(out, "K-OUTRO.mp4"), 12.0, True, 6)      # recap, prompt, next
    k_end(os.path.join(out, "K-END.mp4"), beds[0])
    smp = os.path.join(out, "samples")
    en = STYLE["look"] == "doodle"
    k_card(os.path.join(smp, "K-CARD_sample.mp4"), 2, "Tardigrade" if en else "Biritiba Mirim", "Space, 2007" if en else "SP")
    k_title(os.path.join(smp, "K-TITLE_sample.mp4"), "Animals that refuse to die" if en else "Leis absurdas do Brasil")
    frame = os.path.join(smp, "rehook_frame.png")
    background().save(frame)  # a real block frame goes here in production (K-REHOOK blurs a frame from a later block)
    k_rehook(os.path.join(smp, "K-REHOOK_sample.mp4"), frame)
    os.remove(frame)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--channel", default="collage", choices=sorted(STYLES), help="style entry (kit.STYLES)")
    b.add_argument("--out", help="default: brand/kits/<channel>")
    c = sub.add_parser("card")
    c.add_argument("--n", type=int, required=True)
    c.add_argument("--title", required=True)
    c.add_argument("--label", default="")
    c.add_argument("--out", required=True)
    t = sub.add_parser("title")
    t.add_argument("--text", required=True)
    t.add_argument("--out", required=True)
    r = sub.add_parser("rehook")
    r.add_argument("--frame", required=True)
    r.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "build":
        set_style(a.channel)
        build(a.out or os.path.join(REPO, "brand", "kits", a.channel))
    elif a.cmd == "card":
        k_card(a.out, a.n, a.title, a.label)
    elif a.cmd == "title":
        k_title(a.out, a.text)
    else:
        k_rehook(a.out, a.frame)


if __name__ == "__main__":
    main()
