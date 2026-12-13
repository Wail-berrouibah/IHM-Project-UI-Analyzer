"""FastAPI entry point: upload-and-report backend + static frontend server.

Run with:  uvicorn app:app --reload
Or:        python app.py
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from agents.coordinator import run_pipeline
from reports.render import render_evidence_image, render_html_report, to_report_dict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("usability-evaluator")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
RUNS_DIR = os.path.join(BASE_DIR, "data", "runs")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
EXAMPLES_DIR = os.path.join(BASE_DIR, "data", "examples")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(RUNS_DIR, exist_ok=True)

app = FastAPI(title="Agentic Usability Evaluator", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(FRONTEND_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")


@app.get("/api/examples")
def list_examples():
    if not os.path.isdir(EXAMPLES_DIR):
        return []
    files = [f for f in os.listdir(EXAMPLES_DIR) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
    return sorted(files)


@app.get("/api/examples/{filename}")
def get_example(filename: str):
    path = os.path.join(EXAMPLES_DIR, filename)
    if not os.path.isfile(path):
        raise HTTPException(404, "Example not found")
    return FileResponse(path)


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    interface_name: str = Form("Untitled interface"),
    url: str | None = Form(None),
):
    run_id = uuid.uuid4().hex[:10]
    run_dir = os.path.join(RUNS_DIR, run_id)
    os.makedirs(run_dir, exist_ok=True)

    ext = os.path.splitext(file.filename or "upload.png")[1] or ".png"
    image_path = os.path.join(run_dir, f"input{ext}")
    with open(image_path, "wb") as out:
        shutil.copyfileobj(file.file, out)

    try:
        state = run_pipeline(image_path, url=url or None, interface_name=interface_name)
    except Exception as exc:
        logger.exception("Pipeline failed")
        raise HTTPException(500, f"Pipeline error: {exc}")

    report = to_report_dict(state)
    report["run_id"] = run_id

    evidence_path = os.path.join(run_dir, "evidence.png")
    render_evidence_image(image_path, report, evidence_path)

    html = render_html_report(report, evidence_image_rel_path=f"/api/runs/{run_id}/evidence.png")
    with open(os.path.join(run_dir, "report.html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(run_dir, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return JSONResponse(report)


@app.get("/api/runs/{run_id}/evidence.png")
def get_evidence(run_id: str):
    path = os.path.join(RUNS_DIR, run_id, "evidence.png")
    if not os.path.isfile(path):
        raise HTTPException(404, "Evidence image not found")
    return FileResponse(path)


@app.get("/api/runs/{run_id}/report.html", response_class=HTMLResponse)
def get_report_html(run_id: str):
    path = os.path.join(RUNS_DIR, run_id, "report.html")
    if not os.path.isfile(path):
        raise HTTPException(404, "Report not found")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/runs/{run_id}/report.json")
def get_report_json(run_id: str):
    path = os.path.join(RUNS_DIR, run_id, "report.json")
    if not os.path.isfile(path):
        raise HTTPException(404, "Report not found")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
