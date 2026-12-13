from evaluation.metrics import cohens_kappa, score


def test_perfect_match_scores_1():
    system = [{"category": "accessibility-contrast", "evidence_bbox": None}]
    reference = [{"category": "accessibility-contrast", "region": None}]
    result = score(system, reference)
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0


def test_false_positive_lowers_precision():
    system = [
        {"category": "accessibility-contrast", "evidence_bbox": None},
        {"category": "layout-spacing", "evidence_bbox": None},
    ]
    reference = [{"category": "accessibility-contrast", "region": None}]
    result = score(system, reference)
    assert result.true_positives == 1
    assert result.false_positives == 1
    assert result.precision == 0.5


def test_false_negative_lowers_recall():
    system = [{"category": "accessibility-contrast", "evidence_bbox": None}]
    reference = [
        {"category": "accessibility-contrast", "region": None},
        {"category": "heuristic-visibility", "region": None},
    ]
    result = score(system, reference)
    assert result.false_negatives == 1
    assert result.recall == 0.5


def test_cohens_kappa_identical_labels_is_one():
    assert cohens_kappa(["High", "Low", "Medium"], ["High", "Low", "Medium"]) == 1.0


def test_cohens_kappa_no_agreement_beyond_chance():
    kappa = cohens_kappa(["High", "High", "High"], ["Low", "Low", "Low"])
    assert kappa <= 0.0
