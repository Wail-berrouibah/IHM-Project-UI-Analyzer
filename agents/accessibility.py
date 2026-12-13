"""Accessibility Agent: contrast and target-size checks where evidence allows.

Per the project's core rule, when colour sampling is only an approximation
(no verified source pixels / DPI), findings are reported with confidence
"Possible issue" rather than "Confirmed".
"""
from __future__ import annotations

import itertools

from checks.contrast import contrast_ratio, wcag_level
from checks.target_size import undersized_targets
from state import Issue, UIElement

AGENT_NAME = "accessibility"


def analyze(elements: list[UIElement]) -> list[Issue]:
    issues: list[Issue] = []
    counter = itertools.count(1)

    for el in elements:
        if el.element_type in ("text", "label", "button") and el.mean_color_fg and el.mean_color_bg:
            ratio = contrast_ratio(el.mean_color_fg, el.mean_color_bg)
            level = wcag_level(ratio, large_text=el.bbox.height >= 24)
            if level == "FAIL":
                issues.append(Issue(
                    issue_id=f"ACC-{next(counter):03d}",
                    category="accessibility-contrast",
                    claim=f"Text in element '{el.element_id}' may have insufficient colour contrast.",
                    evidence=f"Estimated contrast ratio {ratio}:1 between sampled foreground "
                              f"{el.mean_color_fg} and background {el.mean_color_bg} "
                              f"(WCAG AA requires >= 4.5:1 for normal text, 3:1 for large text).",
                    severity="Medium" if ratio >= 3.0 else "High",
                    recommendation="Increase the contrast between text and its background to "
                                   "meet WCAG 2.1 AA (>=4.5:1, or >=3:1 for large/bold text).",
                    confidence="Possible issue",
                    related_elements=[el.element_id],
                    evidence_bbox=el.bbox,
                    agent=AGENT_NAME,
                    heuristic_ref="WCAG 2.1 SC 1.4.3 Contrast (Minimum)",
                ))

    for f in undersized_targets(elements):
        issues.append(Issue(
            issue_id=f"ACC-{next(counter):03d}",
            category="accessibility-target-size",
            claim=f"Interactive element '{f['element_id']}' may be too small to tap/click reliably.",
            evidence=f"Measured size {f['size'][0]}x{f['size'][1]}px, below the "
                     f"{f['threshold']}px minimum target size guidance (pixel size is approximate; "
                     f"actual physical size depends on screen DPI).",
            severity=f["severity"],
            recommendation="Increase the touch/click target to at least 24x24px (WCAG 2.5.8) "
                           "or 44x44px for primary mobile actions, including padding.",
            confidence="Possible issue",
            related_elements=[f["element_id"]],
            agent=AGENT_NAME,
            heuristic_ref="WCAG 2.2 SC 2.5.8 Target Size (Minimum)",
        ))

    # Missing required-field indicators: labels without any marker near a text_field
    fields = [e for e in elements if e.element_type == "text_field"]
    labels = [e for e in elements if e.element_type in ("label", "text")]
    if fields and labels:
        has_required_marker = any("*" in (l.text or "") or "required" in (l.text or "").lower() for l in labels)
        if not has_required_marker:
            issues.append(Issue(
                issue_id=f"ACC-{next(counter):03d}",
                category="accessibility-forms",
                claim="Required form fields are not clearly marked.",
                evidence=f"No label among the {len(labels)} recognised text labels contains a "
                         f"required-field marker (e.g. '*' or the word 'required'), while "
                         f"{len(fields)} input field(s) were detected.",
                severity="High",
                recommendation="Add a consistent required-field indicator (e.g. a red asterisk) "
                               "and explain it near the form, or state which fields are optional.",
                confidence="Possible issue",
                agent=AGENT_NAME,
                heuristic_ref="Nielsen: Error prevention / Visibility of system status",
            ))

    return issues
