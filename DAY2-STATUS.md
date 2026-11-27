# Day 2 Status — Tue Nov 24, 2026 (Existence checks + Directory corpus)

**Scope (per SPRINT-PACKET.md):** deepen checks 1, 2, 7; run them against
the Durable Agent Directory's own listed tools as the first real corpus;
land the three fixes carried from Day 1. Model calls: **zero** — the
packet's Day 2 does not call for batched claim extraction, so none was
used. Model spend tally: **$0.00 / $10.00 cap** (in
`runs/day2-corpus/corpus-run-log.json`).

## The three carried fixes — all landed, all tested

1. **Server-card path (a).** The checker now tries
   `/.well-known/mcp/server-card.json`, then `/.well-known/mcp.json`,
   then `/server.json`, using the first parseable card (`_get_card` in
   `checks.py`; `server_card_alt` surface in `fetcher.py`). Live proof:
   the Directory's own card now resolves — server_card flipped from
   Day 1's UNPROVEN to **AGREES** ("dev.nexteleven/durable-agent-directory
   0.2.0").
2. **Homepage fetch hardening (b).** Root cause found, not guessed:
   urllib raised `IncompleteRead` on the Directory homepage (chunked
   stream cut early through the proxy) while curl returned 200. The
   fetcher now sends browser-like headers, recovers the partial body on
   IncompleteRead for text surfaces, falls back to curl when urllib
   fails outright or is refused (403/406/429), and — because a partial
   JSON body is useless — refetches via curl when a `.json` surface
   returns 200 but does not parse (the live listings.json did exactly
   this). Directory homepage now fetches 200, full body.
3. **Link-liveness false positives (c).** Four classes handled in
   `check_link_liveness`, each with a test:
   - trailing punctuation from prose trimmed (`. , ; : ! ?` and
     unbalanced closers), dedupe after trimming;
   - trailing backtick from markdown code spans trimmed (found live on
     the corpus run itself — agentgateway/temporal/langfuse "dead"
     links were this artifact; fixed and re-run);
   - template/placeholder URLs skipped and reported, never "dead":
     `<slug>`/`{slug}`/`YYYY-MM-DD`, empty or template query values
     (`?q=`, `?a=`, `?since=YYYY-MM-DD`), and template prefixes (a URL
     immediately followed by `<` in the source, e.g. `.../tools/<slug>.json`);
   - POST-only endpoints not probed with GET: paths an OpenAPI surface
     declares without GET are skipped, a 405 response counts as
     "exists (method-only)", and 401/403 counts as "exists (auth-gated)".

## Corpus run — checks 1, 2, 7 vs. the Directory's listings

Corpus: the Directory itself + all **18 tools** in
`https://agents.nexteleven.dev/listings.json` (fetched live). Per-tool
reports in the Directory house format (claim / source / verdict /
quotes) are in **`runs/day2-corpus/`** (19 reports + `SUMMARY.md` +
`corpus-run-log.json`). Runner: `scripts/run_directory_corpus.py`
(resumable, disk-cached). For tools with no llms.txt, check 7 ran
against the evidence links in the tool's Directory listing record —
the surface used is named in each report.

Headline results (19 entries):

- **llms_txt:** AGREES 10 · UNPROVEN 9 (no llms.txt at the listed
  website root; several listings point at GitHub repos or product pages).
- **server_card:** AGREES 4 (Durable Agent Directory — via the new
  mcp.json path — Langfuse, Restate, ToolHive) · UNPROVEN 15.
- **link_liveness:** AGREES 15 · DISAGREES 4:
  - **Inngest** — 323 links checked, **15 dead**, all under
    `inngest.com/docs-markdown/patterns/…` — the standout genuine
    finding of the run; a candidate demo disagreement for Dec 1.
  - **E2B** — `https://api.e2b.app` (bare API root linked from
    llms.txt) returns 404; independently confirmed with curl.
  - **Langfuse** — bare `https://langfuse.com/api/search-docs` dead
    (the `?query=` form is a template and was skipped; `/api/mcp`
    correctly counted method-only via 405).
  - **Microsoft Agent Framework** — its own listing-record link
    `github.com/microsoft/agent-framework` returned 404 as probed,
    independently confirmed with curl from this network. Flagged for
    the Day 3/Fri hand-check sample before anyone treats it as settled
    (could be a proxy/geo artifact — the repo is well-known).
- **The Directory against itself:** all three checks AGREE — Day 1's
  26 "dead" links resolved to 13 probed, all live, with 8
  template/POST-only URLs correctly skipped.

## Tests / validation

- **24/24 pass** (`python -m unittest discover -s tests`) — 12 Day 1
  tests + 12 new (card-path fallback ×2, link hygiene ×3, liveness
  false-positive classes ×6, curl-fallback fetcher test ×1).
- Run through the APOLLO gate locally: "APOLLO ✓ recorded …
  (local:ef23202a52fa4ae5)" after the final fix.
- Local git commit `b65b829` (Day 1: `7c5c734`). Nothing pushed or
  published anywhere; no spend.

## Sean-only blockers

- None for Day 2. Standing watch item, unchanged from Day 1: the $10
  Meta Model API credits / API key via the hackathon portal are still
  unconfirmed — only needed if a later day introduces batched claim
  extraction; Day 2 needed no model calls and made none.

## Notes / incidents during the run

- The first full-corpus pass stalled on slow third-party sites
  (per-link urllib+curl timeouts); the runner was made resumable
  (merge-by-tool log + report-file seeding) and the corpus was finished
  in batches. Inngest's 323-link llms.txt is the long pole (~7 min).
- A service restart mid-batch lost nothing: completed per-tool reports
  are written to disk as each tool finishes.

## Next — Day 3 (Wed Nov 25, per packet)

Consistency checks deepened: 5 (pricing), 8 (version), 9 (identity)
over the same corpus. Note the packet's hard line: applications close
12:00 PM ET Nov 25 — approval already landed Nov 23, so the sprint
continues. Hand-check sample should include the Microsoft Agent
Framework 404 above.
