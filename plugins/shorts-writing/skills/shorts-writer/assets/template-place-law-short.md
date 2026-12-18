# Template: place / law Short ("Nessa cidade... é proibido X")

Topic type: a place with a weird law, rule, custom or record. Format: MAP-ZOOM + COLLAGE
(codes in `<skills>/trend-scout/references/format-playbook.md`). Built from an audit of a reference Short
against that day's viral pulls. Fill every slot; keep each VO line short. (The wording is pt-BR; adapt the pattern, not the words, for another language.)

```
WORKING TITLE:     Nessa cidade do Brasil, era PROIBIDO <X> 😳     (past tense or "?!" if it isn't law today)
BACKUP TITLE:      O prefeito que tentou PROIBIR <X> 😳 / A cidade onde <X> é PROIBIDO 😳 (only if it's law today)
TARGET LENGTH:     32 to 40 s (never under 28 s)
CUT PACE:          a visual change every 1 to 2 s (cut, stamp, zoom, slide); no hold over 2 s
TEST SLOT?:        exploit / test (what is being tested: character, real photo, hook type...)

TIME       | VO (pt-BR, informal)                       | ON-SCREEN TEXT (3-5 words)        | VISUAL
-----------|--------------------------------------------|-----------------------------------|-------------------------------------------
0.0-1.5 s  | Hook as a statement (example: "Em <cidade>, <X> dá multa.") | NESSA CIDADE / É PROIBIDO <X>     | Claim card + crossed-out icon of X + red stamp.
           | (lands by 1.5 s)                           |                                   | Frame 1 = cover. Readable on mute.
1.5-3.0 s  | "Péra... como assim?"                      | PÉRA... COMO ASSIM?               | Pattern interrupt: contrast card (dark), quick shake.
3.0-6.0 s  | "Em <cidade>, <estado>, ..."               | <CIDADE> · <ESTADO>               | MAP-ZOOM: Brazil → state → pin on the city, 1 checked
           |                                            |                                   | fact chip (population or distance). Real photo if licensed.
6.0-8.0 s  | "...em <ano>, <quem> <fez o quê>."         | PROJETO DE LEI <ANO> / LEI <ANO>  | The truth, by 8 s at the latest: law / bill / custom.
8.0-20 s   | Why: 2 to 3 causes, linked with            | one key word per beat             | One visual per cause; each cause = 2 moves (appear + stamp/zoom).
           | "porque / mas / então", never "e aí"       |                                   | Numbers on screen when the VO says a number.
~12 s      | Re-hook: "But the strangest part is..."   | MAS...                            | Reset: new background colour or full-screen word.
20-30 s    | Payoff: what happened next (the outcome)   | the outcome in 3-5 words          | Show the result (new building, overturned law, today's photo).
30-36 s    | Punchline that hands back to the hook:     | <PUNCHLINE>                       | Return to the frame-1 composition so the loop is seamless.
           | (example: "...então, se for visitar <cidade>, lembra:") |                                  | No tail silence; cut on the last syllable.

LOOP DESIGN:       audio + visual loop (last line → first line; last frame ≈ first frame)
ORIGINAL ELEMENT:  our research + the map + the outcome + collage built from licensed/public-domain images
SOURCES:           2 sources minimum; pinned comment has both links and says where they disagree
ASSETS + LICENCE:  map base (OSM/Natural Earth + attribution), photos (Commons + licence), icons (ours)
```

## Rules
- **The VO lines above are examples, not a fixed frame.** In a week, at most 3 of 12 blocks may open with "Nessa cidade do Brasil…" or close with "Então, se…" (`<skills>/originality-guard/scripts/batch_variety.py`). Week 1 cloned them in 6 and 7 blocks: that is the templated-storyline risk of the inauthentic-content policy.
- **Hook:** the claim on frame 1, three layers (visual + VO + 3 to 5 words), spoken by 1.5 s. No logo, no intro.
- **Honesty:** if it's not law today, the VO says "projeto de lei" / "foi proibido" / "tentou proibir" by 8 s, and the title uses past tense or "?!".
- **Layout (1080x1920):** visuals centred between y≈300 and y≈1300; captions at 55 to 60% height, 2 to 3 words per chunk, keyword in yellow; nothing important below y≈1440, in the right ~120 px column, or the top-right corner. Top-left: "[A] MY CHANNEL" lockup (`brand/README.md`).
- **Audio:** TTS Francisca by default (Antonio as a test), spelling fixed for pronunciation ("Péra"); code-generated music under the voice; master at about -14 LUFS.
- **AI disclosure:** ON.
- **Never:** present a bill or old law as current law; invent numbers; use other creators' footage or their exact title; stock-footage loops; a character that imitates another channel's mascot (e.g. a cartoon presenter like "Eu sou o Cláudio").
