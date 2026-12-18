# Collage kit (vertical 9:16, local)

A converter plus an HTML/Canvas template that turns a **block spec** (`runs/<channel>/<week>/blocks/<id>.json`) and its **cached narration**
into a vertical collage Short, in a few lines of per-video "direction" (`direcao.json`, about 20 lines, the only text an agent writes).
No credits are spent: it reads the audio and word timings already cached by the voice step.

```
python spec2colagem.py runs/<channel>/<week>/blocks/<id>.json --plano                     # dry run: one line per spoken line, writes nothing
python spec2colagem.py runs/<channel>/<week>/blocks/<id>.json --so-direcao                # draft direcao.json only (no models, no browser)
python spec2colagem.py runs/<channel>/<week>/blocks/<id>.json --jobs 2 --velocidade 1.15 --render
```

Run from the workspace root. Needs Python 3 + NumPy, FFmpeg (NVENC optional), Chromium (Playwright) and, for the motion packs,
**PANDORA installed separately**: point `--pandora` (or the `PANDORA_HOME` environment variable) at its folder. Without `--render` it only prepares the
page, audio, previews and QA.

## What is here
| File | Role |
|---|---|
| `spec2colagem.py` | the converter (spec + cached audio -> page, timeline, QA, MP4) |
| `direcao.py` | builds/validates the per-video direction (hook words, object, crop, opening, closing card) |
| `catalogo.py` | local illustration catalogue and credits |
| `base.html`, `estilos.js` | the vertical template and style switch (collage, archive, map, explainer, line art, data, orbital) |
| `rio.js`, `estacao.js`, `nivel.js` | **example scene modules** (a river story, a seasonal rail, a cross-section/level) written for specific episodes; copy the pattern, not the content |
| `qa.cjs` | automatic QA: paint area per layer group, opening motion, voice start, first-sentence length |
| `README.pt-BR.md` | the full original documentation (Portuguese), including the rules for hook, CTA and credits |

## Honest limits
- Experimental and tied to one reference workspace; the unit tests depended on that workspace's `runs/` and are not shipped.
- The motion packs come from PANDORA and from `mg-styles-15` (MIT); neither is redistributed here (see `integrations/integrations.json`).
- Promise, interpretation, factual identity of photos and voice continuity still need human review.
