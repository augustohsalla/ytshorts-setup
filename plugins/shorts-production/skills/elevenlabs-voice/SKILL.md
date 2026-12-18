---
name: elevenlabs-voice
description: "Narrate with the channel owner's own cloned voice (or a library voice) on ElevenLabs, a paid service: check credits, (re)create the clone from the owner's recordings, generate narration for a block or a test, and wire a block spec to it. Use when asked to use the owner's voice, the ElevenLabs voice, 'EL', the clone, or to check ElevenLabs credits."
---

# ElevenLabs voice (own clone or library voice)

Self-contained connector: `scripts/elevenlabs.py` (Python standard library only). The key is `ELEVENLABS_API_KEY` in `<workspace>/.env` and is
never printed or committed. The same connector ships inside `shorts-production/engine/` so the renderer works on its own
(`tests/test_gate_contract.py` keeps the two copies identical).

## Hard rules
- Clone **only the owner's own voice** (they recorded it and consented). Never a third party's voice.
- **Credits are money.** One character = one credit on every model below. Before any batch, run `usage`. The connector refuses a batch larger
  than what is left, and logs every call to `runs/_elevenlabs/usage.log` (a ledger you can audit).
- Never regenerate what is cached. The renderer caches each line by *text + voice settings*, so changing one line re-buys only that line.
  Compare editing styles on **the same cached audio**: re-narrating per style multiplies the cost.
- Generating audio is not publishing. The usual gates still apply: fact-check before voice, the owner's go before anything goes live,
  altered-content label ON for a realistic synthetic voice.
- A free voice (Edge TTS) stays the default until the owner approves the paid voice for a channel (`CONTEXT.md` → `voice_engine`, `budget`).

## Setup
1. Put `ELEVENLABS_API_KEY=...` in `.env` at the workspace root.
2. Copy `voices.example.json` to `<workspace>/voices.json` and fill in voice ids (`name -> voice_id`; ids are not secrets). Override the file
   location with `YTS_VOICES_FILE`.

## Commands (run from the workspace root)
```
python <skills>/elevenlabs-voice/scripts/elevenlabs.py usage            # tier, used, limit, left, reset date
python <skills>/elevenlabs-voice/scripts/elevenlabs.py voices           # voices in the account
python <skills>/elevenlabs-voice/scripts/elevenlabs.py create-voice owner take1.mp3 take2.mp3   # Instant Voice Clone
python <skills>/elevenlabs-voice/scripts/elevenlabs.py tts jobs.json    # [{"text","out","model"?,"settings"?,"previous_text"?,"next_text"?,"lang"?}]
```

## Using it in a block
Add this to the block spec (or the episode default):
```json
"voice": {"engine": "elevenlabs", "voice_id": "owner", "model": "eleven_multilingual_v2", "lang": "pt"}
```
- The renderer sends all missing lines of a block in one batch, so the credit check runs once.
- Each line is sent with its neighbours as `previous_text` / `next_text`, so intonation flows across lines.
- Optional `"settings"` override the defaults: stability 0.45, similarity 0.8, style 0.15, speed 1.05.
- Shorts standard: speed 1.15 on new lines (and `atempo 1.15` on cached audio); pauses between and inside lines at most ~0.2 s.

## Models (pt-BR, from our listening tests; re-test for your language)
- **`eleven_multilingual_v2`:** the default. Matched the speaker's pitch best (~98 Hz).
- **`eleven_v3` / `eleven_v4`:** more expressive (supports spoken-style text via the `say` field); v4 came out higher in pitch (~120 Hz).
- **`eleven_flash_v2_5` / `eleven_turbo_v2_5`:** faster, lower quality.
Choose by ear with the owner. Do not switch models silently.

## Voice consistency QA
A line can drift in accent or timbre between takes. Before delivering a Short, run `shorts-production/engine/voice_consistency.py` on its block spec
and listen to the flagged lines. A closing CTA is recorded once per voice and reused, so check the seam between the last story line and the CTA.

## Recreating the clone
Keep the source recordings in the workspace (e.g. `runs/<channel>/voice/takes/*.mp3`). About 2.5 minutes of loudness-normalised phone audio is
enough; better takes beat more takes: one consistent mic, a quiet room, the same energy as the videos, 1 to 3 minutes in total. After
`create-voice`, delete the old voice in the ElevenLabs app if the account's voice slots run short.

## Budgeting
Plan the month before the batch: `characters per Short ≈ words × 6` (a 35 s Short is ≈ 650 characters). Narrate each long video **once** and reuse the
block audio in the Shorts. See `docs/costs.md` for worked examples.
