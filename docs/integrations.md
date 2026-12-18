# Integrations

Everything third-party is listed in [`integrations/integrations.json`](../integrations/integrations.json) with licence, role and status. **Nothing is vendored**; the repo only references them. `python scripts/fetch_integrations.py --list` prints the table; `--fetch <name>` clones an entry marked `fetch: true` into `vendor/` (git-ignored) for study. Read the licence first.

## Used by the setup
| Integration | Role | Status |
|---|---|---|
| Vyral content skills (MIT) | the reference material behind `shorts-hooks`, `shorts-writer`, `shorts-captions`, `shorts-ideas`; originals kept as `ORIGINAL-SKILL.md` | adapted in this repo |
| PANDORA Studio (own licence; Pro paid) | local video studio: voices, motion packs, MCP server; used by `pandora-direction` | optional install, not redistributed |
| mg-styles-15 (MIT) | origin of the collage motion style | indirect |
| Fluent UI Emoji (MIT) | emoji stickers for the `art` scene | download on demand |
| Brazil municipality geodata (IBGE) | `map` scene outlines | download on demand |
| Edge TTS, faster-whisper, FFmpeg, Pillow, NumPy | free voice, voice check, rendering | Python/system dependencies |
| yt-dlp | read captions to summarise and vet outside advice (never to reuse footage) | tool |
| Google Earth Studio | satellite zooms, a person logs in | external, manual |
| ElevenLabs | paid voice, opt-in | external service |
| Pexels, Pixabay, Wikimedia Commons | footage and photos with recorded licences | asset sources |

## Evaluated, not adopted (and why)
| Project | Verdict |
|---|---|
| OpenMontage (AGPL) | helper for ideas; copyleft keeps it out of this repo |
| Fooocus (GPL) | local images for illustration only; never as a fake photo |
| huashu-art-motion (MIT), anidoodle (Apache-2.0), manim (MIT) | candidate animation engines; not wired in |
| lemo-opuscar | style docs are CC BY-NC: do not rely on them in a commercial channel |
| vox-director | needs a paid API; excluded by the no-spend default |

## Adding an integration
1. Add an entry to `integrations/integrations.json` (name, repo, pin if any, licence, role, status).
2. Add a row in `THIRD_PARTY_NOTICES.md` if you redistribute anything.
3. Keep paths and keys out of skills: use an environment variable (see `docs/configuration.md`).
4. Prefer free-licence, no-spend options; a paid one needs an explicit budget entry.

## Licence discipline
Only MIT/Apache/BSD/CC0/CC BY material is copied into this repo; copyleft (GPL/AGPL) and non-commercial material is referenced, not included. Licences were recorded from project notes in December 2026: re-check before relying on them.
