import os

import pytest

from agents.coordinator import run_pipeline
from reports.render import to_report_dict

EXAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "examples")
EXAMPLE_IMAGE = os.path.join(EXAMPLES_DIR, "example_1_registration.png")


@pytest.mark.skipif(not os.path.isfile(EXAMPLE_IMAGE), reason="Run data/examples/generate_examples.py first")
def test_pipeline_runs_end_to_end_and_produces_valid_report():
    state = run_pipeline(EXAMPLE_IMAGE, interface_name="University registration form")
    report = to_report_dict(state)

    assert report["run_id"]
    assert report["image_width"] > 0 and report["image_height"] > 0
    assert isinstance(report["issues"], list)
    assert isinstance(report["elements"], list)

    for issue in report["issues"]:
        for field in ("claim", "evidence", "severity", "recommendation", "confidence"):
            assert issue[field], f"issue {issue['issue_id']} missing {field}"
        assert issue["severity"] in ("High", "Medium", "Low")
        assert issue["confidence"] in ("Confirmed", "Possible issue", "Low confidence")

    assert report["summary"]["total_issues"] == len(report["issues"])
