"""Pydantic models for the JSON report (machine-readable source of truth)."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class BBoxModel(BaseModel):
    x: int
    y: int
    width: int
    height: int


class ElementModel(BaseModel):
    element_id: str
    element_type: str
    bbox: BBoxModel
    text: str = ""
    ocr_confidence: float = 0.0


class IssueModel(BaseModel):
    issue_id: str
    category: str
    claim: str
    evidence: str
    severity: str
    recommendation: str
    confidence: str
    related_elements: list[str] = []
    evidence_bbox: Optional[BBoxModel] = None
    agent: str = ""
    heuristic_ref: Optional[str] = None
    validated: bool = False
    validation_note: str = ""


class ReportModel(BaseModel):
    run_id: str
    interface_name: str
    image_width: int
    image_height: int
    orchestrator: str
    duration_sec: float
    elements: list[ElementModel]
    issues: list[IssueModel]
    interaction_evidence: list[dict] = []
    log: list[str] = []
    summary: dict
