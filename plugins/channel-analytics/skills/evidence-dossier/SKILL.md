---
name: evidence-dossier
description: "Build a per-video dossier proving human creative work (timeline, who did what, hours and iterations, script rewrites, fact-check with sources, direction and edit, licences, voice ledger, render hashes, publishing package) from files that already exist in the workspace, with redaction of private data, plus a contestation template for when a platform flags a video as reused, repetitive, 'inauthentic' or mass-produced. Use when preparing a monetization appeal, auditing how defensible the channel is, or when asked for proof of original work."
---

# Evidence dossier (proof of human work)

Platform policies target templated, mass-produced content. If a video is flagged, an appeal is stronger with a dossier that shows the work. This skill
**collects what already exists**; it generates no media, calls no API and spends nothing.

## What it builds
For each video in your manifest, a folder `runs/_provas/<date>_<channel>_<slug>/` with:
- `README.md`: timeline, who did what (the human owner decides and reviews; the agents draft), estimated hours and iterations (a floor);
- `INDICE.md`: files by category with sha256 (script versions, fact-check, direction and edit, material and licences, voice, renders, covers, publishing package);
- `evidencias.json` and the copied small text/image files. **MP4 and audio enter by hash and size only.**
- a top-level `runs/_provas/README.md`: index + a contestation template (public policy quotes with dates read, appeal steps).

## Setup
```
mkdir -p dossier
cp <skills>/evidence-dossier/videos.example.json dossier/videos.json     # one entry per video: slug, block, video_id, date, title, work description
# optional: dossier/redact.txt = extra regexes to hide (account names, project ids, partner names), one per line
```

## Run (from the workspace root)
```
python <skills>/evidence-dossier/collect.py                 # every video in the manifest
python <skills>/evidence-dossier/collect.py <folder-text>   # only folders containing this text
python <skills>/evidence-dossier/collect.py --descobrir     # IDs that appear in upload records but are missing from the manifest
python <skills>/evidence-dossier/collect.py --so-indice     # rebuild only the top-level index
```
Output text is pt-BR (reference implementation); translate the category titles and `L.append(...)` lines for another language.

## Rules
- Built-in redaction hides account e-mails, channel IDs, API keys, the OS user path and voice IDs in everything copied or written; add your own patterns in `dossier/redact.txt`.
- Before sending anything to a platform, re-read the dossier for leaks (internal names, private accounts).
- Only claim what the dossier shows; if a folder lists "Lacunas desta coleta" (gaps), resolve them before citing that item.
- Re-read the platform's current policy page before an appeal: deadlines and buttons change. The template's quotes are dated; check them.
