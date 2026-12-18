---
name: metrics-dashboard
description: "Collect public YouTube channel stats into local snapshots, build a static HTML dashboard, read Studio-only metrics (retention, 'stayed to watch', traffic sources) through the owner's logged-in browser, and write a per-Short scoreboard with a cadence recommendation. Use only when the owner asks to update or review metrics ('update', 'refresh the numbers', 'how did the Shorts do'), or when performance-review needs data."
---

# Metrics dashboard (local, on demand)

Metrics are collected **only when the owner asks**; there is no daily job by default (`CONTEXT.md` → `metrics: on-demand`). Everything is local: a static
HTML page, no server, no publishing. `dashboard/` (data and the generated page) is meant to stay out of git.

## Data in three layers
| Layer | Source | Gives | Needs |
|---|---|---|---|
| 1. Public | YouTube Data API v3 (`channels.list`, `playlistItems.list`, `videos.list`), `YT_API_KEY` in `.env` | subscribers, views; per video: views, likes, comments, duration, date | a free API key (about 3 quota units per round) |
| 2. Private | YouTube Analytics API (OAuth) | watch hours (the monetization bar), average view duration, subs gained, device (TV share), traffic sources | an OAuth client + the owner's consent (not implemented here) |
| 3. Studio read | the Studio UI, read through the owner's logged-in browser, read-only | impressions, thumbnail CTR, "stayed to watch" vs swiped away, retention, traffic origin | the owner logged in; fragile by nature (depends on UI text), replaced by layer 2 |

## Setup (in your workspace)
```
mkdir -p dashboard
cp <skills>/metrics-dashboard/channels.example.json dashboard/channels.json    # slug -> channel ID (UC...), one line per channel
cp <skills>/metrics-dashboard/videos.example.json   dashboard/videos.json      # video ID -> block/episode (new videos are added automatically when titles match)
export YTS_TZ_OFFSET_HOURS=-3      # your UTC offset, for dates
```

## Commands (run from the workspace root)
```
python <skills>/metrics-dashboard/collect.py [--channel <slug>]      # one snapshot per channel -> dashboard/data/snapshots.jsonl
python <skills>/metrics-dashboard/build.py [--open]                  # snapshots + videos.json -> dashboard/index.html
python <skills>/metrics-dashboard/report.py --channel <slug>         # per-Short scoreboard + recommendation -> dashboard/reports/<date>.md
python <skills>/metrics-dashboard/studio_ingest.py <studio-read.json> # store a Studio read (layer 3)
python <skills>/metrics-dashboard/tiktok.py list                     # TikTok metrics kept by hand in dashboard/tiktok.json
```
- Snapshots, not just totals: the API gives cumulative totals only; keeping one snapshot per round gives views per hour/day and the first-48 h curve.
  Views between snapshots are interpolated from 0 at publish time (marked `~` in reports).
- Layer 3: `studio_read.js` loads each video's Studio analytics pages in hidden frames from a browser tab where the owner is logged in, and returns the
  numbers. The agent never asks for credentials; the owner logs in.

## What the report decides
- Per Short: views at 1 h / 24 h / 48 h, % "stayed to watch", average retention, origin, form, hook type, a one-line reading.
- Cadence rule: move up a tier only when the median of the last 3 Shorts is ≥ 500 views/48 h **and** ≥ 45% stayed to watch (tune in the channel profile).
- Always show the sample size; below 5 videos medians carry a warning (`performance-review` needs ≥ 5 Shorts before drawing conclusions).

## Honest limits
Public stats only until layer 2/3 are wired; small samples are noisy; a bad week is not a verdict on the format.
