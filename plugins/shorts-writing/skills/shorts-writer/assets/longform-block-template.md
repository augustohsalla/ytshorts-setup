# Long video spine: generic rules (any theme, any channel)

Project rules. These rules hold for **every** weekly long video. A theme
only fills the slots. The values a channel may change (hub, phrase bank, sting, length) live
in the profile's `## Long-form spine` section. The script that plans and checks a video is
`<skills>/shorts-production/scripts/episode.py`. It reads `runs/<slug>/<week>/episode.json`,
does no rendering, and must pass before anything is voiced.

**Everything around the blocks comes from the channel's kit** (opening, cards, vignettes,
backgrounds, end screen), rendered once and reused every week. See
`<skills>/shorts-production/references/spine-kit.md`. Per video we choose a **preset**:
- **lean:** cards only.
- **standard** (default): vignette between blocks, every 3rd bridge narrated.
- **full:** every bridge narrated.

The writer only writes the voice lines that the preset asks for.

```
COLD OPEN | PROMISE | TITLE | [CARD + BLOCK + TAKE + BRIDGE (+RE-HOOK)] x N | RECAP | TAKE | PROMPT | POINTER | END SCREEN
   = block 1   8-12 s   2 s    1.5 s  30-45 s  3-8 s  5-8 s   +3 s          4-6 s   3-8 s  5-8 s   4-6 s     20 s
```

## 1. Length and number of chapters
- Total **8 to 12 min** (hard limit); target 10:30 (`target_s` 630).
- N = how many (card + block + bridge) fit in the target after the fixed parts. With
  38 s blocks this comes to **12**; the allowed range is **10 to 15**. `episode.py plan` computes it.
- Every block is a complete Short (30 to 45 s, its own hook and payoff) and has passed the fact check.

## 2. The hub (optional: `"hub": "NONE"` by default, the kit's backgrounds play its role)
When it is turned on, there is one recurring screen for the whole video. It shows "where we are". It is what makes
the video a single piece instead of a pile of Shorts. It appears in the promise, in every
bridge, in the re-hooks, in the recap and behind the end screen. Pick it by what the items
have in common:

| Hub | Use when the items are... | Looks like |
|---|---|---|
| MAP | places | Country or world map: one pin per chapter, a dotted route to the next one, counter "3/12" |
| TIMELINE | dates or eras | A line with years: a marker moves forward (or back) |
| SCALE | something measurable (size, age, price, speed) | A ruler or axis: each item lands at its value |
| BOARD | anything else | A grid of N face-down cards: one flips per chapter |

Completed items stay lit or marked. Slots still to come show empty, which shows progress
and makes the viewer want to finish.

## 3. Opening (about 40 s)
1. **Cold open = block 1 in full.** It is the strongest block. The first frame is its hook (the
   same frame as the thumbnail). No logo, no "olá pessoal", no intro music.
2. **Promise (8 to 12 s)** over the hub with every slot empty. It has three parts, in this order:
   - **Escalation:** this was not even the most [adjective] one.
   - **Count:** N [items] + qualifier.
   - **Teaser:** one concrete detail from a later strong block, without the answer.
3. **Title card (2 s):** the video's promise in at most 5 big words, in the channel's card style.

## 4. Chapters
- **Card (1.5 s)** before each block from 2 to N: "#n", the title (at most 28 characters) and a
  sub-label (place, year, category: whatever fits the hub). It plays the channel's sting. The
  chapter title also stays in the top-right corner during the block.
- **YouTube chapters:** the first one is `00:00` and covers block 1 plus the promise. Each
  following chapter starts at its card. The last one is the outro. Each chapter is at least
  10 s and there are at least 3. `episode.py check --description` writes the list.
- **A block inside the long video:**
  - Remove: the loop tail and any element marked "Short only" (a related-video callout, "parte 2").
  - Keep: the hook, the payoff and the captions.
  - `hook_trim`: when the bridge has already named the topic, cut the block's first hook line.
    Never on block 1, and on at most half of the blocks.
- **Order** (each block gets a strength score from 1 to 5, given by the hooks score and the reviewer):
  - Position 1: the strongest block.
  - The second strongest at 35 to 45% of the video.
  - The last block: one of the top 3.
  - Positions 2 and 3: at or above the median.
  - Two blocks of the same category are never next to each other.

## 5. Bridges (between blocks, long video only)
Each bridge has a kind:
- **card:** only K-CARD.
- **sting:** K-STING (1 s, no voice) + K-CARD.
- **narrated:** K-BRIDGE (5 to 8 s, voice) + K-CARD.

The preset sets the kinds, and each one can be changed individually. The rules below apply to **narrated** bridges.
On screen, the hub zooms out, marks the item that just ended and moves to the next one. On
the voice track, there is one line of at most about 20 words. Six types:

| Type | Idea |
|---|---|
| CONTRAST | the next one is the opposite of this one (cause, scale or tone) |
| QUESTION | a question that only the next block answers |
| NUMBER | a distance, a year or an amount that links the two blocks |
| CLUE | a hint about the next item without naming it |
| ESCALATION | "e piora": the next one tops this one |
| CALLBACK | links the next block to an earlier chapter |

Rules:
- The same type never appears twice in a row.
- No type covers more than 30% of the bridges.
- No two bridges start with the same 2 words.
- A bridge never gives away the next block's payoff.
- Every bridge is written for its own pair of blocks; none is generic.

## 6. Re-hooks (against the mid-video drop; standard and full presets)
- How many: 1 when the video is under 9 min, 2 up to 11:30, 3 above that. Spread them
  evenly (about every 3 to 3.5 min).
- Each one goes inside a bridge (+3 s): an "AINDA VEM" card with a blurred frame of a later block, and one line.
- It teases a block at least 2 chapters ahead, with a concrete detail and no answer. The last re-hook teases the last block.

## 6b. Opinion: the take (rule "ensinar + opinar", CONTEXT.md, anti-demonetization)
- Each chapter carries **one opinion line** from the channel ("Sinceramente? Achei genial como protesto."):
  - Either `take`: voiced after the block over K-BG, 3 to 8 s. It is merged into the narrated bridge when there is one.
  - Or `take_in_block: true`: the opinion is already inside the block's script, so it is also in the Short.
- `episode.py check`: an error under 50% of the chapters, a warning under 100%.
- The opinion is about the fact (absurd, genius, fair, sad). It is never advice on health, money,
  law or politics, and never an invented fact.

## 7. Outro (about 20 s + 20 s end screen)
1. **Recap (4 to 6 s):** the hub with every item lit, in one line. Don't list the items again.
2. **Take (3 to 8 s, required):** our verdict on the whole list ("pra mim, a mais absurda é...").
3. **Comment prompt (5 to 8 s):** a question that can be answered with a number or a word.
   Types: VOTE ("qual foi a mais X? comenta o número"), YOUR-PLACE ("sua cidade tem uma
   assim?"), GUESS ("qual você acha que é verdade?"), WOULD-YOU ("você aceitaria...?").
   Rotate the types from week to week.
4. **Pointer (4 to 6 s):** points to something that already exists: the **previous episode** or the
   series playlist (CONTEXT "TV e séries"), which is the same video the end screen shows. It never
   points to "next week". No verbal "inscreva-se"; the end screen asks for it.
5. **End screen (20 s):** the hub with music underneath. Two areas are kept free for the
   Studio elements: a video and the subscribe button. No new information goes here.

## 8. Sound
- The same music bed runs through the whole video. It ducks under the voice and rises for 2 to 3 s in each bridge.
- The sting (about 1 s) plays only on chapter cards.
- The whole video is mastered to -14 LUFS.

## 9. Variation (so the channel doesn't look templated)
- The frame (series name, kit, chapter cards) repeats. That is a series. The content,
  words and mix change every week (CONTEXT "Regras anti-desmonetização": templates are a starting point, never a fixed mold).
- **Knobs:** each week changes at least 2 of `preset`, `hub`, `outro.prompt_type`, `settings.bed` (music
  1 to 3) and `settings.sting_start` (vignette order 1 to 3), compared with the previous episode. `episode.py check` enforces it.
- The long video's title structure and thumbnail also change every week (shorts-pipeline).
- The kit itself can change per "season" (new colours, vignettes), never every week.
- Promise, takes, prompt, bridges and title card: no sentence may repeat any of the channel's last 4
  videos. `episode.py check` compares against the earlier `episode.json` files.
- The profile's phrase bank is a set of examples to vary from, not text to copy.
- **Inside one episode, vary the blocks too.** A theme like "12 places where X is forbidden" must not be 12 copies of one block
  pattern. Rotate at least 3 block forms (e.g. map zoom, before/after, question → answer, number reveal, myth vs fact),
  and never run more than 3 consecutive blocks with the same form.
- **The week's Shorts rotate at least 3 title structures** (e.g. "Nessa cidade...", a question, a number, "O motivo de...").
  No more than 2 Shorts in a row with the same opening words.

## 10. Description (generated)
1. Line 1: the promise in one sentence.
2. Chapters.
3. Sources per chapter (the 2 or more URLs from the fact check).
4. The AI voice line.
5. Links to the week's Shorts, once they are published.

Each Short's description links back to the long video, which is also set as its "related video" in Studio.
