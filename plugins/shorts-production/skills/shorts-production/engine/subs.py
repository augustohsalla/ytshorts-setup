#!/usr/bin/env python3
"""Subtitles (SRT) for an assembled long video, from its pieces' real timings.

  subs.py make <episode.json> <video.mp4>
      reads <work>/concat.txt (the piece list assemble.py joined), rebuilds word timings
      (blocks: block.Block(wide=True).times; narrated pieces: their .ass files) and writes
        <video>.pt.srt     the spoken text, one cue per sentence or ~2 lines
        <video>.cues.json  [{"start","end","text"}], the base for translations
  subs.py apply <video.mp4> <lang> <texts.json>
      texts.json = list of translated cue texts, same count and order as cues.json;
      writes <video>.<lang>.srt with the same timings

The spoken text is what goes in the subtitles: a block line's "say" if present, else "text".
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import caption_chunks  # noqa: E402

REPO = os.environ.get("YTS_WORKSPACE") or os.getcwd()  # workspace root: channels/, runs/, brand/ live here
MAX_CHARS = 84   # 2 lines of ~42
MAX_GAP = 0.6    # a pause this long starts a new cue


def probe(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                capture_output=True, text=True, check=True).stdout)


def ass_words(path):
    """Word timings from an assemble.py .ass: each Dialogue highlights one word."""
    out = []
    for ln in open(path, encoding="utf-8"):
        if not ln.startswith("Dialogue:"):
            continue
        parts = ln.rstrip("\n").split(",", 9)
        a, b = (sum(float(x) * m for x, m in zip(t.split(":"), (3600, 60, 1))) for t in parts[1:3])
        m = re.search(r"\{\\c&H0000D6FF&\}(.*?)\{\\c&H00FFFFFF&\}", parts[9])
        if m:
            out.append((m.group(1), a, b))
    return out


def block_words(spec, ss=0.0, until=None, start_line=0):
    import block
    b = block.Block(spec, wide=True)
    words = []
    for i, ln in enumerate(b.spec["lines"]):
        if i < start_line or (until is not None and i >= until):
            continue
        a, e = b.times[i]
        for g, _, _ in caption_chunks(ln.get("say", ln["text"]), a, e, maxw=99):
            words += [(w, wa - ss, wb - ss) for w, wa, wb in g]
    return words, b


def cues_from_words(words):
    cues, cur = [], []
    for w in words:
        new_piece = cur and len(w) > 3 and w[3] != cur[-1][3]
        if cur and (new_piece or w[1] - cur[-1][2] > MAX_GAP or len(" ".join(x[0] for x in cur + [w])) > MAX_CHARS):
            cues.append(cur)
            cur = []
        cur.append(w)
        if re.search(r"[.!?…]$", w[0]):
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    return [{"start": round(c[0][1], 3), "end": round(c[-1][2], 3), "text": " ".join(x[0] for x in c)} for c in cues]


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"{i}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['text']}\n\n")


def make(ep_path, video):
    import block
    ep = json.load(open(ep_path, encoding="utf-8"))
    chap = {c["id"]: c for c in ep["chapters"]}
    hook_trim_s = float(ep.get("settings", {}).get("hook_trim_s", 2.5))
    work = os.path.join(os.path.dirname(os.path.abspath(video)), "_work", "long_" + os.path.splitext(os.path.basename(video))[0])
    pieces = [ln.strip()[6:-1] for ln in open(os.path.join(work, "concat.txt"), encoding="utf-8") if ln.strip()]
    t0, words, hooked = 0.0, [], set()
    for p in pieces:
        name = os.path.basename(p)
        num, rest = name.split("_", 1)
        stem = os.path.splitext(rest)[0]
        m = re.match(r"(hook|block)_(.+)$", stem)
        if m:
            c = chap[m.group(2)]
            spec = block.load(os.path.join(REPO, c["block_spec"]))
            if m.group(1) == "hook":  # the cold open: line 1 only, cut halfway into the pause after it
                ws, b = block_words(spec, until=1)
                hooked.add(c["id"])
            elif c["id"] in hooked:  # resumes from line 2 at the same cut
                b = block.Block(spec, wide=True)
                cut = (b.times[0][1] + b.times[1][0]) / 2
                ws, _ = block_words(spec, ss=cut, start_line=1)
            else:
                ws, _ = block_words(spec, ss=hook_trim_s if c.get("hook_trim") else 0.0)
            d = probe(p)
            words += [(w, a + t0, min(e, d) + t0, p) for w, a, e in ws if a < d]
        else:
            ass = os.path.join(work, f"{stem}_{num}.ass")
            if stem == "rehook":
                ass = os.path.join(work, f"{int(num) - 1:03d}_rehook_card.mp4.ass")
            if os.path.exists(ass):
                words += [(w, a + t0, e + t0, p) for w, a, e in ass_words(ass)]
        t0 += probe(p)
    cues = cues_from_words(words)
    base = os.path.splitext(video)[0]
    write_srt(cues, base + ".pt.srt")
    json.dump(cues, open(base + ".cues.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(cues)} cues, {t0:.1f}s of pieces (video {probe(video):.1f}s) -> {os.path.basename(base)}.pt.srt")


def apply(video, lang, texts_path):
    base = os.path.splitext(video)[0]
    cues = json.load(open(base + ".cues.json", encoding="utf-8"))
    texts = json.load(open(texts_path, encoding="utf-8"))
    if len(texts) != len(cues):
        raise SystemExit(f"{len(texts)} texts for {len(cues)} cues")
    write_srt([dict(c, text=t) for c, t in zip(cues, texts)], f"{base}.{lang}.srt")
    print(f"wrote {os.path.basename(base)}.{lang}.srt")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("episode")
    m.add_argument("video")
    a = sub.add_parser("apply")
    a.add_argument("video")
    a.add_argument("lang")
    a.add_argument("texts")
    args = ap.parse_args()
    if args.cmd == "make":
        make(args.episode, args.video)
    else:
        apply(args.video, args.lang, args.texts)


if __name__ == "__main__":
    main()
