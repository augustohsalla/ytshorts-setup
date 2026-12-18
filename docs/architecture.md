# Architecture

## Layers
```
knowledge/        the why: principles, decision log, standards (read by humans and agents)
plugins/          the how: skills grouped by purpose (each skill = SKILL.md + scripts/references/assets)
scripts/          repo tooling: install, init workspace, doctor, catalog, portability lint, integrations
templates/        what a new workspace starts from
workspace (yours) the data: CONTEXT.md, channels/, runs/, brand/, dashboard/, dossier/
```
Skills never contain your data. The workspace never contains the skills' source (it holds copies for the agent to read).

## Pipeline and gates
```mermaid
flowchart LR
  A[trend-scout] --> B[shorts-ideas] --> G1{{gate 1<br/>originality-guard}}
  G1 --> F1[fact-checker 2a] --> H[shorts-hooks] --> W[shorts-writer] --> C[shorts-captions]
  C --> K[script-critic] --> G2{{gate 2b<br/>fact-check record}}
  G2 --> V{{batch_variety}} --> P[shorts-production<br/>block.py render]
  P --> O{{owner approves}} --> S[schedule] --> PR[performance-review]
  PR -. learnings .-> A
```
Gates are the hexagons: each is a script or file the next step refuses to run without (principle 1).

## File contracts
| File | Written by | Read by | Contract |
|---|---|---|---|
| `channels/<slug>.md` | channel-profile, performance-review | most skills | front matter + sections; scoreboard and learnings appended |
| `runs/<ch>/<week>/blocks/<id>.json` | shorts-writer | block.py, fact_record.py | the block spec (`lines`, `beats`, `voice`, `theme`) |
| `runs/<ch>/<week>/fact-check.json` | fact_record.py | block.py | `{"blocks": {id: {verdict, hash, in_force, sources, summary, checked_by, date}}}`; hash = sha1 of the claim text keys, first 12 hex |
| `runs/<ch>/<week>/upload.md` | shorts-captions, shorts-production | distribution, post-publish-comments | titles, descriptions, scheduled times, video IDs after upload |
| `runs/_elevenlabs/usage.log` | elevenlabs.py | evidence-dossier | one line per paid call |
| `brand/footage/manifest.json` | footage.py | block.py, evidence-dossier | file, source, licence, author |
| `dashboard/channels.json` | you | metrics-dashboard, hook_overlap.py, missing.py | channel IDs and names (private; git-ignored) |
| `runs/_handoff/*.md` | backup agents | session-start hook | what changed while the main agent was away |

**Two copies of one rule.** The claim-hash keys exist in `engine/block.py` and in `fact-checker/scripts/fact_record.py` (so the fact-checker skill stays portable on its own). A test keeps them equal.

## The engine
`shorts-production/engine/` renders a block spec deterministically: `block.py` (check/render), `lib.py` (voice cache, tempo, pauses, ffmpeg), `collage.py` / `doodle.py` (themes), `footage.py`, `elevenlabs.py`, `assemble.py` (long video from the spine kit), `thumb.py`, `overlap.py`, `subs.py`, `voicecheck.py`, `voice_consistency.py`. Same spec + same cached audio = same video.

## Agents and orchestration
- One orchestrator skill (`shorts-pipeline`) names the steps; each step is a skill with its own checklist.
- **Independence:** the checker and the critic should run in a different session or agent from the writer (fresh context, no writer reasoning).
- **Backup agent:** `agent-handoff` documents how a second agent (Codex, Gemini/Antigravity) takes over when a quota ends, and what it must not touch.
- **Parallel threads on one tree:** stage only your own files, never `git add -A`.

## Extending
- New skill: add `plugins/<plugin>/skills/<name>/SKILL.md` (frontmatter `name` = folder name), run `python scripts/build_catalog.py` and `python scripts/check_portability.py`.
- New plugin: add `plugins/<name>/.claude-plugin/plugin.json`, a row in `plugins/REGISTRY.json` and an entry in `.claude-plugin/marketplace.json`.
- New voice engine or theme: see `plugins/shorts-production/skills/shorts-production/references/`.
