#!/usr/bin/env python3
"""Build dashboard/index.html from dashboard/data/snapshots.jsonl + dashboard/videos.json.

One static file, no server, no external scripts. Open it in the browser.
Views between snapshots are estimated by straight-line interpolation, anchored at
0 views at the publish time, so "last 24 h" works before we have 24 h of snapshots.

Usage: python build.py [--open]
"""
import argparse, bisect, datetime as dt, json, os, re, statistics, sys, webbrowser
from pathlib import Path

ROOT = Path(os.environ.get("YTS_WORKSPACE") or os.getcwd()).resolve()          # workspace root (YTS_WORKSPACE or the current folder)
HERE = Path(__file__).resolve().parent   # this skill (template.html)
CONF = ROOT / "dashboard"                # your config: channels.json, videos.json, tiktok.json (see *.example.json)
DATA = ROOT / "dashboard" / "data"
OUT = ROOT / "dashboard" / "index.html"
SHORT_MAX_S = 180
GRID_H = [1, 2, 3, 6, 12, 18, 24, 36, 48]
SP = dt.timezone(dt.timedelta(hours=float(os.environ.get("YTS_TZ_OFFSET_HOURS", "0"))), "local")  # your timezone offset (no DST handling); set YTS_TZ_OFFSET_HOURS, e.g. -3


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def load():
    snaps = []
    p = DATA / "snapshots.jsonl"
    if p.exists():
        snaps = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    meta = json.loads((DATA / "videos-meta.json").read_text(encoding="utf-8")) if (DATA / "videos-meta.json").exists() else {}
    reg = json.loads((CONF / "videos.json").read_text(encoding="utf-8"))
    return snaps, meta, {k: v for k, v in reg.items() if not k.startswith("_")}


def title_index():
    """Our planned titles -> pipeline files, from every week folder: runs/<slug>/<week>/episode.json
    (long video) and upload*.md sections '## ...: `<block id>`' with a '**Title:** ...' line (Shorts)."""
    idx = {}
    for wk in sorted(ROOT.glob("runs/*/*/")):
        ep = wk / "episode.json"
        if ep.exists():
            t = json.loads(ep.read_text(encoding="utf-8")).get("title")
            if t:
                idx[t.strip()] = {"episode": ep.relative_to(ROOT).as_posix()}
        for up in sorted(wk.glob("upload*.md")):
            block = None
            for line in up.read_text(encoding="utf-8").splitlines():
                h = re.match(r"##\s.*`([\w-]+)`\s*$", line)
                if h:
                    block = wk / "blocks" / f"{h.group(1)}.json"
                    continue
                m = re.match(r"-\s*\*\*(?:Title|Título):\*\*\s*(.+?)\s*$", line)
                if m and block is not None and block.exists():
                    idx.setdefault(m.group(1), {"block": block.relative_to(ROOT).as_posix(),
                                                "package": up.relative_to(ROOT).as_posix()})
                    block = None
    return idx


def autolink(meta, reg):
    """Register new public videos in videos.json by matching their title to our planned titles.
    Series comes from another registered video of the same week folder. Returns the IDs added."""
    idx, added = None, []
    for vid, m in meta.items():
        if vid in reg:
            continue
        idx = idx if idx is not None else title_index()
        hit = idx.get((m.get("title") or "").strip())
        if not hit:
            continue
        week = Path(next(iter(hit.values()))).parent.as_posix().removesuffix("/blocks")
        series = next((r.get("series") for r in reg.values() if isinstance(r, dict) and r.get("series")
                       and any(str(x).startswith(week + "/") for x in r.values())), None)
        reg[vid] = {"series": series, **hit, "hook": None, "_auto": "matched by title"}
        added.append(vid)
    if added:
        path = CONF / "videos.json"
        full = json.loads(path.read_text(encoding="utf-8"))
        full.update({k: reg[k] for k in added})
        path.write_text(json.dumps(full, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return added


def series_of(vid, pub, snaps, key="v"):
    pts = [(pub, 0)]
    for s in snaps:
        it = s["items"].get(vid)
        if it and key in it and ts(s["t"]) >= pub:
            pts.append((ts(s["t"]), it[key]))
    return pts


def value_at(pts, t):
    """Interpolated value at time t; None if t is after the last point (unknown yet)."""
    if t <= pts[0][0]:
        return 0
    xs = [p[0] for p in pts]
    i = bisect.bisect_left(xs, t)
    if i >= len(pts):
        return pts[-1][1] if t - pts[-1][0] < 1 else None
    if xs[i] == t:
        return pts[i][1]
    (x0, y0), (x1, y1) = pts[i - 1], pts[i]
    return y0 + (y1 - y0) * (t - x0) / (x1 - x0)


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def build_channel(slug, snaps, meta, reg):
    snaps = sorted([s for s in snaps if s["channel"] == slug], key=lambda s: s["t"])
    last = snaps[-1]
    now = ts(last["t"])
    vids = {}
    for vid in last["items"]:
        m = meta.get(vid, {})
        r = reg.get(vid, {})
        form = chapter = None
        if r.get("block") and (ROOT / r["block"]).exists():
            b = json.loads((ROOT / r["block"]).read_text(encoding="utf-8"))
            form, chapter = b.get("form"), b.get("chapter")
        pub = ts(m["published"]) if m.get("published") else ts(last["t"])
        pts = series_of(vid, pub, snaps)
        vids[vid] = dict(
            id=vid, title=m.get("title", vid), pub=pub, seconds=m.get("seconds"),
            kind="Short" if (m.get("seconds") or 0) <= SHORT_MAX_S else "Long",
            series=r.get("series") or "—", form=form or "—", chapter=chapter, hook=r.get("hook") or "—",
            pts=pts, **last["items"][vid],
        )

    def total_at(t):
        return sum(value_at(v["pts"], t) or 0 for v in vids.values())

    # Per-video derived numbers
    curves = {}
    for v in vids.values():
        age_h = (now - v["pub"]) / 3600
        v["age_h"] = age_h
        v["vph"] = v.get("v", 0) / age_h if age_h > 0 else None
        prev = value_at(v["pts"], now - 86400)
        v["d24"] = v.get("v", 0) - prev if prev is not None else None
        v["lk1k"] = 1000 * v.get("l", 0) / v["v"] if v.get("v") else None
        curves[v["id"]] = {h: value_at(v["pts"], v["pub"] + h * 3600) for h in GRID_H if h <= age_h}
    # Median at the same age, from the other videos of the same kind that reached that age
    for v in vids.values():
        peers = [u for u in vids.values() if u["id"] != v["id"] and u["kind"] == v["kind"] and u["age_h"] >= v["age_h"]]
        v["peer_n"] = len(peers)
        v["peer_med"] = med([value_at(u["pts"], u["pub"] + v["age_h"] * 3600) for u in peers]) if len(peers) >= 3 else None

    shorts = [v for v in vids.values() if v["kind"] == "Short"]
    ypp_shorts_90d = sum(v.get("v", 0) - (value_at(v["pts"], now - 90 * 86400) or 0) for v in shorts)

    timeline = [{"t": s["t"], "views": total_at(ts(s["t"])), "subs": s.get("subs")} for s in snaps]
    median_curve = {}
    for h in GRID_H:
        xs = [c[h] for c in curves.values() if h in c]
        if len(xs) >= 3:
            median_curve[h] = med(xs)

    groups = []
    for dim in ("series", "form", "hook"):
        by = {}
        for v in vids.values():
            by.setdefault((v["kind"], v[dim]), []).append(v)
        for (kind, val), vs in sorted(by.items()):
            groups.append(dict(dim=dim, kind=kind, val=val, n=len(vs),
                               med_views=med([x.get("v") for x in vs]), med_vph=med([x["vph"] for x in vs])))

    return dict(
        slug=slug, title=last.get("title", slug), t=last["t"], snap_count=len(snaps),
        subs=last.get("subs"), channel_views=last.get("views"),
        video_views=sum(v.get("v", 0) for v in vids.values()),
        d24=total_at(now) - total_at(now - 86400), d7=total_at(now) - total_at(now - 7 * 86400),
        n_short=len(shorts), n_long=len(vids) - len(shorts), ypp_shorts_90d=ypp_shorts_90d,
        timeline=timeline, median_curve=median_curve,
        videos=[{k: v[k] for k in v if k != "pts"} | {"curve": curves[v["id"]]} for v in
                sorted(vids.values(), key=lambda x: -x["pub"])],
        groups=groups,
        last_pub=max((v["pub"] for v in vids.values()), default=None),
        top=max(vids.values(), key=lambda v: (v["d24"] or 0, v.get("v", 0)))["id"] if vids else None,
    )


def carry(pts, t):
    """Value at t from a channel timeline: 0 before it starts, last value after it ends."""
    if not pts or t < pts[0][0]:
        return 0
    v = value_at(pts, t)
    return pts[-1][1] if v is None else v


def build_portfolio(chans, registry):
    """All channels together: totals, one line per channel on a shared time grid, top videos."""
    lines = {c["slug"]: [(ts(p["t"]), p["views"]) for p in c["timeline"]] for c in chans}
    grid = sorted({ts(p["t"]) for c in chans for p in c["timeline"]})
    # Snapshots from one collect run land seconds apart per channel: merge points closer than 10 min.
    merged = []
    for t in grid:
        if merged and t - merged[-1] < 600:
            merged[-1] = t
        else:
            merged.append(t)
    timeline = [{"t": dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(),
                 "by": {slug: carry(pts, t) for slug, pts in lines.items()}} for t in merged]
    videos = [v | {"channel": c["slug"], "channel_title": c["title"]} for c in chans for v in c["videos"]]
    live = {c["slug"] for c in chans}
    pending = [slug for slug in registry if not slug.startswith("_") and slug not in live]
    return dict(
        subs=sum(c["subs"] or 0 for c in chans), video_views=sum(c["video_views"] for c in chans),
        d24=sum(c["d24"] for c in chans), d7=sum(c["d7"] for c in chans),
        n_short=sum(c["n_short"] for c in chans), n_long=sum(c["n_long"] for c in chans),
        timeline=timeline, videos=videos, pending=pending,
    )


TIKTOK_GOALS = {"shop_followers": 1000, "rewards_followers": 10000, "rewards_views_30d": 100000}


def build_tiktok(snaps, meta, reg):
    """TikTok tab: dashboard/tiktok.json (filled by tiktok.py) joined to the YouTube Short of the same block."""
    path = CONF / "tiktok.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for slug, ch in data.items():
        if slug.startswith("_"):
            continue
        csnaps = sorted([s for s in snaps if s["channel"] == slug], key=lambda s: s["t"])
        yt_by_block = {}
        for vid, r in reg.items():
            if isinstance(r, dict) and r.get("block") and vid in meta and meta[vid].get("channel", slug) == slug:
                yt_by_block[r["block"]] = (vid, r)
        week_series = {}  # runs/<slug>/<week> -> series of any registered video from that week
        for r in reg.values():
            if isinstance(r, dict) and r.get("series"):
                for x in r.values():
                    if isinstance(x, str) and x.startswith(f"runs/{slug}/"):
                        week_series.setdefault("/".join(x.split("/")[:3]), r["series"])
        rows = []
        for v in ch["videos"]:
            stats = v.get("stats") or []
            last = stats[-1] if stats else {}
            posted = ts(v["posted"]) if v.get("posted") else None
            read_t = ts(last["t"]) if last.get("t") else None
            age_h = (read_t - posted) / 3600 if posted and read_t else None
            yt, series, form = [], None, []
            for b in v["blocks"]:
                bpath = f"runs/{slug}/{v['week']}/blocks/{b}.json"
                if (ROOT / bpath).exists():
                    form.append(json.loads((ROOT / bpath).read_text(encoding="utf-8")).get("form") or "—")
                hit = yt_by_block.get(bpath)
                if not hit:
                    continue
                vid, r = hit
                series = series or r.get("series")
                pub = ts(meta[vid]["published"])
                pts = series_of(vid, pub, csnaps)
                same = value_at(pts, pub + age_h * 3600) if age_h is not None else None
                yt.append(dict(id=vid, block=b, views=pts[-1][1] if len(pts) > 1 else 0, same_age=same))
            views = last.get("views")
            rows.append(dict(
                id=v["id"], cut=v["cut"], blocks=v["blocks"], form="+".join(form) or "—",
                series=series or week_series.get(f"runs/{slug}/{v['week']}") or "—",
                posted=posted, url=v.get("url"), age_h=age_h, reads=len(stats),
                **{k: last.get(k) for k in ("views", "likes", "comments", "shares", "saves", "avg_watch_s", "full_pct")},
                eng=(sum(last.get(k) or 0 for k in ("likes", "comments", "shares", "saves")) / views * 100) if views else None,
                yt=yt,
                yt_same_age=sum(x["same_age"] for x in yt) if yt and all(x["same_age"] is not None for x in yt) else None,
                curve=[(round((ts(x["t"]) - posted) / 3600, 2), x.get("views")) for x in stats if posted and x.get("views") is not None],
            ))
        acc = ch.get("account") or []
        last_acc = acc[-1] if acc else {}
        posted_rows = [r for r in rows if r["posted"]]
        out.append(dict(
            slug=slug, title=ch.get("title", slug), handle=ch.get("handle"), handle_note=ch.get("handle_note"),
            followers=last_acc.get("followers"), views_30d=last_acc.get("views_30d"), account_t=last_acc.get("t"),
            account=acc, goals=TIKTOK_GOALS, videos=rows, n_posted=len(posted_rows),
            total_views=sum(r["views"] or 0 for r in posted_rows),
        ))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--open", action="store_true", help="open the page in the browser")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # titles carry emoji; Windows console is cp1252
    snaps, meta, reg = load()
    for vid in autolink(meta, reg):
        print(f"linked {vid} ({meta[vid].get('title')}) -> {reg[vid].get('block') or reg[vid].get('episode')}")
    if not snaps:
        raise SystemExit("No snapshots yet. Run collect.py first.")
    chans = [build_channel(slug, snaps, meta, reg) for slug in dict.fromkeys(s["channel"] for s in snaps)]
    portfolio = build_portfolio(chans, json.loads((CONF / "channels.json").read_text(encoding="utf-8")))
    built = dt.datetime.now(SP).strftime("%Y-%m-%d %H:%M")
    html = (HERE / "template.html").read_text(encoding="utf-8")
    tiktok = build_tiktok(snaps, meta, reg)
    payload = json.dumps({"built": built, "channels": chans, "portfolio": portfolio, "tiktok": tiktok}, ensure_ascii=False).replace("</", "<\\/")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html.replace("/*__DATA__*/null", payload), encoding="utf-8")
    print(f"Wrote {OUT} ({len(chans)} channel(s), {sum(c['snap_count'] for c in chans)} snapshot(s))")
    if a.open:
        webbrowser.open(OUT.as_uri())


if __name__ == "__main__":
    main()
