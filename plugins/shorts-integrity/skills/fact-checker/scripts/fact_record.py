"""Record fact-check verdicts so the render gate can enforce them.

The checker (a different model/thread from the writer) writes the human report in fact-check.md and
records each block's verdict here, in runs/<slug>/<week>/fact-check.json. block.py refuses to render a
block that isn't VERIFIED here, or whose text changed after the check (hash of narration + on-screen text).

  python scripts/fact_record.py record runs/<slug>/<week>/blocks/<id>.json \
      --verdict VERIFIED --source URL --source URL [--in-force] --by "<model/thread>" \
      --summary "<one plain sentence for the pinned comment>"
  python scripts/fact_record.py status runs/<slug>/<week>

(paths relative to this skill's folder; run it from the workspace root so the runs/ paths resolve)

THE CONTRACT (file-based, so the checker and the renderer stay independent plugins): the verdict file is
runs/<slug>/<week>/fact-check.json = {"blocks": {<id>: {verdict, hash, in_force, sources, summary, checked_by, date}}}.
`hash` covers everything a block SAYS or SHOWS as text (CLAIM_KEYS under "lines"). The renderer
(shorts-production/engine/block.py) re-computes the same hash; tests/test_gate_contract.py keeps the two in sync.
Any renderer of yours can enforce the gate the same way.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import sys

REPO = os.getcwd()
VERDICTS = ("VERIFIED", "FIX", "DROP")
CLAIM_KEYS = ("text", "say", "label", "sub", "top", "before", "after", "before_tag", "after_tag",
              "value", "prefix", "suffix", "city", "uf")  # keep identical to engine/block.py CLAIM_KEYS


def load(path):
    spec = json.load(open(path, encoding="utf-8"))
    spec["_path"] = os.path.abspath(path)
    return spec


def claims_hash(spec):
    out = []

    def walk(o):
        if isinstance(o, dict):
            for k in sorted(o):
                if k in CLAIM_KEYS and isinstance(o[k], (str, int, float)):
                    out.append(f"{k}={o[k]}")
                walk(o[k])
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(spec["lines"])
    return hashlib.sha1("\n".join(out).encode("utf-8")).hexdigest()[:12]


def fact_file(spec):
    return os.path.join(os.path.dirname(os.path.dirname(spec["_path"])), "fact-check.json")


def fact_entry(spec):
    p = fact_file(spec)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8")).get("blocks", {}).get(spec["id"])


def record(a):
    spec = load(a.spec)
    if a.verdict == "VERIFIED" and len(a.source) < 2:
        raise SystemExit("VERIFIED needs at least 2 independent sources (--source twice)")
    p = fact_file(spec)
    data = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"blocks": {}}
    data["blocks"][spec["id"]] = {
        "verdict": a.verdict,
        "hash": claims_hash(spec),
        "in_force": a.in_force,
        "sources": a.source,
        "summary": a.summary,
        "checked_by": a.by,
        "date": datetime.date.today().isoformat(),
        "note": a.note,
    }
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{spec['id']}: {a.verdict} recorded in {os.path.relpath(p, REPO)}")


def status(a):
    rows = []
    for f in sorted(glob.glob(os.path.join(a.week, "blocks", "*.json"))):
        spec = load(f)
        fc = fact_entry(spec)
        if not fc:
            st = "NOT CHECKED"
        elif fc["verdict"] != "VERIFIED":
            st = fc["verdict"]
        elif fc["hash"] != claims_hash(spec):
            st = "CHANGED since check"
        else:
            st = "OK to render" + (" (in force)" if fc.get("in_force") else "")
        rows.append((spec["id"], st))
    for i, st in rows:
        print(f"{i:24s} {st}")
    if any(not st.startswith("OK") for _, st in rows):
        raise SystemExit(1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("spec")
    r.add_argument("--verdict", required=True, choices=VERDICTS)
    r.add_argument("--source", action="append", default=[], help="URL you opened and read; primary first")
    r.add_argument("--in-force", action="store_true", help="the rule/law is still in force today (allows 'é')")
    r.add_argument("--by", required=True, help="checker model/thread (must differ from the writer)")
    r.add_argument("--summary", default="")
    r.add_argument("--note", default="")
    s = sub.add_parser("status")
    s.add_argument("week", help="runs/<slug>/<week>")
    a = ap.parse_args()
    {"record": record, "status": status}[a.cmd](a)


if __name__ == "__main__":
    main()
