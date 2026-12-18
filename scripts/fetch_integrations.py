#!/usr/bin/env python3
"""List the third-party projects this setup relates to, or clone one for study into vendor/ (git-ignored).

  python scripts/fetch_integrations.py --list
  python scripts/fetch_integrations.py --fetch mg-styles-15 [--dest vendor]

Only entries with "fetch": true can be cloned, shallow, at the pinned ref if there is one. Read the licence first; nothing is vendored into the repo.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fetch", metavar="NAME")
    ap.add_argument("--dest", default="vendor")
    a = ap.parse_args()
    data = json.loads((REPO / "integrations" / "integrations.json").read_text(encoding="utf-8"))["integrations"]
    if a.list or not a.fetch:
        for i in data:
            print(f"{i['name']:34s} {i['status']:22s} {i['licence'][:46]:46s} {'fetchable' if i['fetch'] else ''}")
        return
    item = next((i for i in data if i["name"] == a.fetch), None)
    if not item:
        sys.exit(f"unknown integration: {a.fetch}")
    if not item["fetch"]:
        sys.exit(f"{a.fetch} is not cloneable from here ({item['status']}). See {item['repo']}")
    dest = REPO / a.dest / item["name"]
    print(f"licence: {item['licence']}  (read it before using the code)")
    cmd = ["git", "clone", "--depth", "1", item["repo"], str(dest)]
    subprocess.run(cmd, check=True)
    if item.get("pin"):
        subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", item["pin"]], check=True)
        subprocess.run(["git", "-C", str(dest), "checkout", item["pin"]], check=True)


if __name__ == "__main__":
    main()
