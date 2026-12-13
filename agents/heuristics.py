"""Heuristic Evaluation Agent: examines the interface against Nielsen's 10
usability heuristics using deterministic signals extracted upstream."""
from __future__ import annotations

import itertools

from state import Issue, UIElement

AGENT_NAME = "heuristic_evaluation"

NIELSEN_HEURISTICS = {
    1: "Visibility of system status",
    2: "Match between system and the real world",
    3: "User control and freedom",
    4: "Consistency and standards",
    5: "Error prevention",
    6: "Recognition rather than recall",
    7: "Flexibility and efficiency of use",
    8: "Aesthetic and minimalist design",
    9: "Help users recognize, diagnose, and recover from errors",
    10: "Help and documentation",
}


def analyze(elements: list[UIElement]) -> list[Issue]:
    issues: list[Issue] = []
    counter = itertools.count(1)

    texts = " ".join((e.text or "").lower() for e in elements)
    buttons = [e for e in elements if e.element_type == "button"]
    labels = [e for e in elements if e.element_type in ("label", "text")]

    # H3 — User control and freedom: is there a cancel/back path?
    has_cancel = any(word in texts for word in ("cancel", "back", "close"))
    submit_keywords = ("submit", "save", "continue", "next", "confirm")
    has_submit = any(any(k in (btn.text or "").lower() for k in submit_keywords) for btn in buttons)
    if has_submit and not has_cancel:
        issues.append(Issue(
            issue_id=f"HEU-{next(counter):03d}",
            category="heuristic-user-control",
            claim="The screen offers a forward action but no clearly labelled way to cancel or go back.",
            evidence=f"A submit-like button was detected ({[b.text for b in buttons if b.text]}) "
                      f"but no button/label contains 'cancel', 'back' or 'close'.",
            severity="Medium",
            recommendation="Add a clearly labelled cancel/back control so users can exit the "
                           "flow without unintended submission.",
            confidence="Possible issue",
            agent=AGENT_NAME,
            heuristic_ref=f"Nielsen #3: {NIELSEN_HEURISTICS[3]}",
        ))

    # H1 — Visibility of system status: no progress/feedback area detected
    has_feedback_kw = any(word in texts for word in ("success", "error", "saved", "loading", "progress", "step"))
    if not has_feedback_kw:
        issues.append(Issue(
            issue_id=f"HEU-{next(counter):03d}",
            category="heuristic-visibility",
            claim="No visible system-status or feedback element (progress, confirmation, error) "
                  "was detected in the captured screen.",
            evidence="No recognised text contains status keywords such as 'success', 'error', "
                     "'saved', 'loading', 'progress' or 'step'.",
            severity="Medium",
            recommendation="Confirm (e.g. via interaction testing) that the interface shows "
                           "clear feedback after user actions such as submission.",
            confidence="Possible issue",
            agent=AGENT_NAME,
            heuristic_ref=f"Nielsen #1: {NIELSEN_HEURISTICS[1]}",
        ))

    # H4 — Consistency: duplicate-looking buttons with different labels for the same intent
    submit_like = [b for b in buttons if any(k in (b.text or "").lower() for k in ("submit", "ok", "confirm", "save"))]
    if len(submit_like) > 1:
        distinct_labels = {b.text.strip().lower() for b in submit_like}
        if len(distinct_labels) > 1:
            issues.append(Issue(
                issue_id=f"HEU-{next(counter):03d}",
                category="heuristic-consistency",
                claim="Multiple confirmation-type buttons use different wording for what appears "
                      "to be the same action.",
                evidence=f"Detected labels: {sorted(distinct_labels)}.",
                severity="Low",
                recommendation="Use one consistent label/verb across the interface for the same action.",
                confidence="Possible issue",
                related_elements=[b.element_id for b in submit_like],
                agent=AGENT_NAME,
                heuristic_ref=f"Nielsen #4: {NIELSEN_HEURISTICS[4]}",
            ))

    # H8 — Aesthetic/minimalist design: too many competing elements of same weight
    if len(buttons) >= 6:
        issues.append(Issue(
            issue_id=f"HEU-{next(counter):03d}",
            category="heuristic-minimalism",
            claim="A high number of similarly styled buttons compete for attention on one screen.",
            evidence=f"{len(buttons)} button-like elements detected with no visual hierarchy "
                     f"differentiating primary from secondary actions.",
            severity="Low",
            recommendation="Reduce the number of equally weighted actions, or introduce a clear "
                           "primary/secondary/tertiary visual hierarchy.",
            confidence="Possible issue",
            agent=AGENT_NAME,
            heuristic_ref=f"Nielsen #8: {NIELSEN_HEURISTICS[8]}",
        ))

    # H6 — Recognition rather than recall: labels shorter than 3 chars are ambiguous
    short_labels = [l for l in labels if l.text and 0 < len(l.text.strip()) <= 2]
    if short_labels:
        issues.append(Issue(
            issue_id=f"HEU-{next(counter):03d}",
            category="heuristic-recognition",
            claim="Some field labels are very short and may be ambiguous out of context.",
            evidence=f"Labels with <=2 characters: {[l.text for l in short_labels]}.",
            severity="Low",
            recommendation="Use descriptive labels (e.g. full words instead of abbreviations) "
                           "so users do not need to guess or recall meaning.",
            confidence="Possible issue",
            related_elements=[l.element_id for l in short_labels],
            agent=AGENT_NAME,
            heuristic_ref=f"Nielsen #6: {NIELSEN_HEURISTICS[6]}",
        ))

    return issues
