---
name: shorts-captions
description: "Write the text layer of a YouTube Short for one of our channels: title, description, hashtags, burned-in on-screen text, CTA and pinned comment, without engagement bait. Use when asked for a Shorts title, description, caption, hashtags, CTA or pinned comment, or as the copy step of shorts-pipeline. Adapted from Vyral's viral-captions-and-ctas (MIT)."
---

# Shorts captions

The words around the video decide search and shelf distribution. This version
covers **YouTube Shorts only**, in the channel's language and voice. The
knowledge base is in `references/` (which also has TikTok and IG notes; ignore
those). See `ORIGINAL-SKILL.md` for the original skill.

## Principles
1. **The title and first ~125 characters of the description are ranking signals.** Put the primary keyword early, and make sure it matches the hook → `references/caption-craft.md`.
2. **Most people watch on mute.** Burn the on-screen text in, inside the safe zone. Don't rely on auto-captions → `references/on-screen-text.md`.
3. **One ask per Short**: the project standard is a single sincere request for a comment and a like, merged with the closing question and spoken before the final line (`knowledge/shorts-standard.md`; if your project has no such standard, prefer a heavy action: rewatch, share, the related video). Never "like and subscribe" chains, "comment YES" or "part 2 if…" bait, and never a second ask → `assets/bait-check.md`.
4. **Hashtags:** 3 to 5 niche tags plus #Shorts in the description, never a wall of tags → `references/hashtag-reality.md`.
5. **No borrowed copy.** Don't copy the source Short's title or description. Avoid reusing the same title template across our channels.
6. **Language:** write in the channel's language (for example pt-BR) natively. Don't translate from English.

## Output (goes into shorts-production's upload package)
- Title of 100 characters or fewer, plus 2 alternatives.
- Description, with the first 125 characters marked.
- 3 to 5 hashtags plus #Shorts.
- On-screen text spec: a headline block and body captions → `assets/on-screen-text-spec.md`.
- CTA line and timestamp → `assets/cta-picker.md`.
- Pinned comment → `assets/pinned-comment-template.md`. Use it to pre-empt the obvious objection, or for a second hook.
