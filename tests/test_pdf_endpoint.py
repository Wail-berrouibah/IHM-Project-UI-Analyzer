import json
import os
import time

import pytest
from fastapi.testclient import TestClient

import app as app_module

MINIMAL_REPORT = {
    "run_id": "abc123",
    "interface_name": "Test interface",
    "image_width": 800,
    "image_height": 600,
    "orchestrator": "langgraph",
    "duration_sec": 0.1,
    "elements": [],
    "issues": [],
    "interaction_evidence": [],
    "log": [],
    "summary": {
        "total_issues": 0,
        "by_severity": {},
        "by_confidence": {},
        "by_category": {},
        "validated_count": 0,
    },
}

PDF_BYTES = b"%PDF-1.4\n% test pdf\n"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "RUNS_DIR", str(tmp_path))
    return TestClient(app_module.app)


def _make_run(run_dir):
    run_dir.mkdir()
    (run_dir / "report.json").write_text(json.dumps(MINIMAL_REPORT), encoding="utf-8")


def test_missing_report_returns_404(client):
    res = client.get("/api/runs/doesnotexist/report.pdf")
    assert res.status_code == 404


def test_pdf_is_generated_and_downloaded(client, tmp_path, monkeypatch):
    run_dir = tmp_path / "abc123"
    _make_run(run_dir)
    (run_dir / "evidence.png").write_bytes(b"\x89PNG\r\n\x1a\nfake")
    calls = []

    async def fake_render(html, out_path):
        calls.append(html)
        with open(out_path, "wb") as f:
            f.write(PDF_BYTES)
        return True, ""

    monkeypatch.setattr(app_module, "render_pdf_report", fake_render)
    res = client.get("/api/runs/abc123/report.pdf")

    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert "usability-report-abc123.pdf" in res.headers["content-disposition"]
    assert res.content == PDF_BYTES
    assert (run_dir / "report.pdf").is_file()
    assert not (run_dir / "report.pdf.tmp").exists()
    assert len(calls) == 1
    assert "data:image/png;base64," in calls[0]


def test_fresh_pdf_is_reused_without_regeneration(client, tmp_path, monkeypatch):
    run_dir = tmp_path / "abc123"
    _make_run(run_dir)
    (run_dir / "report.pdf").write_bytes(PDF_BYTES)

    async def fail_render(url, out_path):  # pragma: no cover - must not run
        raise AssertionError("fresh PDF should not be regenerated")

    monkeypatch.setattr(app_module, "render_pdf_report", fail_render)
    res = client.get("/api/runs/abc123/report.pdf")

    assert res.status_code == 200
    assert res.content == PDF_BYTES


def test_stale_pdf_is_regenerated(client, tmp_path, monkeypatch):
    run_dir = tmp_path / "abc123"
    _make_run(run_dir)
    pdf_path = run_dir / "report.pdf"
    pdf_path.write_bytes(b"old pdf")
    old = time.time() - 60
    os.utime(pdf_path, (old, old))

    async def fake_render(html, out_path):
        with open(out_path, "wb") as f:
            f.write(PDF_BYTES)
        return True, ""

    monkeypatch.setattr(app_module, "render_pdf_report", fake_render)
    res = client.get("/api/runs/abc123/report.pdf")

    assert res.status_code == 200
    assert res.content == PDF_BYTES


def test_render_failure_returns_503_and_leaves_no_file(client, tmp_path, monkeypatch):
    run_dir = tmp_path / "abc123"
    _make_run(run_dir)

    async def failing_render(html, out_path):
        with open(out_path, "wb") as f:
            f.write(b"partial")
        return False, "No Chromium-based browser could be launched."

    monkeypatch.setattr(app_module, "render_pdf_report", failing_render)
    res = client.get("/api/runs/abc123/report.pdf")

    assert res.status_code == 503
    assert "No Chromium-based browser could be launched." in res.json()["detail"]
    assert not (run_dir / "report.pdf").exists()
    assert not (run_dir / "report.pdf.tmp").exists()
