"""Interface Perception Agent.

Detects buttons, text fields, menus, icons and text blocks from a raw
screenshot using OpenCV contour/edge heuristics plus OCR (Tesseract via
pytesseract). This module has a single responsibility: turn pixels into a
list of UIElement objects with bounding boxes, approximate type, and text.

OCR is optional at runtime: if the Tesseract binary is not installed, this
module degrades gracefully (elements still detected via CV, just without
recognised text) and logs a warning rather than crashing the pipeline.
"""
from __future__ import annotations

import logging

import cv2
import numpy as np

from state import BoundingBox, UIElement

logger = logging.getLogger(__name__)

try:
    import pytesseract
    _OCR_AVAILABLE = True
except ImportError:  # pragma: no cover
    _OCR_AVAILABLE = False


def _mean_color(img: np.ndarray, bbox: BoundingBox, inset: int = 2) -> tuple:
    x1 = max(0, bbox.x + inset)
    y1 = max(0, bbox.y + inset)
    x2 = min(img.shape[1], bbox.x2 - inset)
    y2 = min(img.shape[0], bbox.y2 - inset)
    if x2 <= x1 or y2 <= y1:
        x1, y1, x2, y2 = bbox.x, bbox.y, bbox.x2, bbox.y2
    patch = img[y1:y2, x1:x2]
    if patch.size == 0:
        return (255, 255, 255)
    mean_bgr = patch.reshape(-1, 3).mean(axis=0)
    b, g, r = mean_bgr
    return (int(r), int(g), int(b))


def _classify_rect(bbox: BoundingBox, has_border: bool, filled: bool) -> str:
    w, h = bbox.width, bbox.height
    aspect = w / max(h, 1)
    if h <= 60 and 1.5 <= aspect <= 10 and filled:
        return "button"
    if h <= 60 and aspect > 2 and not filled:
        return "text_field"
    if w <= 40 and h <= 40:
        return "icon"
    if h <= 30 and aspect > 4:
        return "label"
    return "panel"


def _run_ocr(image_bgr: np.ndarray) -> list[dict]:
    if not _OCR_AVAILABLE:
        logger.warning("pytesseract/Tesseract not available — skipping OCR, text fields will be untagged.")
        return []
    try:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        data = pytesseract.image_to_data(rgb, output_type=pytesseract.Output.DICT)
    except Exception as exc:  # pragma: no cover - depends on local Tesseract install
        logger.warning("OCR failed (%s) — continuing without recognised text.", exc)
        return []
    results = []
    n = len(data.get("text", []))
    for i in range(n):
        txt = data["text"][i].strip()
        conf_raw = data.get("conf", ["-1"])[i]
        try:
            conf = float(conf_raw)
        except (TypeError, ValueError):
            conf = -1.0
        if not txt or conf < 0:
            continue
        results.append({
            "text": txt,
            "conf": conf,
            "bbox": BoundingBox(data["left"][i], data["top"][i], data["width"][i], data["height"][i]),
        })
    return results


def detect_elements(image_bgr: np.ndarray) -> list[UIElement]:
    """Main entry point: combine contour-based shape detection with OCR text
    boxes into a unified list of interface elements."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 120)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    h_img, w_img = gray.shape[:2]
    elements: list[UIElement] = []
    seen_boxes: list[BoundingBox] = []
    idx = 0

    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        if w < 20 or h < 14:
            continue
        if w > 0.98 * w_img and h > 0.98 * h_img:
            continue  # whole-canvas border
        bbox = BoundingBox(x, y, w, h)
        if any(bbox.iou(b) > 0.6 for b in seen_boxes):
            continue
        seen_boxes.append(bbox)

        region = gray[y:y + h, x:x + w]
        fill_ratio = float(np.mean(region < 200)) if region.size else 0.0
        filled = fill_ratio > 0.45
        bg_color = _mean_color(image_bgr, bbox)
        etype = _classify_rect(bbox, has_border=True, filled=filled)

        idx += 1
        elements.append(UIElement(
            element_id=f"el-{idx:03d}",
            element_type=etype,
            bbox=bbox,
            mean_color_bg=bg_color,
        ))

    ocr_boxes = _run_ocr(image_bgr)
    for ocr in ocr_boxes:
        obox = ocr["bbox"]
        matched = False
        for el in elements:
            if obox.iou(el.bbox) > 0.15 or (
                el.bbox.x <= obox.x and el.bbox.x2 >= obox.x2 and
                el.bbox.y <= obox.y2 and el.bbox.y2 >= obox.y - 4
            ):
                el.text = (el.text + " " + ocr["text"]).strip()
                el.ocr_confidence = max(el.ocr_confidence, ocr["conf"])
                matched = True
                break
        if not matched:
            idx += 1
            fg = _mean_color(image_bgr, obox)
            elements.append(UIElement(
                element_id=f"el-{idx:03d}",
                element_type="text",
                bbox=obox,
                text=ocr["text"],
                ocr_confidence=ocr["conf"],
                mean_color_fg=fg,
            ))

    # refine type: a panel-sized box with short text and clear fill -> button
    for el in elements:
        if el.element_type == "panel" and el.text and len(el.text.split()) <= 3:
            el.element_type = "button"

    return elements


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Could not read image at {path}")
    return img
