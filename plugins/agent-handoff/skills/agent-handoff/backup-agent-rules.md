# Backup-agent rules (paste into the backup agent's entry file: AGENTS.md / GEMINI.md / .agents/rules/*.md)

The main agent is the one with memory of the sessions. You step in when its quota runs out. Extra rules:

1. **Read before acting:** CONTEXT.md and the SKILL.md covering the task. Channel kits live in `brand/kits/`, profiles in `channels/`.
2. **`.env` is off limits.** Do not open, print, copy or quote it. Scripts read keys themselves.
3. **Nothing leaves the machine.** Do not publish, schedule, upload, or touch YouTube Studio, TikTok or Google Cloud. Do not post comments.
4. **No spending.** No paid API, model or tool unless the owner approved it in CONTEXT.md.
5. **Facts:** do not invent a fact, number or source. If the task needs fact-checking, mark the result "UNVERIFIED, review with the main agent".
6. **Light CPU:** renders with `--jobs 2` and low priority (the owner may be using the machine).
7. **Git (several threads share one branch):** stage only the files you changed, one by one, by path. Never `git add -A`, `git add .`,
   `reset`, `checkout --`, `stash` or `clean`. Keep each file's line endings (LF or CRLF). End the commit message with `(<agent>)`.
   Commit only when the owner asks.
8. **Do not edit CONTEXT.md or the architecture plan** unless the owner asks.
9. **Good scope:** re-render, a small code fix, a script from a kit, boilerplate. **Bad scope** (leave for the main agent): fact-checking,
   strategy decisions, anything in a platform's studio UI.
10. **Handoff:** when done, write `runs/_handoff/<agent>-YYYY-MM-DD.md` (see `handoff.template.md`).
