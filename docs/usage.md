# Usage playbooks

Each playbook is a short prompt you give your agent. Replace `<ch>` with your channel slug. The agent loads the matching skill from its description. Every playbook ends at **your approval**; nothing publishes itself.

## 1. A new channel
1. *"Run channel-creator for the niche '<niche>' in <language>."* → a package: names, checked @handle, description, art brief, upload defaults, pillars, cadence, a manual setup guide.
2. *"Run channel-reviewer on that package."* (in a fresh session) → PASS / FIX / BLOCK.
3. You create the channel by hand (the API cannot), then *"Run channel-profile for <ch>."*
4. Respect the launch gate: no second channel until the first format meets your bar (`knowledge/decision-log.md` D09).

## 2. This week's Shorts (the pipeline)
*"Run shorts-pipeline for <ch>, strategy shorts-first."* It does, with gates:
`trend-scout` → `shorts-ideas` → **gate 1** `originality-guard` → **gate 2a** `fact-checker` → `shorts-hooks` → `shorts-writer` → `shorts-captions` → `script-critic` → **gate 2b** `fact-checker` (mandatory before voice/render) → `batch_variety` → `shorts-production` (render) → upload package → **you approve** → schedule.

Run a single step on its own by naming the skill.

## 3. One idea to one Short
*"I want a Short about <idea> for <ch>."* → `shorts-writer` (script as a block spec) → `fact-checker` → `block.py check` → render stills → you look → full render.

## 4. Is this script good?
In a **fresh session or another agent**: *"Run script-critic on runs/<ch>/<week>/blocks/<id>.json."* → scores, verdict, lines to change. Apply fixes, run again.

## 5. Which style fits this script?
*"Run style-compare on <id> with collage and doodle."* → contact sheet, scores, winner. No new voice cost.

## 6. Check facts only
*"Fact-check runs/<ch>/<week>/blocks/*.json."* → a record per block in `fact-check.json` with sources. Then `block.py check` tells you what may render.

## 7. After posting
- *"Run performance-review for <ch>"* 48–72 h after posting (VVSA, average percentage viewed, what to repeat/avoid) → learnings go into the channel profile.
- *"Update the metrics."* → `metrics-dashboard` collects and builds the local dashboard. Only when you ask.
- *"Check pinned comments."* → `post-publish-comments` finds live videos without the sources comment; it posts only text you approved.

## 8. TikTok
*"Prepare TikTok posts for this week's blocks."* → the 26–45 s reach cut (`--no-cta`) and the 61+ s cut, captions and settings. Posting needs a person at the keyboard; you approve each post.

## 9. A flagged video or channel
*"Build the evidence dossier for <video id>."* → human-work timeline, sources, licences, voice ledger, and a contestation draft. See `knowledge/anti-inauthentic-rules.md`.

## 10. Two agents on one repo
Install `agent-handoff`; the backup agent writes `runs/_handoff/<agent>-<date>.md`; the main agent's session start shows it. Stage only your own files.

## Habits that pay
- Look at rendered stills before a full render.
- Keep one scoreboard per channel and change one variable per week.
- Re-read `CONTEXT.md` when an agent behaves oddly: it is the first thing every skill reads.
