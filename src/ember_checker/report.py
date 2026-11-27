"""Per-tool evidence report, in the Directory's house format.

claim / source checked against / verdict (agrees | disagrees | unproven) /
the two conflicting quotes where they exist. No score is computed or implied;
the report is evidence only.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Finding:
    check: str            # e.g. "version_consistency"
    claim: str            # what the tool claims (or what was looked for)
    source: str           # the surface(s) it was checked against
    verdict: str          # "agrees" | "disagrees" | "unproven"
    quote_a: str = ""     # quote from the claiming surface
    quote_b: str = ""     # quote from the checked-against surface

    def __post_init__(self):
        assert self.verdict in ("agrees", "disagrees", "unproven"), self.verdict


@dataclass
class ToolReport:
    tool: str
    findings: list[Finding] = field(default_factory=list)

    def render(self) -> str:
        lines = [f"# Evidence report — {self.tool}", ""]
        for f in self.findings:
            lines.append(f"## [{f.verdict.upper()}] {f.check}")
            lines.append(f"- Claim: {f.claim}")
            lines.append(f"- Checked against: {f.source}")
            if f.quote_a:
                lines.append(f"- Source A: \"{f.quote_a}\"")
            if f.quote_b:
                lines.append(f"- Source B: \"{f.quote_b}\"")
            lines.append("")
        return "\n".join(lines)
