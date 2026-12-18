# Using the skills with any agent

The skills are plain folders (`SKILL.md` + `scripts/`, `references/`, `assets/`). Any agent that can read Markdown instructions and run shell commands can use them. Only the install location differs.

| Agent | Install command | Skills folder | Entry file |
|---|---|---|---|
| **Claude Code** | `python scripts/install.py --agent claude --dest <workspace>` or `/plugin marketplace add <repo>` | `.claude/skills/` | `CLAUDE.md` (imports `AGENTS.md`) |
| **Codex** | `--agent codex` | `.agents/skills/` | `AGENTS.md` |
| **Antigravity / Gemini CLI** | `--agent gemini` | `.agents/skills/` | `AGENTS.md` (or `GEMINI.md` importing it) |
| **Cursor** | `--agent cursor` | `.agents/skills/` | `AGENTS.md` |
| **Anything else** | `--agent generic --skills-dir tools/skills` | your choice | tell the agent to read `AGENTS.md` |

`install.py` copies the skills (or `--link` symlinks them), copies `knowledge/`, and writes a fenced block into `AGENTS.md` between `<!-- ytshorts-setup:begin -->` and `<!-- ytshorts-setup:end -->`. Re-running it updates the block and leaves your own text alone.

## Claude Code plugins
```
/plugin marketplace add /path/to/ytshorts-setup          # or  your-github-user/ytshorts-setup
/plugin install shorts-integrity@ytshorts-setup
/plugin install shorts-pipeline@ytshorts-setup           # orchestrator: install its dependencies too
```
Each plugin under `plugins/` has its own `.claude-plugin/plugin.json`. The `agent-handoff` plugin also ships a SessionStart hook (`hooks/hooks.json`). *Marketplace installation was not exercised against a live Claude Code in the build of this repo; the `install.py` path was.*

## Writing for several agents
- Put rules in `CONTEXT.md` and `AGENTS.md`, not in one agent's private memory file.
- Skills name tools generically ("read the file", "run the script"). If your agent has no shell, it can still follow the checklists and you run the scripts.
- Use a **second agent** for independence: the critic and the fact-checker should not share context with the writer. A common split: Claude writes, Codex or Gemini critiques (or the reverse).

## Handoff when a quota ends
See `plugins/agent-handoff`: the backup agent follows `backup-agent-rules.md`, writes a handoff note, commits with a recognisable suffix; the main agent's next session shows it. Set `YTS_BACKUP_AGENT` to the backup's name.

## Safety notes common to all agents
- Never let an agent print or open `.env`.
- Give an agent publish rights only through you: every outward action needs your explicit go.
- Prefer read-only access to the browser session unless you are present; do not store credentials in the workspace.
