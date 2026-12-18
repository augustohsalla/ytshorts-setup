# Costs and budget

**Default cost: R$0 / US$0.** Everything needed to make and schedule Shorts has a free path. Paid services are opt-in, one at a time, and the workspace setting `budget` records what you approved.

## Voice: four options (free is the default)
| Engine | Cost | Quality / notes | Set with |
|---|---|---|---|
| **Edge TTS** | free | good, clearly synthetic; the engine's default (`block.py` uses it when the spec has no `voice`) | `voice_engine: edge` |
| **PANDORA local voices** | free (needs the PANDORA studio, local GPU/CPU) | 10 ready voices; local clone from a 10–30 s sample | `voice_engine: pandora-local` |
| **Chatterbox local clone** | free (local) | clone of your own voice; **evaluated and shelved** for quality (D28); code kept in `engine/voiceclone.py` | `voice_engine: chatterbox` |
| **ElevenLabs** | paid plan | best result in our tests; Instant Voice Clone of your own voice, `eleven_v3` expressive model | `voice_engine: elevenlabs` + `ELEVENLABS_API_KEY` |

Rules for the paid option (D13, D14): opt-in per channel; every call is appended to `runs/_elevenlabs/usage.log`; a batch that needs more characters than credits left is refused; audio is cached by text hash, so a re-render costs nothing. Clone **only your own voice, with consent.**

## What ElevenLabs costs per Short (worked example)
Figures below come from project notes and **must be checked against the vendor's current price list** (see `knowledge/platform-facts.md`).
- Rule of thumb: about **1 credit per character**. A 40-second Short is about 110 words, about **650 characters**, so **≈ 650 credits**.
- At a plan of about US$6/month for 40,000 credits that is **≈ US$0.10 per Short** if narrated once.
- 5 Shorts re-rendered in 7 visual styles: **≈ 3,300 credits** if each is narrated **once** and the audio reused; **≈ 23,000 credits** if you wrongly re-narrate for every style.
- A 10-minute long video narrated once is about 8,000–10,000 credits; reuse its audio for the Shorts cut from it.
- Budget guard: read `elevenlabs.py usage` before narrating; reserve the long video's credits first.

## Visual styles cost nothing extra
A Short is a data spec. Re-rendering the **same spec in another style reuses the cached audio**: 0 credits, only render time (about 3 s for key frames, minutes for a full video on a normal PC). That is why `style-compare` is cheap.

## PANDORA
- PANDORA Gratuito (free): the local studio, its voices and motion packs; the 16:9 long-video flow only in this version.
- PANDORA Pro (about R$80/month per the vendor's README, **not required**): adds the native 9:16 Shorts studio. This setup does **not** need it: Shorts come from the free hybrid path (the engine or the local collage kit, which has 7 styles and uses installed motion packs).
- Any paid plan needs the owner's explicit approval and an entry in `budget.approved_exceptions`.

## Other costs
| Item | Cost |
|---|---|
| YouTube Data API (trends, metrics, uploads) | free tier; ≈ 6 API uploads/day on the default quota; Studio uploads cost no quota |
| Footage (Pexels, Pixabay, Wikimedia, own recordings) | free, with licences recorded |
| Music | free libraries / the platform's audio library |
| Google Earth Studio (satellite zooms) | free, manual |
| Edge TTS, faster-whisper, FFmpeg | free |
| Your machine | render time and power; renders use 2 jobs and low priority by default |

## Not measured
Render time per style and energy use per video were **not** measured; the figures above are for credits and money only.
