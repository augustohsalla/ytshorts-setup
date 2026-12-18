---
name: performance-review
description: "Review how a channel's recent Shorts performed (VVSA, average percentage viewed, Engaged Views, subs gained, shares), find what worked and what didn't, and write the learnings back into the channel profile. Use 48 to 72 hours after posting, weekly per channel, or when asked why a Short flopped or which Shorts worked."
---

# Performance review

## Inputs
For each Short: the stayed-to-watch (VVSA) %, the average percentage viewed,
the retention curve shape, Engaged Views, subscribers gained, shares, and comments.
These come from YouTube Studio > Analytics > Content > Shorts, as a screenshot
or a CSV the user exports. Later they can come from the YouTube Analytics API.
Also needed: the upload package, which has the trend, hook archetype and format.

## Steps
1. Fill in `assets/review-table.md`, one row per Short.
2. Diagnose each Short with `shorts-writer` diagnose mode. VVSA under ~60%
   means the hook or first frame lost people. A cliff in the middle means the
   escalation stalled. A percentage viewed over 100% means the loop worked.
3. Find patterns across **at least 5 Shorts** before drawing conclusions, such as
   which hook archetypes, trends, lengths and posting times win.
4. Update the profile's **Format scoreboard**: group the Shorts by topic type × format code (from the trend brief's format pick) and update the medians. Compare `test` Shorts against the exploit ones of the same topic type. The trend scout uses this table to pick formats.
5. Write 1 to 3 learnings into the profile's Learnings table, with evidence, and
   suggest profile changes (themes, cadence, format). Apply them only after the user agrees.
6. For each long video, record the **thumbnail CTR** with its layout (`episode.json` → `thumb.used.layout`). After 3 or more episodes per layout, blend it 50/50 into `channels/<slug>-thumbs.json` (method in `<skills>/trend-scout/references/thumb-playbook.md`).
7. For each long video, record the **TV share** (Analytics → Device type → TV) and the playlist/series traffic. Compare it before and after the series playlist exists, and note whether the next episode gets views from the previous one.
7. Flag any Short with an originality, copyright or AI-label problem (a claim,
   limited ads, a label applied by YouTube) so originality-guard can learn from it.

## Honesty
A small sample is noisy. Say how confident each learning is, and don't rewrite the strategy because of one Short.
