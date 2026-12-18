---
name: script-critic
description: "Independent critic for a finished Short script or block spec: scores it 0-10 on hook, clarity, progression, payoff, ask and loop against the project's Shorts standard, flags factual risk and retention killers, and returns PASS / FIX / BLOCK with the exact lines to change. Use after shorts-writer and before the final fact-check and render, when asked to critique or review a script, or when a Short flopped and you need a second opinion. Prefer running it in a different agent or a fresh context than the one that wrote the script."
---

# Script critic

The writer is biased toward its own draft. This skill is the **second pair of eyes**: it does not rewrite the script, it scores it, says why, and names the lines to change. The writer (or you) applies the fixes and runs the critic again.

## Independence
- Run it in a **fresh context** or a **different agent** from the one that wrote the script (a second Claude session, Codex, Gemini/Antigravity). Give it only the script/spec, the channel profile and the standard, not the writer's reasoning.
- It never edits the script file. Output is a review note.

## Inputs
1. The script or block spec (`runs/<slug>/<week>/blocks/<id>.json`, or a text script).
2. The channel profile (`channels/<handle>.md`): voice, original element, red lines.
3. `knowledge/shorts-standard.md` (or the project's own standard in `CONTEXT.md`).
4. Optional: the fact-check record and, if the Short already aired, its retention numbers (VVSA, APV, first-3-second curve).

## Procedure
1. **Read cold.** Read the script once without the profile. Write one sentence: what is this Short about, and what would make a viewer stay? If you cannot, the hook failed.
2. **Score** each criterion 0-10 using `references/rubric.md`. Quote the line numbers behind every score under 7.
3. **Run the mechanical checks** if a block spec exists: `python <skills>/shorts-production/engine/block.py check <spec>` and note errors/warnings (frame 0, change every 2-3 s, duration, overlap).
4. **Factual risk pass:** list every claim that a viewer could dispute, whether it has a VERIFIED entry, and any claim that was changed after the check (hash mismatch means re-check). You do not verify facts here; `fact-checker` does.
5. **Originality pass:** is there an original element and an opinion line? Does the opening or closing copy a recent Short of ours (`originality-guard`)?
6. **Verdict:**
   - **PASS:** every score ≥ 7, no blocker.
   - **FIX:** one or more scores < 7 or a warning that changes retention; list ≤ 5 changes, ordered by expected retention impact, each with the line and a suggested direction (not a rewrite).
   - **BLOCK:** invented or unverifiable claim, YMYL advice, bait, missing original element, or a policy risk. Nothing proceeds until resolved.
7. **Write the review** to `runs/<slug>/<week>/reviews/<id>-critic.md` using the template below, and tell the owner the verdict and the top change.

## Review template
```
# Critic review: <id>  (<date>, reviewer: <agent>)
Verdict: PASS | FIX | BLOCK
One-line read: <what the Short is about / why a viewer stays>

| Criterion | Score | Evidence (line) |
|---|---|---|
| Hook (first second) | | |
| Clarity | | |
| Progression (a change every 2-3 s) | | |
| Payoff and twist | | |
| Ask + loop | | |
| Voice and pace | | |
| Original element | | |

Mechanical check: <block.py check result>
Factual risk: <claims, status, hash>
Top changes (max 5): 1. ... 2. ...
Do not change: <what already works>
```

## Rules
- A score without a quoted line is a guess; do not give it.
- Never praise to be polite. "Do not change" lists only what the evidence says works.
- Do not invent retention data. If the Short has not aired, say the scores are a prediction from the standard.
- Compare to the channel's own scoreboard when it exists (`channels/<handle>.md`, Format scoreboard).
