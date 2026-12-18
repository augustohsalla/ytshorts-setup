---
name: tiktok
description: "Adapt the week's fact-checked blocks into TikTok posts for one of your channels: the reach cut (26-45 s, no YouTube 'related video' pill), the paid cut (61+ s, two blocks with depth lines), captions, post settings, cadence, review and monetization ladder. Use when asked to prepare, post, schedule or review TikTok videos. No new scripts or facts: only blocks that passed the fact-check gate."
---

# TikTok (distribution cut of the same blocks)

Reuse, don't re-create. TikTok is a second outlet for blocks that already passed the pipeline; it never gets its own scripts or facts.
Project rules from `CONTEXT.md` apply here: no spend, **nothing is posted without the owner's OK**, the owner does the login and sign-up, the
agent edits the rest in the browser.

## 1. Input
Only blocks with a `VERIFIED` verdict in `runs/<slug>/<week>/fact-check.json`. Never new scripts, never new facts.
A present-tense claim ("is banned") has a check date: past the in-force window, re-check before posting (see `fact-checker`).

## 2. Two cuts
| Cut | Length | Purpose | How |
|---|---|---|---|
| **A: reach** | 26-45 s | Algorithm test, followers | `shorts-production/engine/block.py render <block> --no-cta` (no YouTube related-video pill). |
| **B: paid** | 61-80 s | The creator-rewards program only pays original videos of **1 minute or more** | Block A with its depth lines checked (`--depth --no-loop`) + a paper sting + block B as a Short. |

A good pair = same subject or a clear contrast. Cut B: 1 to 2 a week. Cut A: the rest.

## 3. Caption
- Line 1: the hook, containing a phrase someone would **search** (topic, place name). TikTok reads speech, on-screen text and caption; hashtags matter little.
- One line of context, the source by name (no link: links are not clickable), and image credits. **CC BY credit is mandatory.**
- 3 to 5 hashtags in the channel's language (`#curiosities #yourchannel` + 1 or 2 about the subject).
- Same tense and no-bait rules as `shorts-captions`.

## 4. Post settings
- **AI-generated content: ON** (realistic synthetic voice).
- Cover = first frame. Comments, duet and stitch on. Series playlist when the profile allows it.
- **Personal** account (a business account loses the sound library and creator rewards).
- Sound: see section 8 (open test).

## 5. Publishing
- From a PC: TikTok Studio web (`tiktok.com/tiktokstudio/upload`), the owner logs in (QR). Schedule up to ~10 days ahead.
- API (Content Posting) only after the app audit; before that it posts private only.
- Cadence: **1 a day**; 2 a day only if views per video hold; cap 4. A fixed time slot, so results are comparable.
- Answer comments in the first hour. **Never delete** a weak video.

## 6. Review (every 10 videos)
- Rank by views, then average watch time and % watched to the end (TikTok Studio, by hand).
- Next 10: ~30% variations of the winners (same subject with another hook, or the winning hook in another pillar), ~70% new blocks.
- Study other creators' videos that beat their own average: copy the **pattern** (hook type, pace, theme), never the title or script.
- Results go to the channel's format scoreboard (`performance-review`).

## 7. Stop
A policy notice, a video marked "ineligible for recommendation", a label applied by TikTok, or a restriction: stop posting that day and review
(same rule as YouTube).

## 8. Open tests
- **Trending sound under the narration** (common on faceless videos, no proof it helps): A/B it before it becomes a rule. Half the videos with
  your own bed, half with a trending sound at low volume (added on TikTok only, never in the master).
- **TikTok Shop affiliate** (follower threshold varies by source): the owner decides on reaching it. If yes: only products tied to the video's
  fact, marked as advertising, at most 1 in 5 videos.

## 9. Never
A person or AI model pretending to be a real person selling a product; paid tools; copying another creator's hook or title; LIVE; another
network's watermark; a link in the caption.

## 10. Monetization ladder (check the numbers in TikTok Studio; they change)
1. ~1,000 followers: affiliate shop (if approved).
2. ~10k followers + ~100k views in 30 days + a cut B online: creator rewards.
