# Platform facts (time-sensitive)

Facts that were true **when the setup was built** and that change. Each has an as-of date and a status. Re-check before relying on one, and update this file (a monthly `policy-watch` pass is on the [roadmap](../docs/roadmap.md)).

Status: **observed** = seen in the product or an official page by the operator; **reported** = from a creator/course source, not re-verified; **unverified** = not checked.

| Fact | As of | Status | Where it matters |
|---|---|---|---|
| YouTube Partner Program (monetization) asks for either a Shorts-view threshold in 90 days or long-form watch hours in 365 days; the numbers have changed before. At build time the project noted 20 M Shorts views / 90 days **or** 8,000 h / 365 days for the full programme from 2027-02-01. | 2026-12 | reported, re-check on the official help page | strategy: long-form is the realistic path, Shorts the funnel |
| Uploading through the YouTube Data API costs quota; the default 10,000 units/day allowed about 6 uploads/day. Uploading by hand in Studio costs none. | 2026-12 | observed | `distribution`, batch size |
| The API cannot create a channel or set name/handle/avatar; a person does it in the UI following the package. | 2026-12 | observed | `channel-creator` |
| A scheduled long video should be set ≥ 24 h ahead (Studio minimum is about 3 h). | 2026-12 | observed | `distribution` |
| Thumbnails for long videos: 3840×2160 accepted, few words. | 2026-12 | reported | `thumb.py` |
| An altered/synthetic-content disclosure exists in upload settings and should be ON for synthetic voice. | 2026-12 | observed | upload checklist |
| TikTok: videos above 1 minute can qualify for creator rewards; shorter ones do not; the reach cut (26–45 s) and the paid cut (61+ s) follow from this. Posting from a PC uses the web studio. | 2026-12 | reported | `tiktok` skill |
| Multiple audio tracks per video (for multilingual) were rolling out; recheck monthly. | 2026-12 | unverified | `D32` |
| Phone numbers verify a limited number of channels per year. | 2026-12 | reported | channel creation |
| "Stayed to watch" (the share who do not swipe away) and "average percentage viewed" are the Shorts retention metrics used in this setup; Studio shows them, the public API does not. | 2026-12 | observed | `metrics-dashboard` |
| Pricing of paid tools (ElevenLabs plan credits and price, PANDORA Pro) as noted in project files: Starter about US$6/month for ~40,000 credits; ~1 credit per character. | 2026-12 | reported, check the vendor page | `docs/costs.md` |

## How to use this file
- Before a decision that depends on a number (monetization plan, batch size, spend), read the row and its date; if it is older than three months, re-verify.
- When you verify, change the **As of** and **Status** cells and cite the page in the row.
- Never present a "reported" or "unverified" row as fact in a deliverable.
