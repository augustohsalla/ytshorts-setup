# Agent instructions (this repository)

This repo contains skills, rules and an engine for faceless YouTube Shorts channels. It is a **toolkit**, not a workspace: channels, runs and secrets live in a separate workspace created by `python scripts/init_workspace.py`.

## If you are working on this repo
- Skills are folders under `plugins/<plugin>/skills/<name>/` with a `SKILL.md` (frontmatter `name` equals the folder name; `description` ≤ 1,024 characters and says when to use it).
- After any change to a skill: `python scripts/build_catalog.py` and `python scripts/check_portability.py`; then `python -m unittest discover tests`.
- Keep skills portable: relative paths inside a skill; `<skills>/<name>/…` for other skills; workspace paths relative to the workspace root; no absolute paths, e-mail addresses, channel IDs or keys.
- Do not vendor third-party code with copyleft or non-commercial licences; reference it in `integrations/integrations.json`.
- Decisions go in `knowledge/decision-log.md` with the rule, the reason, the knob and where it is enforced. If a rule changes, mark the old one superseded.
- Never commit `.env`, voice IDs, channel IDs or anything from a real workspace.

## If you are running a channel
Use the workspace's own `AGENTS.md` and `CONTEXT.md`, which `install.py` and `init_workspace.py` create. Hard rules that apply everywhere:
- Never publish anything without the owner's explicit approval; schedule, do not publish.
- Never print, open, paste or commit `.env` or any key.
- No spending unless `CONTEXT.md` lists an approved exception.
- Fact-check before any voice or render (the renderer enforces it).
- Clone only the owner's own voice, with consent.
