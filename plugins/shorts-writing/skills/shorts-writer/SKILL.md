---
name: shorts-writer
description: "Write, critique, or diagnose a YouTube Short script for one of our channels, built from a trend brief angle and tuned for VVSA, retention and loops on the Shorts feed. Use when asked for a Shorts script, to fix a flopping Short, to critique a draft, or as the script step of shorts-pipeline. Adapted from Vyral's viral-youtube-shorts (MIT)."
---

# Shorts writer

Writes Shorts that survive the first 3 seconds, hold the retention curve and
loop. This version is adapted for **several channels built on trends**: every
script starts from an angle on a trend and the channel profile, and has to pass
originality-guard. The knowledge base is in `references/`, copied from the
original skill (see `ORIGINAL-SKILL.md`).

## Before writing (always)
1. Read the channel profile (`channels/<handle>.md`): voice, signature format, original element, red lines, length target, and funnel.
2. Read the angle and its trend row in the trend brief. You borrow the **mechanic** (structure, type of payoff), never the source's lines, jokes, footage or sequence of beats.
3. Use the hook picked by `shorts-hooks`. If there isn't one, run it first.

## Operating principles
1. **Each Short is judged on its own.** The Shorts feed ranks each video independently, and channel size barely matters.
2. **VVSA is the gate.** Under ~60% tends to flop, and 70 to 90% tends to break out. The first 3 seconds decide it → `references/shorts-algorithm.md`.
3. **The retention curve is the diagnosis** → `references/shorts-retention.md`.
4. **Loops are free retention.** Write the last beat so it flows back into the first.
5. **The original element carries the Short.** The trend brings the viewer, and the channel's own element (test, explanation, story, take) is the payoff. If removing that element leaves the source video, the script fails.
6. **Engaged Views are what count**, not Views.
7. **Pattern-matching, not prediction.** Never promise virality.

## Workflow
1. **Length and format.** Default to the profile's target, which is usually 30 to 45 seconds. Use 9:16. Sub-15s rarely clears watch time.
2. **First 3 seconds.** The hook is on frame 1, with no logo, no "hey guys" and no intro.
3. **Structure:** promise → escalation or turn at 5 to 8s → the original element → payoff before the drop-off → a beat that loops back → `references/shorts-retention.md`.
4. **Funnel.** Only if the profile has long-form: add an in-video callout and a related-video link → `references/shorts-to-longform-funnel.md`. Otherwise leave it out. No "subscribe!" call to action; the single comment/like ask follows the Shorts standard (`knowledge/shorts-standard.md`).
5. **Music and monetization pass** → `references/shorts-monetization.md`. Prefer original audio or the Audio Library.
6. **Anti-pattern sweep** → `references/shorts-anti-patterns.md`. **Override:** that file mentions removing TikTok watermarks. For us that applies only to **our own** footage that we cross-post. Never take another creator's video and strip its watermark.
7. **Output** in `assets/shorts-script-template.md`, plus one line naming the original element and one line naming the trend mechanic it borrows.

## Modes
- **Write** → workflow above.
- **Long-form (weekly default)** → write the week's blocks (each a complete Short, from the channel's default pattern) plus the long video's spine with `assets/longform-block-template.md`. Blocks must work alone; bridges live only in the long video. Each block is delivered as a block spec (`runs/<slug>/<week>/blocks/<id>.json`: lines + beats from the scene library, see `<skills>/shorts-production/references/block-spec.md`), not as prose; `block.py check` must pass.
- **Diagnose a flop** → ask for VVSA, APV and the first-3s curve, then map them to causes (`references/shorts-retention.md` + anti-patterns). Rewrite the weak beats.
- **Critique a draft** → `assets/shorts-vvsa-checklist.md` + anti-pattern sweep, then rewrite.
- **Variants** → when a trend fits several of our channels, write a clearly different script for each channel, with a different angle, format and voice, never the same script reworded.
