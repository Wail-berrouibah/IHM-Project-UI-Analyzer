"""Touch/click target size checks (WCAG 2.5.5 / Material Design guidance).

Assumes a nominal 96 DPI screenshot unless metadata says otherwise, so the
absolute px->mm conversion is approximate: findings from this module should
be reported with "possible issue" confidence unless DPI is known.
"""
from __future__ import annotations

from state import UIElement

MIN_TARGET_PX_STRICT = 44   # WCAG AAA 2.5.5, common mobile guidance
MIN_TARGET_PX_RELAXED = 24  # WCAG AA 2.5.8 minimum (2.2)


def undersized_targets(elements: list[UIElement], interactive_types=("button", "icon", "checkbox", "link")) -> list[dict]:
    findings = []
    for el in elements:
        if el.element_type not in interactive_types:
            continue
        w, h = el.bbox.width, el.bbox.height
        if min(w, h) < MIN_TARGET_PX_RELAXED:
            findings.append({
                "element_id": el.element_id,
                "size": [w, h],
                "threshold": MIN_TARGET_PX_RELAXED,
                "severity": "High",
            })
        elif min(w, h) < MIN_TARGET_PX_STRICT:
            findings.append({
                "element_id": el.element_id,
                "size": [w, h],
                "threshold": MIN_TARGET_PX_STRICT,
                "severity": "Low",
            })
    return findings
