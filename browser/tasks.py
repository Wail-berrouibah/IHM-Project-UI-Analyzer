"""Playwright task runner for the Interaction Simulation Agent.

Only runs against a local/demo URL supplied explicitly by the user (never
scrapes arbitrary third-party sites without permission, per the project's
responsible-use rule). If no URL is given, or Playwright/browsers are not
installed, the agent is skipped gracefully and the pipeline continues with
screenshot-only evidence.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

DEFAULT_TASKS = [
    {"name": "submit_empty_form", "action": "click", "selector": "button[type=submit], button:has-text('Submit')"},
    {"name": "focus_first_field", "action": "focus", "selector": "input, textarea"},
]


def run_tasks(url: str, tasks: list[dict] | None = None, timeout_ms: int = 8000) -> list[dict]:
    """Run a small set of predefined tasks against `url` and collect evidence
    (console errors, whether feedback text appeared, response time)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.warning("Playwright not installed — skipping interaction simulation.")
        return []

    tasks = tasks or DEFAULT_TASKS
    evidence = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            console_errors = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.goto(url, timeout=timeout_ms)

            for task in tasks:
                entry = {"task": task["name"], "status": "skipped", "detail": ""}
                try:
                    locator = page.locator(task["selector"]).first
                    if locator.count() == 0:
                        entry["detail"] = f"No element matched selector '{task['selector']}'."
                    elif task["action"] == "click":
                        locator.click(timeout=3000)
                        page.wait_for_timeout(500)
                        entry["status"] = "ok"
                        entry["detail"] = "Clicked successfully; no crash observed."
                    elif task["action"] == "focus":
                        locator.focus(timeout=3000)
                        entry["status"] = "ok"
                        entry["detail"] = "Field focused successfully."
                except Exception as exc:  # pragma: no cover - depends on live page
                    entry["status"] = "error"
                    entry["detail"] = str(exc)
                evidence.append(entry)

            evidence.append({
                "task": "console_errors",
                "status": "ok" if not console_errors else "warning",
                "detail": console_errors[:10],
            })
            browser.close()
    except Exception as exc:  # pragma: no cover - depends on local environment
        logger.warning("Interaction simulation failed: %s", exc)
        return []

    return evidence
