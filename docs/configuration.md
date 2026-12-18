# Configuration

Everything per-channel or per-person is configured in the **workspace**, never inside the skills. Three places:

| File | What | Read by |
|---|---|---|
| `CONTEXT.md` | settings block (YAML front matter) + the rules in force | every agent, first |
| `channels/<slug>.md` | one channel's profile: niche, voice, format palette, red lines, cadence, scoreboard | channel-aware skills |
| `.env` | secrets (`YT_API_KEY`, `ELEVENLABS_API_KEY`) | scripts only; agents never print it |

## Settings block (`CONTEXT.md`)
| Key | Values | Default | Enforced by |
|---|---|---|---|
| `project`, `owner` | text | | labels |
| `language_primary`, `languages` | language codes | `en` | **agent instructions**; also `cta.json` picks the CTA by spec language |
| `timezone` | IANA name | `UTC` | agent instructions; `YTS_TZ_OFFSET_HOURS` for scripts |
| `google_account`, `gcp_project` | labels | | agent instructions (confirm before cloud work); keep out of public docs |
| `platforms` | `youtube`, `tiktok` | `youtube` | which `distribution` skills apply |
| `strategy` | `shorts-first`, `long-first` | `shorts-first` | `shorts-pipeline` instructions |
| `publish_policy` | `owner-approves-then-schedule` | | agent instructions; no script publishes |
| `voice_engine` | `edge`, `pandora-local`, `chatterbox`, `elevenlabs` | `edge` | the **block spec** `voice.engine` decides at render time; this key tells agents what to write there |
| `budget` | monthly USD + approved exceptions | 0 | agent instructions; `elevenlabs.py` also refuses a batch larger than the credits left |
| `metrics` | `on-demand`, `daily` | `on-demand` | agent instructions |
| `render` | `jobs`, `priority` | 2, low | `--jobs` flag; priority is your launcher |
| `fact_check` | `min_sources`, `primary_if_exists`, `in_force_max_days` | 2, true, 14 | agent instructions; **code enforces** verified + unchanged hash + the in-force window |
| `variety` | `max_same_open_or_close_per_12` | 3 | `batch_variety.py` flag |

**Be honest about what is enforced.** Only these are enforced by code: the fact-check record (`block.py`, hash + verdict), the batch-variety and hook-overlap scripts, the overlap/safe-area check, the voice-credit preflight, the free-licence rule in `footage.py`. Everything else is an instruction the agent follows; a different agent may follow it less strictly. When a rule matters, move it into a script.

## Environment variables
| Variable | Purpose | Default |
|---|---|---|
| `YTS_WORKSPACE` | workspace root for the engine scripts | current directory |
| `YTS_TZ_OFFSET_HOURS` | UTC offset (hours, no DST handling) used by the dashboard and TikTok scripts, e.g. `-3` | `0` (UTC) |
| `YTS_VOICES_FILE` | path of your `voices.json` (voice name → ElevenLabs voice id) | `voices.json` in the workspace |
| `PANDORA_HOME` | where PANDORA Studio is installed | none (integration disabled) |
| `CHATTERBOX_PY` | Python with Chatterbox for local cloning | `python` |
| `YTS_BACKUP_AGENT` | name shown by the handoff hook | `backup agent` |

## Channel profile
Created by `channel-profile`; the template is `templates/workspace/channels/_template.md`, a filled example is `examples/channels/curious-corners.md`. Required reading for any skill that writes or reviews: **niche, original element, red lines, format palette, cadence**.

## Block spec (one Short)
See `plugins/shorts-production/skills/shorts-production/references/block-spec.md`. Essentials: `channel`, `id`, `form`, `theme` (`collage` or `doodle`), `voice` (Edge TTS `rate`; for a paid engine `{"engine": "elevenlabs", ...}` as described in `elevenlabs-voice`), `line_gap`, `music`, `loop`, `lines` (each line has `text`, an optional `say` that overrides only the spoken text, and `beats`: the scenes on screen, e.g. `card`, `stamp`). Defaults for `tempo`, `max_pause`, `hold` are the Shorts standard in `engine/block.py` and can be overridden per block.

## Voices (`voices.json`)
Copy `voices.example.json`; map your own names to ElevenLabs voice IDs (never commit real IDs if the repo is public). Only your own voice, with consent.

## Which rules can I change?
All of them, via the settings or your own `CONTEXT.md` text, **except** the ones you would regret: fact-check before render, owner approval before publishing, secrets out of git. The decision log marks the knob for each rule.
