# Local studio notes (PANDORA pilot)

The setup piloted producing a full long video with a local studio (PANDORA free edition, driven from the command line and through its MCP server) instead of a web service.
The working notes from that pilot (contracts, states, cache, isolation, acceptance tests and the limits of PANDORA's CLI) were written against a private reference workspace and are **not** included in this repository.

What survives, generalized:
- Treat the studio as a **replaceable renderer** behind the same gates: the fact-check record, the Shorts standard, the voice rules and the owner's approval apply unchanged.
- Give it **ready inputs** (an approved script and your own audio) and stop it by stage, so it never decides facts or scenes.
- Compare against your existing renderer on the **same script and audio**, and judge by retention data, not by looks (`knowledge/decision-log.md` D27).
- Keep originals; write variants to a separate folder in the workspace (`runs/local-studio/`).
