#!/usr/bin/env python3
"""Take one snapshot of each channel's public stats (YouTube Data API v3, API key only).

Reads YT_API_KEY from the environment or from the repo's .env (never prints it).
Appends one line per channel to dashboard/data/snapshots.jsonl and refreshes
dashboard/data/videos-meta.json (title, publish date, duration, privacy).

Quota: 1 unit for channels.list + 1 per 50 uploads (playlistItems) + 1 per 50 videos
(videos.list). About 3 units per channel per run.

Only public videos are visible with an API key. Watch time, retention, CTR and
traffic sources need the YouTube Analytics API (OAuth), which is phase 2.

Usage: python collect.py [--channel <slug>]   (run from the workspace root)
"""
import argparse, datetime as dt, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()
HERE = Path(__file__).resolve().parent
CONF = ROOT / "dashboard"
DATA = ROOT / "dashboard" / "data"
API = "https://www.googleapis.com/youtube/v3/"


def api_key():
    key = os.environ.get("YT_API_KEY")
    if not key and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*YT_API_KEY\s*=\s*(.+?)\s*$", line)
            if m:
                key = m.group(1).strip("'\"")
    if not key:
        sys.exit("YT_API_KEY not found in the environment or .env.")
    return key


def call(key, endpoint, **params):
    params["key"] = key
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        # Never echo the URL: it carries the key.
        body = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(body)["error"]["message"]
        except Exception:
            msg = body[:300]
        sys.exit(f"API error on {endpoint}: HTTP {e.code}: {msg}")


def iso_seconds(d):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return None
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return ((dd * 24 + h) * 60 + mi) * 60 + s


def snapshot(key, slug, channel_id, now):
    ch = call(key, "channels", part="snippet,statistics,contentDetails", id=channel_id).get("items", [])
    if not ch:
        print(f"[{slug}] channel {channel_id} not found", file=sys.stderr)
        return None, {}
    ch = ch[0]
    st = ch["statistics"]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    ids, token = [], None
    while True:
        p = dict(part="contentDetails", playlistId=uploads, maxResults=50)
        if token:
            p["pageToken"] = token
        r = call(key, "playlistItems", **p)
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
        token = r.get("nextPageToken")
        if not token:
            break

    items, meta = {}, {}
    for i in range(0, len(ids), 50):
        r = call(key, "videos", part="snippet,statistics,contentDetails,status", id=",".join(ids[i:i + 50]))
        for v in r.get("items", []):
            s = v.get("statistics", {})
            items[v["id"]] = {k: int(s[f]) for k, f in (("v", "viewCount"), ("l", "likeCount"), ("c", "commentCount")) if f in s}
            meta[v["id"]] = {
                "channel": slug,
                "title": v["snippet"]["title"],
                "published": v["snippet"]["publishedAt"],
                "seconds": iso_seconds(v["contentDetails"].get("duration")),
                "privacy": v["status"].get("privacyStatus"),
            }

    snap = {
        "t": now,
        "channel": slug,
        "channel_id": channel_id,
        "title": ch["snippet"]["title"],
        "subs": int(st["subscriberCount"]) if not st.get("hiddenSubscriberCount") else None,
        "views": int(st.get("viewCount", 0)),
        "videos": int(st.get("videoCount", 0)),
        "items": items,
    }
    return snap, meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", help="only this channel slug (from channels.json)")
    a = ap.parse_args()

    channels = json.loads((CONF / "channels.json").read_text(encoding="utf-8"))
    key = api_key()
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    DATA.mkdir(parents=True, exist_ok=True)

    meta_path = DATA / "videos-meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    with open(DATA / "snapshots.jsonl", "a", encoding="utf-8") as out:
        for slug, cid in channels.items():
            if slug.startswith("_") or (a.channel and slug != a.channel):
                continue
            snap, m = snapshot(key, slug, cid, now)
            if not snap:
                continue
            out.write(json.dumps(snap, ensure_ascii=False) + "\n")
            # Videos we saw before that the API no longer returns went private or were deleted.
            for vid, old in meta.items():
                if old.get("channel") == slug and vid not in m and old.get("privacy") == "public":
                    old["privacy"] = "not public"
            meta.update(m)
            print(f"[{slug}] subs={snap['subs']} views={snap['views']} public videos={len(snap['items'])}")

    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
