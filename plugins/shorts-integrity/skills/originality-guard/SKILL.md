---
name: originality-guard
description: "Check a Short idea or a finished Short package against YouTube's reused-content and inauthentic-content monetization rules, copyright, AI disclosure, and copying between our own channels. Use as gate 1 (angle) and gate 2 (final) in shorts-pipeline, or whenever asked if a Short is safe to post, monetizable, or too close to a source video."
---

# Originality guard

Building on trends is fine. **Re-uploading or lightly changing other people's
videos, or mass-producing the same template across channels, is what gets
channels demonetized or removed.** This skill is the gate between those two.
Details and sources are in `references/youtube-policies.md`.

## Gate 1: angle check (fast, before writing)
For each candidate angle, answer:
1. Does it use any footage, audio track (other than a licensed or trending sound picked from YouTube's library), narration or script from the source video? → **FAIL**
2. Is it the same video retold with a different voice or captions ("re-narrate", "re-caption", "AI voice over their clip")? → **FAIL**
3. Does it have the channel's **original element** (from the profile's signature format)? If not → **FIX**: add one.
4. Is it a near-duplicate of one of this channel's last 20 Shorts, or of a Short planned or posted by another of our channels? → **FIX** (change the angle or format) or **DROP**.

## Gate 2: final check (before upload)
Fill in `assets/transformation-checklist.md` for every Short. Mark the Short **PASS** only if every line passes:
- **Original value:** a viewer gets something the source didn't give them (a test, an explanation, data, a story, commentary, humour, or an illustration made by us).
- **Assets cleared:** every clip, image, font, and piece of music is ours, licensed, from YouTube's Audio Library, or used under fair use with a stated reason. Write the source and licence next to each asset.
- **Not templated:** this Short differs from the channel's recent ones in more than the topic swapped into the same template, the same synthetic voice, and the same stock loop. Vary the structure, visuals, and delivery.
- **Batch variety:** run `python scripts/batch_variety.py <week>/blocks` on the whole week. At most 3 of 12 blocks may share an opening or closing frame (e.g. "Nessa cidade do Brasil…", "Então, se…"). Exit 1 = **FIX**: rewrite the extras with other hook archetypes.
- **Hook overlap (advisory):** `python scripts/hook_overlap.py <week>/blocks --lang pt|en` (~100 quota units per block). WARN = 2+ other channels already lead with this fact: keep the fact if it's strong, but change the opening line and lead with what they lack (outcome, proof, new number).
- **AI disclosure:** realistic synthetic people, voices, places or events → the "altered or synthetic content" toggle must be ON. No AI "expert" giving health, legal, financial or political advice.
- **No deception:** the title, thumbnail frame and hook match what the video delivers. No fake news, fake celebrity claims or misleading thumbnails.
- **Cadence:** the channel's upload rate stays within its profile cadence. Don't flood a channel with many near-identical uploads a day.
- **Cross-channel:** no other channel of ours is posting this script, these visuals or this voiceover.

## Output
PASS / FIX (with the exact changes) / DROP, one line of reasoning for each failed check, and the filled checklist saved next to the Short's package.

## Tone
Be strict and concrete. If something is borderline, say so and suggest the smallest change that makes it clearly original. This check isn't legal advice. When the user is unsure about copyright, point them to YouTube's policy pages.
