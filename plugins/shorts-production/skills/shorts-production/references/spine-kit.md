# Spine kit: the reusable pieces of every long video

Project decision: a long video must cost as little as possible to make.
So the opening, transitions, cards and ending are **not** made per video. Each channel has a
**kit**, rendered **once**, and every long video reuses it. Only three things are new each week:
1. **The blocks:** they already exist, because they are the week's Shorts rendered in 16:9.
2. **A few voice lines:** promise, outro and the narrated bridges, if any. Edge TTS is free and takes seconds.
3. **Text on the cards:** "#n", titles and labels. This is an overlay on a ready-made clip and takes seconds, with no full render.

Assembling the video is an ffmpeg join plus overlays, not a render.

## The kit (per channel, in `brand/kits/<slug>/`, 16:9; 9:16 copies for the TikTok cut if needed)
Generator: `engine/kit.py`.
- `build` renders the fixed pieces plus samples. It takes about 2 min, and it is deterministic, so the mp4 and wav files are not committed.
- `card` / `title` / `rehook` render the param pieces, about 4 s each.
- A new channel copies the file and changes `STYLE` only.

Reference deployment (a pt-BR collage channel): the kit consists of `K-STING_1..3`, `K-BG` (promise and bridges), `K-OUTRO`, `K-END`, `audio/` (bed_1..3, sting_1..3, whoosh, rip, thump) and `samples/`.

| Id | Piece | Made | Varies per video | Length |
|---|---|---|---|---|
| K-TITLE | Title card (the channel's card animation) | once | text: at most 5 words | 2 s |
| K-PROMISE | Background for the promise (channel texture + soft motion), with a caption area | once (loop) | voice + captions | 8 to 12 s |
| K-CARD | Chapter card: paper rip in, sting | once | "#n", title, label | 1.5 s |
| K-STING | Short vignette between blocks (paper rip + whoosh), no voice | once (2 to 3 variants, rotated) | nothing | 1 s |
| K-BRIDGE | Background for a narrated bridge, with a caption area | once (loop) | voice + captions | 5 to 8 s |
| K-REHOOK | "AINDA VEM" card with a slot for a blurred frame | once | frame from a later block + 1 line | 3 s |
| K-OUTRO | Background for recap, prompt and next | once (loop) | voice + captions | ~15 s |
| K-END | End screen: background + music, 2 empty areas for the Studio elements | once | nothing | 20 s |
| K-AUDIO | Sting, whoosh, 2 to 3 music beds | once | nothing | n/a |

A new channel makes its kit **once**, during `channel-creator` (fonts, colours and texture
from its profile). Changing the kit later is allowed (a "season"), but never every week.

## How much spine a video gets: the preset
`episode.json` → `"preset"`. Each bridge can also be overridden one by one (`"kind"`).

| Preset | Between blocks | Re-hooks | Voice lines per video | Use when |
|---|---|---|---|---|
| **lean** | K-CARD only | none | promise + outro | the cheapest; needs ~15 blocks for 10 min |
| **standard** (default) | K-STING + K-CARD; every 3rd one narrated (K-BRIDGE) | yes | promise + 4 to 5 bridges + re-hooks + outro | the normal week |
| **full** | every bridge narrated | yes | promise + all bridges + re-hooks + outro | a theme with a real story connecting the items |

`episode.py plan --preset <lean|standard|full>` sets the bridges. `check` applies the bridge
rules (types, variety) only to the narrated ones.

## The hub (optional, costs extra)
A per-video hub (map with pins, timeline, board) is drawn for each video, so it is **not** part
of the kit. The default is `"hub": "NONE"`: the K-BRIDGE / K-PROMISE backgrounds play its role.
Turn it on (`MAP`, `TIMELINE`, `SCALE`, `BOARD`) only when the theme pays for it. For example,
a channel about places can use `MAP` (the map scene already exists in the block engine).

## Why this is fine under YouTube's inauthentic-content policy
Reusing an opening, a vignette and an end screen is what every TV show does. In the series
model (CONTEXT "TV e séries"), the frame repeats. What must vary is the content:
- the blocks, the promise, the opinion lines (takes), the narrated bridges and the prompts;
- and at least 2 knobs per week: preset, hub, prompt type, music bed, vignette order.

`episode.py check` blocks repeated sentences against the channel's last 4 videos and a week that is too close to the previous one.
