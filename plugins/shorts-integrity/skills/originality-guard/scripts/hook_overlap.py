"""Search YouTube for each block's opening line and flag hooks other channels already use.

Usage: python scripts/hook_overlap.py runs/<channel>/<week>/blocks [--lang pt] [--only id1,id2] [--dry]

For every blocks/*.json it takes the first narration line, searches it on YouTube
(search.list, 100 quota units per block, so ~1,200 for a 12-block week) and compares it
with each result's title and the start of its description (word overlap, accents and
stop words ignored). A result counts as a match at >= 60% of the hook's content words.
2 or more other channels matching = WARN: the fact is already covered. Don't drop it for that
(a fact covered by 15+ channels can still be our best Short); change the opening line and
lead with what they don't have (the outcome, the proof, a new year or number).
Titles are a proxy: the API doesn't give the spoken first line.

Needs YT_API_KEY in the environment or in the project's .env (read silently, never printed).
Exit code 0 always (advisory); WARN lines go into the originality-guard gate 2 notes.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/search"
def _our_channels():
    """Your own channel IDs (excluded from the overlap count): dashboard/channels.json in the workspace (slug -> UC... id)."""
    f = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()) / "dashboard" / "channels.json"
    try:
        return {v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    except Exception:
        return set()


OUR_CHANNELS = _our_channels()
STOP = set("""a o e é de da do das dos em no na nos nas um uma uns umas que se por pra para com sem
mas ou como mais esse essa isso este esta isto nesse nessa neste nesta ele ela eles elas voce você
the a an of in on at to and or is are was were be it this that these those for with from by as its
your you can can't not just""".split())


def key() -> str:
    k = os.environ.get("YT_API_KEY")
    if k:
        return k
    env = Path(__file__).resolve().parents[3] / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("YT_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("YT_API_KEY not set (env or .env).")


def words(text: str) -> set:
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP and len(w) > 2}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("blocks_dir")
    ap.add_argument("--lang", default="pt")
    ap.add_argument("--only", default="")
    ap.add_argument("--threshold", type=float, default=0.6)
    ap.add_argument("--dry", action="store_true", help="print the queries, spend no quota")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    only = set(filter(None, a.only.split(",")))
    region = {"pt": "BR", "en": "US", "es": "MX"}.get(a.lang, "US")
    for p in sorted(Path(a.blocks_dir).glob("*.json")):
        if only and p.stem not in only:
            continue
        lines = json.loads(p.read_text(encoding="utf-8")).get("lines") or []
        if not lines:
            continue
        hook = lines[0]["text"]
        hw = words(hook)
        query = " ".join(sorted(hw, key=lambda w: -len(w))[:6])
        if a.dry:
            print(f"{p.stem}: q=\"{query}\"")
            continue
        params = dict(part="snippet", q=query, type="video", maxResults=25, regionCode=region,
                      relevanceLanguage=a.lang, key=key())
        with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=30) as r:
            items = json.load(r).get("items", [])
        matches = []
        for it in items:
            sn = it["snippet"]
            if sn.get("channelId") in OUR_CHANNELS:
                continue
            ov = len(hw & words(sn.get("title", "") + " " + sn.get("description", "")[:150])) / max(len(hw), 1)
            if ov >= a.threshold:
                matches.append((ov, sn.get("channelTitle", ""), sn.get("title", ""), it["id"]["videoId"]))
        channels = {m[1] for m in matches}
        verdict = "WARN" if len(channels) >= 2 else "PASS"
        print(f"{verdict} {p.stem}: \"{hook}\" ({len(channels)} other channels)")
        for ov, ch, title, vid in sorted(matches, reverse=True)[:4]:
            print(f"    {ov:.0%} {ch}: {title}  https://youtu.be/{vid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
