---
name: shorts-production
description: "Turn an approved Short script into everything needed to produce and post it: shot list, asset sourcing with licences, voiceover and edit specs, a choice of video-generation tool, and the upload package (title, description, tags, AI disclosure, posting slot). Use after originality-guard passes, or when asked to produce, edit, package, or schedule a Short."
---

# Shorts production

## Inputs
The script (shorts-writer template), the copy (shorts-captions), the channel profile, and a PASS from originality-guard.

For PANDORA previews, visual variants, or channel style reviews, use [pandora-direcao](../pandora-direcao/SKILL.md) to compare styles against the channel HUD and score script and aesthetics separately.
For `tools/colagem/`, apply that skill before writing `direcao.json` and use its [review form](../pandora-direcao/scripts/revisao.py) alongside the 16-frame sheet after rendering. Keep the two scores and pending checks with the preview.

## Steps
1. **Pick the production route.** Consult `references/video-tools.md` (the
   comparison of video-generation tools), then pick based on the Short's format
   and the channel's signature format: live action, screen recording,
   animated explainer, motion graphics, or AI-generated visuals. Write down why.
2. **Shot list.** For each beat in the script, give the timestamp, the visual,
   the on-screen text, the VO line and the sound cue. The first frame must carry
   the hook visually.
3. **Assets.** List every asset with its source and licence (our own footage,
   stock with its licence, AI-generated with the tool named, or YouTube Audio
   Library). Never source from the trend video itself.
4. **Voice.** Owner's voice, a hired voice, or TTS. TTS with a realistic human voice means AI disclosure is ON.
5. **Edit spec.** 9:16 at 1080x1920. Length from the script (default 30 to 45s).
   Captions burned in, inside the safe zone. No intro or logo sting. The ending
   loops back to the opening. Use the channel's fonts and colours from the profile. Burn in the shared "A" studio mark at top-left next to the channel tag (`brand/README.md`).
6. **Upload package.** Fill in `assets/upload-package.md`.
7. **Schedule.** Pick a slot from the profile's posting times, spaced at least 3
   hours from the channel's other Shorts unless the profile says otherwise.

## Long video and other cuts (weekly flow)
- **Render per block, twice:** 9:16 (the Short) and 16:9 (the long video), from the same assets and voice.
  **Generic generator:** each block is a data file (`runs/<slug>/<week>/blocks/<id>.json`). `engine/block.py` turns it into the Short (`render`) and the 16:9 block (`render --wide`), after `check` passes the rules.
  - A new Short is a new spec, never new render code.
  - A missing visual is added once to the scene library.
  - Format and scenes: `references/block-spec.md`.
- **Spine kit:** opening, cards, vignettes, backgrounds and end screen are rendered **once per channel** and reused (`references/spine-kit.md`). Per video only the voice lines and card texts are new; pick the preset (lean / standard / full).
- **Plan and check the spine first:** `python scripts/episode.py plan --channel <slug> --week <YYYY-Www> --hub <MAP|TIMELINE|SCALE|BOARD> > runs/<slug>/<week>/episode.json`, fill it in (texts from `shorts-writer`, sources from the fact check), then `python scripts/episode.py check <file> --description` must show 0 errors before any voice or render. It checks length, chapter count, order, bridge variety, re-hooks, YouTube chapter rules and repeated sentences against the channel's last 4 videos, and prints the chapters and description. Rules: `<skills>/shorts-writer/assets/longform-block-template.md`.
- **Assemble** the long video from `episode.json`: cold open (block 1) + promise + title card + [card + block + bridge (+ re-hook)] x N + recap + prompt + next + end screen, joined with ffmpeg (same codec settings, so it's a join, not a re-render).
  Tool: `python engine/assemble.py runs/<slug>/<week>/episode.json`. It runs `episode.py check` first and refuses on errors.
  - Voice: it voices the spine lines with Edge TTS, using the same voice as the Shorts and caching by text.
  - Spine pieces: kit loops + big captions (libass), and cards, title and re-hooks from `kit.py` (seconds each).
  - Join and master: it joins everything and masters the audio at -14 LUFS.
  - Outputs: `<out>.chapters.txt` and `<out>.description.txt` with the real timestamps.
  - Speed: about 1 min of work per 2 min of video. Each chapter needs `wide_file` (the block in 16:9).
- **Fix = one block.** Re-voice and re-render only the block with the error, then re-join.
- **TikTok cut (optional, not published while we're YouTube-only):** 60 to 180 s, 9:16, from 2 to 4 blocks of the week with a short bridge. Master without any platform watermark; AI label on. Store it next to the week's files.
- **Loudness:** master at about -14 LUFS for every version.
- **Thumbnail for the long video:** `python engine/thumb.py runs/<slug>/<week>/episode.json`.
  - It builds a seeded random composition of `thumb.text` (at most 4 words) and real frames from the episode's blocks.
  - The layout is weighted by `channels/<slug>-thumbs.json`, which the trend-scout's thumbnail mode updates, and is never the previous episode's layout.
  - It writes 3840×2160 + 1920×1080 files. `--seed` gives a new roll, and `--layout` forces one, for example for Studio's "Test & compare".
  - Patterns: `<skills>/trend-scout/references/thumb-playbook.md`.
  - Render at 3840×2160 (YouTube reportedly accepts 4K thumbnails now; fall back to 1920×1080 if Studio refuses). It's shown large on TVs, so use few words, big type and one clear subject. Change the layout week to week; keep only the series mark constant.

## Uploading
- Default: the user uploads in YouTube Studio (or the YouTube app) from the package, following `references/manual-upload.md` step by step. This uses no API quota.
- Later: API upload through `videos.insert`, with one OAuth login per channel.
  An unverified Google Cloud project uploads videos as private until it passes a
  YouTube API audit, so the API route needs that audit first.
- Never publish without the user's go-ahead for that batch.
