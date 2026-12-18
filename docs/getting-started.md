# Getting started

Goal: from a fresh clone to one checked, rendered Short for **any** channel, using free tools only. About 20 minutes.

## 0. What you need
- Python 3.9+, FFmpeg/ffprobe, `pip install pillow numpy edge-tts` (Node.js only for the optional collage kit; `faster-whisper` only for voice checks).
- An AI coding agent that reads Markdown instructions: Claude Code, Codex, Antigravity/Gemini, Cursor, or any other (see [agents.md](agents.md)).
- Optional: a free YouTube Data API key (trends, metrics). Nothing else is required.

## 1. Clone and check the machine
```
git clone <this repo> ytshorts-setup && cd ytshorts-setup
python scripts/doctor.py            # OK / WARN / FAIL with a fix hint for each tool
python scripts/build_catalog.py --check   # CATALOG.md is current (optional)
```

## 2. Create a workspace (your channels live here, not in this repo)
```
python scripts/init_workspace.py --dest ~/my-channels --channel my-channel --agent claude
```
- `--agent` is one of `claude`, `codex`, `gemini`, `cursor`, `generic`. It copies the skills to the folder that agent reads (`.claude/skills` or `.agents/skills`), copies `knowledge/`, and writes an `AGENTS.md` block (plus `CLAUDE.md` for Claude Code).
- It creates `CONTEXT.md`, `.env`, `channels/my-channel.md`, `runs/`, `brand/`, `dashboard/`, `dossier/`. It never overwrites an existing file.
- Claude Code users can instead install per plugin: `/plugin marketplace add <path-or-user/repo>` then `/plugin install shorts-integrity@ytshorts-setup`.

## 3. Configure (5 minutes, see [configuration.md](configuration.md))
1. Open `~/my-channels/CONTEXT.md` and edit the **settings block** at the top: your language, timezone, strategy, voice engine (leave `edge`, it is free), budget (leave 0).
2. Put your free `YT_API_KEY` in `.env` if you want trend scouting; leave the rest empty. Never commit `.env`.
3. Fill the channel profile `channels/my-channel.md` by asking your agent: *"Run channel-profile for my-channel: niche X, audience Y."* The profile is what makes the skills specific to your channel.
4. `python scripts/doctor.py --workspace ~/my-channels` should end with "All required checks passed".

## 4. Make one Short (the manual path, to see the gate work)
Run from the workspace root, with `<skills>` = `.claude/skills` (or `.agents/skills`).
```
mkdir -p runs/my-channel/2026-W01/blocks
cp <repo>/examples/blocks/example-number.json runs/my-channel/2026-W01/blocks/hello.json
python <skills>/shorts-production/engine/block.py check  runs/my-channel/2026-W01/blocks/hello.json
```
You will see `ERROR no fact-check`: **that is the gate**. Record a real verification (this demo uses placeholder sources; for a real claim open and read two independent sources):
```
python <skills>/fact-checker/scripts/fact_record.py record runs/my-channel/2026-W01/blocks/hello.json \
    --verdict VERIFIED --source <url1> --source <url2> --by "<you or your checker>" --summary "<what was verified>" --in-force
python <skills>/shorts-production/engine/block.py check  runs/my-channel/2026-W01/blocks/hello.json
python <skills>/shorts-production/engine/block.py render runs/my-channel/2026-W01/blocks/hello.json --frames 0.5,2,4   # fast: still frames
python <skills>/shorts-production/engine/block.py render runs/my-channel/2026-W01/blocks/hello.json                     # the full MP4
```
Change a word in `lines` and run `block.py check` again: it refuses, because the claim hash no longer matches the record.

## 5. Let the agent run the week
Ask the agent in plain language, one step at a time:
- *"Scout trends for my-channel."* (`trend-scout`)
- *"Give me 10 angles."* (`shorts-ideas`) → *"Check originality of angle 3."* (`originality-guard`)
- *"Fact-check and write the block."* (`fact-checker`, `shorts-hooks`, `shorts-writer`)
- *"Critique the script."* in a fresh session (`script-critic`)
- *"Render it."* (`shorts-production`), then *"Package for upload."*

Or: *"Run shorts-pipeline for my-channel this week."* It chains everything with the gates in between and **stops for your approval** before anything is scheduled. More in [usage.md](usage.md).

## 6. Before the first upload
- Read `knowledge/anti-inauthentic-rules.md` and `knowledge/shorts-standard.md` once.
- The synthetic-content label ON, a pinned comment with sources, scheduled (never published directly), and **your** OK. The repo never publishes for you.

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| `ERROR no fact-check` | no record for this block id; run `fact_record.py record` |
| `claim changed since fact-check` | you edited `lines` after verification; re-verify |
| doctor WARN `faster-whisper` | only needed for `voicecheck.py`; install when you use it |
| Garbled characters in the Windows console | set `PYTHONIOENCODING=utf-8` (not a file problem) |
| Render is slow | use `--frames` for stills; keep `--jobs 2`; a fast encoder preset for tests |
