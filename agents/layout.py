"""Layout Analysis Agent: alignment, spacing, visual hierarchy, grouping."""
from __future__ import annotations

import itertools

from checks.spacing import find_misaligned_groups, inconsistent_button_styles, spacing_inconsistency
from state import Issue, UIElement

AGENT_NAME = "layout_analysis"


def analyze(elements: list[UIElement]) -> list[Issue]:
    issues: list[Issue] = []
    counter = itertools.count(1)

    misaligned = find_misaligned_groups(elements)
    for group in misaligned:
        issues.append(Issue(
            issue_id=f"LAY-{next(counter):03d}",
            category="layout-alignment",
            claim="A group of elements in the same visual row is not consistently left-aligned.",
            evidence=f"Elements {group['outliers']} deviate from the dominant left edge "
                      f"x={group['dominant_x']}px shared by the rest of the row {group['row_elements']}.",
            severity="Medium",
            recommendation="Align all fields/controls in this row to a shared grid column "
                            "to improve scanability and perceived order.",
            confidence="Confirmed",
            related_elements=group["outliers"],
            agent=AGENT_NAME,
        ))

    spacing_findings = spacing_inconsistency(elements)
    for f in spacing_findings:
        issues.append(Issue(
            issue_id=f"LAY-{next(counter):03d}",
            category="layout-spacing",
            claim="Vertical spacing between stacked elements is inconsistent, weakening visual grouping.",
            evidence=f"Mean gap={f['mean_gap_px']}px, std={f['std_gap_px']}px "
                      f"(coefficient of variation={f['coefficient_of_variation']}, >0.6 flagged).",
            severity="Low",
            recommendation="Use a consistent vertical rhythm (e.g. an 8px/16px spacing scale) "
                            "between related fields and sections.",
            confidence="Confirmed",
            agent=AGENT_NAME,
        ))

    buttons = [e for e in elements if e.element_type == "button"]
    for f in inconsistent_button_styles(buttons):
        if f["issue"] == "height_variance":
            issues.append(Issue(
                issue_id=f"LAY-{next(counter):03d}",
                category="layout-hierarchy",
                claim="Action buttons on screen have inconsistent sizes.",
                evidence=f"Button heights observed: {f['heights']} for elements {f['button_ids']}.",
                severity="Low",
                recommendation="Standardise button height/padding so primary and secondary "
                                "actions follow one predictable style.",
                confidence="Confirmed",
                related_elements=f["button_ids"],
                agent=AGENT_NAME,
            ))
        else:
            issues.append(Issue(
                issue_id=f"LAY-{next(counter):03d}",
                category="layout-hierarchy",
                claim="Action buttons use visually inconsistent colours/shapes without a clear "
                      "primary/secondary hierarchy.",
                evidence=f"Sampled background colours (RGB): {f['colors']} for elements {f['button_ids']}.",
                severity="Medium",
                recommendation="Pick one primary action style (colour+shape) and a distinct, "
                                "lower-emphasis secondary style; apply consistently.",
                confidence="Confirmed",
                related_elements=f["button_ids"],
                agent=AGENT_NAME,
            ))

    return issues
