"""Voice QA for block specs: does the TTS say what the script says, clearly and at a good pace?

For every voiced line of a block (the same Edge TTS mp3 block.py renders with, cached by text):
  - transcribes it with a local Whisper model (faster-whisper, MIT, free, CPU) and compares the words with the
    script -> mispronounced or swallowed words show up as a mismatch;
  - measures pace (words per second) and dead air at the start/end of the clip.
Outputs a table per block and a summary. Lines below --min (word match) or outside the pace range are flagged.
Fix a flagged line with a "say" (spoken variant, e.g. a phonetic spelling) in the spec; that re-voices only that line.

  python voicecheck.py runs/<slug>/<week>/blocks/*.json [--model small.en] [--min 0.9] [--out report.md]

Needs faster-whisper on the path: pip install faster-whisper (or --target a folder and set PYTHONPATH).
"""
import argparse
import difflib
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import block  # noqa: E402

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words_of(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + words_of(n % 100))
    if n < 1_000_000:
        return words_of(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + words_of(n % 1000))
    return str(n)


def norm_words(text, lang="en"):
    t = text.lower().replace("°c", " degrees celsius").replace("%", " percent")
    t = re.sub(r"(\d),(\d{3})", r"\1\2", t)           # 46,000 -> 46000
    if lang == "en":
        t = re.sub(r"\b(1[0-9])(\d{2})s\b", lambda m: m.group(1) + m.group(2), t)  # 1800s -> 1800
        t = re.sub(r"\d+", lambda m: " " + words_of(int(m.group())) + " " if len(m.group()) <= 6 else m.group(), t)
        t = t.replace(" and ", " ")
    t = re.sub(r"[^a-z0-9à-ÿ' ]+", " ", t.replace("-", " "))
    return [w.strip("'") for w in t.split() if w.strip("'") and w not in ("and", "a", "the", "e", "o")]


def silence_edges(path):
    """Seconds of near-silence at the start and end (ffmpeg silencedetect)."""
    out = subprocess.run(["ffmpeg", "-i", path, "-af", "silencedetect=noise=-40dB:d=0.05", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True).stdout.strip())
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    lead = ends[0] if starts and starts[0] < 0.02 and ends else 0.0
    tail = dur - starts[-1] if starts and (len(ends) < len(starts)) else 0.0
    return dur, lead, tail


def pcm16k(path):
    """16 kHz mono float32 via ffmpeg (avoids faster-whisper's PyAV decoder)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", "adelay=300", "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--min", type=float, default=0.9, help="minimum word match (0-1) before a line is flagged")
    ap.add_argument("--wps", default="2.0,3.6", help="ok pace range, words per second")
    ap.add_argument("--out")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    from faster_whisper import WhisperModel
    model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=2)
    lo, hi = (float(x) for x in a.wps.split(","))
    paths = [p for s in a.specs for p in sorted(glob.glob(s))]
    rep, flagged = ["# Voice QA", "", f"model {a.model}; match = share of script words heard (stop words ignored); pace in words/s.", ""], 0
    for p in paths:
        spec = block.load(p)
        block.apply_theme(spec)
        voice = dict(block.VOICE, **spec.get("voice", {}))
        cache = os.path.join(os.path.dirname(spec["_path"]), "_work", "block_" + spec["id"], "voice")
        rep += [f"## {spec['id']}", "", "| # | match | wps | lead/tail s | heard (if different) |", "|---|---|---|---|---|"]
        for i, line in enumerate(spec["lines"]):
            said = line.get("say", line["text"])
            mp3 = block.tts(said, block.line_voice(voice, line), cache)
            segs, _ = model.transcribe(pcm16k(mp3), language=a.lang, beam_size=5, vad_filter=False)
            heard = " ".join(s.text.strip() for s in segs)
            exp, got = norm_words(line["text"], a.lang), norm_words(heard, a.lang)
            sm = difflib.SequenceMatcher(None, exp, got)
            match = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(exp))
            dur, lead, tail = silence_edges(mp3)
            wps = len(line["text"].split()) / max(0.1, dur - lead - tail)
            bad = match < a.min or not lo <= wps <= hi or lead > 0.4 or tail > 0.6
            diffs = []
            for op, i1, i2, j1, j2 in sm.get_opcodes():
                if op != "equal":
                    diffs.append(f"{' '.join(exp[i1:i2]) or '∅'} → {' '.join(got[j1:j2]) or '∅'}")
            flag = " **FLAG**" if bad else ""
            flagged += bad
            rep.append(f"| {i + 1}{' (wide)' if line.get('wide') else ''}{flag} | {match:.2f} | {wps:.1f} | {lead:.2f}/{tail:.2f} | "
                       f"{'; '.join(diffs) if diffs else ''} |")
            print(f"{spec['id']} {i + 1:2d} match {match:.2f} wps {wps:.1f}{'  FLAG' if bad else ''}  {'; '.join(diffs)}", flush=True)
        rep.append("")
    rep.insert(3, f"**{flagged} line(s) flagged** (match < {a.min}, pace outside {lo}-{hi} w/s, or long dead air). Listen to every flagged line.\n")
    if a.out:
        open(a.out, "w", encoding="utf-8").write("\n".join(rep) + "\n")
        print("wrote", a.out)


if __name__ == "__main__":
    main()
