---
name: channel-creator
description: "Design a new YouTube Shorts channel from a niche or trend signal and produce a ready-to-paste channel package: name options, @handle (checked), description, keywords, language/country, audience setting, avatar and banner, upload defaults, AI disclosure, content pillars, cadence and a manual setup guide. Use when the weekly niche explorer proposes a new channel, when asked to create/set up/launch a channel, or to (re)build the package of a drafted channel in channels/."
---

# Channel creator

Turns a niche into a **channel package** that the owner uses to create the channel by
hand on YouTube. The YouTube API cannot create channels or set the name, @handle or
avatar, so this skill **never** tries to create one, sign in, or drive a browser.
After the channel exists and OAuth is approved, a later step can push description,
keywords, banner and defaults through `channels.update` / `channelBanners.insert`.

Every package goes to `channel-reviewer` before the owner sees it.

## Inputs
- A niche signal: the weekly explorer report (`research/niche-momentum-*.md`), a trend brief, or the user's idea.
- Or an existing draft: `channels/<slug>.md` (then build the package from it, don't redesign it).
- `references/portfolio-strategy.md`: decides **whether** a new channel is justified at all.

## Steps
1. **Should this channel exist?** Apply the launch gate in `references/portfolio-strategy.md`. If it fails (no momentum, overlaps an existing channel, portfolio is at its cap), stop and say why. A trend that fits an existing channel goes to that channel, not to a new one.
2. **Profile.** If `channels/<slug>.md` doesn't exist, run `channel-profile` (new-channel mode) first. The package is built on the profile; never contradict it.
3. **Name, handle and URL.** The handle is the channel URL (`youtube.com/@handle`), so choose it like a domain name. Propose 5 name options with a matching handle each. Rules in `references/youtube-channel-specs.md`. Then check the handles:
   `python scripts/check_handle.py @handle1 @handle2 ...`
   (needs `YT_API_KEY` in `.env`; 1 quota unit per handle). Add `--search "Name"` to list existing channels with a similar name (100 units; use once per package). Rank the options; recommend one.
4. **Copy.** Write the description (≤1,000 chars; first ~150 chars carry the promise and main search words; language of the channel), channel keywords, and the upload-default description footer (source line, AI disclosure line, no spammy hashtags).
5. **Settings.** Fill every row of the settings table in `assets/channel-package-template.md`: country, language, category, audience = not made for kids, AI disclosure default, license, comments, links, watermark, posting slots.
6. **Art.** Generate avatar and banner:
   `python scripts/make_channel_art.py --name "My Channel" --tagline "..." --bg 1c2c42 --accent ffd600 --out runs/channels/<slug>/art`
   Then look at both PNGs (Read tool). The avatar must read at 98 px; banner text must sit in the safe area. Regenerate if not.
7. **Launch plan.** Copy the warm-up and cadence ladder from `references/portfolio-strategy.md`, adapted to this channel (first theme, first 14 days of slots, buffer size).
8. **Write the package** to `runs/channels/<slug>/package.md` from `assets/channel-package-template.md`, including the step-by-step manual setup guide.
9. **Review.** Run `channel-reviewer` on the package. Fix every FIX item once; if it still fails, report it instead of shipping.
10. **Hand off.** Tell the owner: the recommended name and handle, the review verdict, and the package path. Status in the profile stays `draft` until the owner confirms the channel exists; then set `status: warming-up` and record in the profile's front matter: `channel_name`, `handle`, `channel_id`, `url` (`youtube.com/@handle`), `permanent_url` (`youtube.com/channel/<id>`) and `created`. Re-check with the API that the live name and handle match the package; if the owner picked a backup, note why.

## Rules
- Google account: use only the project's dedicated account (CONTEXT.md → `google_account`), each channel as its own Brand Account. Never a personal or main account, and never a Google Cloud project that belongs to something else (CONTEXT.md → `gcp_project`). Confirm the account and project before touching Google Cloud.
- Never print or commit `YT_API_KEY`. Scripts read it from the environment or `.env`.
- No paid tools. Art is generated locally with Pillow.
- No names, logos or styles that imitate an existing channel, brand or person.
- One niche signal never justifies more than one new channel.
