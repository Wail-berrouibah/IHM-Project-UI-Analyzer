"""WCAG 2.x contrast ratio calculations.

Reference: https://www.w3.org/TR/WCAG21/#contrast-minimum
Students should treat OCR-derived colour sampling as an approximation;
the core rule requires flagging low-confidence results as "possible issue".
"""
from __future__ import annotations


def _srgb_to_linear(channel: float) -> float:
    c = channel / 255.0
    if c <= 0.03928:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple) -> float:
    r, g, b = rgb
    r_lin, g_lin, b_lin = _srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b)
    return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin


def contrast_ratio(fg_rgb: tuple, bg_rgb: tuple) -> float:
    l1 = relative_luminance(fg_rgb) + 0.05
    l2 = relative_luminance(bg_rgb) + 0.05
    lighter, darker = max(l1, l2), min(l1, l2)
    return round(lighter / darker, 2)


def wcag_level(ratio: float, large_text: bool = False) -> str:
    """Return 'AAA', 'AA', or 'FAIL' per WCAG 2.1 contrast minimum."""
    aa_threshold = 3.0 if large_text else 4.5
    aaa_threshold = 4.5 if large_text else 7.0
    if ratio >= aaa_threshold:
        return "AAA"
    if ratio >= aa_threshold:
        return "AA"
    return "FAIL"


def passes_aa(ratio: float, large_text: bool = False) -> bool:
    return wcag_level(ratio, large_text) != "FAIL"
