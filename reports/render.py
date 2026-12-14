"""Turns a PipelineState into a JSON-serialisable report dict, an annotated
evidence image, and a standalone HTML report."""
from __future__ import annotations

import os
from collections import Counter

import cv2
import numpy as np
from jinja2 import Environment, FileSystemLoader, select_autoescape

from reports.quality import compute_quality_metrics
from state import PipelineState

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html"]),
)

SEVERITY_COLOR = {
    "High": (33, 23, 162),      # BGR for cv2: Wine Red-ish
    "Medium": (122, 183, 214),  # Champagne gold-ish
    "Low": (120, 120, 120),
}


def build_summary(issues: list) -> dict:
    sev_counts = Counter(i.severity for i in issues)
    conf_counts = Counter(i.confidence for i in issues)
    cat_counts = Counter(i.category for i in issues)
    return {
        "total_issues": len(issues),
        "by_severity": dict(sev_counts),
        "by_confidence": dict(conf_counts),
        "by_category": dict(cat_counts),
        "validated_count": sum(1 for i in issues if i.validated),
    }


def to_report_dict(state: PipelineState) -> dict:
    elements = state.get("elements", [])
    issues = state.get("issues", [])
    return {
        "run_id": state["run_id"],
        "interface_name": state.get("interface_name", "Untitled interface"),
        "image_width": state.get("image_width", 0),
        "image_height": state.get("image_height", 0),
        "orchestrator": state.get("meta", {}).get("orchestrator", "unknown"),
        "duration_sec": state.get("meta", {}).get("duration_sec", 0.0),
        "elements": [e.to_dict() for e in elements],
        "issues": [i.to_dict() for i in issues],
        "interaction_evidence": state.get("interaction_evidence", []),
        "log": state.get("log", []),
        "summary": build_summary(issues),
    }


def render_evidence_image(image_path: str, report: dict, out_path: str) -> str:
    img = cv2.imread(image_path)
    if img is None:
        return ""
    for issue in report["issues"]:
        bbox = issue.get("evidence_bbox")
        color = SEVERITY_COLOR.get(issue["severity"], (100, 100, 100))
        if bbox:
            pt1 = (bbox["x"], bbox["y"])
            pt2 = (bbox["x"] + bbox["width"], bbox["y"] + bbox["height"])
            cv2.rectangle(img, pt1, pt2, color, 2)
            cv2.putText(img, issue["issue_id"], (pt1[0], max(pt1[1] - 6, 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)
    cv2.imwrite(out_path, img)
    return out_path


def render_html_report(report: dict, evidence_image_rel_path: str | None = None) -> str:
    template = _env.get_template("report_template.html")
    return template.render(
        report=report,
        evidence_image=evidence_image_rel_path,
        metrics=compute_quality_metrics(report),
    )
