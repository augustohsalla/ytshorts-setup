#!/usr/bin/env python3
"""Check whether YouTube @handles are already used, and (optionally) list channels with a similar name.

Reads YT_API_KEY from the environment or from the repo's .env file. Never prints the key.

  python scripts/check_handle.py @fatoesquisito @fatoesquisitobr
  python scripts/check_handle.py @myhandle --search "My Channel"

Quota: 1 unit per handle; --search costs 100 units.
"No channel found" means no live channel uses the handle. YouTube can still refuse it
(reserved, recently released, or banned words), so the final check is in YouTube itself.
"""
import argparse, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
HANDLE_RE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")


def api_key():
    key = os.environ.get("YT_API_KEY")
    if not key:
        env = Path(__file__).resolve().parents[3] / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("YT_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
    return key or sys.exit("YT_API_KEY not set (env or .env).")


def call(endpoint, **params):
    params["key"] = api_key()
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # don't echo the URL (it holds the key)
        sys.exit(f"YouTube API error {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")


def check(handle):
    h = handle.lstrip("@")
    if not HANDLE_RE.match(h):
        return f"@{h}: INVALID (3-30 chars; letters, numbers, . _ -)"
    items = call("channels", part="snippet,statistics", forHandle="@" + h).get("items", [])
    if not items:
        return f"@{h}: no channel found (probably free)"
    c = items[0]
    subs = c.get("statistics", {}).get("subscriberCount", "?")
    return f"@{h}: TAKEN by \"{c['snippet']['title']}\" ({subs} subs) https://youtube.com/channel/{c['id']}"


def search(name):
    res = call("search", part="snippet", q=name, type="channel", maxResults=10)
    ids = [i["snippet"]["channelId"] for i in res.get("items", [])]
    if not ids:
        return ["  (none)"]
    stats = {c["id"]: c for c in call("channels", part="snippet,statistics", id=",".join(ids)).get("items", [])}
    out = []
    for cid in ids:
        c = stats.get(cid)
        if c:
            out.append(f"  {c['snippet']['title']} | {c['snippet'].get('customUrl', '')} | "
                       f"{c['statistics'].get('subscriberCount', '?')} subs | {c['statistics'].get('videoCount', '?')} videos")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("handles", nargs="+")
    ap.add_argument("--search", help="also list existing channels matching this name (100 units)")
    a = ap.parse_args()
    for h in a.handles:
        print(check(h))
    if a.search:
        print(f"\nChannels similar to \"{a.search}\":")
        print("\n".join(search(a.search)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
