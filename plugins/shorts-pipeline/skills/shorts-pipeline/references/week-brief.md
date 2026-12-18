# Week brief (load this, not the skill references)

One page with the rules the weekly run actually uses. Steps 3 and 6 to 8 of shorts-pipeline
read **this file + the channel profile + the template for the topic type**, nothing else.
Open a file under `skills/*/references/` only for a named question (e.g. "diagnose a flop":
`shorts-writer/references/shorts-retention.md`), and say which one and why.
Distilled from shorts-ideas, shorts-hooks, shorts-writer and shorts-captions
(full text stays there) plus our own data (CONTEXT.md, research/tendencias-2026-12.md).

## Ideas (step 3)
- If a checked topic bank exists for the week (e.g. `runs/<slug>/week<N>-pautas.md` + its fact-check), use it and skip trend-scout and shorts-ideas.
- Otherwise: 12 to 20 facts on one theme. Score each 1 to 5 on shock, "is that real?", visual-ability, how easy it is to verify. Keep the top 12.
- Each fact names its original element (our research, map, outcome, comparison). No angle planned on another of our channels.

## Hooks (step 6)
- **2 hooks per block, not 6 to 10:** one recommended, one backup. Spread the 12 blocks over at least 4 archetypes:
  Investigator ("found X in a familiar place"), Contrarian ("everyone thinks X; wrong"), Magician (visual carries it),
  Teacher (named result + odd method), Fortuneteller (near-future stake), plus our own: Number-first ("R$ 200 de multa por…"), Second person ("Se você…").
- Spoken as a **statement**, not a question; a question can go in the title. Lands by 1.5 s.
- Three layers on frame 1: visual + spoken line + 3 to 5 words on screen. Works on mute.
- Concrete beats clever: real place, year, number. Promise = payoff (no bait).
- Never: logo/intro, "hey guys", "você sabia…?", slow build-up, imperative command, a hook that needs explaining.
- **Proof it's real in the first 2 s** (map pin, year, law number): our edge over the fictional "Nessa cidade…" channels.

## Script (step 7)
- Block = a complete Short: hook → turn at 5 to 8 s → the facts (2 to 3 causes linked with "porque / mas / então") → re-hook ~12 s → payoff (what happened) → line that loops back to the hook.
- Length: default 30 to 45 s. Optional test (once the base format is proven): some blocks at 65 to 75 s for multi-cause facts; needs the owner's OK.
- Honesty: not law today → "projeto de lei / foi proibido / tentou proibir" by 8 s; title in past tense or "é (ou já foi)".
- Each block gets 1 line of the channel's own opinion or humour (anti-inauthentic rule); the long video adds one in the outro.
- **Batch variety:** at most 3 of 12 blocks share an opening or a closing frame. Run `<skills>/originality-guard/scripts/batch_variety.py <week>/blocks` before the fact check.
- Write for the TV: the narration carries every fact alone.
- Output = block spec JSON (`shorts-production/references/block-spec.md`); `block.py check` must pass.

## Copy (step 8)
- Short title ≤ 100 chars; keyword (place name / topic) first; matches the hook. 1 alternative.
- Description: first 125 chars = the fact + keyword; then 2 sources; 3 to 5 niche hashtags + #Shorts.
- Pinned comment: the sources and the obvious objection ("isso ainda vale?").
- Exactly one ask per Short, sincere and short (a comment and a like, "it helps a lot"), merged with the closing question and placed **before** the final line so the Short still loops (`knowledge/shorts-standard.md`, D19-D20). The related long video is the pill, not a second spoken ask. No "like and subscribe" chains, no "comment YES" bait, no repeating the ask.
- Long video: search-style title (what people type), chapters per block, sources per chapter.
- Write natively in the channel's language; never reuse a title template across our channels.
