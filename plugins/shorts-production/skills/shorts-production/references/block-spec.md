# Block spec: a Short is a data file, not code

Project decision: the Shorts generator is **generic**. A new Short (= a block of
the weekly long video) is a `blocks/<id>.json` file. `engine/block.py` turns it into:
- the Short (9:16, with the loop ending);
- the long-video block (16:9, `--wide`, no loop).

If a Short needs a visual that the scene library doesn't have, add the scene to `SCENES` in block.py
**once**, document it here, and every later Short can use it. Never write a one-off renderer again;
fato4.py was the hand-made prototype the library came from.

```
python engine/block.py check  runs/<slug>/<week>/blocks/<id>.json        # rules, before any render
python engine/block.py render runs/<slug>/<week>/blocks/<id>.json        # Short 9:16
python engine/block.py render runs/<slug>/<week>/blocks/<id>.json --wide # block 16:9
python engine/block.py render <spec> --frames 0.5,4,9                    # preview PNGs only
```

Voice: Edge TTS (free), one mp3 per line, cached by text. A fix in one line re-voices only that line.
Frames are drawn in parallel on CPU cores - 2 (`--jobs N` to change, `--jobs 1` = serial); the output is
identical to a serial render. About 1 min per format for a 30 s block on the 10-core PC.
Example: `examples/blocks/example-number.json` in this repo (a runnable 4-line block).

## File
```json
{
  "channel": "my-channel", "id": "example", "form": "MAP", "chapter": "Example town (SP)", "theme": "collage",
  "voice": {"rate": "+10%"}, "line_gap": 0.12, "music": {"seed": 21, "bpm": 110}, "loop": true,
  "lines": [
    {"text": "Nessa cidade do Brasil... é proibido morrer?", "say": "(optional spoken variant)",
     "keep": "dim (optional: keep the previous shot, darkened)", "take": false,
     "beats": [ {"scene": "card", "text": "NESSA CIDADE", "slot": "top"},
                {"scene": "stamp", "text": "PROIBIDO MORRER?", "at": "proibido"} ]}
  ]
}
```

**Lines:** one voice line each. `text` is both the captions and the voice; `say` overrides only the voice.
`take: true` marks the line that carries the channel's opinion.
`wide: true` marks a **depth line**: it is voiced and shown only in the long video (16:9 `--wide`);
the Short skips it. Use it to give the long video more substance (context, numbers, who/when) without
slowing the Short. Never put depth lines in the first two lines (the long video's cold open cuts after line 1).
Depth lines are part of the fact-check hash like any other line. `check` prints the long-video length.

**Pace (project default):** voice `rate` +10% and `line_gap` 0.12 s (pause between lines; default 0.22).
Don't slow the voice down to reach a length: add substance (depth lines) instead. Short target 25 to 45 s.

**Beats:** visuals on the line's timeline.
- `at`: when the beat starts.
  - omitted or 0: the line start;
  - a word of the line: when that word is spoken;
  - `"33%"`: a fraction of the line;
  - a number: seconds after the line start.
  - `delay` adds seconds on top.
- **Shots:**
  - Each line starts a new shot, unless it has `keep`.
  - `cut: true` starts a new shot inside a line.
  - Inside a shot, beats add up.
  - Every new beat gives the frame a small punch-in zoom.
- **Position:**
  - `slot`: top 300 / upper 460 / center 780 / lower 1000 / bottom 1150, in the 9:16 band.
  - `dx` / `dy` nudge it; `x` is absolute.
  - `tilt` sets the angle. It alternates automatically when omitted.

## Scene library (SCENES in block.py)
| Scene | Params | Use |
|---|---|---|
| `card` | `text`, `font` title/serif, `size` XL/L/M/S, `style` paper/yellow/red/alert | Torn-paper text card (the main element) |
| `stamp` | `text`, `size` (px), `tilt`, `instant` | Red rubber stamp: PROIBIDO, LOTADO, 2005 |
| `icon` | `icon`: `tomb` (`no`, `scale`), `gate`, `road_sign` (`text`, `top`), `doc` (`text`, `sub`) | Drawn props |
| `no` | `r` | The red "prohibited" sign over whatever is under it |
| `count` | `icon`, `n`, `cols`, `dur` | Icons filling a grid (the tombs that fill up) |
| `number` | `value`, `prefix`, `suffix`, `size`, `dur` | Big number counting up (NUMBER form) |
| `before_after` | `before`, `after`, `before_tag`, `after_tag`, `gap` (s until the after side lands, default 0.35) | Two cards side by side (BEFORE-AFTER form) |
| `art` | `art` (file name in brand/art, e.g. `snake`), `size` (default 240), `from` (left/right/top/bottom fly-in), `x`/`dx`/`dy` | Illustration sticker (free-license art, see brand/art/README.md): pops in, floats and wobbles. Use one or two per line to fill empty space with what the narration says. Not part of the fact-check hash. |
| `clip` | `clip` (name in brand/footage/manifest.json), `mode` (`full` default, or `frame`), `dark` (tint 0-255, default 120 full / 0 frame), `start` (s into the clip), `rate`, `w` + `x`/`dx`/`dy`/`tilt` for frame | Real footage (free licence only, added with engine/footage.py; see brand/footage/README.md). `full` fills the frame behind the cards and must be the line's FIRST beat; in 16:9 it fills the whole wide frame. `frame` is a tilted photo window that pops in. Keeps playing under a `keep: "dim"` line. Counts as visual change. `check` prints the CREDIT lines that go in the description. Not part of the fact-check hash; never put footage where it could be read as showing the actual place or people of the fact (use it for the generic thing said: fireworks, rain, a beach). |
| `map` | `stops`: `[{label}, {at, uf, label}, {at, uf, city, label, sub, zoom}]` | IBGE map zoom Brazil → state → city, any of the 5,570 municipalities (downloaded once into geo/) |
| `city_shape` | `city`, `uf`, `fill` water/red/green/yellow | One municipality's outline filling with colour |
| `dim` | `alpha` | Darkens what is under it (used by `keep: "dim"`) |

## Rules checked by `block.py check` (render refuses on errors; `--draft` only for tests)
- `form` is set: MAP, BEFORE-AFTER, QA, NUMBER, MYTH-FACT or STORY. `episode.py` then requires at least 3 forms per long video, never more than 3 in a row.
- **Fact-check gate:** the block is VERIFIED in `runs/<slug>/<week>/fact-check.json`, recorded by the
  `fact-checker` skill (`fact_record.py`), with at least 2 sources, and its text hasn't changed since
  (hash of narration + on-screen text). The spec itself never says it's verified.
- **True tense:** a present-tense claim ("é proibido") needs `--in-force` in the fact-check record,
  and that in-force check must be at most 14 days old (re-check "still in force?" in the publishing week).
  Write fixed dates ("desde 2023", "no fim de 2025"), never "hoje" / "atualmente", which age.
  Otherwise use "era" / "já foi", or **ask it as a question** ("é proibido morrer?"). A question is not a claim, and the video answers it.
- The hook has a visual at 0 s. Line 1's 0-s beats are drawn already settled at frame 0 (no pop-in), because frame 0 is
  the swipe decision. Put the fact's **picture** there (icon, art, stamp, clip or map), not only text cards: the top
  pt-BR curiosity Shorts fill the screen with the subject at 0 s (pace comparison against top performers).
- Every `at` word exists in its line, and every scene exists in the library.
- Warnings:
  - a duration outside 30 to 45 s;
  - no visual change for more than 2.5 s;
  - no opinion line;
  - frame 0 shows only text cards.

**Sound effects (Shorts default):** the 9:16 render adds a synthetic whoosh into each new shot and a short
pop on each new element or map stop (frame 0 stays clean, at most one sound per 0.3 s), about 18 dB under the voice.
The 16:9 long-video blocks have none. `"sfx": false` in the spec turns them off; `"sfx": true` turns them on in 16:9.

## How a writer fills it (shorts-writer)
1. Write the lines (30 to 45 s, hook first, payoff, a loop line at the end).
2. Mark the opinion line.
3. For each line, pick 1 to 3 beats so that something changes every 1 to 2 s, anchored on the
   words that carry the meaning (the name of the place, the number, the "proibido").
4. Run `check`, then `--frames` for a quick look, then `render`.
