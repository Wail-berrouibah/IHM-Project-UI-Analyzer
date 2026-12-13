"""Evaluation protocol (slide 5): precision, recall, F1, agreement, and a
reproducibility check, comparing system findings against a human/ground-truth
reference.

Matching rule (must be defined before scoring, per the slides): two findings
match if they target the same usability category AND their regions overlap
(IoU > IOU_THRESHOLD), or no region is given and categories match.
"""
from __future__ import annotations

from dataclasses import dataclass

IOU_THRESHOLD = 0.2


def _iou(a: list[int], b: list[int]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union else 0.0


def _region_of(issue: dict) -> list[int] | None:
    bbox = issue.get("evidence_bbox")
    if not bbox:
        return None
    return [bbox["x"], bbox["y"], bbox["x"] + bbox["width"], bbox["y"] + bbox["height"]]


def _matches(system_issue: dict, ref_issue: dict) -> bool:
    if system_issue["category"] != ref_issue["category"]:
        return False
    sys_region = _region_of(system_issue)
    ref_region = ref_issue.get("region")
    if sys_region is None or ref_region is None:
        return True  # category match is enough when no region given
    return _iou(sys_region, ref_region) >= IOU_THRESHOLD


@dataclass
class ScoreResult:
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1: float


def score(system_issues: list[dict], reference_issues: list[dict]) -> ScoreResult:
    matched_refs = set()
    tp = 0
    for s in system_issues:
        for i, r in enumerate(reference_issues):
            if i in matched_refs:
                continue
            if _matches(s, r):
                matched_refs.add(i)
                tp += 1
                break

    fp = len(system_issues) - tp
    fn = len(reference_issues) - len(matched_refs)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    return ScoreResult(tp, fp, fn, round(precision, 3), round(recall, 3), round(f1, 3))


def cohens_kappa(labels_a: list[str], labels_b: list[str]) -> float:
    """Inter-rater agreement for two raters over the same matched items,
    using identical categorical labels (e.g. severity)."""
    if len(labels_a) != len(labels_b) or not labels_a:
        return 0.0
    n = len(labels_a)
    categories = sorted(set(labels_a) | set(labels_b))
    agree = sum(1 for a, b in zip(labels_a, labels_b) if a == b)
    po = agree / n

    pe = 0.0
    for cat in categories:
        pa = sum(1 for x in labels_a if x == cat) / n
        pb = sum(1 for x in labels_b if x == cat) / n
        pe += pa * pb

    if pe == 1.0:
        return 1.0
    return round((po - pe) / (1 - pe), 3)


def reproducibility(run_a_issue_ids: list[str], run_b_issue_ids: list[str]) -> dict:
    """Compare two runs of the same screenshot: what fraction of categories
    found in run A is still found in run B (stability of findings)."""
    set_a, set_b = set(run_a_issue_ids), set(run_b_issue_ids)
    stable = set_a & set_b
    only_a = set_a - set_b
    only_b = set_b - set_a
    stability = len(stable) / len(set_a) if set_a else 0.0
    return {
        "stable_count": len(stable),
        "only_in_run_a": sorted(only_a),
        "only_in_run_b": sorted(only_b),
        "stability_ratio": round(stability, 3),
    }
