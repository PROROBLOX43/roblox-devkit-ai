"""The one result shape every check returns, so tools and reports stay consistent."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, Iterable, List, Optional

SEVERITIES = ("error", "warning", "info")
_ORDER = {s: i for i, s in enumerate(SEVERITIES)}


@dataclass
class Finding:
    severity: str  # error / warning / info
    rule: str  # stable id, e.g. "remote-unvalidated-args"
    message: str
    where: str  # file or DataModel path
    line: Optional[int] = None
    snippet: Optional[str] = None
    fix: Optional[str] = None

    def as_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


def sort_findings(findings: Iterable[Finding]) -> List[Finding]:
    return sorted(findings, key=lambda f: (_ORDER.get(f.severity, 9), f.where, f.line or 0, f.rule))


def summarize(findings: List[Finding], limit: int = 200) -> dict:
    """Structured result: counts plus findings (capped, so huge projects don't flood the context)."""
    ordered = sort_findings(findings)
    counts: Dict[str, int] = {s: 0 for s in SEVERITIES}
    for f in ordered:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    result = {
        "counts": counts,
        "findings": [f.as_dict() for f in ordered[:limit]],
    }
    if len(ordered) > limit:
        result["truncated"] = f"Showing {limit} of {len(ordered)} findings (most severe first). " \
                              "Narrow the path or raise the limit."
    return result
