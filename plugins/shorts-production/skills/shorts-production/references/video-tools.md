# Video-generation tools: what to use when

Reviewed in Dec 2026, read-only (nothing installed). Re-check before relying on it. shorts-production
uses this file to pick a production route. Re-check a repo before installing
it, because these projects change fast.

## Quick pick
| If the Short is… | Use first | Fallback |
|---|---|---|
| A fact / explainer / "how X works", faceless | **huashu-art-motion** (explainer grammars: Kurzgesagt, Vox, whiteboard, kinetic type, finance charts; portrait supported) | lemo-opuscar |
| A narrated story (history, myth, legend, "the story of…") | **Drive storytelling skills** (7 styles, vertical, VO-driven) | anidoodle, lemo-opuscar |
| Math, science, data or a visual proof | **manim** | huashu (3b1b grammar) |
| A cinematic mini-film in a distinctive look | **lemo-opuscar** (99 styles; set `--size 1080x1920`) | anidoodle |
| Hand-drawn / doodle / illustration that draws itself | **anidoodle** (9:16 built in, original music in code) | huashu |
| A fast, polished topic explainer with fully AI-generated visuals | **vox-director** (paid API) | huashu (Vox grammar, code only) |
| Promo for an app or website | **brag / brag-slim** | none needed |

Rule of thumb: **code-rendered tools** (manim, anidoodle, huashu, lemo-opuscar,
the Drive skills on a code route) cost tokens once and give repeatable,
original-looking output, which helps with the inauthentic-content rules.
**Generative-video tools** (vox-director) are faster to get looking rich, but cost
money for every second of video and need AI disclosure when the result looks
realistic.

## The tools

### huashu-art-motion (alchaincyf/huashu-art-motion)
- **What:** an agent skill that turns art styles and explainer "grammars" into animation. It has 36 art-style recipes, 9 explainer grammars (Kurzgesagt-like, Vox-like, whiteboard, 3b1b-like, storytime, kinetic type, Keynote UI, finance charts, presenter), parameterized clips from a JSON spec, and music synthesized in code. A QA script includes an "anti-slideshow" gate.
- **In → out:** narration or a topic, then a shot list, then MP4 (landscape or **portrait**, optional transparency).
- **Needs:** uv (Python), ffmpeg, Playwright Chromium. An image model is optional, only for characters.
- **License:** MIT. **Maturity:** active (last commit Nov 2026). **Catch:** the skill and most docs are in **Chinese**, which Claude handles fine but is harder for you to read.
- **Best for us:** the default engine for faceless explainer Shorts. The JSON-spec clips fit an automated pipeline well.

### Drive folder: "claude skills for editing storytelling reels" (7 SKILL.md files)
- **What:** 7 style variants of one skill, each turning a **mythology voiceover** into an animated vertical reel: Folk Scroll, Cutout Puppet, Luminous Temple Diorama, Painterly Storybook, Cinematic Cel-Shaded, Chibi Cartoon, and Pixel Art. They share the same production pipeline (sections 1 to 6): check inputs and tools → character bible → shot table timed to the VO → a 4 to 6s test shot → captions (SRT/ASS) + licensed music/SFX + mix targets (−16 to −14 LUFS) → MP4 at 1080×1920, 30fps, plus QA.
- **In → out:** your voiceover (Hindi, English or Hinglish) → reel.mp4 + captions.srt + a clean version + an asset manifest. If rendering tools are missing, it honestly outputs a production package instead.
- **Needs:** whatever's available: code (SVG rigs, canvas, Blender, FFmpeg) or connected image/video generators.
- **License:** none stated. Treat it as reference material and ask the owner before redistributing it.
- **Best for us:** the strongest **production checklist** of the set (character consistency, caption safe zones, audio mix, QA). It's written for Indian mythology, but the style direction plus the shared pipeline adapt easily to any storytelling niche, for example a "lendas brasileiras" channel. A good template for a per-channel style skill.

### lemo-opuscar (lemomo-ai/lemo-opuscar)
- **What:** 99 film styles in 15 categories. Each has a STYLE.md and a demo film. The agent directs, draws, scores and mixes a film **entirely in code** (canvas/WebGL rendered frame by frame, original scores from free sample libraries, TTS narration). It uses no video generation and no stock footage. You can make a custom style, for example your channel's brand.
- **In → out:** a one-sentence brief plus a style → MP4 (default 1920×1080; use `--size 1080x1920` for Shorts).
- **Needs:** Node 20+, ffmpeg 7+, Python 3.11+. About **30 to 60 minutes and a lot of tokens per film**. Three styles need an image generator.
- **License:** mixed. Code and demos are under several licences, but **docs and STYLE.md files are CC BY-NC 4.0 (non-commercial)**. Monetized channels are commercial use, so check with LemoLab before relying on its style guides.
- **Maturity:** very popular (20k stars), actively maintained.
- **Best for us:** signature-format channels with a distinctive look. Too slow to run for every Short at volume, but good for building a channel's visual identity once.

### anidoodle (alexgreensh/anidoodle)
- **What:** hand-drawn art written as code. It has 32 styles (pencil, watercolour, risograph, pixel art, sumi-e…), drawings that animate themselves as they're drawn, and music composed in code across 21 genres. Output is deterministic, so the same source gives the same video.
- **In → out:** a brief → PNG, MP4 with a score, GIF, WebM, or HTML. Supports **9:16** among 4 formats from one timeline.
- **Needs:** Node. An optional 373 MB sound library.
- **License:** Apache 2.0, so commercial use is fine. **Maturity:** active, polished.
- **Best for us:** "drawing reveal" Shorts (a satisfying-to-watch format) and a hand-drawn channel identity.

### manim (3b1b/manim)
- **What:** the Python animation engine behind 3Blue1Brown, for precise maths and diagram animation.
- **In → out:** a Python scene → MP4. Any resolution, including 1080×1920.
- **Needs:** Python, ffmpeg, LaTeX (for equations).
- **License:** MIT. **Maturity:** mature. **Catch:** this is Grant Sanderson's own version. The community fork (**ManimCE**, manim.community) is better documented and easier for an agent to use, so prefer it unless you need this one.
- **Best for us:** science, maths or data Shorts. Use it inside the huashu or production flow for precise diagrams.

### vox-director (alisa0808/vox-director)
- **What:** topic → a finished Vox-style paper-collage explainer. It writes a beat map, runs a style bake-off, creates keyframe posters with an image model, animates them with an image-to-video model, adds TTS narration and AI music, and assembles everything with ffmpeg. It has two human approval gates. There are also modes to restyle a talking-head video, anchor a photo in the collage, or add an AI presenter.
- **In → out:** a one-line topic → final.mp4 (16:9 or **9:16**).
- **Needs:** an **Atlas Cloud API key (paid, per generation**; for example the presenter mode costs about $0.36 per second), ffmpeg, Python + Pillow.
- **License:** MIT. **Maturity:** smaller project (52 files), last commit Oct 2026.
- **Catches:** it burns a **"Made with Atlas Cloud" watermark** by default, so change the config. It uses AI-generated visuals and voice, so the AI disclosure toggle must be on when they look realistic. A fully generated pipeline is exactly what the inauthentic-content rules look at, so keep a real original angle in every Short.
- **Best for us:** rich-looking explainers quickly, when the budget allows.

### brag / brag-slim (latent-spaces/brag)
- **What:** turns a software project or website into a 20-second launch video with music and share copy. `brag` uses HeyGen's Hyperframes. `brag-slim` uses only the tools already on the machine.
- **In → out:** a repo or URL → MP4 (landscape, **vertical 1080×1920**, or square).
- **Needs:** Node 22+, ffmpeg, and the Hyperframes CLI (full version only).
- **License:** MIT.
- **Best for us:** **little fit** for trending Shorts. Useful only for a tech or app-review channel, or for promoting your own tools.

## Not covered yet (gaps)
- **Voice:** no dedicated TTS or voice-cloning choice yet (lemo, huashu and anidoodle include basic TTS, and vox uses xAI TTS). Decide per channel in its profile.
- **Live action / screen recording:** none of these tools help. Use CapCut, DaVinci Resolve or ffmpeg templates.
- **Upload:** none of these tools upload. See shorts-production.
