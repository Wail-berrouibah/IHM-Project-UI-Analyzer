from checks.contrast import contrast_ratio, passes_aa, wcag_level


def test_black_on_white_is_max_contrast():
    ratio = contrast_ratio((0, 0, 0), (255, 255, 255))
    assert ratio == 21.0
    assert wcag_level(ratio) == "AAA"
    assert passes_aa(ratio)


def test_low_contrast_pale_text_fails():
    ratio = contrast_ratio((210, 210, 215), (255, 255, 255))
    assert wcag_level(ratio) == "FAIL"
    assert not passes_aa(ratio)


def test_large_text_has_lower_threshold():
    # a ratio that fails normal text AA but passes large text AA
    ratio = contrast_ratio((120, 120, 120), (255, 255, 255))
    assert wcag_level(ratio, large_text=True) in ("AA", "AAA")
