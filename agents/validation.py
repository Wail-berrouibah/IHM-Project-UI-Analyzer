"""Validation Agent: checks that every issue satisfies the project's core
rule (claim + evidence + severity + recommendation + confidence) and that the
evidence text is non-trivial, before issues reach the final report.

This agent does not have ground truth, so it performs consistency / schema
validation only. Comparison against human review happens in evaluation/.
"""
from __future__ import annotations

from state import Issue

REQUIRED_FIELDS = ("claim", "evidence", "severity", "recommendation", "confidence")
VALID_SEVERITIES = {"High", "Medium", "Low"}
VALID_CONFIDENCE = {"Confirmed", "Possible issue", "Low confidence"}
MIN_EVIDENCE_LEN = 15


def validate(issues: list[Issue]) -> list[Issue]:
    validated: list[Issue] = []
    for issue in issues:
        notes = []
        ok = True

        for field_name in REQUIRED_FIELDS:
            if not getattr(issue, field_name):
                ok = False
                notes.append(f"missing required field '{field_name}'")

        if issue.severity not in VALID_SEVERITIES:
            ok = False
            notes.append(f"severity '{issue.severity}' not in {VALID_SEVERITIES}")

        if issue.confidence not in VALID_CONFIDENCE:
            ok = False
            notes.append(f"confidence '{issue.confidence}' not in {VALID_CONFIDENCE}")

        if issue.evidence and len(issue.evidence) < MIN_EVIDENCE_LEN:
            ok = False
            notes.append("evidence text is too short to be verifiable")

        # Downgrade confidence automatically if evidence is weak (no measured
        # numbers/elements) and the agent did not already mark it as such.
        has_measurement = any(ch.isdigit() for ch in issue.evidence) or issue.related_elements
        if issue.confidence == "Confirmed" and not has_measurement:
            issue.confidence = "Possible issue"
            notes.append("downgraded to 'Possible issue': no measured evidence found")

        issue.validated = ok
        issue.validation_note = "; ".join(notes) if notes else "passed schema and consistency checks"
        validated.append(issue)

    return validated
