"""Voice consistency QA (a review caught a pt-BR voice drifting to another accent mid-Short).
eleven_v3 drifts in accent/timbre between separate generations, so a Short whose lines were synthesized on different
days can switch voice mid-video. Per line: median pitch (F0), spectral centroid/tilt and a 20-band log-spectrum
envelope (timbre); a line far from the block's median is flagged. Reads only the voice cache (0 credits).

    python -X utf8 tools/render-poc/fato-v2/voice_consistency.py <spec.json>... [--z 2.5]
"""
import argparse, json, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SR = 16000


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def features(x):
    n, hop = 1024, 256
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    rms = np.sqrt((fr ** 2).mean(1))
    voiced = fr[rms > np.percentile(rms, 60)]  # loudest 40 %: speech, not pauses
    spec = np.abs(np.fft.rfft(voiced, axis=1)) + 1e-9
    f = np.fft.rfftfreq(n, 1 / SR)
    cent = float((spec * f).sum(1).mean() / spec.sum(1).mean())
    edges = np.geomspace(80, 7000, 21)
    bands = np.array([spec[:, (f >= a) & (f < b)].mean(1) for a, b in zip(edges[:-1], edges[1:])]).T
    env = np.log(bands).mean(0)
    env -= env.mean()
    f0s = []
    for w in voiced:  # autocorrelation pitch, 70-400 Hz
        ac = np.correlate(w, w, "full")[n - 1:]
        lo, hi = SR // 400, SR // 70
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]:
            f0s.append(SR / k)
    return dict(f0=float(np.median(f0s)) if f0s else 0.0, cent=cent, env=env)


def check(spec_path, z=3.5):
    import block
    spec = json.load(open(spec_path, encoding="utf-8"))
    spec["_path"] = os.path.abspath(spec_path)
    blk_spec = spec
    block.apply_theme(spec)
    lines = [l for l in spec["lines"] if not l.get("wide")]
    if spec.get("cta_line", block.THEME.get("cta_line")) and spec.get("voice", {}).get("engine") == "elevenlabs":
        lines = block.with_cta(dict(spec, lines=lines))
    voice = dict(block.VOICE, **spec.get("voice", {}))
    vdir = os.path.join(os.path.dirname(spec["_path"]), "_work", "block_" + spec["id"], "voice")
    import hashlib
    rows = []
    for i, l in enumerate(lines):
        t = l.get("say", l["text"])
        p = os.path.join(vdir, hashlib.sha1(json.dumps([voice, t], ensure_ascii=False).encode()).hexdigest()[:16] + ".mp3")
        if not os.path.exists(p):
            rows.append((i, None, t, None))
            continue
        rows.append((i, features(load(p)), t, os.path.getmtime(p)))
    ok = [r for r in rows if r[1]]
    f0 = np.array([r[1]["f0"] for r in ok])
    ce = np.array([r[1]["cent"] for r in ok])
    env = np.array([r[1]["env"] for r in ok])
    med_env = np.median(env, 0)
    dist = np.sqrt(((env - med_env) ** 2).mean(1))
    def zs(v):
        m = np.median(v)
        mad = np.median(np.abs(v - m)) * 1.4826 + 1e-9
        return (v - m) / mad
    zf, zc, zd = zs(f0), zs(ce), zs(dist)
    flags = []
    for (i, ft, t, mt), a, b, c, dd in zip(ok, zf, zc, zd, dist):
        bad = abs(a) > z or abs(b) > z or c > z
        day = __import__("time").strftime("%d/%m %H:%M", __import__("time").localtime(mt))
        print(f"  {'OUTLIER' if bad else 'ok     '} line {i:2} f0 {ft['f0']:5.0f} Hz (z {a:+.1f})  centroid z {b:+.1f}  timbre z {c:+.1f}  [{day}]  {t[:50]}")
        if bad:
            flags.append(i)
    for i, _, t, _ in rows:
        if _ is None:
            print(f"  missing line {i} (not synthesized yet): {t[:50]}")
    return flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--z", type=float, default=3.5)
    a = ap.parse_args()
    bad = 0
    for s in a.specs:
        print(os.path.basename(s))
        fl = check(s, a.z)
        print(f"{os.path.basename(s)}: " + ("VOICE OK" if not fl else f"VOICE {len(fl)} outlier line(s): {fl}"))
        bad += bool(fl)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
