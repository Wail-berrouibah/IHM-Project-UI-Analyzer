"""Quality metric computation shared by the standalone report and PDF export."""
from __future__ import annotations

from math import floor, pi

CONFIDENCE_WEIGHTS = {"Confirmed": 100, "Possible issue": 60, "Low confidence": 20}
BREADTH_TARGET = 6
PIPELINE_PHASES = ("perception", "analysis", "interaction", "recommendation", "validation")
GAUGE_RADIUS = 48
GAUGE_CIRCUMFERENCE = 2 * pi * GAUGE_RADIUS


def _clamp(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(100.0, number))


def _pct(part: int, whole: int, fallback: float = 0.0) -> float:
    return (part / whole) * 100 if whole else fallback


def _status(value: int) -> tuple[str, str]:
    if value >= 90:
        return "Excellent", "excellent"
    if value >= 75:
        return "Good", "good"
    if value >= 55:
        return "Average", "average"
    return "Needs Attention", "attention"


def compute_quality_metrics(report: dict) -> list[dict]:
    issues = report.get("issues") or []
    total = len(issues)
    validated = sum(1 for issue in issues if issue.get("validated"))
    high = sum(1 for issue in issues if issue.get("severity") == "High")
    linked = sum(1 for issue in issues if issue.get("related_elements"))
    confidence = (
        sum(CONFIDENCE_WEIGHTS.get(issue.get("confidence"), 40) for issue in issues) / total
        if total else 0.0
    )
    categories = {issue.get("category") for issue in issues if issue.get("category")}
    log_text = "\n".join(report.get("log") or []).lower()
    phases_done = sum(1 for phase in PIPELINE_PHASES if phase in log_text)

    definitions = [
        ("validation", "Validation", "Findings satisfying the evidence rule.",
         _pct(validated, total, 100.0)),
        ("confidence", "Confidence", "Average verification strength of findings.",
         confidence),
        ("linkage", "Element Linkage", "Findings tied to detected UI elements.",
         _pct(linked, total, 0.0)),
        ("lowrisk", "Low-Risk Findings", "Findings below high severity.",
         _pct(total - high, total, 100.0)),
        ("breadth", "Breadth", "Usability dimensions covered.",
         min(100.0, (len(categories) / BREADTH_TARGET) * 100)),
        ("completion", "Completion", "Pipeline stages completed.",
         _pct(phases_done, len(PIPELINE_PHASES), 0.0)),
    ]

    metrics = []
    for metric_id, title, description, raw_value in definitions:
        value = int(floor(_clamp(raw_value) + 0.5))
        status_label, status_key = _status(value)
        metrics.append({
            "id": metric_id,
            "title": title,
            "desc": description,
            "value": value,
            "status": status_label,
            "status_key": status_key,
            "dash_offset": round(GAUGE_CIRCUMFERENCE * (1 - value / 100), 3),
        })
    return metrics
