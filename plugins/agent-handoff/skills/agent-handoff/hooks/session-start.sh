#!/usr/bin/env bash
# SessionStart hook: tells the main agent what a backup agent did while it was away.
# Prints nothing when there is no recent handoff or tagged commit.
#
# Convention (see SKILL.md):
#   - the backup agent writes runs/_handoff/<agent>-YYYY-MM-DD.md when it finishes
#   - the backup agent ends each commit message with "(<agent>)"
# Configure the agent name with YTS_BACKUP_AGENT (default: backup). Run from the workspace root,
# or set YTS_WORKSPACE.
cd "${YTS_WORKSPACE:-${CLAUDE_PROJECT_DIR:-.}}" || exit 0
agent="${YTS_BACKUP_AGENT:-backup}"
out=""
latest=$(find runs/_handoff -maxdepth 1 -name "${agent}-*.md" -mtime -7 2>/dev/null | sort | tail -1)
if [ -n "$latest" ]; then
  out+="== Handoff from ${agent}: $latest ==\n$(head -c 4000 "$latest")\n\n"
fi
commits=$(git log --since='7 days ago' --grep="(${agent})" --fixed-strings --format='%h %ad %s' --date=short 2>/dev/null | head -20)
if [ -n "$commits" ]; then
  out+="== Commits by ${agent} in the last 7 days ==\n$commits\n"
fi
if [ -n "$out" ]; then
  printf '%b' "$out"
  printf '\nReview this before continuing: re-check any fact marked UNVERIFIED and any file another thread owns.\n'
fi
exit 0
