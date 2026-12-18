# Examples

- `blocks/example-number.json`: a runnable 4-line block spec. Copy it into a workspace as `runs/my-channel/2026-W01/blocks/`, then:
  ```
  python <skills>/fact-checker/scripts/fact_record.py record runs/my-channel/2026-W01/blocks/example-number.json --verdict VERIFIED \
      --source https://example.org/a --source https://example.org/b --by "your checker" --summary "demo"
  python <skills>/shorts-production/engine/block.py check  runs/my-channel/2026-W01/blocks/example-number.json
  python <skills>/shorts-production/engine/block.py render runs/my-channel/2026-W01/blocks/example-number.json --frames 0.5,2,4
  ```
  (The sources above are placeholders: a real run needs real, opened, independent sources. `docs/getting-started.md` walks through it.)
- `channels/curious-corners.md`: a filled channel profile for a fictional channel.
