#!/usr/bin/env python3
"""Store one Studio read (the JSON from studio_read.js) in dashboard/data/studio.jsonl.

One line per video per read: {"t", "id", "overview", "engagement", "reach"}.
Hubs that came back with an "error" are kept out, so a bad read never hides an older good one.

Usage: python studio_ingest.py <studio-read.json>
"""
import json, os, sys
from pathlib import Path

ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()
OUT = ROOT / "dashboard" / "data" / "studio.jsonl"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if isinstance(raw, str):  # preview_evaluate result passed through JSON.stringify
        raw = json.loads(raw)
    if raw.get("status") not in (None, "done"):
        sys.exit(f"Studio read not finished: {raw.get('status')} {raw.get('error', '')}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(OUT, "a", encoding="utf-8") as f:
        for vid, hubs in raw["videos"].items():
            rec = {"t": raw["read_at"], "id": vid}
            for hub, data in hubs.items():
                if isinstance(data, dict) and "error" not in data:
                    rec[hub] = data
                else:
                    print(f"{vid} {hub}: {data and data.get('error')}", file=sys.stderr)
            if len(rec) > 2:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
    print(f"Stored {n} video(s) in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
