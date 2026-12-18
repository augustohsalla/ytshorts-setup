#!/usr/bin/env python3
"""TikTok metrics for the dashboard, phase 1: a local file filled by hand or from a TikTok Studio read.

The TikTok Display/Research APIs need an approved app, so nothing is fetched here. Data lives in
dashboard/tiktok.json; this script only records what the owner (or the agent reading TikTok
Studio in the browser, with the owner logged in) sees. Every stats call adds a timestamped entry, so the
dashboard can show growth.

  python tiktok.py account  --channel my-channel --handle @myhandle
  python tiktok.py account  --followers 120 --views-30d 15400
  python tiktok.py post     block-id --date 2026-12-07T12:00 --url https://www.tiktok.com/@x/video/123
  python tiktok.py stats    block-id --views 950 --likes 40 --comments 3 --shares 5 --saves 7 \
                                            --avg-watch 18.5 --full-pct 31
  python tiktok.py add      B2 --cut B --blocks block-a,block-b
  python tiktok.py list

Dates without an offset use YTS_TZ_OFFSET_HOURS. Then: python build.py
"""
import argparse, datetime as dt, json, os, sys
from pathlib import Path

ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()
FILE = ROOT / "dashboard" / "tiktok.json"
SP = dt.timezone(dt.timedelta(hours=float(os.environ.get("YTS_TZ_OFFSET_HOURS", "0"))), "local")
STAT_KEYS = ("views", "likes", "comments", "shares", "saves", "avg_watch_s", "full_pct")


def load():
    return json.loads(FILE.read_text(encoding="utf-8"))


def save(d):
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def when(s):
    t = dt.datetime.fromisoformat(s) if s else dt.datetime.now(SP)
    if t.tzinfo is None:
        t = t.replace(tzinfo=SP)
    return t.isoformat(timespec="minutes")


def channel(d, slug):
    chans = {k: v for k, v in d.items() if not k.startswith("_")}
    if slug:
        if slug not in chans:
            sys.exit(f"unknown channel {slug!r}; known: {', '.join(chans)}")
        return chans[slug]
    if len(chans) != 1:
        sys.exit("several channels: pass --channel")
    return next(iter(chans.values()))


def video(ch, vid):
    for v in ch["videos"]:
        if v["id"] == vid:
            return v
    sys.exit(f"unknown video {vid!r}; add it first (tiktok.py add)")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", help="channel slug (only needed when there are several)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("account")
    a.add_argument("--handle"); a.add_argument("--followers", type=int); a.add_argument("--views-30d", type=int)
    a.add_argument("--at", help="when it was read (default now)")
    p = sub.add_parser("post")
    p.add_argument("id"); p.add_argument("--date", help="post time (default now)"); p.add_argument("--url")
    s = sub.add_parser("stats")
    s.add_argument("id"); s.add_argument("--at", help="when it was read (default now)")
    for k in ("views", "likes", "comments", "shares", "saves"):
        s.add_argument("--" + k, type=int)
    s.add_argument("--avg-watch", type=float, help="average watch time, seconds")
    s.add_argument("--full-pct", type=float, help="%% who watched to the end")
    n = sub.add_parser("add")
    n.add_argument("id"); n.add_argument("--cut", choices=["A", "B"], required=True)
    n.add_argument("--blocks", required=True, help="block ids, comma separated (same ids as runs/<slug>/<week>/blocks)")
    n.add_argument("--week", help="runs/<slug>/<week> folder name, default: the channel's latest")
    sub.add_parser("list")
    a_ = ap.parse_args()

    d = load()
    ch = channel(d, a_.channel)
    if a_.cmd == "account":
        if a_.handle:
            ch["handle"] = a_.handle
        if a_.followers is not None or a_.views_30d is not None:
            ch.setdefault("account", []).append({"t": when(a_.at), "followers": a_.followers, "views_30d": a_.views_30d})
    elif a_.cmd == "post":
        v = video(ch, a_.id)
        v["posted"] = when(a_.date)
        if a_.url:
            v["url"] = a_.url
    elif a_.cmd == "stats":
        v = video(ch, a_.id)
        if not v.get("posted"):
            sys.exit(f"{a_.id} has no post date yet: run 'tiktok.py post {a_.id}' first")
        vals = dict(views=a_.views, likes=a_.likes, comments=a_.comments, shares=a_.shares, saves=a_.saves,
                    avg_watch_s=a_.avg_watch, full_pct=a_.full_pct)
        v.setdefault("stats", []).append({"t": when(a_.at), **{k: x for k, x in vals.items() if x is not None}})
    elif a_.cmd == "add":
        if any(v["id"] == a_.id for v in ch["videos"]):
            sys.exit(f"{a_.id} already exists")
        ch["videos"].append({"id": a_.id, "cut": a_.cut, "blocks": a_.blocks.split(","),
                             "week": a_.week or ch["videos"][-1]["week"], "posted": None, "url": None, "stats": []})
    if a_.cmd != "list":
        save(d)
    print(f"{ch.get('handle') or '(handle not set)'}  followers/views30d: {(ch.get('account') or [{}])[-1]}")
    for v in ch["videos"]:
        last = (v.get("stats") or [{}])[-1]
        print(f"  {v['id']:<14} cut {v['cut']}  {'+'.join(v['blocks']):<28} posted {v.get('posted') or '—':<17} "
              + " ".join(f"{k}={last[k]}" for k in STAT_KEYS if k in last))


if __name__ == "__main__":
    main()
