# Ember Evidence Checker — Sprint Packet

**Project:** Ember Evidence Checker, built for the Durable Agent Directory (agents.nexteleven.dev)
**Event:** Muse Ember hackathon
**Prepared:** Sunday, November 22, 2026

## Status line

**Application status as of the evening of Sunday, November 22, 2026: PENDING — no approval notice found.**
The company inbox (nextelevenstudios@gmail.com) was searched for Ember and hackathon mail on Nov 22; the only matches were unrelated newsletters. No approval, rejection, or confirmation message from the hackathon has arrived. The application itself was submitted Nov 20 with the Ember Evidence Checker as the project idea.

Key dates on record:

- First approvals expected: **Monday, November 23, 2026**
- Applications close: **Wednesday, November 25, 2026, 12:00 PM ET**
- Build window: **November 23 – December 2, 2026**
- Submissions due: **Wednesday, December 2, 2026, 9:00 PM ET**
- Budget if selected: **$10 in Meta Model API credits — hard cap, no top-up**

## ⛔ HOLD CONDITION — READ FIRST

**If the Ember approval does not arrive, nothing in this packet is acted on.** No checker is built, no code is written against the hackathon, and nothing is submitted. This packet stays held as a prepared plan only. The build starts on one trigger and one trigger only: an approval notice for the Ember application landing in the company inbox. If applications close on Nov 25 with no approval, the hold becomes permanent for this event and the packet is archived, not repurposed into a quiet build.

## What the checker is

The Directory's whole model is claims checked against source: a listing's statements are verified against the project's own pages and live endpoints before anyone pays the $299 evidence review. The Ember Evidence Checker automates the cheap first pass of that work — the checks that need nothing but public fetches and text comparison, run at scale, inside the $10 credit cap. It takes an agent tool's own published surfaces (its llms.txt, its MCP server card, its registry listings, its docs) and reports where those surfaces disagree with each other or with the tool's own claims. It is a Directory component, scoped to evidence, not a general auditor.

## The evidence checks (all cheap, all automated, no paid APIs)

Each check is a plain fetch plus a comparison — no paid data sources, and model calls are used only to extract claims from prose, batched and cached so the full corpus run stays inside the $10 cap.

1. **llms.txt existence and honesty** — Does the tool publish an llms.txt at its domain root? Does every tool, endpoint, and link it names actually appear in the tool's own documentation?
2. **MCP server card vs. docs** — Fetch the server's published card (.well-known / server.json). Do the server name, version, and tool list match what the project's docs claim?
3. **Live tools list vs. documented tools** — Where a public endpoint allows it, compare the tools the server actually exposes against the tools its documentation lists. Flag documented-but-missing and exposed-but-undocumented.
4. **Registry agreement** — Compare the Official MCP Registry and other registry listings (name, description, version, publisher) against the project's own pages. Registries are signposts; disagreement with the source is a finding.
5. **Pricing claim consistency** — Every price figure stated on the landing page, in llms.txt, and in registry listings must be the same number in the same terms. Any drift is reported with both quotes.
6. **Verification and badge claims** — Any "verified", "certified", or badge claim must link to evidence that resolves. A claim whose evidence link is dead or missing is reported as unproven.
7. **Evidence link liveness** — Every source/evidence link in the tool's docs and listing is fetched; anything that does not return successfully is listed.
8. **Version consistency** — The version string must agree across the server card, registry listings, and the project's changelog/README.
9. **Identity consistency** — Publisher name and domain must match across the project's site, its registry entries, and its server card.
10. **Freshness vs. maintenance claims** — Last-updated and recent-activity dates are compared against any "actively maintained" claim, and the dates are reported as found.

Output per tool: a short evidence report in the Directory's house format — claim, source it was checked against, verdict (agrees / disagrees / unproven), and the two conflicting quotes where they exist. No score is sold or implied; the report is evidence only.

## Day-by-day scope — Nov 23 to Dec 2

- **Mon Nov 23 — Kickoff (approval day).** Confirm the approval notice and that the $10 credits are live before writing any code. Scaffold the checker: fetch layer, per-tool report format, run log with a running credit tally. Exit condition: one tool fetched end to end by hand.
- **Tue Nov 24 — Existence checks.** Build checks 1, 2, and 7 (llms.txt, server card, link liveness). Run against the Directory's own listed tools as the first corpus.
- **Wed Nov 25 — Consistency checks.** Build checks 5, 8, and 9 (pricing, version, identity). Note: applications close at 12:00 PM ET today — if approval somehow has not landed by now, the hold hardens and the sprint stops here.
- **Thu Nov 26 — Thanksgiving, light day.** Build check 3 (live tools list vs. documented) and check 4 (registry agreement). Fix false positives from the first corpus runs; Sean's day stays his.
- **Fri Nov 27 — Cross-source checks.** Build checks 6 and 10 (badge/verification claims, freshness). Full run over the Directory corpus; hand-check a sample of reports against the real pages.
- **Sat Nov 28 — Report generator.** Turn raw check output into the finished per-tool evidence report (claim / source / verdict / quotes). Freeze the check list — nothing new after today.
- **Sun Nov 29 — Scale and cost test.** Batch-run the whole corpus, audit total model spend against the $10 cap, add fetch caching so repeat runs cost near zero. Any check that cannot run inside the cap is cut, not financed.
- **Mon Nov 30 — Hardening.** Edge cases: tools with no llms.txt, dead homepages, registry-only listings. Every failure mode must produce an honest "unproven" line, never a crash or a guessed verdict.
- **Tue Dec 1 — Demo prep.** Public repo polished, README with run instructions, demo walkthrough recorded against real Directory listings, submission form drafted and reviewed.
- **Wed Dec 2 — Submission day.** Final full run, checklist below completed top to bottom, submission sent well ahead of the deadline.

## Submission checklist — Wednesday, December 2, 2026

- [ ] Approval was received and is on file (no approval = no submission, per the hold condition)
- [ ] Checker runs end to end from a clean checkout using only the README instructions
- [ ] Full corpus run completed; per-tool evidence reports generated for the Directory's listings
- [ ] Total Meta Model API spend logged and at or under the $10 credit cap
- [ ] Public repo is presentable: README, license, no keys or tokens anywhere in the tree
- [ ] Demo shows a real disagreement the checker caught between a tool's docs and its own published surfaces
- [ ] Submission form filled in completely and read back once before sending
- [ ] Submission sent and confirmation screen captured
- [ ] **HARD DEADLINE: everything above done before 9:00 PM ET, Wednesday, December 2, 2026**

## Notes

- The checker feeds the Directory's existing evidence-review model; it does not replace the human review behind the $299 verification, and its reports carry the same rule as the board and the listings: verify against source, label what is unproven, never sell a score.
- Scope discipline: ten checks, frozen Nov 28. Anything beyond the list is a post-hackathon idea, not sprint work.
