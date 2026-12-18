# Decision log

Rules that shaped this setup, each with the reason, the setting that tunes it and where it is enforced. They are **defaults from one real operation** (a small multi-channel Shorts + long-form portfolio). Treat them as a starting point: change the knob in your `CONTEXT.md`, and record your own deviations in your own log.

Legend: **Enforced by** = `code` (a script refuses), `skill` (an agent instruction), `human` (the owner decides).

| ID | Decision | Enforced by |
|---|---|---|
| D01 | Nothing is published without the owner's approval; always schedule | human + skill |
| D02 | One dedicated project account; secrets only in `.env` | human + skill |
| D03 | Fact-check gate is a file the renderer enforces | code |
| D04 | Two independent sources, one primary; three verdicts; 14-day in-force window | code + skill |
| D05 | No health/finance/legal/political advice by synthetic voice | skill |
| D06 | Every video has an original element and an opinion | skill |
| D07 | Batch variety: at most 3 of 12 with the same opening or closing | code |
| D08 | Hook-overlap check against own and reference channels | code |
| D09 | Prove the format before adding channels (launch gate) | human + skill |
| D10 | No concealed ownership or detection evasion | human |
| D11 | Weekly series theme; long first, Shorts daily (**superseded by D21**) | skill |
| D12 | A Short is a data file (JSON block spec) | code |
| D13 | Free voice is the default; paid voice is opt-in, ledgered and cached | code + human |
| D14 | Narrate once, reuse the audio | code |
| D15 | Voice speed +15%, pauses ≤ 0.2 s | code + skill |
| D16 | Something changes on screen every 2–3 s; visuals follow the words literally | skill + code |
| D17 | Reveal values hold ≥ 1.5 s | code |
| D18 | The first second is designed | skill + code |
| D19 | Like/comment ask comes before the closing line; the Short loops | skill + code |
| D20 | Closing question and CTA are one sentence; no question before the CTA | skill |
| D21 | Shorts-first: mature the Short, then assemble longs from Shorts | human + skill |
| D22 | Overlap and safe-area check on every render | code |
| D23 | Free licences only, with a manifest | code + skill |
| D24 | Footage is illustration; fakes only if visibly illustrative | skill |
| D25 | Metrics collected on request, not on a timer | human |
| D26 | Renders are light on the machine (2 jobs, low priority) | code |
| D27 | The local studio (PANDORA) is adopted in phases and judged by retention | human |
| D28 | Local voice clone evaluated and discarded; paid voice chosen; only your own voice | human |
| D29 | Vet outside advice before adopting it | skill + human |
| D30 | Multi-agent hygiene and a handoff file for backup agents | skill + hook |
| D31 | Sources go in a pinned comment after a video is live | skill |
| D32 | Multilingual in two stages: metadata first, then channel per language | skill |
| D33 | Keep an evidence dossier of human work | code |

---

## Trust, approval and risk

### D01 Owner approval; always schedule
- **Rule:** no Short, long video, post or comment goes public without an explicit go from the owner. Schedule instead of publishing; schedule long videos ≥ 24 h ahead (minimum 3 h). Altered/synthetic-content label ON on every upload.
- **Why:** a published mistake cannot be unpublished from search caches and recommendations; a scheduled one can still be fixed. The label is the platform's own disclosure rule for synthetic voice.
- **Knob:** `publish_policy` in `CONTEXT.md` (`approve-then-schedule` default).
- **Where:** `shorts-pipeline`, `distribution` skills.

### D02 Dedicated account, secrets in `.env`
- **Rule:** run the project from one dedicated account and cloud project, never your personal one. Keys live in `.env` and are never printed, opened by an agent, pasted in chat or committed. Confirm the account before touching the cloud console. Documents that leave the workspace omit account emails and IDs.
- **Why:** a quota or policy problem on the project must not touch a personal account; a leaked key is the cheapest way to lose a channel.
- **Knob:** `google_account`, `gcp_project` (labels only; the secret is in `.env`). `scripts/check_portability.py` scans for key shapes.

### D05 No YMYL advice by synthetic voice
- **Rule:** health, money, legal and political advice is out of scope for AI voice or avatar channels.
- **Why:** highest policy risk and the highest harm if wrong.
- **Where:** `shorts-ideas`, `originality-guard`, `channel-creator` red lines.

### D09 Prove the format first; launch gate
- **Rule:** no new channel until the current format meets a stated bar (default: ≥ 5 of 9 Shorts with ≥ 45% "stayed to watch" and ≥ 1 Short above 5k views). Then launch more channels through a gate (profile review, independent reviewer, owner approval).
- **Why:** a second channel on an unproven format doubles the cost of the answer. Platforms can judge an owner's channels together, so one risky channel can drag the rest.
- **Knob:** `strategy`, and the bar in `channel-ops/skills/channel-creator/references/portfolio-strategy.md`.

### D10 No concealment
- **Rule:** no anti-detect browsers, proxies or hidden accounts to split ownership. Protect the portfolio by making every channel safe, and pause the risky one early.
- **Why:** concealment is itself a policy violation and turns a fixable problem into a ban.

## Truth and originality

### D03 The fact-check gate is a file
- **Rule:** before any voice or render, each block has an entry in `runs/<slug>/<week>/fact-check.json` with verdict, sources, who checked, date, and a **hash of the claim text**. The renderer recomputes the hash; a changed claim, a missing entry or a non-VERIFIED verdict stops the render.
- **Why:** a rule only in a prompt gets skipped under time pressure, and a script edited after the check silently ships unchecked claims.
- **Knob:** `fact_check` in `CONTEXT.md` (`required` default). Do not turn it off for a monetized channel.
- **Where:** `fact-checker/scripts/fact_record.py`, `shorts-production/engine/block.py`. The hash keys list is duplicated in both and a test keeps them equal.

### D04 Sources and verdicts
- **Rule:** at least two independent sources, at least one primary when one exists; verdicts VERIFIED / FIX / DROP, with URLs. Translations are checked too. A VERIFIED entry carries an "in force" window of 14 days: after that, re-check, because facts and links move.
- **Why:** "two blogs copying one article" is one source. The URLs become the pinned comment (D31).
- **Knob:** the window length in `fact_record.py`.

### D06 Teach and opine; original element
- **Rule:** each long video has an opinion line per block and at the close. Each Short has something that is ours (research, angle, a line of opinion). Templates are starting points.
- **Why:** the "inauthentic/repetitive content" policy targets mass-produced sameness, not a recognisable frame. Repeated frame is allowed; repeated content is not. For Shorts the bar is stricter.
- **Where:** `knowledge/anti-inauthentic-rules.md`, `originality-guard`.

### D07 Batch variety
- **Rule:** in a batch of 12, at most 3 share the same opening or closing pattern.
- **Why:** variety inside a week is what makes a batch look made by a person.
- **Where:** `originality-guard/scripts/batch_variety.py` (mandatory at gate 2).

### D08 Hook overlap
- **Rule:** compare new hooks to your own recent ones and to reference channels' hooks; rewrite near-duplicates.
- **Where:** `originality-guard/scripts/hook_overlap.py` (reads `dashboard/channels.json`).

### D24 Footage is illustration
- **Rule:** generic footage is never captioned as another place; a generated image is used only if it is visibly an illustration; no copyrighted characters. Use "dramatisation" labels when re-creating.
- **Why:** a wrong-place caption is a fabricated fact.

## Writing and editing (the Shorts standard)

The detail and numbers are in [`shorts-standard.md`](shorts-standard.md); the decisions:

### D12 A Short is data
- **Rule:** each Short is a JSON spec (`lines`, `scene`, `voice`, `theme`). Rendering is deterministic: same spec, same video.
- **Why:** reviewable, diffable, re-renderable on cached audio at zero voice cost, and easy for an agent to write.

### D15 Voice +15%, pauses ≤ 0.2 s
- **Rule:** time-stretch narration by about 15% (tempo on cached audio; speed on new takes); no pause longer than ~0.2 s unless it sets up a reveal.
- **Why:** reviewing early Shorts showed slow narration was the loudest "boring" signal. **Knob:** spec keys `tempo`, `max_pause`, `hold` (theme defaults 1.15 / 0.2 s / 1.5 s in `engine/block.py`; override per block).

### D16 Something changes every 2–3 s; literal visuals
- **Rule:** a cut, zoom, entering element or new image every 2–3 s. The picture shows what the line says: "sweeping" shows sweeping; a named place shows that region; a mechanism with measurements gets a diagram.

### D17 Hold the value
- **Rule:** a number or answer stays on screen ≥ 1.5 s after it is revealed.

### D18 The first second
- **Rule:** frame 0 already moving and carrying a 3–5 word hook readable without sound; voice starts ≤ 0.1 s; first sentence ≤ 2 s, concrete and surprising, "you" when possible; a whoosh at 0; in the first 3 s promise the end (an open loop closed only by the last line); never open with context ("In this town…", "In 1890…").
- **Why:** the measured bottleneck: most viewers swipe in the first seconds. **Origin:** see case study for the hook data.

### D19 Ask before the last line; loop
- **Rule:** one sincere like/comment request, recorded once per voice and reused, **before** the final line. The final line closes the Short and flows back into the opening so the loop replays.
- **Why:** ending on the ask makes viewers leave on the ask; ending on the payoff keeps the replay.
- **Reconciliation:** older versions of the writing skills said "one ask per Short, no like-and-subscribe". The standard now is: exactly one ask, empathetic, merged with the closing question (D20), never bait ("like if you agree 100%"), never repeated.
- **Knob:** `engine/cta.json` per language.

### D20 One closing sentence
- **Rule:** the closing question and the CTA are a single sentence ("Would you stay or leave? Tell me in the comments."). No closing question before the CTA.
- **Why:** a question followed by more speech is a second chance to swipe.

### D22 Overlap and safe area
- **Rule:** no layers overlap and nothing sits in the platform's UI zones; every render runs `overlap.py`.

### D14 Narrate once
- **Rule:** write the long script once, narrate once, and reuse the cut audio for the Shorts. Voice cache is keyed by text hash.
- **Where:** `elevenlabs.py` cache; ledger in `runs/_elevenlabs/usage.log`.

## Production economics

### D13 Free voice by default
- **Rule:** the default voice engine is Edge TTS (free). Paid engines (ElevenLabs) are opt-in per channel; every call is ledgered and a preflight refuses a batch that needs more characters than the credits left.
- **Knob:** `voice_engine`, `budget` in `CONTEXT.md`. See `docs/costs.md` for the four options.

### D26 Light renders
- **Rule:** `--jobs 2`, low CPU priority; one FFmpeg at a time; use a fast preset for tests and the slow preset only for the final render.
- **Why:** you will be on the same machine.

### D23 Free licences only
- **Rule:** footage and music from public-domain, CC0, CC BY (credit), or the platform's free terms. Exclude share-alike, non-commercial and no-derivatives. Every file is in `brand/footage/manifest.json`.

## Strategy

### D11 → D21 Long-first superseded by Shorts-first
- **D11 (original):** one theme per week; publish the long video first; then one Short per day pointing to it.
- **D21 (current):** mature the Short model first; long videos are assembled from Shorts plus transitions; additional channels reuse the same model with a new look.
- **Why the change:** the Shorts loop gives a feedback signal in days, a long video in weeks.
- **Knob:** `strategy: shorts-first | long-first`. `shorts-pipeline` supports both.

### D25 Metrics on request
- **Rule:** collect and report metrics when asked, not on a timer.
- **Why:** a timer produces reports nobody reads and spends API quota. **Knob:** `metrics: on-demand | daily`.

### D27 Local studio adopted in phases
- **Rule:** a local video studio (PANDORA) can be used for all content, introduced channel by channel, keeping the fact-check and originality rules, and judged by retention against the previous format.
- **Why:** adopt a tool because the numbers improve, not because it is new.
- **Where:** `plugins/pandora-direction` (integration, experimental).

### D32 Multilingual in two stages
- **Rule:** A: one main language per channel, other languages in title/description/subtitles (audio tracks when available; recheck monthly). B: a channel per language reusing checked facts.

## Voice and cloning

### D28 Local clone discarded; paid voice chosen
- **Rule:** clone only your own voice, with consent. A local clone (Chatterbox, PANDORA's OmniVoice) was evaluated and **discarded for quality**; the setup uses a paid cloned voice (ElevenLabs Instant Voice Clone) for the owner's voice, alternating with a library voice. The local clone code remains in `engine/voiceclone.py` as an option.
- **Why:** audible artefacts at Shorts speed lost more retention than the cost saved.
- **Knob:** `voice_engine: edge | pandora | chatterbox | elevenlabs`.

## Working with agents

### D29 Vet outside advice
- **Rule:** advice from videos or courses is summarised and checked against your rules and data before it becomes a rule. A bare video link means "summarise and vet in chat"; it does not change the rules.

### D30 Multi-agent hygiene
- **Rule:** stage only your own files; never `git add -A`; watch line endings; read another agent's handoff before continuing; use `agent-handoff` to leave notes when a quota ends. Before resuming after a break, read your own thread first.

### D31 Pinned comment with sources
- **Rule:** after a video is live, post and pin a comment listing the sources. A recurring task finds videos without one (IDs only from upload records, never typed).
- **Where:** `distribution/skills/post-publish-comments`.

### D33 Evidence dossier
- **Rule:** keep a record of human work (iterations, time, decisions) per video, for appeals and for the platform's review.
- **Where:** `channel-analytics/skills/evidence-dossier`.
