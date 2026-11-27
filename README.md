# Ember Evidence Checker

Cheap first-pass evidence checks for agent tools, built for the
[Durable Agent Directory](https://agents.nexteleven.dev) during the
Muse Ember hackathon (build window Nov 23 – Dec 2, 2026).

The Directory's model is claims checked against source. This checker
automates the cheap first pass: it takes a tool's own published surfaces
(homepage, llms.txt, MCP server card, registry listings, docs) and reports
where those surfaces disagree with each other or with the tool's own
claims. Ten checks, all plain fetch-and-compare — no paid data sources.
Output per tool is an evidence report (claim / source / verdict / quotes).
No score is sold or implied; the report is evidence only.

## Run it

Offline, against the bundled fixture (no network):

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m ember_checker --fixture tests/fixtures/sample-tool --name sample/sample-tool
```

Against a live tool:

```bash
PYTHONPATH=src python3 -m ember_checker https://example.dev \
  --registry <registry-listing-json-url> --docs <docs-url> --readme <readme-url>
```

Reports land in `runs/<tool>.md`; `runs/run-log.json` keeps a running
tally of Meta Model API spend against the $10 credit cap (Day 1: $0.00 —
no model calls yet; extraction is regex-based).

## The ten checks

1. llms.txt existence and honesty · 2. MCP server card vs. docs ·
3. Live tools list vs. documented tools · 4. Registry agreement ·
5. Pricing claim consistency · 6. Verification/badge claims ·
7. Evidence link liveness · 8. Version consistency ·
9. Identity consistency · 10. Freshness vs. maintenance claims

Full design and day-by-day plan: `SPRINT-PACKET.md`.

## Status

Day 1 (Nov 23): scaffold, fetch layer with caching, all ten checks
implemented in fetch-and-compare form, offline fixture corpus, test
harness green. See `DAY1-STATUS.md`.
