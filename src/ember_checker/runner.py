"""Evidence-check runner.

Runs the ten checks for one tool, writes the per-tool report, and appends
to the run log with a running Meta Model API credit tally. Day 1: model
spend is $0.00 — no model calls exist yet; when they are added they must
be recorded here against the $10 hard cap.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from . import checks as checks_mod
from .fetcher import Fetcher, ToolSurfaces
from .report import ToolReport

CREDIT_CAP_USD = 10.00


def run_tool(tool: ToolSurfaces, fetcher: Fetcher, out_dir: str,
             model_spend_usd: float = 0.0) -> ToolReport:
    surfaces = tool.fetch_all(fetcher)
    report = ToolReport(tool=tool.name)
    for fn in checks_mod.ALL_CHECKS:
        if fn.__name__ in checks_mod.FETCHER_CHECKS:
            report.findings.append(fn(surfaces, fetcher=fetcher))
        else:
            report.findings.append(fn(surfaces))
    os.makedirs(out_dir, exist_ok=True)
    slug = tool.name.replace("/", "_")
    with open(os.path.join(out_dir, f"{slug}.md"), "w", encoding="utf-8") as fh:
        fh.write(report.render())
    log_path = os.path.join(out_dir, "run-log.json")
    log = {"runs": [], "model_spend_usd_total": 0.0, "credit_cap_usd": CREDIT_CAP_USD}
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as fh:
            log = json.load(fh)
    log["model_spend_usd_total"] = round(log.get("model_spend_usd_total", 0.0) + model_spend_usd, 4)
    log["runs"].append({
        "tool": tool.name,
        "at": datetime.now(timezone.utc).isoformat(),
        "model_spend_usd": model_spend_usd,
        "verdicts": {f.check: f.verdict for f in report.findings},
    })
    with open(log_path, "w", encoding="utf-8") as fh:
        json.dump(log, fh, indent=2)
    return report
