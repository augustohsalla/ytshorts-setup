---
name: shorts-pipeline
description: "Run the weekly production cycle for one YouTube channel: pick the week's theme, research and fact-check 12 to 20 facts, script them as self-contained blocks, render a Short (9:16) per block plus an assembled long video (8 to 12 min, 16:9), and prepare the upload packages. Use when asked to make this week's videos for a channel, run the pipeline, produce a long video or a batch of Shorts for a channel."
---

# Shorts pipeline (weekly cycle, one channel per run)

The orchestrator. It owns the order of the steps and the gates between them; every step is done by another skill.
Run it for **one channel per run**. Never reuse one channel's script on another.

## Conventions
- Workspace paths (`channels/`, `runs/`, `brand/`, `CONTEXT.md`) are relative to the project root. Run scripts from there.
- `<skills>` is the folder where these skills are installed.
- Rules in force live in `CONTEXT.md` (created by `scripts/init_workspace.py`). Keys this skill reads:
  `strategy` (`long-first` | `shorts-first`), `platforms`, `languages`, `publish_policy`, `voice_engine`, `budget`.

## Strategy mode (CONTEXT.md → `strategy`)
Both modes use the same blocks; they differ in what is published first.
- **`long-first`** (the original plan): the long video goes out first. It builds watch hours toward the monetization bar and
  earns more per view; the Shorts cut from it grow the channel and point back to it.
- **`shorts-first`** (the later decision in the reference deployment, see `knowledge/decision-log.md` D21): mature the Shorts model
  first (structure, retention rules, kit). The long video is *assembled from the finished Shorts* plus transitions, bridges,
  chapters and an ending, reusing the narration already paid for. Never plan a long-first run in this mode.

Platform scope (YouTube only, or also TikTok) comes from `platforms`. The TikTok cut is prepared here (step 12), never published.

## Inputs
- Channel slug (required). Profile in `channels/<slug>.md`. If it is missing, run `channel-creator` first.
- Optional: a theme the owner picked, or links.

## Token budget
Steps 3 and 6 to 8 load `references/week-brief.md` + the channel profile + the topic template, not the references of
shorts-ideas, shorts-hooks, shorts-writer or shorts-captions. Open one of those only for a named question. Hooks: 2 per block
(recommended + backup), not 6 to 10. Fact-check, render and upload steps stay as they are.

## Weekly flow
1. **Load the profile.** Read `channels/<slug>.md` completely: voice, format palette, default patterns, red lines, format scoreboard, learnings.
2. **Theme of the week.** If a checked topic bank exists (`runs/<slug>/week<N>-pautas.md` + its fact-check), use it and skip steps 2 to 5 for those
   facts. Otherwise run `trend-scout` in theme mode: one evergreen theme with momentum that fits the channel. A very hot daily trend can still
   become a one-off Short, as an exception.
3. **Facts.** `shorts-ideas`: 12 to 20 facts for the theme, each tied to a topic type and a format from the palette.
4. **Gate 1: `originality-guard` (angle check)** on every fact.
5. **Gate 2a: fact pre-check.** `fact-checker` (Mode 1) on the fact list, in a *different model or thread* from the writer. Facts without
   2 independent reliable sources are dropped now, before anyone writes a script for them. Output: `runs/<slug>/<week>/fact-check.md`.
6. **Hooks.** 2 per block (`references/week-brief.md`); every block opens with its own hook because it is also a Short. Then
   `originality-guard/scripts/batch_variety.py` on the batch.
7. **Script.** `shorts-writer`: blocks of 30 to 45 s from the channel's default pattern, plus (for the long video) the spine
   (`shorts-writer/assets/longform-block-template.md`). Each block is a **block spec** (`runs/<slug>/<week>/blocks/<id>.json`),
   not prose; `shorts-production/engine/block.py check` must pass.
8. **Copy.** `shorts-captions`: long-video title and description (chapters, sources), and each Short's title, description, pinned comment.
9. **Gate 2b: script fact check (mandatory, before any voice or render).** `fact-checker` Mode 1 on the final script, on-screen text, titles,
   hooks and spine. Per block: VERIFIED / FIX / DROP. The writer applies FIX lines; the checker re-checks only the changed lines. DROP
   blocks leave the week. The verdict is **recorded** with `fact-checker/scripts/fact_record.py`, and the render refuses any block that is not
   VERIFIED or whose text changed after the check (hash). `fact_record.py status runs/<slug>/<week>` shows the gate for the week.
10. **Translations** (only for languages in CONTEXT.md → `languages`). Translate verified blocks, adapt wording, never add or strengthen a
    fact. `fact-checker` Mode 2 on each language; only VERIFIED translations go to voice.
11. **Gate 3: `originality-guard` (final check)** on every Short and the long video, in every language.
12. **Production.** `shorts-production`: voice per block, render each block in 9:16 (and 16:9 for the long video), assemble the long video,
    optionally a TikTok cut (`tiktok` skill). Voice and spend rules: `elevenlabs-voice`.
13. **Review + approval.** The owner reviews **block by block before assembly** (a published long video cannot have its file replaced),
    then the assembled long video. Never schedule a long video before the owner has watched the final file.
14. **Publish plan** (after approval only; always *schedule*, never publish directly; long videos ≥ 24 h ahead, minimum 3 h).
    - `long-first`: long video first, then 1 Short a day, each with the long video as its "related video".
    - `shorts-first`: 1 Short a day; the long video is assembled from the published Shorts when enough exist.
    The long video goes into the channel's series playlist; its end screen and closing line point to the previous episode or the playlist.
    After each Short goes live, `post-publish-comments` posts and pins the sources comment.
15. **Report.** `runs/<slug>/<week>/README.md`: theme, blocks, source status, files, publish calendar, what the owner must do.

## Rules
- Uploading and publishing are the owner's call. Prepare packages; never publish unless the owner says so for that batch.
- A fix inside a block = re-voice and re-render that block only, then re-join. Never re-render the whole week for one error.
- Nothing gets a voice or a render before its block is VERIFIED (steps 5 and 9), and each translation is VERIFIED in Mode 2 (step 10).
- A block changed after the check (new line, new number, new title) goes back to `fact-checker` for those lines.
- Be honest: present everything as a bet with better odds, never a guaranteed viral video.
- **Write for the TV.** Much of the long-video audience half-listens on a TV. The narration carries every fact alone; on-screen text only
  supports it and must be readable from a sofa.
- **Series, not template.** Keep the series name and episode frame; change title structure, thumbnail, script structure and editing every week
  (`knowledge/anti-inauthentic-rules.md`).
- Local compute etiquette: renders with `--jobs 2` and low priority; one voice or render job at a time.
