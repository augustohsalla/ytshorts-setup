---
name: fact-checker
description: "Verify every factual claim in a channel's scripts before any voice or render: split blocks into atomic claims, find at least 2 independent reliable sources (1 primary/official when it exists), and return VERIFIED / FIX / DROP per block with URLs for the pinned comment and the long video's description. Also re-checks translations (en, es) against the verified claims. Use as the mandatory fact-check gate in shorts-pipeline, or whenever asked to check, verify or source the facts in a script, Short or long video."
---

# Fact checker

Project rule (CONTEXT.md, knowledge/decision-log.md D03): **nothing gets a voice or a render until its
facts are checked.** A wrong fact in a published long video can't be fixed by replacing the file;
we'd have to re-upload and lose the views and the Shorts' links. This gate is cheap; that mistake isn't.

**Independence:** run this in a different model or thread from the one that wrote the script
(e.g. Codex via `delegate_task`, or a fresh Claude thread). Never let the writer check its own
script. Don't read the writer's notes on "why it's true"; check from scratch.

Source rules and red flags: `references/source-rules.md`. Report format: `assets/fact-check-template.md`.

## Inputs
- The week's blocks (`runs/<slug>/<week>/blocks/*.md` or the script file), in the source language.
- Or, for the pre-check (pipeline step 5), the week's fact list from `shorts-ideas`: run Mode 1 on each fact as if it were a block, and DROP weak facts before scripting.
- Optional: the writer's candidate sources. Use them only as leads; they don't count until you open and confirm them.

## Mode 1: check the source-language script (before voice)
For each block:
1. **Split into atomic claims.** One checkable statement each: who, what, where, when, how many, why.
   Include claims hidden in the on-screen text, the title, the hook and the thumbnail frame, not just the narration.
   Skip pure opinion and the channel's jokes, but flag a joke that a viewer could take as fact.
2. **Classify the risk.** HIGH: numbers, dates, laws, health, science, named living people, "the first/only/biggest".
   NORMAL: everything else.
3. **Find sources.** For each claim, at least **2 independent reliable sources**, and **1 primary or official** when one
   exists (law text, government or court site, official statistics, peer-reviewed paper, the institution itself).
   Independent = not copying each other. Two news sites quoting the same viral post count as one.
   HIGH-risk claims need the primary source if it exists anywhere online.
4. **Open and read.** Confirm the page actually says the claim: the same number, date, place and tense.
   Note the exact supporting sentence. Never cite a search snippet or a page you didn't open.
5. **Judge each claim:**
   - **OK**: 2+ independent sources agree, primary found if it exists.
   - **REWORD**: true, but the script overstates it, the tense is wrong, or sources disagree on a detail. Give the
     narrowest wording that is true under every reliable version. Example: a town's "ban on dying" was a bill (2005),
     and sources disagree on whether it passed. So "mandou um projeto de lei" and "era proibido", not "é proibido".
   - **UNSUPPORTED**: fewer than 2 independent sources, or only low-quality ones.
   - **FALSE**: reliable sources contradict it.
6. **Verdict per block:**
   - **VERIFIED**: all claims OK.
   - **FIX**: one or more REWORD, or a non-essential claim UNSUPPORTED that can be cut. Give the exact new lines
     for narration, on-screen text and title.
   - **DROP**: the block's core claim (the hook or payoff) is UNSUPPORTED or FALSE. The block leaves the week;
     the long video goes on with the others. Don't rescue a hook by softening it into nothing.
7. **Sources output.** Per block, the 1 to 3 best URLs (primary first) plus a one-sentence plain summary.
   These feed the Short's pinned comment and the long video's description per chapter.

## Mode 2: check a translation (en, es) against the verified claims
For each block and language:
1. Map every sentence back to a verified claim.
2. **FIX** if the translation adds, drops or strengthens a claim: number, tense, "law" vs "bill", "only", "first".
   Check units and number formats (1.000 vs 1,000; km vs miles: convert only if the script says so).
3. Keep names of places, laws and institutions in the original language, with a translation in brackets if needed.
4. Translation verdict: VERIFIED or FIX with the exact corrected lines. No new sources needed unless a claim changed.

## Output
Write `runs/<slug>/<week>/fact-check.md` from `assets/fact-check-template.md`:
- summary table (block, verdict, claims OK/REWORD/UNSUPPORTED/FALSE);
- per block: claims, sources with the supporting sentence, verdict, exact fixes;
- a translations section (Mode 2) per language.

**Record each block's verdict for the render gate** (mandatory; the report alone doesn't unlock anything):
```
python scripts/fact_record.py record runs/<slug>/<week>/blocks/<id>.json     --verdict VERIFIED|FIX|DROP --source <primary URL> --source <URL> [--in-force]     --by "<your model/thread>" --summary "<one plain sentence for the pinned comment>"
python scripts/fact_record.py status runs/<slug>/<week>   # every block: OK / NOT CHECKED / CHANGED
```
This writes `runs/<slug>/<week>/fact-check.json` with a hash of the block's narration and on-screen text.
`block.py` refuses to voice or render a block that isn't VERIFIED there, and any wording change after the check
changes the hash, so the block comes back to you. `--in-force` only when you confirmed the rule is still in force
today: it is what allows the script to say "é" instead of "era". The spec can't declare itself verified.
An in-force verdict expires after 14 days (`IN_FORCE_MAX_DAYS` in block.py): in the publishing week, re-check
"still in force?" for every "é" block and record it again. Past and myth blocks don't expire.

Then tell the pipeline:
- which blocks go on to voice;
- which need the fixes applied first (the writer applies them, and you re-check only the changed lines);
- which are dropped.

## Rules
- No source, no claim. "Everyone knows" is not a source.
- Never invent, guess or "reconstruct" a URL. If you can't open it, it doesn't count.
- Prefer the original language of the event for the primary source (a Brazilian law: the municipal site or legislative record).
- Wikipedia is a lead, not a source. Follow its references and cite those.
- Date-sensitive facts ("still in force", "current record"): add the date you checked them to the report.
- **Umbrella titles must be true for every block.** A long-video or series title like "places where it IS forbidden" stays in the
  present tense only if every block's ban is in force today. If any block is a bill, repealed or historical, the title becomes
  "is or was" / "já foi", or that block leaves the episode.
- Health, legal and financial facts are told as stories, never as advice.
- Be honest about doubt. If sources conflict and no wording is true under all of them, DROP. Don't pick the more viral version.
