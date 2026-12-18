# Real footage (free licences only)

Short real video clips the block generator shows with the scene `clip` (`<skills>/shorts-production/engine/block.py`). Add and fetch them with
`<skills>/shorts-production/engine/footage.py`.

- `manifest.json` (in git) records, for every clip: source, page, licence, author, trim and the credit line.
- The `.mp4` files are **not** in git. `python <skills>/shorts-production/engine/footage.py restore` downloads them again from the manifest.
- `_cache/` holds decoded frames and can be deleted at any time.

## Allowed licences
Only licences that allow commercial use in a monetized video and do not bind your video to a licence:
- **CC0 / public domain**: no credit needed (credit anyway).
- **CC BY**: credit in the description is **required**. `block.py check` prints the `CREDIT` lines; the long-video description and the upload packages include them.
- **Pexels License, Pixabay Content License**: no credit needed. Free API keys go in `.env` as `PEXELS_API_KEY` / `PIXABAY_API_KEY`.

Never use: CC BY-SA (share-alike), anything NC or ND, paid stock, other creators' YouTube or TikTok videos, or images from search engines.
`footage.py` refuses non-allowed Wikimedia licences.

Optional, owner-approved exception: a CC BY-SA photo may appear **whole and uncropped** as a `proof` card (no zoom, no crop, no clip) with the source on
screen and the credit + licence link in the description. Shown unchanged it is a collection, not an adaptation. Never through `footage.py` (that path crops and zooms).

## Use rules
- No audio from footage, ever: `footage.py` strips it.
- Footage illustrates the **generic** thing said (fireworks, rain, a beach), never "this is the place or the person of the fact" unless it really is.
  Stock licences forbid showing an identifiable person in a negative or false context; prefer crowds far away, hands, or backs.
- Content ID: re-uploaders sometimes claim free footage. If a claim comes in, dispute it with the page and the licence from `manifest.json`.
