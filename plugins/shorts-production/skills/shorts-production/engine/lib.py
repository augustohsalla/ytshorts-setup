"""Shared helpers for the POC Shorts renderer (PIL frames -> ffmpeg)."""
import math, random, subprocess, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, SS = 1080, 1920, 30, 2  # SS = supersampling factor
SR = 44100
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(ROOT, "fonts/x/package/files")
FONTS = {
    "hand": os.path.join(FONT_DIR, "patrick.ttf"),
    "marker": os.path.join(FONT_DIR, "marker.ttf"),
    "anton": os.path.join(FONT_DIR, "anton.ttf"),
}
_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[name], size)
    return _fc[k]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def clamp01(x):
    return max(0.0, min(1.0, x))


# ---------------------------------------------------------------- audio
def tts(text, lang, path):
    if lang == "en":
        txt = path + ".txt"
        open(txt, "w").write(text)
        subprocess.run(["text2wave", "-eval", "(voice_cmu_us_slt_arctic_hts)",
                        "-eval", "(Parameter.set 'Duration_Stretch 0.92)",
                        txt, "-o", path + ".raw.wav"], check=True)
    else:
        subprocess.run(["espeak-ng", "-v", "pt-br", "-s", "172", "-p", "42",
                        "-w", path + ".raw.wav", text], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".raw.wav",
                    "-ar", str(SR), "-ac", "1", "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5",
                    path], check=True)
    return read_wav(path)


def read_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a


def write_wav(path, a):
    a = np.clip(a, -1, 1)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def build_voice(segments, lang, workdir, lead=0.4, gap=0.35):
    """segments: list of text. Returns (audio, [(start,end), ...])."""
    os.makedirs(workdir, exist_ok=True)
    parts, times, t = [np.zeros(int(lead * SR), np.float32)], [], lead
    for i, s in enumerate(segments):
        a = tts(s, lang, os.path.join(workdir, f"seg{i:02d}.wav"))
        d = len(a) / SR
        times.append((t, t + d))
        parts += [a, np.zeros(int(gap * SR), np.float32)]
        t += d + gap
    return np.concatenate(parts), times


def music_bed(seconds, chords, bpm=84, seed=1, beat=True, swell=None):
    """Original procedurally generated music: soft pad + pluck arpeggio + optional kick."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    bar = 4 * 60 / bpm
    rng = np.random.default_rng(seed)
    for bi in range(int(seconds / bar) + 1):
        ch = chords[bi % len(chords)]
        s0 = int(bi * bar * SR); s1 = min(n, int((bi + 1) * bar * SR) + int(0.5 * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - bi * bar
        env = np.minimum(1, tt / 0.6) * np.exp(-np.maximum(0, tt - bar) * 4)
        for f in ch:
            fr = 440 * 2 ** ((f - 69) / 12)
            out[s0:s1] += 0.05 * env * (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(2 * np.pi * fr * 2.003 * tt))
        # arpeggio, 8th notes
        step = bar / 8
        for k in range(8):
            f = ch[k % len(ch)] + 12
            fr = 440 * 2 ** ((f - 69) / 12)
            a0 = int((bi * bar + k * step) * SR)
            a1 = min(n, a0 + int(0.9 * SR))
            if a0 >= n:
                break
            ta = t[a0:a1] - (bi * bar + k * step)
            out[a0:a1] += 0.045 * np.exp(-ta * 5) * np.sin(2 * np.pi * fr * ta) * (0.7 + 0.3 * rng.random())
        if beat:
            for k in range(4):
                a0 = int((bi * bar + k * bar / 4) * SR); a1 = min(n, a0 + int(0.25 * SR))
                if a0 >= n:
                    break
                tk = t[a0:a1] - (bi * bar + k * bar / 4)
                out[a0:a1] += 0.22 * np.exp(-tk * 18) * np.sin(2 * np.pi * (50 + 90 * np.exp(-tk * 30)) * tk)
    if swell is not None:
        out *= swell(t)
    fade = np.minimum(1, np.minimum(t / 1.0, (seconds - t) / 1.2))
    return (out * fade / (np.abs(out).max() + 1e-6) * 0.6).astype(np.float32)


def mix(voice, music, music_gain=0.12, duck=0.45):
    n = max(len(voice), len(music))
    v = np.pad(voice, (0, n - len(voice))); m = np.pad(music, (0, n - len(music)))
    # duck music under voice
    envv = np.convolve(np.abs(v), np.ones(4410) / 4410, mode="same")
    g = music_gain * (1 - duck * np.clip(envv * 20, 0, 1))
    return v + m * g


# ---------------------------------------------------------------- video
class Writer:
    def __init__(self, path):
        self.path = path
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                                   "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                   "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                                   "-pix_fmt", "yuv420p", path + ".video.mp4"], stdin=subprocess.PIPE)

    def frame(self, img):
        if img.size != (W, H):
            img = img.resize((W, H), Image.LANCZOS)
        self.p.stdin.write(img.convert("RGB").tobytes())

    def close(self, audio_path):
        self.p.stdin.close(); self.p.wait()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", self.path + ".video.mp4", "-i", audio_path,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", self.path], check=True)
        os.remove(self.path + ".video.mp4")


def word_timings(text, start, end):
    words = text.split()
    w = np.array([len(x) + 2 for x in words], float)
    c = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    return [(wd, start + (end - start) * c[i], start + (end - start) * c[i + 1]) for i, wd in enumerate(words)]


def caption_chunks(text, start, end, maxw=3):
    wt = word_timings(text, start, end)
    chunks = []
    for i in range(0, len(wt), maxw):
        g = wt[i:i + maxw]
        chunks.append((g, g[0][1], g[-1][2]))
    return chunks


def draw_caption(d, chunks, t, cy, fnt, fill, hi, stroke, sw, s=1):
    for g, a, b in chunks:
        if a <= t < b:
            words = [w for w, _, _ in g]
            sp = fnt.getlength(" ")
            widths = [fnt.getlength(w) for w in words]
            total = sum(widths) + sp * (len(words) - 1)
            x = (W * s - total) / 2
            pop = 1.0
            for (w, wa, wb), ww in zip(g, widths):
                col = hi if wa <= t < wb else fill
                d.text((x, cy), w, font=fnt, fill=col, stroke_width=sw, stroke_fill=stroke, anchor="lm")
                x += ww + sp
            return


# ---------------------------------------------------------------- doodle geometry
def wobble(pts, seed, amp=3.0):
    r = random.Random(seed)
    ph1, ph2 = r.random() * 6.28, r.random() * 6.28
    out = []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        u = i / max(1, n - 1)
        out.append((x + amp * math.sin(u * 7 + ph1), y + amp * math.sin(u * 9 + ph2)))
    return out


def ellipse_pts(cx, cy, rx, ry, a0=0, a1=360, n=80):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def line_pts(x0, y0, x1, y1, n=20):
    return [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1)) for i in range(n)]


def bezier(p0, p1, p2, n=40):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in [i / (n - 1) for i in range(n)]]


def plen(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def partial(pts, frac):
    if frac >= 1:
        return pts
    if frac <= 0:
        return []
    L = plen(pts) * frac
    out, acc = [pts[0]], 0.0
    for i in range(len(pts) - 1):
        d = math.dist(pts[i], pts[i + 1])
        if acc + d >= L:
            u = (L - acc) / d if d else 0
            out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u))
            return out
        out.append(pts[i + 1]); acc += d
    return out


def draw_stroke(d, pts, width, color, s=SS):
    pts = [(x * s, y * s) for x, y in pts]
    if len(pts) >= 2:
        d.line(pts, fill=color, width=int(width * s), joint="curve")
        r = width * s / 2
        for p in (pts[0], pts[-1]):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color)


def draw_strokes(d, strokes, frac, width, color, s=SS):
    """Reveal a list of strokes in order; frac 0..1 over their combined length."""
    lens = [plen(p) for p in strokes]
    total = sum(lens) or 1
    budget = frac * total
    for p, L in zip(strokes, lens):
        if budget <= 0:
            break
        draw_stroke(d, partial(p, min(1, budget / L) if L else 1), width, color, s)
        budget -= L


def paper(color=(246, 239, 222), seed=3, s=SS, grain=6):
    rng = np.random.default_rng(seed)
    a = np.ones((H * s, W * s, 3), np.float32) * np.array(color, np.float32)
    n = rng.normal(0, grain, (H // 4, W // 4, 1)).astype(np.float32)
    n = np.array(Image.fromarray(np.clip(n[:, :, 0] + 128, 0, 255).astype(np.uint8)).resize((W * s, H * s), Image.BICUBIC), np.float32)[:, :, None] - 128
    fine = rng.normal(0, grain * 0.5, (H * s, W * s, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:H * s, 0:W * s]
    vig = 1 - 0.10 * (((xx / (W * s) - 0.5) ** 2 + (yy / (H * s) - 0.5) ** 2) * 2.2)
    a = (a + n + fine) * vig[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def voice_from_files(files, lead=0.25, gap=0.15, speed=1.0, max_pause=None):
    """Use pre-made narration files (e.g. Edge TTS mp3 files), one per segment.
    speed: atempo on the cached audio (0 new TTS). max_pause: silences inside a line longer than this are cut down to it."""
    parts, times, t = [np.zeros(int(lead * SR), np.float32)], [], lead
    for i, f in enumerate(files):
        g = gap[i] if isinstance(gap, (list, tuple)) else gap  # per-line silence after the line (list) or one value
        tmp = f + ".44k.wav"
        af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5"
        if max_pause:
            af = (f"silenceremove=stop_periods=-1:stop_duration={max_pause}:stop_threshold=-42dB:stop_silence={max_pause * 0.9:.3f},") + af
        if speed != 1.0:
            af = f"atempo={speed}," + af
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-ar", str(SR), "-ac", "1", "-af", af, tmp], check=True)
        a = read_wav(tmp)
        d = len(a) / SR
        times.append((t, t + d))
        parts += [a, np.zeros(int(g * SR), np.float32)]
        t += d + g
    return np.concatenate(parts), times
