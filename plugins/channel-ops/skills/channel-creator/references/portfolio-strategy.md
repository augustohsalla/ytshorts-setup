# Portfolio strategy: how many channels, how many Shorts

Goal: grow the number of channels and Shorts as fast as the results allow, without
looking like a content farm to YouTube. Growth is earned. Each step up is unlocked by
data, not by the calendar.

## 0. Weekly cycle (project decision, see knowledge/decision-log.md; overrides sections 1 and 2 where they differ)
Each channel produces **one long video a week (8 to 12 min, 16:9)** built from 12 to 20 blocks, and every block is also a Short. Publishing: the long video first, then 1 Short a day (raise to 2 a day once the ladder in section 2 allows it; the week's blocks are the pool). YouTube only for now; TikTok can be evaluated at any time, and the long video can yield a 1 to 3 min TikTok cut.
Why: the YPP bar from 1 Feb 2027 is 20M Shorts views in 90 days **or 8,000 long-form watch hours in 12 months**; the second is far more reachable for a new channel (research/monetizacao-multiplataforma-2026-12.md).

## 1. Produced is not the same as published
Each day the Producer makes a **pool** of Shorts per channel. The channel publishes
only its current **tier** (section 2). The rest are spares:
- **Trend-dated** Shorts (news, a viral moment) expire after 48 h. Publish them or delete them.
- **Evergreen** Shorts (a fact that stays true) go to the channel's **bank**, capped at 5. The bank covers bad days (the GPU is busy, a Short fails review, the owner is away).
- Pool size = tier + 1 (minimum 3). The Reviewer and the owner pick the best ones. Making more than we post is how quality goes up.

## 2. Cadence ladder (per channel)
| Tier | Shorts/day | Unlocks when | Falls back when |
|---|---|---|---|
| 0 Warm-up | 1 to 2 (one theme) | Channel created | n/a |
| 1 | 2 | 14 days in warm-up, ≥20 Shorts, "viewed vs swiped away" ≥ 60% on the median Short | Median views per Short drop 30% for 7 days |
| 2 | 3 | 14 days at tier 1 and median views per Short still flat or rising | Same |
| 3 | 4 to 5 (cap) | 14 days at tier 2, still rising, zero policy warnings | Same, or any policy warning (go back to tier 1) |

Raise the cadence only while views per Short hold up. If posting more makes each Short
weaker, the channel is past what its audience wants. Space the slots at least 3 h apart.

## 3. Portfolio growth (this is the "exponential" part)
Channels are bets. Launch them small, keep the winners, close the losers, and launch
faster when more bets are paying off.

**Launch gate.** A new channel is created only if all of these are true:
1. **Signal.** The niche shows momentum in the weekly explorer report for ≥2 weeks running, or a cluster of trends that fits none of our channels showed up ≥3 times in 3 weeks (the "unrouted trends" backlog, section 4).
2. **Distinct.** A different audience from our existing channels (language, country or topic), and a signature format with an original element (see `channel-profile`).
3. **Capacity.** GPU time, API quota (section 5) and the owner's review time can cover tier 0 for one more channel.
4. **Pace.** No more than 2 channels in warm-up at the same time.

**Launch rate.**
- Start: at most 1 new channel every 14 days.
- When ≥50% of the live channels are **growing** (section 3, day-30 review): up to 2 every 14 days.
- When ≥75% are growing and at least one is monetized: up to 4 every 14 days.
- When <30% are growing: stop launching and fix the existing ones first.

**Day-30 review (per channel).**
- **Growing:** median views per Short going up week over week, subscribers going up. Keep, climb the ladder.
- **Flat:** change the format once (hook style, look, voice, or length) and give it 30 more days.
- **Dead:** flat after the pivot, or under 500 views per Short after 60 days. Pause it (stop posting; don't delete the channel) and give its slot to a new bet.
- **Policy warning (any time, not only on day 30):** limited ads on several videos, a label or notice applied by YouTube, a reused/inauthentic-content notice, or a strike. Pause new uploads on that channel the same day and review it before posting again. All our channels share one AdSense account, and a demonetized channel can drag down the others. Opening new channels (including per-language ones) also waits until the warning is resolved.

**Cheapest new channels: a winning format in a new language.** When a format works
(for example a pt-BR curiosity channel), the next bet is the same format for a new
audience (an English or Spanish curiosity channel). The research, script and visuals
are made for that audience, never a copy of the pt-BR Shorts with a translated voice.

## 4. Routing trends to channels
The Trend Scout runs once a day for all channels. Each trend is scored against every channel:
- **Fit:** matches one of the channel's content themes and none of its red lines.
- **Freshness:** news trends need same-day production; evergreen ones can wait.
- **Uniqueness:** no other channel of ours takes the same trend in the same language.

Each channel gets its top N trends, where N is its pool size. A trend that fits **no**
channel goes to `research/unrouted-trends.md` with the date. That file is the
evidence the launch gate uses (section 3, rule 1).

Channels stay broad enough to absorb trends ("curiosidades", not "curiosidades
about frogs"). A narrow niche runs out of trends; a broad niche with a clear format
keeps getting them.

## 5. Bottlenecks to plan around
| Limit | Number (check before relying on it) | What it means |
|---|---|---|
| YouTube Data API quota | 10,000 units/day per GCP project. `videos.insert` is about 1,600 units, `search.list` 100 | **About 6 API uploads a day** in total on the default quota, minus the Trend Scout's searches. Beyond that, ask Google for more quota (free, needs a compliance form). Uploading by hand in Studio uses no quota. Never create extra GCP projects to dodge the quota: that breaks Google's terms. |
| Approval (the owner) | About 30 s per Short | 30 Shorts/day is about 15 min/day |
| GPU | 1 voice or render job at a time | Render time × Shorts/day must fit before the first slot |
| Edge TTS | Free, unofficial | Can stop working; Chatterbox is the plan B |

## 6. Starting plan (Dec 2026)
- Channels: the 3 drafted ones, created one at a time, about 1 week apart. The strongest bet first.
- Pool: 3 Shorts/day per live channel. Publish tier 0 (1 a day, 2 once the pipeline is stable). Spares go to the bank or are deleted.
- First explorer-driven channel: not before the day-30 review of the first channel.

## Why not one channel per trend, or post 3+ a day from day one
- YouTube's inauthentic-content policy is judged per channel and targets templated, high-volume uploads. In the Jan 2026 enforcement wave, the channels removed combined synthetic voice, templates and very high upload rates. A new channel with no history posting a lot looks exactly like that.
- The Shorts feed needs a steady, consistent channel to learn who its audience is. A new channel for each trend starts from zero every time.
- Posting 3 a day isn't banned. We get there in about 4 weeks if the numbers back it up.
