# Principles

The decisions in [`decision-log.md`](decision-log.md) came from running real channels. These are the ideas underneath them, stripped of any one channel. Each one is a rule you can keep, tune or drop in your own `CONTEXT.md`.

## 1. Gates are files, not good intentions
An agent (or a person in a hurry) will skip a step that is only written down. Anything that must not be skipped is a **file the next step refuses to run without**. The fact-check record is the model: the renderer reads `fact-check.json`, compares a hash of the claims, and stops. Prefer a small contract that code enforces over a long instruction that an agent may forget.

## 2. Prove the format before multiplying it
One channel, one format, a measurable bar (a share of Shorts that hold viewers, one Short that breaks out). Only then add channels or languages. A second channel built on an unproven format doubles the cost of finding out it does not work.

## 3. The channel is the unit of risk
Platforms judge a whole channel (and often everything under one owner or one ad account) for "inauthentic" or "repetitive" content. A portfolio is only as safe as its weakest channel, so: launch gate for new channels, pause risky ones early, never hide ownership or evade detection.

## 4. Original element in every video
Reused frames or a template are fine. Reused content is not. Every video carries something that is ours: research with a primary source, an opinion line, a new angle. If you cannot name it, do not ship it. Templates are starting points; vary thumbnail, title structure, script and edit week to week.

## 5. Truth is cheaper to keep than to repair
Never invent a fact, event, quote or emotion, including in titles and thumbnails. Two independent sources, one primary when it exists. A wrong fact in a faceless channel is the whole product failing. Keep the evidence (the sources become the pinned comment).

## 6. Measure, then change one thing
Retention numbers beat taste. Keep an append-only scoreboard (topic type × format × hook type × length), read it before planning the next week, and change one variable at a time. Collect metrics when asked, not on a timer that nobody reads.

## 7. Generate once, reuse everywhere
Voice is the only real money in the pipeline. Narrate once, cache by text hash, reuse the audio in the Shorts cut from a long video, and re-render visuals on cached audio for free. Free engines are the default; paid ones are opt-in and ledgered.

## 8. Free sources, recorded licences
Only footage and music whose licence you can write down: public domain, CC0, CC BY with attribution, or the platform's free-to-use terms. No share-alike, non-commercial or no-derivatives. Keep a manifest. Real footage is illustration, never captioned as another place.

## 9. The owner approves; the agent proposes
Nothing is published, scheduled or posted without an explicit go from the owner. Agents draft, check, render and package; a human decides. Scheduling beats publishing directly. The owner's face and voice are used only with consent and only the owner's own.

## 10. Secrets stay out of the repo and out of the chat
Keys live in `.env` (git-ignored). Agents never print, open, paste or commit them. Documents that leave the workspace (reports, dossiers, READMEs) omit account emails, private IDs and credentials.

## 11. Small decisions get a knob
Every rule here has a reason and a setting. When your channel differs (other language, other length, other platform), change the setting in `CONTEXT.md`; do not edit the skill. If a rule turns out wrong, record the new decision in your own log and mark the old one superseded rather than deleting it.

## 12. Many agents, one tree
Parallel agents on one checkout need hygiene: stage only your own files, never `git add -A`, keep a handoff note when one agent runs out of quota and another takes over, and treat another agent's files as read-only unless told otherwise.

## 13. Vet advice before adopting it
Guru videos, course rules and "growth hacks" are inputs, not instructions. Check each one against your own rules and your own data; adopt it only if it fits and write down where it came from and what you expect it to change.
