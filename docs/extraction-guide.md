# Extracting skills into a global skill set

A skill is a folder. Moving it somewhere else (your user-level skills, another repo, a team skill set) should be a copy, not a rewrite. This guide says which skills are ready and how to check.

## Tiers (from `plugins/REGISTRY.json`)
| Tier | Meaning | Plugins |
|---|---|---|
| **portable** | self-contained; copy the folder anywhere and it works | shorts-research, shorts-writing, shorts-integrity, channel-ops, agent-handoff |
| **orchestrator** | needs other plugins (listed in `depends_on`) | shorts-pipeline |
| **reference-engine** | code you adapt to your look and tools | shorts-production |
| **integration** | needs third-party software installed separately | pandora-direction |
| (mixed) | scripts need the workspace layout | distribution, channel-analytics |

## Conventions that make extraction safe
1. Paths **inside** a skill are relative to the skill folder (`scripts/x.py`, `references/y.md`).
2. Paths to **other** skills use `<skills>/<name>/…`; `<skills>` is wherever the skills are installed.
3. Paths to **your data** are relative to the workspace root (`channels/`, `runs/`, `brand/`, `CONTEXT.md`), and scripts run from there. `YTS_WORKSPACE` overrides the current directory.
4. No absolute paths, e-mail addresses, channel IDs or keys inside a skill. `python scripts/check_portability.py` fails the build on any.
5. A skill that depends on a contract (the fact-check record) carries its own copy of the code that reads it.

## Promote a skill to a global set
```
cp -r plugins/shorts-integrity/skills/fact-checker  ~/.claude/skills/        # Claude Code, user level
cp -r plugins/shorts-integrity/skills/fact-checker  ~/.agents/skills/        # Codex / Gemini / Cursor convention
```
Then check:
- `SKILL.md` frontmatter: `name` equals the folder name; `description` ≤ 1,024 characters and says **when** to use it.
- Every `python <skills>/…` command points to a file that exists (the lint checks this).
- It runs from a workspace that has none of this repo.

## Best candidates for a global set
`script-critic`, `fact-checker`, `originality-guard`, `shorts-hooks`, `shorts-writer`, `shorts-captions`, `channel-profile`, `performance-review`, `agent-handoff`. They need only a channel profile, not the engine.

## Keep out of a global set
Anything with your channels, IDs, voices or accounts (`dashboard/channels.json`, `voices.json`, `.env`). Those stay in the workspace.

## When you change a skill
Run `python scripts/build_catalog.py` (updates `CATALOG.md`) and `python scripts/check_portability.py`; both are in the test suite.
