# Third-party notices

This repository's own code and text are MIT ([`LICENSE`](LICENSE)). The items below are third-party material that is included, adapted or referenced. Licences were taken from project notes in December 2026: verify against the upstream before you redistribute.

## Included or adapted in this repository
### Vyral content skills (MIT)
Adapted into `shorts-hooks`, `shorts-writer`, `shorts-captions` and `shorts-ideas` (their `references/` and `assets/`; the original skill text is kept as `ORIGINAL-SKILL.md` in each). Upstream: https://github.com/vyralcontent/content-skills

```
MIT License

Copyright (c) 2026 Vyral

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Fonts (`plugins/shorts-production/skills/shorts-production/engine/fonts/`)
| Font | Licence (as published by Google Fonts / its project; verify) |
|---|---|
| Anton | SIL Open Font License 1.1 |
| Patrick Hand | SIL Open Font License 1.1 |
| Permanent Marker | Apache License 2.0 |
| DejaVu Sans Bold / Serif Bold | Bitstream Vera / DejaVu free licence |

### Collage motion helpers (`pandora-direction/collage-kit`)
Written for this repository. The style idea derives from **mg-styles-15** (MIT, https://github.com/Vincentwei1021/mg-styles-15). The PANDORA motion packs themselves are **not** included.

## Referenced, not included (install or download separately)
| Project | Licence | Used for |
|---|---|---|
| PANDORA Studio | its own licence (free use, no resale; Pro is paid) | optional local studio |
| Fluent UI Emoji | MIT | `art` scene stickers (download on demand, keep their LICENSE) |
| geodata-br / IBGE | open data | `map` scene outlines (download on demand) |
| edge-tts | LGPL-3.0 | default free voice (a Python dependency; uses an unofficial service that can stop working) |
| faster-whisper | MIT | optional voice check |
| yt-dlp | Unlicense | reading captions to vet advice |
| Pillow, NumPy | HPND / BSD | rendering |
| FFmpeg | LGPL/GPL depending on build | encoding (system install) |
| OpenMontage (AGPL-3.0), Fooocus (GPL-3.0) | copyleft | evaluated as helpers; **not** included |
| lemo-opuscar | docs CC BY-NC 4.0 | evaluated; not to be used commercially |

## Services and content you add
ElevenLabs, Google Earth Studio, Pexels, Pixabay, Wikimedia Commons and YouTube have their own terms. Footage you add must carry a licence you recorded in `brand/footage/manifest.json`; the setup refuses share-alike, non-commercial and no-derivatives files for channel use.
