---
name: style-compare
description: "Compare visual styles for an already-written Short and pick the best one on evidence: choose 2-4 candidate styles from the script's content, render the same spec in each on cached audio (no new voice cost), build one contact sheet of key frames, score each style 0-10 on the first frame, legibility, sync with the words, identity and fit, and record the winner and why. Use when asked which style or theme suits a script, to test a new look, or before changing a channel's look. Needs shorts-production; the optional local studio styles need pandora-direction."
---

# Style compare

Pick the style from a **side-by-side of the same script**, not from taste or from a style catalogue.

## Why this is cheap
A Short is a data spec and the voice is cached by text hash. Re-rendering the **same spec in another style reuses the audio**, so it costs no voice credits, only render time (light renders: `--jobs 2`, low priority).

## Styles you can compare
| Source | Styles | Needs |
|---|---|---|
| Native engine (`shorts-production`) | themes `collage` and `doodle` (spec key `theme`) | nothing extra |
| Local collage kit (`pandora-direction/collage-kit`) | collage, archive, map, explainer, line art, data, orbital | PANDORA motion packs installed separately |

If the project has only the native engine, compare themes; otherwise add the kit styles.

## Procedure
1. **Shortlist 2-4 styles from the content** (not all of them):
   - a place or route → map; a mechanism with measurements → explainer or line art; numbers and rankings → data; an object or archive-flavoured story → archive or collage; space/scale → orbital.
   - Always keep the channel's current style as the control.
2. **Fix everything except the style:** same spec, same cached audio, same footage manifest. Never change the words between renders.
3. **Render key frames** (cheap). `block.py render --frames` writes `<id>_9x16_<seconds>.png` next to the spec, so give each candidate its own copy of the spec (new `id`, different `theme`, same `lines`) and record a fact-check entry for each copy (the claim hash is the same, so `fact_record.py record` is instant):
   ```
   python <skills>/shorts-production/engine/block.py render runs/<slug>/<week>/blocks/<id>-collage.json --frames 0.5,2,4,8,16 --jobs 2
   python <skills>/shorts-production/engine/block.py render runs/<slug>/<week>/blocks/<id>-doodle.json  --frames 0.5,2,4,8,16 --jobs 2
   ```
   For the kit styles use `pandora-direction/collage-kit/spec2colagem.py` with the style option instead. Pick moments that matter: first frame, first reveal, the held value, the ask, the last line.
4. **Build the contact sheet** (one row per style, one column per moment, labelled):
   ```
   python <skills>/style-compare/scripts/contact_sheet.py --out runs/<slug>/<week>/style-compare/<id>.jpg \
       "collage=runs/<slug>/<week>/blocks/<id>-collage_9x16_*.png" "doodle=runs/<slug>/<week>/blocks/<id>-doodle_9x16_*.png"
   ```
   Open the sheet and look at it; do not score from the file names.
5. **Score each style 0-10** on five criteria (write one line of evidence per score):
   | Criterion | Question |
   |---|---|
   | First frame | Is the hook legible without sound at frame 0, and is something moving? |
   | Legibility | Readable on a phone at arm's length; safe area; no overlap |
   | Sync | Does the picture show what the line says, literally? |
   | Identity | Is it recognisably this channel, and different from five other channels? |
   | Fit | Does the style suit this script's content and tone? |
6. **Pick the winner** and say why in two lines. If scores are within 1 point, prefer the channel's control style and test the other on **one** later Short, not on a whole week.
7. **Record** `style-compare/<id>.md` (candidates, scores, winner, the contact sheet path). Later, `performance-review` compares the winner's retention with the control's. Taste does not settle the question; the numbers do.

## Rules
- Compare on the **same words**. Only the style changes.
- Do not re-narrate to compare styles (that spends credits and changes the voice).
- Do not switch a whole channel's style on one preview; test on one Short, then a batch (`knowledge/decision-log.md` D27).
- Keep layers from overlapping in every style (`overlap.py` runs in `block.py render`).
