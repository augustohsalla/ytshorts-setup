# Staying monetizable: "inauthentic / repetitive content" rules

Platforms demonetize channels (not just videos) whose content looks mass-produced, repetitive or deceptive. These are the working rules this setup applies. They are an interpretation of public policy, **not legal or policy advice**; policies change, so re-read the platform's current text (see [`platform-facts.md`](platform-facts.md)).

## What gets a channel in trouble
1. **Mass production:** many videos that differ only in a swapped word, image or voice.
2. **Reused content without transformation:** clips, narration or text from others with nothing added.
3. **Fabrication:** invented facts, events, quotes, fake news presented as real, misleading titles or thumbnails.
4. **Synthetic realism without disclosure:** realistic synthetic voice or people presented as real.
5. **Risky advice from a synthetic speaker:** health, finance, legal, political.
6. **Quantity over care:** lazy edits (a few still images under a voice-over).

## The rules (each one is enforced somewhere)
| Rule | Enforced by |
|---|---|
| Never invent a fact, event, news item or emotion, including in titles and thumbnails | `fact-checker` gate (code) |
| No YMYL advice by synthetic voice | `shorts-ideas`, `channel-creator` red lines |
| Teach **and** opine: an original line per block and at the close | `shorts-writer`, `originality-guard` |
| Vary thumbnail, title structure, script and edit every week; a repeated frame is fine, repeated content is not; the bar for Shorts is higher | `originality-guard` |
| Batch variety: ≤ 3 of 12 with the same opening or closing | `batch_variety.py` |
| Hook overlap check vs own and reference channels | `hook_overlap.py` |
| Edits are never lazy: change something every 2–3 s | `block.py check` warnings |
| Footage is illustration, never captioned as another place; fakes only if visibly illustrative; no copyrighted characters | `shorts-production`, `footage.py` |
| Altered/synthetic-content label ON for every upload | `distribution` upload checklist |
| Thumbnail test: if it could swap with five other channels' thumbnails unnoticed, redo it | `channel-reviewer` |
| Human touch: answer comments, use the community tab (with approval) | owner |
| Before copying a reference channel, check it is monetized | `trend-scout` |
| Keep evidence of human work | `evidence-dossier` |

## Portfolio-level rules
- The platform looks at the whole channel; channels with a common owner or ad account can fall together. Protection is making **every** channel safe, not hiding the link between them.
- Launch gate for new channels; pause the risky one early.
- Rejected on purpose: anti-detect browsers, proxies, hidden accounts.

## When a video or channel is flagged
1. Do not delete in panic: export the evidence dossier first.
2. Compare the flagged video to the rules above and fix the real cause.
3. Use the contestation template from the dossier (pt-BR/EN) with the evidence.
