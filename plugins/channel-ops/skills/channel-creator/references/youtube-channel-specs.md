# YouTube channel fields: limits and rules (checked Dec 2026, verify in YouTube Help)

| Field | Limit / spec | Set by | Our rule |
|---|---|---|---|
| Channel name | up to 50 chars; can change 2x per 14 days | Manual (Studio > Customization) | 1 to 3 words, easy to say and search, language of the audience, no trademark, no famous person, no "Official", no emoji |
| @handle | 3 to 30 chars; letters, numbers, `.` `_` `-`; unique across YouTube | Manual | Same words as the name. If taken, add a short suffix (`br`, `tv`). Never "oficial"/"official" (implies being an official source). Avoid digits that look random |
| Description | up to 1,000 chars | API `channels.update` (brandingSettings.channel.description) or manual | First ~150 chars = promise + main search words. No keyword lists, no fake promises, no links to sketchy sites |
| Channel keywords | up to 500 chars total | API (brandingSettings.channel.keywords) or manual | 8 to 15 honest keywords; multi-word ones in quotes |
| Country | ISO code | API (brandingSettings.channel.country) or manual | Where the audience is (BR for pt-BR channels) |
| Default language | e.g. pt-BR | API (brandingSettings.channel.defaultLanguage) | Language of the voice-over |
| Made for kids | channel-level default | API (status.selfDeclaredMadeForKids) or manual | **No** for all our channels (audience 14+). Declare it; never leave it unset |
| Profile picture | 800x800 px, shown as a circle down to 98 px; JPG/PNG/GIF (no animation), ≤4 MB | Manual only | Bold mark readable at 98 px: initials or a symbol, high contrast, nothing near the edge |
| Banner | 2560x1440 px, ≤6 MB; safe area 1546x423 px in the center | API `channelBanners.insert` + `channels.update`, or manual | All text and the logo inside the safe area |
| Video watermark | 150x150 px, PNG | API `watermarks.set` or manual | Our shared studio mark `brand/watermark_150.png` on every channel. Not shown on Shorts, so it's also burned into each Short (see `brand/README.md`) |
| Links | up to 14 | Manual | None until we have something real to link |
| Upload defaults | title, description, tags, category, license, comments | Manual (Studio > Settings > Upload defaults) | Category per profile; Standard YouTube License; comments on, "hold potentially inappropriate" |
| Altered/synthetic content | per video | Per upload (API `status.containsSyntheticMedia`) | ON when voice or images are realistic synthetic (our TTS voice counts) |
| Contact email | business email | Manual | the project's business email, only when needed |

## How many channels per Google account
- One Google account can manage many channels through **Brand Accounts** (YouTube > Settings > Add or manage your channels > Create a channel). Google states a limit of 100 brand accounts per account; creating many in a short time triggers verification and spam checks.
- Each new channel needs phone verification for long uploads, custom thumbnails and live. Shorts work without it, but verify anyway.
- Each channel needs its own OAuth consent for API uploads (one token per channel).

## What the API cannot do
Create a channel, set the name, set the @handle, set the profile picture, add links,
verify the channel. These stay manual (The owner).

## Sources
- Channel customization: https://support.google.com/youtube/answer/2657964
- Handles: https://support.google.com/youtube/answer/11585688
- Brand accounts / multiple channels: https://support.google.com/youtube/answer/1646861
- Made for kids: https://support.google.com/youtube/answer/9528076
- API channels.update: https://developers.google.com/youtube/v3/docs/channels/update
