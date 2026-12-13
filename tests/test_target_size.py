from checks.target_size import MIN_TARGET_PX_RELAXED, MIN_TARGET_PX_STRICT, undersized_targets
from state import BoundingBox, UIElement


def make_el(eid, etype, w, h):
    return UIElement(element_id=eid, element_type=etype, bbox=BoundingBox(0, 0, w, h))


def test_flags_very_small_icon_as_high_severity():
    els = [make_el("el-1", "icon", 18, 18)]
    findings = undersized_targets(els)
    assert len(findings) == 1
    assert findings[0]["severity"] == "High"


def test_flags_slightly_small_button_as_low_severity():
    els = [make_el("el-1", "button", 30, 30)]
    findings = undersized_targets(els)
    assert findings[0]["severity"] == "Low"


def test_adequately_sized_button_not_flagged():
    els = [make_el("el-1", "button", MIN_TARGET_PX_STRICT + 5, MIN_TARGET_PX_STRICT + 5)]
    assert undersized_targets(els) == []


def test_non_interactive_elements_ignored():
    els = [make_el("el-1", "panel", 5, 5)]
    assert undersized_targets(els) == []
