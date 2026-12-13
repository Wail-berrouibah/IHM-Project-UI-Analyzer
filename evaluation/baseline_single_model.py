"""Baseline for the research question: 'does an agentic evaluator find more
reproducible/actionable issues than a single vision-language model?'

This module defines the documented prompt used for the single-model
baseline and a thin wrapper to call it, so both systems are evaluated on the
exact same screenshots (slide 5: "use the same screenshots and a documented
prompt for the single vision-language model").

No model is called here by default (no API key required to run the rest of
the project); set ANTHROPIC_API_KEY and fill in `call_model` to activate it.
"""
from __future__ import annotations

import base64
import json
import os

BASELINE_PROMPT = """You are a usability expert. You are given a screenshot of a
user interface. List every usability problem you can find. For each problem,
output a JSON object with fields: category, claim, evidence, severity
(High/Medium/Low), recommendation, confidence (Confirmed/Possible issue/Low
confidence). Only report confidence 'Confirmed' when the screenshot gives
clear, measurable evidence. Return a JSON array only, no extra text."""


def call_model(image_path: str) -> list[dict]:
    """Call a single vision-language model once on the whole screenshot.
    Returns a list of issue dicts in the same shape the agentic pipeline
    produces, so evaluation.metrics.score() can compare both directly.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. The single-model baseline is optional; "
            "set this environment variable and install the 'anthropic' package to run it."
        )

    import anthropic  # local import: optional dependency, not in requirements.txt

    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=2000,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": img_b64}},
                {"type": "text", "text": BASELINE_PROMPT},
            ],
        }],
    )
    text = response.content[0].text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("["), text.rfind("]") + 1
        return json.loads(text[start:end])
