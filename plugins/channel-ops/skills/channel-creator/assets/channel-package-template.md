# Channel package: <Name>

Status: draft | reviewed (PASS/FIX) | approved by the owner | created
Profile: `channels/<slug>.md` · Review: `runs/channels/<slug>/review.md`

## 1. Name, handle and URL
The @handle **is** the channel URL: `https://www.youtube.com/@<handle>`. That's the address we share, so pick it like a domain name: short, same words as the name, easy to say out loud and type. The `youtube.com/channel/UC...` link is the permanent ID and never changes, even when the handle does. The handle can be changed later (Studio > Customization > Basic info), but it's best to get it right on day 1.

Recommended URL: `https://www.youtube.com/@<handle>`

| # | Name | @handle | Handle check | Notes |
|---|---|---|---|---|
| 1 (recommended) | | | free / taken | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |

Similar existing channels (from `--search`): ...

## 2. Description (paste as is, ≤1,000 chars)
```
<description>
```
Characters: <n>

## 3. Channel keywords (≤500 chars)
```
<keywords>
```

## 4. Settings
| Setting | Value | Where |
|---|---|---|
| Country | | Studio > Settings > Channel > Basic info |
| Language | | same |
| Audience (made for kids) | No, not made for kids | Studio > Settings > Channel > Advanced settings |
| Default category | | Studio > Settings > Upload defaults > Advanced |
| Default license | Standard YouTube License | same |
| Default title | (empty) | Upload defaults > Basic info |
| Default description footer | see below | same |
| Comments | On, hold potentially inappropriate for review | Upload defaults > Advanced |
| Altered or synthetic content | Yes, per upload (TTS voice) | Each upload |
| Links | none for now | Customization > Basic info |
| Contact email | the project's business email (optional) | same |
| Watermark | `brand/watermark_150.png` (shared studio mark), display "Entire video" | Customization > Branding |
| Posting slots | | (pipeline) |

Default description footer:
```
<footer>
```

## 5. Art
- Avatar: `art/avatar.png` (800x800). Preview at small size: `art/avatar_preview.png`.
- Banner: `art/banner.png` (2560x1440, text in the 1546x423 safe area). Safe-area guide: `art/banner_guide.png`.

## 6. Content pillars and launch
- Pillars: (from the profile)
- Warm-up theme (days 1 to 14):
- Tier and pool: tier 0, publish N/day, pool 3/day
- First 14 slots: (dates and times)

## 7. Manual setup (The owner, about 10 minutes)
1. Sign in to youtube.com with **the project's dedicated Google account** (the one named in CONTEXT.md; never a personal or main account).
2. Profile picture > Settings > **Add or manage your channel(s)** > **Create a channel**. This creates a separate Brand Account.
3. Name: `<Name>`. Handle: `@<handle>` (if YouTube says it's taken, use option 2 from section 1).
4. Upload the avatar (`art/avatar.png`).
5. Studio > Customization > Branding: upload the banner (`art/banner.png`). Basic info: paste the description (section 2).
6. Studio > Settings > Channel: country, keywords (section 3); Advanced settings: "No, set this channel as not made for kids".
7. Studio > Settings > Upload defaults: the values in section 4.
8. Verify the channel by phone: youtube.com/verify.
9. Send the channel URL back so the profile can be updated (`status: warming-up`, channel ID).
