from agents.validation import validate
from state import Issue


def make_issue(**overrides):
    base = dict(
        issue_id="X-001",
        category="layout-alignment",
        claim="Something is misaligned",
        evidence="Element el-1 at x=100 deviates from dominant x=40 by 60px",
        severity="Medium",
        recommendation="Align the element to the grid",
        confidence="Confirmed",
        related_elements=["el-1"],
    )
    base.update(overrides)
    return Issue(**base)


def test_well_formed_issue_passes_validation():
    issues = validate([make_issue()])
    assert issues[0].validated is True


def test_missing_evidence_fails_validation():
    issue = make_issue(evidence="")
    issues = validate([issue])
    assert issues[0].validated is False
    assert "missing required field 'evidence'" in issues[0].validation_note


def test_confirmed_without_measurement_is_downgraded():
    issue = make_issue(evidence="Looks a bit off visually", related_elements=[])
    issues = validate([issue])
    assert issues[0].confidence == "Possible issue"


def test_invalid_severity_fails_validation():
    issue = make_issue(severity="Critical")
    issues = validate([issue])
    assert issues[0].validated is False
