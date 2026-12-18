# The Shorts standard

Defaults measured and tuned on real Shorts. Numbers are starting points: tune them against your own retention data (`performance-review`). Spec keys and engine behaviour are in `plugins/shorts-production`.

## Length and structure
- 30–45 s per block (a block is both a Short and a chapter of a longer video).
- Structure: **hook → proof in the first 2 s → explanation → twist → ask → closing line that loops to the hook**.
- A mid-Short "return" never repeats the opening; it brings a more surprising fact.

## Voice
- +15% tempo on cached audio (`tempo: 1.15`); new takes generated with speed 1.15.
- No pause > ~0.2 s inside or between lines (`max_pause`), except a deliberate pause before a reveal (`"pause"` key on a line).
- One voice, consistent timbre and accent through the whole Short: check per line with `voice_consistency.py` before delivering.
- Closing question with call-to-answer intonation (punctuation and emphasis). `eleven_v3` and later accept a spoken-style `say` text per line; see `elevenlabs-voice`.

## Picture
- Something changes every 2–3 s: cut, zoom, entering element.
- Literal visuals: the picture shows what the line says.
- Mechanisms with measurements get a diagram.
- Numbers/values hold ≥ 1.5 s after the reveal (`hold`).
- Layers never overlap; keep clear of the platform's UI zones (`overlap.py` on every render).
- Real footage as illustration only; free licences with a manifest.

## The first second (the measured bottleneck)
1. Frame 0 already moving, with a 3–5 word hook readable without sound.
2. Voice starts ≤ 0.1 s; first sentence ≤ 2 s, concrete and surprising, "you" when possible.
3. Whoosh at 0 s.
4. In the first 3 s, promise the end: a loop that only the last line closes.
5. Never open with context ("In this town…", "In 1890…").

## The ending
- One sincere ask for a comment and a like ("it helps a lot"), recorded once per voice and reused, **before** the final line.
- Closing question and ask are one sentence; no question before the ask.
- The final line closes the Short and flows into the opening so the loop replays.
- The TikTok cut renders with `--no-cta`, which drops the "related video" pill that points to a YouTube long video (no link on that platform). The spoken ask stays.

## Packaging
- Title structure and thumbnail change every week; thumbnail test (swap with five other channels).
- Category Education (or what fits), tags from the video's own topic, altered-content label ON.
- The sources become a pinned comment after going live.

## Checklist before delivering one Short
- [ ] fact-check VERIFIED and in force
- [ ] hook is a mystery or contradiction, not a bare number/law/place (see case study)
- [ ] voice +15%, no long pauses, consistent timbre
- [ ] change every 2–3 s, literal visuals, values held 1.5 s
- [ ] ask before the last line; loop works
- [ ] `block.py check` has no errors; overlap check clean
- [ ] originality gate (variety, overlap) passed
- [ ] owner approved; scheduled, not published
