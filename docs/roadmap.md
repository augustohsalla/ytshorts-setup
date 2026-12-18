# Roadmap

What exists today is listed in [`CATALOG.md`](../CATALOG.md). This file is the list of **candidates** drawn from the decision log. Marks: 🟢 wraps code that already exists; 🟡 needs new code or data.

| Candidate | Decision | Idea | Size |
|---|---|---|---|
| `advice-vetter` 🟢 | D29 | A link or transcript from a video/course → summary + check against `CONTEXT.md` and your data → adopt / adapt / reject, with the reason | small |
| `launch-gate` 🟢 | D09 | Read the scoreboard and say whether the bar for opening another channel is met | small |
| `footage-scout` 🟢 | D23 | Find free-licence footage per script line, write the manifest, refuse BY-SA/NC/ND (`footage.py` does the heavy lifting) | small |
| `voice-budget` 🟢 | D13, D14 | Estimate credits before narrating; read the usage log; per-line timbre check (`voice_consistency.py`) | small |
| `hook-lab` 🟡 | D18 | Hook type × first-second retention table from the channel scoreboard; suggest next week's hook type | medium |
| `retention-diagnose` 🟡 | D15–D19 | Take the Studio retention curve and map each drop to the rule it breaks | medium |
| `batch-planner` 🟡 | D07 | Plan 12 blocks with opening/closing variety and daily slots before writing | medium |
| `long-from-shorts` 🟡 | D21 | Guided assembly of a long video from approved Shorts, with chapter cards and opinion lines | medium |
| `localize` 🟡 | D32 | Translate checked blocks and **re-check the translation**; metadata per language | medium |
| `policy-watch` 🟡 | `platform-facts.md` | Monthly review of dated facts (monetization thresholds, quota, specs) | small |
| `review-council` 🟡 | D29, D30 | Route the critic to another agent and compare scores | medium |

## Repo work
- Live check of marketplace installation in Claude Code.
- A real sample week (anonymised) as an `examples/` workspace.
- Per-style render-time measurement to put numbers in `docs/costs.md`.
- Translate `docs/` to pt-BR.

## Principles for additions
Every new skill must pass `scripts/check_portability.py`, appear in `CATALOG.md`, name the decision it implements, and say which parts are enforced by code versus by instruction.
