"""Recommendation Agent: deduplicates, prioritises and polishes recommendations
produced by the upstream analysis agents."""
from __future__ import annotations

from state import Issue

SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def prioritize(issues: list[Issue]) -> list[Issue]:
    """Sort by severity (High first) then by confidence (Confirmed first),
    and drop near-duplicate claims that target the same elements."""
    confidence_order = {"Confirmed": 0, "Possible issue": 1, "Low confidence": 2}

    deduped: list[Issue] = []
    seen_signatures = set()
    for issue in issues:
        signature = (issue.category, tuple(sorted(issue.related_elements)))
        if signature in seen_signatures and signature != (issue.category, ()):
            continue
        seen_signatures.add(signature)
        deduped.append(issue)

    deduped.sort(key=lambda i: (
        SEVERITY_ORDER.get(i.severity, 3),
        confidence_order.get(i.confidence, 3),
        i.issue_id,
    ))
    return deduped
