#!/usr/bin/env python3
"""Day 2 corpus run: checks 1, 2, and 7 against the Durable Agent
Directory's own listed tools (https://agents.nexteleven.dev/listings.json),
plus the Directory itself as entry zero.

Per tool, surfaces are built from the tool's own website (from its
Directory listing):
  - check 1 (llms_txt): <website>/llms.txt existence (+ docs honesty when
    a docs surface is not separately known, existence is the verdict).
  - check 2 (server_card): card at /.well-known/mcp/server-card.json,
    /.well-known/mcp.json, or /server.json.
  - check 7 (link_liveness): links from the tool's llms.txt when it
    exists; otherwise the evidence/source links in the tool's Directory
    listing record (tools/<slug>.json) — packet check 7 covers "docs and
    listing" links. The surface used is named in the report.

Reports land in runs/day2-corpus/<slug>.md in the Directory house format
(claim / source / verdict / quotes), with a SUMMARY.md and a corpus
run-log.json carrying the model-spend tally ($0.00 — no model calls).

Usage: python3 scripts/run_directory_corpus.py [--limit N] [--only slug]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ember_checker import checks as c  # noqa: E402
from ember_checker.fetcher import FetchResult, HttpFetcher, ToolSurfaces  # noqa: E402
from ember_checker.report import ToolReport  # noqa: E402

DIRECTORY = "https://agents.nexteleven.dev"
MAX_LINKS_PER_TOOL = 40


def run_one(name: str, base_url: str, fetcher: HttpFetcher,
            listing_json_url: str | None = None,
            openapi_url: str | None = None) -> ToolReport:
    extra = {}
    if openapi_url:
        extra["openapi"] = openapi_url
    tool = ToolSurfaces.from_base(name, base_url, **extra)
    surfaces = tool.fetch_all(fetcher)
    report = ToolReport(tool=name)
    report.findings.append(c.check_llms_txt(surfaces))
    report.findings.append(c.check_server_card(surfaces))
    # Check 7: prefer the tool's own llms.txt; fall back to its Directory
    # listing record (evidence links) when no llms.txt exists.
    llms = surfaces.get("llms_txt")
    if llms is not None and llms.ok:
        liveness_surfaces = dict(surfaces)
        src_note = "llms.txt"
    elif listing_json_url:
        listing = fetcher.fetch(listing_json_url)
        liveness_surfaces = {"docs": listing}
        if openapi_url:
            liveness_surfaces["openapi"] = surfaces.get("openapi")
        src_note = "directory listing record"
    else:
        liveness_surfaces = dict(surfaces)
        src_note = "llms.txt"
    finding = c.check_link_liveness(liveness_surfaces, fetcher=fetcher)
    finding.source = f"{finding.source} ({src_note})"
    report.findings.append(finding)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default=None)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "runs", "day2-corpus"))
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)

    fetcher = HttpFetcher(cache_dir=os.path.join(os.path.dirname(__file__), "..", ".cache"),
                          timeout=10.0)
    listings_result = fetcher.fetch(DIRECTORY + "/listings.json")
    if not listings_result.ok or listings_result.json() is None:
        print(f"FATAL: listings.json fetch status {listings_result.status}", file=sys.stderr)
        return 1
    listings = listings_result.json()["listings"]

    entries = [{
        "slug": "durable-agent-directory",
        "name": "durable-agent-directory",
        "website": DIRECTORY,
        "listing_json_url": None,
        "openapi_url": DIRECTORY + "/openapi.json",
    }]
    for lst in listings:
        entries.append({
            "slug": lst["slug"],
            "name": lst["slug"],
            "website": lst["website"],
            "listing_json_url": f"{DIRECTORY}/tools/{lst['slug']}.json",
            "openapi_url": None,
        })
    entries_all = list(entries)
    if args.only:
        entries = [e for e in entries if e["slug"] == args.only]
    if args.limit:
        entries = entries[: args.limit]

    # Resumable: merge into any existing corpus log (keyed by tool) so a
    # stalled run can be finished with --only batches.
    log_path = os.path.join(out_dir, "corpus-run-log.json")
    merged: dict[str, dict] = {}
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as fh:
            for r in json.load(fh).get("runs", []):
                merged[r["tool"]] = r
    log = {"runs": [], "model_spend_usd_total": 0.0, "credit_cap_usd": 10.0,
           "corpus": "durable-agent-directory listings.json",
           "checks": ["llms_txt", "server_card", "link_liveness"]}
    summary_rows = []
    for e in entries:
        report = run_one(e["name"], e["website"], fetcher,
                         listing_json_url=e["listing_json_url"],
                         openapi_url=e["openapi_url"])
        with open(os.path.join(out_dir, f"{e['slug']}.md"), "w", encoding="utf-8") as fh:
            fh.write(report.render())
        verdicts = {f.check: f.verdict for f in report.findings}
        merged[e["slug"]] = {"tool": e["slug"], "website": e["website"],
                             "at": datetime.now(timezone.utc).isoformat(),
                             "model_spend_usd": 0.0, "verdicts": verdicts}
        print(e["slug"], verdicts)

    # Seed any tool whose report file already exists (written by an
    # earlier partial run) but which was not re-run this time.
    import re as _re
    for e in entries_all:
        slug = e["slug"]
        path = os.path.join(out_dir, f"{slug}.md")
        if slug not in merged and os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            verdicts = {chk: v.lower() for v, chk in
                        _re.findall(r"## \[(\w+)\] (\w+)", text)}
            if len(verdicts) == 3:
                merged[slug] = {"tool": slug, "website": e["website"],
                                "at": "earlier partial run (report file on disk)",
                                "model_spend_usd": 0.0, "verdicts": verdicts}
    log["runs"] = [merged[k] for k in sorted(merged)]
    summary_rows = [(r["tool"], r["website"], r["verdicts"]) for r in log["runs"]]
    with open(log_path, "w", encoding="utf-8") as fh:
        json.dump(log, fh, indent=2)

    lines = ["# Day 2 corpus — checks 1, 2, 7 vs. the Directory's listed tools", "",
             f"Run: {datetime.now(timezone.utc).isoformat()} · Model spend: $0.00 / $10.00 cap", "",
             "| Tool | Website | llms_txt | server_card | link_liveness |",
             "|---|---|---|---|---|"]
    for slug, site, v in summary_rows:
        lines.append(f"| {slug} | {site} | {v['llms_txt']} | {v['server_card']} | {v['link_liveness']} |")
    lines.append("")
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"\n{len(summary_rows)} reports -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
