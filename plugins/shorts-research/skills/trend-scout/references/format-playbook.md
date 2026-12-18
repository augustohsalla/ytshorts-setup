# Format playbook: picking the best format for each topic

For each trend, the scout picks **how** the Short should look and move, based on
what is working right now for that kind of topic, our own results, and what we can
make for free. "Format" here means visual style + structure + pace + audio.

The pick must come from the channel's **format palette** (in its profile). The
palette keeps the channel recognisable; the scout chooses the best fit inside it. A
format outside the palette can only be suggested as a test (section 4).

## 1. Format codes
| Code | What it looks like | How to spot it in a viral Short (thumbnail, title, first frame) | Our route (see `shorts-production/references/video-tools.md`) | Cost / time |
|---|---|---|---|---|
| COLLAGE | Paper cut-outs, torn edges, real photos, highlighter, map pins (Vox-like) | Torn paper, photos with white borders, yellow marks, newspaper bits | Our Pillow collage renderer (tools/render-poc/fato-v2) or huashu (Vox grammar) | Free, fast |
| MAP-ZOOM | Satellite/map zooms into a place, pins, borders | A map or satellite view in frame 1, a place name in the title | Collage renderer with public-domain maps (Natural Earth, OSM with attribution) | Free, fast |
| DOODLE | Hand-drawn lines that draw themselves, white or paper background | Line drawings, marker style, stick figures | anidoodle | Free, medium |
| DIAGRAM | Clean animated diagram, arrows, cutaways, numbers that move | Labelled diagrams, cross-sections, equations | manim (ManimCE) or huashu (3b1b grammar) | Free, medium |
| KINETIC-TEXT | Big words that animate to the voice or beat, little or no imagery | Huge text in the first frame, one word per beat | Pillow + ffmpeg, huashu (kinetic type) | Free, fast |
| SPLIT-SCREEN | Two halves compared (A vs B, two paths) | A vertical or horizontal divider, "vs" | Pillow + ffmpeg | Free, fast |
| RANKING | Numbered countdown, items stacking or a tier list | "Top 5", "do pior ao melhor", numbers on screen | Collage or kinetic text with a ranking frame | Free, fast |
| STORYBOOK | Illustrated scenes telling a story (legend, history) | Painted or cut-out characters, scene changes | Drive storytelling skills, anidoodle | Free, slow |
| DATA-CHART | Bars or lines racing, a number growing | Charts, big numbers, "%" | huashu (finance charts), matplotlib + ffmpeg | Free, medium |
| PHOTO-REAL-AI | Photorealistic generated scenes | Glossy realistic images, cinematic look | Paid tools only | **Not allowed now** (costs money, needs AI label, higher inauthentic risk) |
| STOCK-LOOP | Stock footage under a TTS voice | Generic b-roll, mismatched clips | n/a | **Never**: the pattern YouTube removed channels for in Jan 2026 |
| FACE-CAM | A person talking to camera | A face in frame 1 | Needs the owner on camera | Only if the owner opts in |

Structure and pace are recorded next to the visual code:
- **Hook type:** claim, question, "proibido/impossível", number, POV, comparison (archetypes in `shorts-hooks/references/hook-archetypes.md`).
- **Length:** seconds.
- **Cuts:** seconds per visual change (target 1 to 2 s).
- **Audio:** voice (TTS / own), music only, trending sound.
- **Loop:** does the ending lead back into the start?

## 2. Default fit (starting point before we have our own data)
| Topic type | 1st pick | 2nd pick | Why |
|---|---|---|---|
| A place, a law, a city ("Nessa cidade...") | MAP-ZOOM + COLLAGE | RANKING (if several places) | The viewer needs to see *where*; a map in frame 1 is an instant hook (our v2 reference) |
| An animal or plant | COLLAGE (real photos) | DOODLE | People want to see the real animal; drawings explain the weird part |
| The body, physics, "how it works" | DIAGRAM | DOODLE | Cause and effect need arrows and cutaways |
| History, a story, a legend | STORYBOOK | COLLAGE (archive photos) | Characters and scenes carry a narrative |
| Numbers, money, records, "biggest/smallest" | DATA-CHART | RANKING | A growing number is the hook |
| Lists ("5 coisas...") | RANKING | KINETIC-TEXT | The countdown keeps people watching |
| Comparisons, choices, motivation | SPLIT-SCREEN | KINETIC-TEXT | Two sides on screen at once |
| A quote, a short idea, a mindset | KINETIC-TEXT | SPLIT-SCREEN | Words are the content |

## 3. How to decide, per trend
1. **Look at what is winning.** Run the scout with `--thumbs <dir>` and open the thumbnails of the top 10 to 15 Shorts for this topic (Read tool). Tag each with a format code, hook type and length (the length comes from the API). Watch the first 3 seconds of the top 3 in the browser when available. Never download videos.
2. **Count.** Which format codes appear among the top performers for this topic (weighted by score)? A format used by ≥3 different channels that are all doing well is evidence. One video is a data point.
3. **Check our own scoreboard.** The channel profile's "Format scoreboard" (filled by performance-review) beats outside evidence once a format × topic pair has ≥5 of our Shorts.
4. **Filter.** Keep only formats in the channel's palette, that we can make for free, and that pass originality-guard. If the winning outside format isn't in the palette, take the closest one from the palette and write down the gap.
5. **Pick** one format + hook type + length + cut pace + audio, with a confidence (high / medium / low) and one line of reasoning.

## 4. Explore vs exploit
- About 70% of a channel's Shorts use the best-known format for their topic type.
- About 30% test something: another palette format, a different hook type, or a different length. Label them `test` in the brief so performance-review can compare.
- A format from outside the palette can be tested at most once a week, and only if it fits the channel's look. If it wins 3 tests, propose adding it to the palette (channel-profile update).

## 5. Feedback loop
performance-review adds one row per Short to the profile's Format scoreboard: topic type, format code, hook type, length, views at 72 h, "viewed vs swiped away", average view duration. The scout reads it on the next run. This is how the system learns which format goes viral for which topic on *our* channels.
