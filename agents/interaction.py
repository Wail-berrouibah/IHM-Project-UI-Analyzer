"""Interaction Simulation Agent: wraps browser/tasks.py and turns raw
interaction evidence into Issue objects when a problem is observed."""
from __future__ import annotations

import itertools

from browser.tasks import run_tasks
from state import Issue

AGENT_NAME = "interaction_simulation"


def analyze(url: str | None) -> tuple[list[Issue], list[dict]]:
    if not url:
        return [], []

    evidence = run_tasks(url)
    issues: list[Issue] = []
    counter = itertools.count(1)

    for entry in evidence:
        if entry["task"] == "console_errors" and entry["status"] == "warning":
            issues.append(Issue(
                issue_id=f"INT-{next(counter):03d}",
                category="interaction-errors",
                claim="The page produced JavaScript console errors during a basic interaction task.",
                evidence=f"Console errors captured: {entry['detail']}.",
                severity="High",
                recommendation="Investigate and fix the reported console errors; they often "
                               "indicate broken functionality for real users.",
                confidence="Confirmed",
                agent=AGENT_NAME,
            ))
        elif entry["status"] == "error":
            issues.append(Issue(
                issue_id=f"INT-{next(counter):03d}",
                category="interaction-task-failure",
                claim=f"The simulated task '{entry['task']}' could not be completed.",
                evidence=entry["detail"],
                severity="Medium",
                recommendation="Verify the corresponding control exists, is visible, and is "
                               "reachable via keyboard/mouse as expected.",
                confidence="Possible issue",
                agent=AGENT_NAME,
            ))

    return issues, evidence
