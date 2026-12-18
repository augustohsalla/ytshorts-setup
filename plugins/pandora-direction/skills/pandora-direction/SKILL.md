---
name: pandora-direction
description: "Choose and test visual styles from PANDORA (a local video studio, installed separately) for Shorts and long videos, keep each channel's identity, score script and aesthetics separately from 0 to 10, and fold prior feedback into the next direction. Use when directing, reviewing or re-reading a preview made with PANDORA or with the local collage kit."
---

# Adaptive direction for a local studio (PANDORA integration)

An *integration* skill: it only applies if you use [PANDORA](https://github.com/Suaviiiii/PANDORA-Studio) (a free local studio) or the
`collage-kit/` shipped with this skill. PANDORA is **not** included in this repository; install it yourself and respect its licence.
Experimental: written against PANDORA 1.0.9 (free edition).

Read the channel profile (`channels/`), the channel kit (`brand/kits/`) and a recent approved reference of the same channel. Check the
channel's direction memory (`memory.template.md` is the format; keep your own copy per channel). **The owner's most recent guidance wins.**
For a review, use the existing material and do not start production.

## Choose by content
1. Identify what must be obvious in the first second, the central explanation and the final reward. Write one sentence: what the animation must
   show. For a long video, split by narrative function and keep continuity between blocks.
2. Separate the channel's **fixed layer** (brand, fonts, palette, caption position, voice, CTA, safe areas) from the **variable part**
   (illustrations, photography, motion, texture, transitions). Reuse the fixed layer; check the first frame, the densest scene and the ending at
   phone size.
3. Check which motion packs are actually installed (`motion_pacotes/*/pacote.json`), their licences, aspect ratios and files. Compare the most
   plausible candidates against the current version. If the owner chose a style, prioritise it. A pack's name does not guarantee a good result.

| Need | Starting candidates | Decisive test |
|---|---|---|
| A real place, a memory, a historical curiosity | Collage, Vox explainer, Archive | Does the photo help understand the story? Are credits preserved? |
| Space, scale, movement, an extraordinary object | Orbital, Line art | Is the action readable without audio and without covering the brand? |
| A map, a route, a location | Satellite briefing, Orbital | Does the caption compete with coordinates and labels? |
| A number, a law, documentary evidence | Noir documentary, Archive, Vox explainer | Can the data be read before the cut? Is the illustration distinguishable from the real document? |

4. To test a new look, keep audio and duration constant in the first comparison. Use cheap samples before a full render. Inspect motion, seams
   and sync. Fix overlaps. In a tie, prefer the alternative most recognisable as part of the channel. Say which alternatives were only judged on paper.
5. Tell apart a native module, an adapted style pack and a custom HTML-engine composition. In the free 1.0.9 edition the vertical tests here are
   hybrids; see `local-studio/README.md` and your PANDORA installation. Preserve originals and write variants locally under `runs/local-studio/`.
   Low priority, at most two jobs at a time. Respect the project's permissions, credits and approvals.

## Two independent scores
Score each item 0 to 2: 0 = observed failure, 1 = partial, 2 = clear execution (half points allowed). Sum the five items of each column; do not
average the columns. If material is missing, mark the item pending and the score provisional; do not fill gaps with points. Compare the same script with
the same score when only the visual changes.

| Script / 10 | Aesthetics / 10 |
|---|---|
| A concrete hook that raises curiosity | The first frame communicates the subject |
| Clear premise and enough context | Brand, typography, colours and HUD of the channel |
| Progression without repetition or detours | Phone legibility, contrast and safe areas |
| The ending delivers the title's promise | Motion, edit, sound and caption in sync |
| Closing and CTA feel natural, where applicable | The style reinforces the subject and separates illustration from evidence |

For a long video, go through the [long-video assembly checklist](long-video-assembly-checklist.md) before the aesthetics score and cite the timestamp of every failed item. Deliver both scores with the visible sum, one piece of timed evidence, the biggest weakness and the highest-impact change. Identify the version and
whether it was fully inspected or sampled. For a spoken CTA, judge the continuity of timbre, rhythm and volume between the last line and the invitation;
if you only have a transcript and a loudness measurement, leave listening pending. Exclude from the recommendation any version the owner rejected, even
with a high score. Scores are editorial judgement; retention and conversion depend on observed metrics. No score replaces fact-checking, licence checks,
human review or permission to publish.

## Local collage kit integration
Before filling `direction.json`, read the memory, choose the style and record the reason. Reuse the template and cached audio when compatible. The
converter in `collage-kit/` does the assembly; do not write a new HTML per episode if the template already covers the scene (see `collage-kit/README.md`).

After closing the direction, create a review sheet per version next to the MP4 (the review script is Portuguese-named; the field names are the contract):

```
python scripts/revisao.py runs/<channel>/<week>/blocks/<id>.json runs/local-studio/<id>-collage/direcao.json --criar runs/local-studio/<id>-collage/revisao-direcao-v1.json
python scripts/revisao.py <spec> <direcao.json> --avaliar <ficha.json>
```

Review the 16-frame sheet, the moving opening, proof scenes with credits, the CTA and the voice seam. Record the video version, style, reason, timed
evidence and priority fix. Enter the observed points and leave the rest `null`. Mark listening `pendente` / `conferida` / `reprovada`. The calculation
does not watch the video. A new MP4 version needs a new review even if both JSONs are identical; the input key only detects changes to the script and direction.

## Learning
Record the scores and what was tested next to the preview. Update the memory only with an explicit preference or a documented result; include channel,
date, context and source, and separate a test, a user decision and measured performance. Do not turn one episode's choice into a rule for all channels.
If the text, voice or CTA changes, re-evaluate the version and note what stopped being comparable.
