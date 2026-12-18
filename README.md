# YTShortsSetup

A set of **agent skills, rules and a reference rendering engine** for running faceless YouTube Shorts (and long-form) channels with AI agents, built from a real multi-channel operation and generalized so it works for **any niche, language or look**.

> You bring a niche and a channel profile. The skills bring research, writing, fact-checking, originality gates, a deterministic renderer, upload packaging and a measurement loop, with a human approving everything that goes public.

- **22 skills in 10 plugins**, see [`CATALOG.md`](CATALOG.md) (generated from the files).
- **33 documented decisions** with the reason and the knob to change each: [`knowledge/decision-log.md`](knowledge/decision-log.md).
- **Agent-agnostic:** Claude Code, Codex, Antigravity/Gemini, Cursor or anything that reads Markdown. Skills are plain folders.
- **Free by default:** free voice (Edge TTS), free footage licences, no paid service required. Paid options are opt-in and ledgered ([`docs/costs.md`](docs/costs.md)).
- **Honest gates:** a Short cannot render until its facts have a verified record, and editing a claim afterwards invalidates it.

## How it fits together
```mermaid
flowchart LR
  A[trend-scout] --> B[shorts-ideas] --> G1{{originality gate}}
  G1 --> F[fact-checker] --> H[shorts-hooks] --> W[shorts-writer] --> C[shorts-captions]
  C --> K[script-critic] --> G2{{fact-check record}}
  G2 --> P[block.py render] --> O{{you approve}} --> S[schedule] --> R[performance-review]
  R -.-> A
```

## Plugins
| Plugin | Tier | What it gives you |
|---|---|---|
| `shorts-research` | portable | trend scouting, idea angles |
| `shorts-writing` | portable | hooks, scripts, captions, **script critic** |
| `shorts-integrity` | portable | fact-check gate (hash-enforced), originality and variety guards |
| `channel-ops` | portable | channel profile, creator, independent reviewer, performance review, launch gate |
| `shorts-pipeline` | orchestrator | the weekly cycle with gates (shorts-first or long-first) |
| `shorts-production` | reference engine | JSON block spec → MP4, voices, footage, thumbnails, **style comparison** |
| `distribution` | portable | TikTok adaptation, post-publish pinned comments |
| `channel-analytics` | portable | metrics dashboard, evidence dossier for appeals |
| `pandora-direction` | integration | direction and a local collage kit for the PANDORA studio (optional) |
| `agent-handoff` | portable | backup-agent rules and a handoff hook for several agents on one repo |

## Quickstart (about 20 minutes, no spend)
```bash
git clone https://github.com/<you>/ytshorts-setup && cd ytshorts-setup
python scripts/doctor.py
python scripts/init_workspace.py --dest ~/my-channels --channel my-channel --agent claude   # or codex | gemini | cursor | generic
# edit ~/my-channels/CONTEXT.md, then ask your agent: "Run channel-profile for my-channel"
```
Then follow [`docs/getting-started.md`](docs/getting-started.md) to render and gate your first Short.

## Documentation
| | |
|---|---|
| [`docs/getting-started.md`](docs/getting-started.md) | install, configure, first Short |
| [`docs/configuration.md`](docs/configuration.md) | settings, env vars, what is enforced by code vs instruction |
| [`docs/usage.md`](docs/usage.md) | playbooks for every task |
| [`docs/costs.md`](docs/costs.md) | the four voice options, worked ElevenLabs numbers, PANDORA |
| [`docs/architecture.md`](docs/architecture.md) | layers, gates, file contracts |
| [`docs/agents.md`](docs/agents.md) | setup per agent; handoff between agents |
| [`docs/extraction-guide.md`](docs/extraction-guide.md) | move skills into a global skill set |
| [`docs/integrations.md`](docs/integrations.md) | third-party projects and licences |
| [`docs/roadmap.md`](docs/roadmap.md) | candidate skills |
| [`knowledge/`](knowledge/) | principles, decision log, Shorts and long-video standards, anti-inauthentic rules, platform facts, case study |

## Principles in one breath
Gates are files, not intentions. Prove the format before multiplying it. The channel is the unit of risk. Every video carries an original element. Truth is cheaper to keep than to repair. Measure, then change one thing. Generate once, reuse everywhere. The human approves; the agent proposes. See [`knowledge/principles.md`](knowledge/principles.md).

## What this is not
- Not a publisher: nothing here posts for you. You approve and schedule.
- Not a guarantee of monetization or reach. The numbers in the case study are a small sample from one operation.
- Not a legal or policy opinion. Platform rules change; see [`knowledge/platform-facts.md`](knowledge/platform-facts.md) for dates and status.
- Not a bundle of third-party tools: integrations are referenced and installed separately ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).

## Status
Tested on Windows with Python 3.12 and FFmpeg: clean-workspace smoke test (init → gate → render), the gate contract, the portability lint and the catalog check. Not verified: marketplace install inside a live Claude Code, render time per style, vendor prices (taken from project notes). Tests: `python -m unittest discover tests`.

## Licence
MIT for this repository's own code and text ([`LICENSE`](LICENSE)); third-party material keeps its own licences ([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). Português: [`README.pt-BR.md`](README.pt-BR.md).
