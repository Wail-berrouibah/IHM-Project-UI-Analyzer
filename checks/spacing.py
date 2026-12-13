"""Deterministic layout rules: alignment, spacing consistency, visual grouping."""
from __future__ import annotations

from collections import Counter
from itertools import combinations

from state import BoundingBox, UIElement

ALIGNMENT_TOLERANCE_PX = 6


def find_misaligned_groups(elements: list[UIElement]) -> list[dict]:
    """Group elements by similar left-edge (x) position; flag outliers within a
    row-like cluster (similar y) that break the dominant alignment."""
    findings = []
    # cluster elements into rows by y-center proximity
    rows: list[list[UIElement]] = []
    sorted_els = sorted(elements, key=lambda e: e.bbox.y)
    for el in sorted_els:
        cy = el.bbox.y + el.bbox.height / 2
        placed = False
        for row in rows:
            row_cy = sum(r.bbox.y + r.bbox.height / 2 for r in row) / len(row)
            if abs(cy - row_cy) <= 14:
                row.append(el)
                placed = True
                break
        if not placed:
            rows.append([el])

    for row in rows:
        if len(row) < 3:
            continue
        xs = [e.bbox.x for e in row]
        common_x = Counter(round(x / ALIGNMENT_TOLERANCE_PX) * ALIGNMENT_TOLERANCE_PX for x in xs)
        dominant, count = common_x.most_common(1)[0]
        if count >= len(row) - 1:
            continue  # already aligned
        outliers = [e for e in row if abs(e.bbox.x - dominant) > ALIGNMENT_TOLERANCE_PX]
        if outliers and count / len(row) >= 0.5:
            findings.append({
                "row_elements": [e.element_id for e in row],
                "outliers": [e.element_id for e in outliers],
                "dominant_x": dominant,
            })
    return findings


def spacing_inconsistency(elements: list[UIElement]) -> list[dict]:
    """Detect inconsistent vertical gaps between stacked elements (e.g. form
    fields) which hurts perceived grouping/visual hierarchy."""
    sorted_els = sorted(elements, key=lambda e: e.bbox.y)
    gaps = []
    for a, b in zip(sorted_els, sorted_els[1:]):
        gap = b.bbox.y - a.bbox.y2
        if 0 <= gap <= 200:
            gaps.append(gap)
    if len(gaps) < 3:
        return []
    mean_gap = sum(gaps) / len(gaps)
    variance = sum((g - mean_gap) ** 2 for g in gaps) / len(gaps)
    std = variance ** 0.5
    findings = []
    if mean_gap > 0 and std / max(mean_gap, 1) > 0.6:
        findings.append({
            "mean_gap_px": round(mean_gap, 1),
            "std_gap_px": round(std, 1),
            "coefficient_of_variation": round(std / mean_gap, 2),
        })
    return findings


def inconsistent_button_styles(buttons: list[UIElement]) -> list[dict]:
    """Flag when primary-looking action buttons have inconsistent shape/size,
    which breaks a predictable visual hierarchy."""
    if len(buttons) < 2:
        return []
    heights = [b.bbox.height for b in buttons]
    widths = [b.bbox.width for b in buttons]
    colors = [b.mean_color_bg for b in buttons if b.mean_color_bg]
    findings = []
    if heights and (max(heights) - min(heights)) / max(max(heights), 1) > 0.25:
        findings.append({
            "issue": "height_variance",
            "heights": heights,
            "button_ids": [b.element_id for b in buttons],
        })
    if len(set(colors)) > 1 and len(colors) == len(buttons):
        # crude distance check between colors
        def dist(c1, c2):
            return sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5
        pairs = list(combinations(colors, 2))
        if any(dist(a, b) > 60 for a, b in pairs):
            findings.append({
                "issue": "color_variance",
                "colors": colors,
                "button_ids": [b.element_id for b in buttons],
            })
    return findings
