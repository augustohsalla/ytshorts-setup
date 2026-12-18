"""Check a week's blocks for templated openings and closings (inauthentic-content rule).

Usage: python scripts/batch_variety.py runs/<channel>/<date>/blocks [--max-share 3]

Reads every blocks/*.json (block spec with "lines": [{"text": ...}]) and groups the first
and the last narration line by their first 3 words. A group bigger than --max-share
(default 3 of 12) means the batch reuses one sentence frame: rewrite some of them.
Exit code 1 when a group is too big, so the pipeline can treat it as a FIX.
"""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path


def frame(text: str, n: int = 3) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    words = re.findall(r"[a-z0-9']+", t)
    # "nessa/essa/esta cidade" are the same frame
    words = [{"nessa": "essa", "nesta": "essa", "esta": "essa", "this": "this"}.get(w, w) for w in words]
    return " ".join(words[:n])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("blocks_dir")
    ap.add_argument("--max-share", type=int, default=3)
    a = ap.parse_args()
    files = sorted(p for p in Path(a.blocks_dir).glob("*.json"))
    groups = {"opening": defaultdict(list), "closing": defaultdict(list)}
    for p in files:
        lines = json.loads(p.read_text(encoding="utf-8")).get("lines") or []
        if not lines:
            continue
        groups["opening"][frame(lines[0]["text"])].append(p.stem)
        groups["closing"][frame(lines[-1]["text"], 2)].append(p.stem)
    bad = False
    for kind, g in groups.items():
        for key, names in sorted(g.items(), key=lambda kv: -len(kv[1])):
            if len(names) > a.max_share:
                bad = True
                print(f"FIX {kind}: {len(names)}/{len(files)} start with \"{key} ...\": {', '.join(names)}")
    if not bad:
        print(f"PASS: no opening or closing frame used by more than {a.max_share} of {len(files)} blocks")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
