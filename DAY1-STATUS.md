# Day 1 Status — Mon Nov 23, 2026 (Kickoff)

**Trigger confirmed:** Muse Ember application APPROVED — Cerebral Valley email,
Mon Nov 23 17:09Z, company Gmail thread 1a209622504c2aa3. Build window open
(Nov 23 12:00 PM EST → Dec 2 9:00 PM EST). Sean approved starting today per
the packet. The packet's hold condition is lifted.

**Credit status:** $10 Meta Model API credits — whether they are live on an
account is NOT yet confirmed from here (no portal check done; no API key on
file). Not blocking: Day 1 makes zero model calls by design. Model spend
tally: **$0.00 / $10.00 cap**.

## What exists

- `src/ember_checker/` — fetch layer (`fetcher.py`: HTTP fetcher with disk
  cache + offline `FixtureFetcher`; failures return data, never raise),
  report model (`report.py`: claim / source / verdict / quotes, Directory
  house format), the ten checks (`checks.py`), runner with run log +
  credit tally (`runner.py`), CLI (`cli.py`, `python -m ember_checker`).
- All **ten checks implemented** in fetch-and-compare form (regex claim
  extraction; no model calls). Missing/dead surfaces yield an honest
  "unproven" verdict, never a crash — verified by test.
- `tests/fixtures/sample-tool/` — synthetic tool with planted disagreements
  (pricing $49 vs $59, registry version 1.1.0 vs card 1.2.0, llms.txt tool
  missing from docs, undocumented live tool).
- `SPRINT-PACKET.md` — the approved build plan, copied in.
- Local git repo initialized (nothing pushed anywhere).

## What runs — verified today

- **Test suite: 12/12 pass** (`python -m unittest discover -s tests`), also
  run through the APOLLO gate: "APOLLO ✓ recorded … OK".
- **Fixture run end-to-end** (CLI): exactly the planted verdict spread —
  DISAGREES on llms_txt, live_tools, registry_agreement, pricing,
  version_consistency; AGREES on server_card, badge_claims, link_liveness,
  identity, freshness. Report at `runs/sample_sample-tool.md`, tally in
  `runs/run-log.json`.
- **One live tool fetched end to end by hand** (packet Day 1 exit
  condition): the Durable Agent Directory itself, https://agents.nexteleven.dev.
  - llms_txt: AGREES (exists, fetched live).
  - server_card: UNPROVEN — the checker's default card path
    (/.well-known/mcp/server-card.json) 404s; the Directory serves its card
    at /.well-known/mcp.json. Checker needs that path variant (Day 2 fix).
  - link_liveness: DISAGREES over 26 links in llms.txt — mostly checker
    false-positive classes, identified honestly: POST-only API endpoints
    probed with GET, template URLs with placeholders
    (changes.json?since=YYYY-MM-DD, search.json?q=), and trailing
    punctuation captured from prose. False-positive fixing is the packet's
    Nov 26 work; it starts early with these classes named.
  - badge_claims / pricing / version / identity: UNPROVEN — the homepage
    fetch via urllib failed in both live runs (curl returns 200 for the
    same URL), and registry/readme surfaces weren't wired for the live run.
    Fetch-layer hardening is Day 2 work; nothing was guessed.

## Sean-only blockers

- None for Day 1. Watch item: confirming the $10 credits are live and
  obtaining a Meta Model API key will need the hackathon portal at some
  point before model calls are introduced (packet introduces them only
  for batched claim extraction, inside the cap). No signup/payment step
  was taken today.

## Next — Day 2 (Tue Nov 24, per packet)

Existence checks deepened: checks 1, 2, 7 against the Directory's own
listed tools as the first corpus. Carried fixes from today: add the
/.well-known/mcp.json card path variant, harden the homepage fetch,
teach link-liveness the three false-positive classes (method-aware
probing, placeholder-URL skip, punctuation trim).
