---
name: trend-scout
description: "Find the Shorts that are taking off right now in a channel's niche and turn them into a trend brief: what is spreading, why it works, which mechanic we can reuse, and which format (visual style, hook, length, pace, audio) to use for each topic so it has the best odds of going viral. Use when asked what's trending, what's hyped this week, which Shorts are blowing up in a niche, or as step 2 of shorts-pipeline."
---

# Trend scout

The goal is to find **mechanics** that are working right now (formats, topics,
hook types, questions people are asking), never videos to re-upload. The
output is a trend brief that `shorts-ideas` turns into original angles.

## Inputs
- Channel profile (`channels/<handle>.md`): niche, seed keywords, reference channels, region, language.
- Time window (default: last 3 days, and 7 days for slower niches).

## Sources (use what's available; see `references/sources.md`)
1. **YouTube Data API** via `scripts/trend_scout.py`. This needs `YT_API_KEY`. Search by seed keywords for Shorts from the last N days, ranked by views per hour and an outlier factor (views ÷ subscribers).
   `python scripts/trend_scout.py --keywords "<kw1>" "<kw2>" --region BR --lang pt --days 3 --out runs/<handle>/<date>/raw-trends.md --thumbs runs/<handle>/<date>/thumbs`
   (`--thumbs` saves the thumbnail of each result so you can see the visual format; it costs no quota.)
2. **Reference channels' outliers.** Look for videos with 3 to 4x the channel's usual views (method in `shorts-ideas/references/mining.md`).
3. **Manual / browser.** The YouTube Shorts feed on a fresh profile for the niche, YouTube search autocomplete, Google Trends, TikTok Creative Center, and Reddit for the niche. Trends often appear on TikTok 2 to 7 days before they peak on Shorts.
4. **User-supplied links.** The owner may drop links directly. Treat them as top-priority candidates.

## Steps
1. Pull candidates (aim for 30 to 50). Remove duplicates.
2. Filter: drop anything that breaks the channel's red lines, is news you can't verify, or is already fading (views per hour dropping and older than 7 days).
3. For the top 10 to 15, **watch or read them** (title, first 3 seconds, structure, comments) and fill in one row each in `assets/trend-brief.md`:
   - **Mechanic:** the reusable part (e.g. "ranking 5 X from worst to best", "myth → test on camera", "POV reaction to a sound").
   - **Why it's spreading:** hook archetype, emotion, a question it answers, the loop, a trending sound.
   - **Our angle space:** how it could fit the channel's themes and signature format.
   - **Shelf life:** a spike of days, a wave of weeks, or evergreen.
4. Group candidates into 3 to 6 **trends** (one mechanic or topic each) and rank them by fit × momentum × how easy it is to make an original version.
5. **Format pick, per trend.** Follow `references/format-playbook.md`: open the thumbnails of the top Shorts for that topic, tag their format codes, count what wins, check the channel's Format scoreboard, and pick one format from the channel's format palette (visual code + hook type + length + cut pace + audio), with a confidence and a reason. Mark about 30% of picks as `test`.
6. Save `runs/<handle>/<date>/trend-brief.md`. Downstream, shorts-writer and shorts-production must follow the format pick unless they write down why not.

## Theme mode (weekly, default for the long-form flow)
Pick **one theme for the week** instead of daily trends: an evergreen topic with momentum that can hold 12 to 20 facts (e.g. "strange laws of small towns", "animals that look made up"). Use the same data (search + thumbnails + outliers), but rank themes by: momentum over 2+ weeks, how many verifiable facts it holds, fit with the channel's pillars and format palette, and how well it works as both a long video and 30 to 45 s blocks. Write it to `runs/<slug>/<week>/theme-brief.md` with 2 backup themes. A very hot daily trend can still go out as a one-off Short.
**Sequels first:** before searching, check the channel's last episodes. A theme that beat the channel median earns a follow-up episode (e.g. "leis estranhas do Sudeste" → "... do Nordeste") as one of the candidates, ranked by the same criteria.

## Thumbnail mode (monthly, or when long-video CTR drops)
Model which long-video thumbnail layout is working now. Run `trend_scout.py --long` with `--thumbs`, tag the
thumbs with the layout codes (GRID / HERO / NUMBER / SPLIT / OTHER), and re-weight
`channels/<slug>-thumbs.json`. `thumb.py` picks each episode's layout from those weights. Full method: `references/thumb-playbook.md`.

## Rules
- Record the source URL for every trend. It's for reference and for originality-guard, not for downloading.
- Never plan to download, re-upload, crop, or re-narrate another creator's video. Studying it is fine, reusing the footage is not.
- Numbers from the API are proxies. Say so, and don't overfit to one viral video. A mechanic that works across 3 or more channels is a trend, and one video is a data point.
