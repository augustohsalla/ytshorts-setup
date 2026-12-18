#!/usr/bin/env python3
"""Find trending YouTube Shorts for a niche, using the YouTube Data API v3.

Only uses the Python standard library. Needs an API key in the env var YT_API_KEY
(Google Cloud console > APIs & Services > enable "YouTube Data API v3" > Credentials > API key).

Examples:
  python trend_scout.py --keywords "curiosidades" "fatos" --region BR --lang pt --days 3
  python trend_scout.py --popular --region BR --category 24
  python trend_scout.py --keywords "space facts" --region US --days 7 --out trends.md
  python trend_scout.py --keywords "curiosidades" --region BR --lang pt --out raw.md --thumbs thumbs/
  python trend_scout.py --long --keywords "curiosidades" --region BR --lang pt --days 30 --thumbs thumbs/
    (--long: 4 to 20 min videos instead of Shorts; used to model long-video thumbnails and themes)
    (--thumbs saves each result's thumbnail as <id>.jpg, so the agent can tag the visual format; no quota cost)

Quota (default 10,000 units/day): each search page = 100 units, each videos/channels call = 1.
One keyword with 1 page costs ~102 units.

Score = views per hour since upload x outlier factor (views / channel subscribers, capped).
Treat the score as a way to rank videos for review, not as the truth.
"""
import argparse, datetime as dt, json, os, re, sys, urllib.parse, urllib.request

API = "https://www.googleapis.com/youtube/v3/"
MAX_SHORT_SECONDS = 180  # Shorts can be up to 3 minutes
LONG = False  # set by --long: search 4 to 20 min videos (videoDuration=medium)


def call(endpoint, **params):
    params["key"] = os.environ.get("YT_API_KEY") or sys.exit("Set YT_API_KEY first.")
    url = API + endpoint + "?" + urllib.parse.urlencode(params, doseq=True)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 10**9
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def search_ids(keyword, region, lang, days, pages):
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids, token = [], None
    for _ in range(pages):
        p = dict(part="id", q=keyword, type="video", videoDuration="medium" if LONG else "short", order="viewCount",
                 publishedAfter=after, maxResults=50, regionCode=region)
        if lang:
            p["relevanceLanguage"] = lang
        if token:
            p["pageToken"] = token
        res = call("search", **p)
        ids += [i["id"]["videoId"] for i in res.get("items", [])]
        token = res.get("nextPageToken")
        if not token:
            break
    return ids


def popular_items(region, category):
    p = dict(part="snippet,statistics,contentDetails", chart="mostPopular", regionCode=region, maxResults=50)
    if category:
        p["videoCategoryId"] = category
    return call("videos", **p).get("items", [])


def video_items(ids):
    out = []
    for i in range(0, len(ids), 50):
        out += call("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).get("items", [])
    return out


def subscriber_counts(channel_ids):
    subs = {}
    ids = list(set(channel_ids))
    for i in range(0, len(ids), 50):
        for c in call("channels", part="statistics", id=",".join(ids[i:i + 50])).get("items", []):
            subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0) or 0)
    return subs


def best_thumb(thumbs):
    for k in ("maxres", "standard", "high", "medium", "default"):
        if k in thumbs:
            return thumbs[k]["url"]
    return ""


def save_thumbs(rs, folder):
    """Download thumbnails (images only) for the agent to look at. Never downloads videos."""
    os.makedirs(folder, exist_ok=True)
    for r in rs:
        url = r.get("thumb", "")
        if not url.startswith("https://i.ytimg.com/"):
            continue
        path = os.path.join(folder, r["id"] + ".jpg")
        if os.path.exists(path):
            continue
        try:
            with urllib.request.urlopen(url, timeout=20) as resp, open(path, "wb") as out:
                out.write(resp.read())
        except Exception as e:
            print(f"thumb {r['id']}: {e}", file=sys.stderr)


def rows(items, source):
    now = dt.datetime.now(dt.timezone.utc)
    if LONG:
        items = [v for v in items if 240 <= seconds(v["contentDetails"].get("duration")) <= 1200]
    else:
        items = [v for v in items if seconds(v["contentDetails"].get("duration")) <= MAX_SHORT_SECONDS]
    subs = subscriber_counts([v["snippet"]["channelId"] for v in items])
    out = []
    for v in items:
        sn, st = v["snippet"], v.get("statistics", {})
        views = int(st.get("viewCount", 0) or 0)
        pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
        hours = max((now - pub).total_seconds() / 3600, 1)
        s = subs.get(sn["channelId"], 0)
        outlier = min(views / max(s, 1000), 50)
        out.append(dict(
            source=source, id=v["id"], url=f"https://www.youtube.com/{'watch?v=' if LONG else 'shorts/'}{v['id']}",
            title=sn["title"], channel=sn["channelTitle"], subs=s, views=views,
            likes=int(st.get("likes", st.get("likeCount", 0)) or 0), comments=int(st.get("commentCount", 0) or 0),
            hours=round(hours), vph=round(views / hours), outlier=round(outlier, 1),
            score=round(views / hours * (1 + outlier)), secs=seconds(v["contentDetails"]["duration"]),
            published=sn["publishedAt"][:16], thumb=best_thumb(sn.get("thumbnails", {})),
        ))
    return out


def to_markdown(rs):
    lines = ["| # | Score | Views/h | Outlier | Views | Len | Title | Channel (subs) | Link |",
             "|---|---|---|---|---|---|---|---|---|"]
    for n, r in enumerate(rs, 1):
        t = r["title"].replace("|", "/")[:70]
        lines.append(f"| {n} | {r['score']:,} | {r['vph']:,} | {r['outlier']}x | {r['views']:,} | {r['secs']}s | {t} | "
                     f"{r['channel']} ({r['subs']:,}) | [{r['id']}]({r['url']}) |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keywords", nargs="*", default=[])
    ap.add_argument("--popular", action="store_true", help="also pull the mostPopular chart (Shorts filtered by length)")
    ap.add_argument("--category", default="", help="videoCategoryId for --popular (e.g. 24 Entertainment, 28 Sci&Tech)")
    ap.add_argument("--region", default="BR")
    ap.add_argument("--lang", default="", help="relevanceLanguage, e.g. pt, en")
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--out", default="", help=".md or .json output file (default: print markdown)")
    ap.add_argument("--thumbs", default="", help="folder to save the thumbnails of the results (for format tagging)")
    ap.add_argument("--long", action="store_true", help="4 to 20 min videos instead of Shorts (long-video themes and thumbnails)")
    a = ap.parse_args()
    global LONG
    LONG = a.long
    if not a.keywords and not a.popular:
        ap.error("give --keywords and/or --popular")

    allrows, seen = [], set()
    for k in a.keywords:
        for r in rows(video_items(search_ids(k, a.region, a.lang, a.days, a.pages)), f"search:{k}"):
            if r["id"] not in seen:
                seen.add(r["id"]); allrows.append(r)
    if a.popular:
        for r in rows(popular_items(a.region, a.category), "mostPopular"):
            if r["id"] not in seen:
                seen.add(r["id"]); allrows.append(r)
    allrows.sort(key=lambda r: r["score"], reverse=True)
    allrows = allrows[: a.top]
    if a.thumbs:
        save_thumbs(allrows, a.thumbs)

    if a.out.endswith(".json"):
        open(a.out, "w", encoding="utf-8").write(json.dumps(allrows, ensure_ascii=False, indent=2))
    else:
        md = to_markdown(allrows)
        if a.out:
            open(a.out, "w", encoding="utf-8").write(md + "\n")
        else:
            print(md)


if __name__ == "__main__":
    main()
