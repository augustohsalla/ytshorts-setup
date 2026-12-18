# Thumbnail playbook (long videos)

Project decision:
- Every long video gets its own thumbnail. It is a random composition (seeded per episode) of the
  title and **real frames from the video's own blocks**.
- The trend-scout models which layout is working now, and that sets the odds of each layout.

Tool: `<skills>/shorts-production/engine/thumb.py runs/<slug>/<week>/episode.json`. It writes a 3840x2160 JPEG
(≤ 2 MB) plus a 1920x1080 copy, and records the pick in `episode.json` → `thumb.used`.

## Layouts (faceless only: the channels never show a real face)
| Code | What it is | Seen in the scout pull as |
|---|---|---|
| GRID | 4 or 6 tiles of block frames, a short label on each, optional text banner across the middle | "Gatos que nasceram com aparência mutante" (7.7k views/h), "25 cosas que no sabías" (8 to 9k/h) |
| HERO | One strong frame big and framed, blurred copy behind, 2-line punch text (white + yellow) on the left | The pattern of big faceless curiosity channels (1 to 3M views): a punch line over one strong frame ("IT CAME BACK!") |
| NUMBER | Giant number (the chapter count) + one line, hero frame on the right | "50 SECRETOS", "65 DATOS", "35" |
| SPLIT | Two frames side by side with a slanted accent divider, a label on each, title on top | "antes / depois", "internet / realidade", "7°C vs 56°C" |

**Common to all of them:**
- 4 words at most.
- Condensed heavy type (Anton), white plus yellow or orange, a thick black outline.
- One focal point, saturated colour.
- The small "A" mark in the top-right corner (the series frame).

**Callout** (red circle or arrow on a detail) appears in about 1 in 4 winners. thumb.py only draws it
when `thumb.callout` gives the exact point, set by someone who has seen the frame. It is never placed
at random, because a circle on nothing is a misleading thumbnail (CONTEXT "Regras anti-desmonetização").

## How the pick works
1. **Weights:** `channels/<slug>-thumbs.json` → `weights` (for example GRID 0.35, HERO 0.30, NUMBER 0.20, SPLIT 0.15).
2. **Never the same layout as the previous episode** (series, not template).
3. **Seeded random choices:** accent colour, rotation, 4 or 6 tiles, banner or not, divider direction.
   The seed is the hash of channel + week, so the same episode always gives the same thumb, and `--seed` gives a new roll.
4. **References:**
   - By default, the frames come from the strongest chapters.
   - The tool picks the most colourful and least text-heavy frame from 5 points of each block.
   - `chapters[].thumb_at` (0 to 1) pins a frame.
   - `chapters[].thumb_label` sets a short tile label.
   - `thumb.refs` sets which chapters are used.
5. **Overrides:** `thumb.layout` or `--layout` forces a layout, for example to A/B test a second thumb in Studio's "Test & compare".

## Thumbnail mode of the trend-scout (monthly, or when CTR drops)
1. `python scripts/trend_scout.py --long --keywords <the channel's niche words> --region <BR> --lang <pt> --days 30 --top 40 --out research/thumb-pull-<date>/long-<niche>.json --thumbs research/thumb-pull-<date>/thumbs`
   - Cost: about 100 quota units per keyword.
   - It downloads only the thumbnail images, never the videos.
2. Make a contact sheet of the thumbs, numbered, and look at it.
3. Tag each one with a layout code. Use OTHER for patterns we can't make, such as a real face or a vlog.
   For the faceless ones, note views per hour and the outlier factor.
4. Re-weight each layout by its share of the top half by views per hour among the faceless ones,
   blended 50/50 with the channel's own CTR per layout from performance-review once there are at least 3 episodes per layout.
5. Write the evidence to `research/thumb-patterns-<date>.md` and update `channels/<slug>-thumbs.json` (date + source).
6. If a new faceless pattern wins 3 or more times, add it as a new layout in thumb.py.

The downloaded thumbnails are other channels' work: they are references for tagging only, and they are never committed or reused.
