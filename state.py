"""Shared data schema passed between agents in the pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, TypedDict


@dataclass
class BoundingBox:
    x: int
    y: int
    width: int
    height: int

    def to_dict(self) -> dict:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}

    @property
    def x2(self) -> int:
        return self.x + self.width

    @property
    def y2(self) -> int:
        return self.y + self.height

    def area(self) -> int:
        return max(0, self.width) * max(0, self.height)

    def iou(self, other: "BoundingBox") -> float:
        ix1, iy1 = max(self.x, other.x), max(self.y, other.y)
        ix2, iy2 = min(self.x2, other.x2), min(self.y2, other.y2)
        iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
        inter = iw * ih
        if inter == 0:
            return 0.0
        union = self.area() + other.area() - inter
        return inter / union if union else 0.0


@dataclass
class UIElement:
    """A single detected interface element (button, field, text block, icon...)."""
    element_id: str
    element_type: str  # button, text_field, label, text, icon, checkbox, link, unknown
    bbox: BoundingBox
    text: str = ""
    ocr_confidence: float = 0.0
    mean_color_bg: Optional[tuple] = None
    mean_color_fg: Optional[tuple] = None
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "element_id": self.element_id,
            "element_type": self.element_type,
            "bbox": self.bbox.to_dict(),
            "text": self.text,
            "ocr_confidence": round(self.ocr_confidence, 2),
            "mean_color_bg": self.mean_color_bg,
            "mean_color_fg": self.mean_color_fg,
        }


@dataclass
class Issue:
    """A single usability finding. Every field in the core rule must be present."""
    issue_id: str
    category: str          # e.g. "accessibility", "layout", "heuristic-visibility"
    claim: str              # (1) what is wrong
    evidence: str            # (2) why we believe it — measurable facts
    severity: str            # (3) High | Medium | Low
    recommendation: str      # (4) concrete fix
    confidence: str          # (5) Confirmed | Possible issue | Low confidence
    related_elements: list = field(default_factory=list)   # element_ids
    evidence_bbox: Optional[BoundingBox] = None
    agent: str = ""
    heuristic_ref: Optional[str] = None
    validated: bool = False
    validation_note: str = ""

    def to_dict(self) -> dict:
        return {
            "issue_id": self.issue_id,
            "category": self.category,
            "claim": self.claim,
            "evidence": self.evidence,
            "severity": self.severity,
            "recommendation": self.recommendation,
            "confidence": self.confidence,
            "related_elements": self.related_elements,
            "evidence_bbox": self.evidence_bbox.to_dict() if self.evidence_bbox else None,
            "agent": self.agent,
            "heuristic_ref": self.heuristic_ref,
            "validated": self.validated,
            "validation_note": self.validation_note,
        }


class PipelineState(TypedDict, total=False):
    """Shared state object threaded through the LangGraph nodes."""
    run_id: str
    image_path: str
    url: Optional[str]
    interface_name: str
    image_width: int
    image_height: int
    elements: list            # list[UIElement]
    issues: list               # list[Issue]
    interaction_evidence: list  # list[dict]
    log: list                  # list[str] execution trace
    meta: dict
