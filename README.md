# Agentic Usability Evaluator

An agentic AI system that analyses a screenshot of a web or mobile interface
and produces a structured usability report — each finding backed by a claim,
measurable evidence, a severity level, a concrete recommendation, and a
confidence/verification status.

Built for the IHM (Human-Computer Interaction) 4th-year engineering project
brief: *"An Agentic AI System for Automatic Usability Evaluation of
Graphical Interfaces."*

---

## 1. What it does

1. You upload a screenshot (and, optionally, a live demo URL).
2. Seven specialised agents run in a coordinated pipeline:
   - **Interface Perception** — detects buttons, fields, labels, icons and text (OpenCV + OCR).
   - **Layout Analysis** — checks alignment, spacing consistency, visual hierarchy.
   - **Accessibility** — checks colour contrast, touch/click target size, required-field markers.
   - **Heuristic Evaluation** — checks the interface against Nielsen's 10 usability heuristics.
   - **Interaction Simulation** — (optional) runs predefined tasks in a real browser via Playwright.
   - **Recommendation** — deduplicates and prioritises findings.
   - **Validation** — enforces the project's core rule and downgrades unverifiable claims.
3. You get a structured usability report (web UI, downloadable JSON, and a standalone HTML report),
   with every issue annotated on the original screenshot.

**Core rule enforced by the Validation agent:** every reported issue includes
`(1) a claim, (2) evidence, (3) severity, (4) a recommendation, (5) a confidence /
verification status`. When evidence is weak, the system reports **"Possible
issue"** rather than a confirmed finding.

---

## 2. Architecture

```
Input (screenshot + optional URL)
        │
        ▼
Interface Perception Agent  — OCR + CV, outputs UIElements
        │
        ▼
Analysis agents (run together): Layout + Accessibility + Heuristic Evaluation
        │
        ▼
Coordinator (LangGraph state / routing, with a deterministic sequential fallback)
        │
        ▼
Interaction Simulation Agent (Playwright, only if a URL is given)
        │
        ▼
Recommendation Agent — dedupes & prioritises
        │
        ▼
Validation Agent — enforces the core rule, flags weak evidence
        │
        ▼
Final structured report (issue · evidence · severity · recommendation · confidence)
```

Human review remains the reference for research evaluation — this system
produces draft, evidence-linked findings, not ground truth.

---

## 3. Project structure

```
usability-evaluator/
  app.py                     # FastAPI app: API + serves the frontend
  state.py                   # Shared data schema (UIElement, Issue, PipelineState)
  conftest.py                # Makes the project importable from tests/
  requirements.txt
  agents/
    perception.py            # Interface Perception Agent (OpenCV + OCR)
    layout.py                # Layout Analysis Agent
    accessibility.py         # Accessibility Agent
    heuristics.py            # Heuristic Evaluation Agent (Nielsen's 10)
    interaction.py            # Interaction Simulation Agent (wraps browser/tasks.py)
    recommendation.py        # Recommendation Agent
    validation.py             # Validation Agent
    coordinator.py            # LangGraph orchestration + sequential fallback
  checks/
    contrast.py               # WCAG contrast ratio calculations
    spacing.py                 # Alignment / spacing / button-consistency rules
    target_size.py             # Touch/click target size rules
  browser/
    tasks.py                   # Playwright task runner
  reports/
    schema.py                  # Pydantic models (machine-readable source of truth)
    render.py                   # Builds report dict, annotated evidence image, HTML report
    templates/report_template.html
  frontend/
    index.html                  # Single-page app (Evaluate / Report / Architecture)
    static/css/style.css         # Dark slate theme (blue + cyan accents)
    static/js/app.js
  data/
    examples/                    # 5 synthetic, redistributable example screenshots
      generate_examples.py       # Regenerates them + ground_truth.json
      ground_truth.json
    uploads/, runs/               # Created at runtime (git-ignored)
  evaluation/
    metrics.py                    # Precision / recall / F1 / Cohen's kappa / reproducibility
    baseline_single_model.py      # Documented prompt + optional single-VLM baseline
  tests/
    test_contrast.py
    test_target_size.py
    test_validation.py
    test_metrics.py
    test_pipeline_e2e.py
```

---

## 4. Installation

Requires **Python 3.11+** (tested on 3.13).

```powershell
cd usability-evaluator
python -m venv venv
venv\Scripts\activate          # on Windows PowerShell
pip install -r requirements.txt
```

On macOS/Linux: `source venv/bin/activate` instead.

### Optional: OCR (Tesseract)

The Interface Perception Agent uses Tesseract OCR to read on-screen text. It
is **optional** — without it, the system still detects shapes/elements via
OpenCV, just without recognised text, and continues without crashing.

- Windows: install from https://github.com/UB-Mannheim/tesseract/wiki and
  ensure `tesseract.exe` is on your PATH.
- macOS: `brew install tesseract`
- Linux: `sudo apt install tesseract-ocr`

### Optional: Playwright browsers (for Interaction Simulation)

Only needed if you pass a demo URL for interaction testing:

```powershell
playwright install chromium
```

### Generate the example screenshots

```powershell
python data/examples/generate_examples.py
```

This creates 5 synthetic, permitted screenshots (not scraped from any real
site) plus `ground_truth.json` used by the evaluation protocol.

---

## 5. Running the application

```powershell
python -m uvicorn app:app --reload
```

Then open **http://127.0.0.1:8000** in your browser. From there you can:

- Drag & drop a screenshot, or pick one of the 5 built-in examples.
- Optionally provide a local demo URL to enable interaction simulation.
- Watch the 7-agent pipeline run, then browse/filter the resulting report.
- Download the report as JSON (machine-readable source of truth) or a
  standalone, styled HTML file.

---

## 6. Running the tests

```powershell
pytest -q
```

17 unit + integration tests cover: WCAG contrast math, target-size rules,
the Validation agent's core-rule enforcement, the evaluation metrics, and a
full pipeline run producing a schema-valid report.

---

## 7. Evaluation protocol

`evaluation/metrics.py` implements the protocol used to compare the system
against human reviewers and against a single vision-language model baseline:

| Measure | What it reports |
|---|---|
| Precision | Share of reported issues judged valid |
| Recall | Share of reference issues the system found |
| F1 | Harmonic mean of precision & recall |
| Cohen's kappa | Agreement between two raters on categorical labels (e.g. severity) |
| Reproducibility | Stability of findings across repeated runs on the same screenshot |

**Matching rule** (define before scoring): two findings match if they share
the same usability category **and** their evidence regions overlap
(IoU ≥ 0.2), or no region is given and categories match.

`evaluation/baseline_single_model.py` documents the exact prompt used for the
single-vision-language-model baseline, so both systems are evaluated on
identical screenshots — fulfilling the project's research question: *does a
coordinated agentic evaluator produce more reproducible and actionable
findings than a single vision-language model?* Running the baseline is
optional and requires `ANTHROPIC_API_KEY` plus `pip install anthropic`.

---

## 8. Limitations & responsible use

- All findings from screenshot-only analysis are inherently approximate
  (colour sampling, OCR, pixel-based geometry); the system reports
  **"Possible issue"** rather than "Confirmed" whenever evidence is not
  directly measurable.
- The Interaction Simulation Agent only runs against local/demo URLs the
  user explicitly supplies — it does not scrape third-party sites.
- Severity levels (High/Medium/Low) are a documented, illustrative scale;
  they should be reviewed by a human evaluator before being treated as final.
- This tool assists, but does not replace, human usability review.

---

## 9. Suggested team roles (for a 5-student team)

| Student | Focus |
|---|---|
| A | Input, OCR, and Interface Perception agent |
| B | Layout and Accessibility checks |
| C | Heuristic evaluation and evidence catalogue |
| D | Agent orchestration (coordinator) and Interaction Simulation |
| E | Report generation, testing, and evaluation protocol |

For smaller teams, combine roles — every student should understand the full
pipeline and contribute to testing.

---

## 10. Submission checklist

- [x] Runnable source code, README, dependency list, and installation instructions.
- [x] At least five permitted example screenshots and a documented ground-truth checklist (`data/examples/`).
- [x] Architecture diagram and explanation of every agent's inputs/outputs (§2, §3, and the in-app "Architecture" tab).
- [x] Annotated evidence screenshots and structured JSON reports (per-run, under `data/runs/<run_id>/`).
- [x] Unit tests for rules and an end-to-end test (`tests/`).
- [ ] Evaluation against human reviewers and a single-model baseline — protocol implemented in `evaluation/`; running it requires your own human-rated reference set and (optionally) an API key for the baseline.
- [x] Discussion of limitations, false positives, privacy, accessibility, and responsible use (§8).
- [ ] Short demo (5–8 minutes) showing input, evidence, findings, recommendations, and validation — record this from the running app.
