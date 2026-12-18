---
name: agent-handoff
description: "Coordinate a main agent with a backup agent (and parallel threads) on one repository: backup-agent rules, a handoff file convention, a SessionStart hook that shows the main agent what the backup did, and safe git hygiene for several agents on one branch. Use when setting up a second agent (Codex, Gemini/Antigravity, another Claude thread), when a quota limit may interrupt work, or when asked how to avoid agents overwriting each other."
---

# Agent handoff (multi-agent hygiene)

Content pipelines run for weeks, and quotas run out. This skill makes switching agents safe. It is agent-neutral: the rules are Markdown,
the hook is a shell script.

## Pieces
| File | Use |
|---|---|
| `backup-agent-rules.md` | Paste into the backup agent's entry file (`AGENTS.md`, `GEMINI.md`, `.agents/rules/`). Ten rules: read context first, never touch `.env`, nothing leaves the machine, no spend, no invented facts, light CPU, per-path git staging, scope, handoff. |
| `handoff.template.md` | What the backup writes to `runs/_handoff/<agent>-YYYY-MM-DD.md` when it stops. |
| `hooks/session-start.sh` | A SessionStart hook. On start, the main agent sees the last 7 days of handoff text and the commits tagged `(<agent>)`. Silent when there is nothing. |

## Install the hook (Claude Code)
Add to `.claude/settings.json`:
```json
{"hooks": {"SessionStart": [{"hooks": [{"type": "command",
  "command": "bash \"$CLAUDE_PROJECT_DIR/<path-to>/hooks/session-start.sh\" 2>/dev/null || true", "timeout": 15}]}]}}
```
Set `YTS_BACKUP_AGENT=antigravity` (or your agent's name) in the environment. For agents without hooks, add one line to their entry file:
"At the start of a session, read the newest file in `runs/_handoff/`."

## Why these rules (generalised from the reference deployment)
- **Several threads on one branch, no remote:** a stray `git add -A` stages another thread's half-finished files. Per-path staging is the cheapest guard.
- **Line endings:** mixed LF/CRLF on Windows makes whole-file diffs and merge noise. Keep what the file uses.
- **Handoff file instead of chat memory:** the main agent has no memory of what the backup did; a file in the repo does.
- **Mark the unverified:** a backup agent may be a weaker fact-checker. It never claims "verified"; the main agent re-checks.
- **Bad scope is named:** fact-checking, strategy and Studio UI stay with the agent (and person) accountable for them.

## Orchestration notes (optional)
In the reference deployment, scheduled prompts, parallel worktrees and cross-provider delegation came from an agent-orchestration app. The pattern is
tool-independent: independent checker = a different model or thread from the writer (see `fact-checker`); delegate small, well-scoped tasks; read the
child's handoff before continuing.
