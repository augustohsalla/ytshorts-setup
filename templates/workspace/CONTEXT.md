---
# Settings the skills read first. Edit these, then the rules below. (Which are enforced by code vs by instructions: docs/configuration.md)
project: my-shorts-setup
owner: "your name"                      # the human who approves everything outward-facing
language_primary: en                    # language of the main channel(s); one main language per channel
languages: [en]                         # extra languages go in titles/descriptions/subtitles first, separate channels later
timezone: UTC
google_account: "dedicated-project-account@example.com"   # a dedicated account, never a personal one; keep out of public docs
gcp_project: "your-gcp-project-id"      # confirm before touching Google Cloud
platforms: [youtube]                    # youtube | tiktok
strategy: shorts-first                  # long-first | shorts-first (see skills/shorts-pipeline)
publish_policy: owner-approves-then-schedule   # never publish directly; long videos scheduled >= 24 h ahead (minimum 3 h)
voice_engine: edge                      # edge (free) | pandora-local | chatterbox | elevenlabs (paid, needs budget approval)
budget: {monthly_usd: 0, approved_exceptions: []}   # "no spend while testing"; list every approved exception with its date
metrics: on-demand                      # only when the owner asks
render: {jobs: 2, priority: low}        # the owner may be using the machine
fact_check: {min_sources: 2, primary_if_exists: true, in_force_max_days: 14}
variety: {max_same_open_or_close_per_12: 3}
---
# Project context (rules in force, short version)

Read this before any task. Only rules and decisions in force. Reasons and history: `knowledge/decision-log.md` (read only when you need the why).

## Goal
<One sentence: e.g. "Several faceless YouTube channels with original, fact-checked content, monetizing as soon as possible." Say the cadence:
e.g. one long video a week made of 12 to 20 blocks, each block also a daily Short.>

## Fixed rules
- Use only the dedicated account in `google_account`. Never a personal account. Never expose `.env` or keys: scripts read them, nobody prints them.
- **No spending** while testing. Exceptions are only those listed in `budget.approved_exceptions`.
- **Never publish anything** (video, post, comment) without the owner's approval. Always *schedule*, never publish directly.
- Confirm the account and project before touching Google Cloud.
- Answer in the owner's language. Time zone in `timezone`.
- The owner's face never appears. Licensed third-party footage may (see `brand/footage/README.md`).

## Channels
<One block per channel: slug, handle, language, status (draft | warming-up | active | paused), format, series/pillars. Profiles live in `channels/<slug>.md`.>
- **No new channel until the current format is proven**, then multiply through the launch gate (`skills/channel-creator/references/portfolio-strategy.md`).

## Pipeline
trend-scout → shorts-ideas → originality-guard → fact-checker → shorts-hooks → shorts-writer → shorts-captions → fact-checker → shorts-production → performance-review.
Orchestration: shorts-pipeline.
- **Fact check is mandatory before voice and render:** ≥ 2 independent sources, ≥ 1 primary when one exists; VERIFIED / FIX / DROP with URLs
  (they become the pinned comment). The checker is a different model or thread from the writer. Translations are checked too.
- Voice per `voice_engine`. Cache every voice line by text; narrate a long video once and reuse its audio in the Shorts.
- API quota: about 6 API uploads/day on the default quota; uploading by hand in Studio costs no quota.
- Metrics only when asked. Renders with `--jobs 2` and low priority.

## Anti-demonetization (inauthentic-content) rules
- Never invent a fact, event, news item or emotion; this includes titles and thumbnails.
- No health, finance, legal or political advice (YMYL) by an AI voice or avatar.
- Teach **and** opine: every long video has the channel's own opinion (a line per block and in the close).
- Vary: thumbnail, title structure, script and editing change every week. **A repeated frame is fine; repeated content is not.** For Shorts the bar is higher.
- Batch variety: at most `variety.max_same_open_or_close_per_12` of 12 blocks with the same opening or closing.
- Never lazy editing (a few still images with a voice over).
- Evasion (anti-detect browsers, proxies, hidden accounts) is rejected: the protection is to have no channel fall (launch gate, pause the risky one early).

## Shorts standard (defaults; tune with your own retention data)
See `knowledge/shorts-standard.md`.

## Open decisions
- <list what is undecided so agents ask instead of assuming>
