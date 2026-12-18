---
name: post-publish-comments
description: "After scheduled Shorts go live, find public videos that still lack the channel's own pinned comment (sources + one hook line to the related video), then post and pin the approved comment text from the upload record, never inventing text. Use on a schedule after publish times, when asked why a live video has no first comment, or whenever metrics are updated."
---

# Post-publish comments (sources + hook, after the video is live)

YouTube blocks comments on scheduled videos, so the pinned comment (the **sources** plus one line pointing to the long video or next video) can only be
posted **after** each video goes public. Skipping it is easy to miss for a week; this skill makes the gap visible.

## The check (read-only)
```
python <skills>/post-publish-comments/missing.py [--days 10] [--json]
```
- Needs `dashboard/channels.json` (slug -> channel ID, shared with `metrics-dashboard`) and `YT_API_KEY` in `.env` (never printed).
- Lists public videos from the last N days with **no comment by their own channel**, and prints the upload-record lines (`runs/**/upload*.md`,
  `runs/**/package.md`) that mention each video ID.
- The agent takes the approved comment text **from the record that owns that ID**, never from a hard-coded ID or its own memory.
- A video whose ID appears in no record is flagged `NO_RECORD`: **do not post**; report it (likely a re-upload that did not update its record).
- `dashboard/skip-comments.txt` (`<video id> <reason>`) lists approved exceptions (e.g. a long video whose comment is the description).

## Posting (needs the owner logged in; the agent edits, the owner never shares credentials)
1. Open the video in YouTube Studio / the watch page as the channel (switch channel via the account switcher).
2. Post the record's comment text; pin it. Do not add text the record does not contain.
3. If the page cannot be driven (login, challenge), stop and tell the owner; do not retry in loops.

## Scheduling it
Run the check **every 2 hours** as an idempotent task rather than once at publish time: a single-time job fails silently when the machine sleeps or a
quota limit hits. Work in the main workspace, not an old worktree (stale upload records). When a video is re-uploaded, update its upload record first.

## Rules
- The comment is part of the approved package; nothing is posted that the owner has not approved in the package.
- Video IDs always come from the upload record; re-uploads must update the record.
