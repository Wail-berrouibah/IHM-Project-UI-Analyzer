"""Coordinator: orchestrates the agent pipeline using LangGraph when
available, with a deterministic sequential fallback so the system still runs
in environments where langgraph is not installed (per the slides: "begin
with a deterministic graph; add an LLM/orchestrator after it works").
"""
from __future__ import annotations

import logging
import time
import uuid

from agents import accessibility, heuristics, interaction, layout, perception, recommendation, validation
from state import PipelineState

logger = logging.getLogger(__name__)

try:
    from langgraph.graph import END, StateGraph
    _LANGGRAPH_AVAILABLE = True
except ImportError:  # pragma: no cover
    _LANGGRAPH_AVAILABLE = False


def _node_perception(state: PipelineState) -> PipelineState:
    img = perception.load_image(state["image_path"])
    h, w = img.shape[:2]
    elements = perception.detect_elements(img)
    state["image_width"], state["image_height"] = w, h
    state["elements"] = elements
    state["log"].append(f"perception: detected {len(elements)} elements")
    return state


def _node_analysis(state: PipelineState) -> PipelineState:
    elements = state["elements"]
    issues = []
    issues += layout.analyze(elements)
    issues += accessibility.analyze(elements)
    issues += heuristics.analyze(elements)
    state["issues"] = issues
    state["log"].append(f"analysis: layout+accessibility+heuristics produced {len(issues)} raw issues")
    return state


def _node_interaction(state: PipelineState) -> PipelineState:
    url = state.get("url")
    new_issues, evidence = interaction.analyze(url)
    state["issues"] = state.get("issues", []) + new_issues
    state["interaction_evidence"] = evidence
    state["log"].append(
        f"interaction: {'skipped (no URL)' if not url else f'ran, {len(new_issues)} new issues'}"
    )
    return state


def _node_recommendation(state: PipelineState) -> PipelineState:
    state["issues"] = recommendation.prioritize(state["issues"])
    state["log"].append(f"recommendation: prioritised to {len(state['issues'])} issues")
    return state


def _node_validation(state: PipelineState) -> PipelineState:
    state["issues"] = validation.validate(state["issues"])
    passed = sum(1 for i in state["issues"] if i.validated)
    state["log"].append(f"validation: {passed}/{len(state['issues'])} issues passed full schema validation")
    return state


def _build_graph():
    graph = StateGraph(PipelineState)
    graph.add_node("perception", _node_perception)
    graph.add_node("analysis", _node_analysis)
    graph.add_node("interaction", _node_interaction)
    graph.add_node("recommendation", _node_recommendation)
    graph.add_node("validation", _node_validation)

    graph.set_entry_point("perception")
    graph.add_edge("perception", "analysis")
    graph.add_edge("analysis", "interaction")
    graph.add_edge("interaction", "recommendation")
    graph.add_edge("recommendation", "validation")
    graph.add_edge("validation", END)
    return graph.compile()


def run_pipeline(image_path: str, url: str | None = None, interface_name: str = "Untitled interface") -> PipelineState:
    """Execute the full multi-agent pipeline on a single screenshot."""
    state: PipelineState = {
        "run_id": uuid.uuid4().hex[:10],
        "image_path": image_path,
        "url": url,
        "interface_name": interface_name,
        "elements": [],
        "issues": [],
        "interaction_evidence": [],
        "log": [],
        "meta": {"started_at": time.time()},
    }

    if _LANGGRAPH_AVAILABLE:
        try:
            app = _build_graph()
            state = app.invoke(state)
            state["meta"]["orchestrator"] = "langgraph"
        except Exception as exc:  # pragma: no cover
            logger.warning("LangGraph execution failed (%s); falling back to sequential pipeline.", exc)
            state = _run_sequential(state)
    else:
        state = _run_sequential(state)

    state["meta"]["finished_at"] = time.time()
    state["meta"]["duration_sec"] = round(state["meta"]["finished_at"] - state["meta"]["started_at"], 3)
    return state


def _run_sequential(state: PipelineState) -> PipelineState:
    state["meta"] = state.get("meta", {})
    state["meta"]["orchestrator"] = "sequential-fallback"
    state = _node_perception(state)
    state = _node_analysis(state)
    state = _node_interaction(state)
    state = _node_recommendation(state)
    state = _node_validation(state)
    return state
