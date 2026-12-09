"""Compiled LangGraph state machine orchestrating all 4 SQL Mentor layers."""

from langgraph.graph import END, START, StateGraph

from app.agent.nodes.compute_complexity import compute_complexity_node
from app.agent.nodes.detect_patterns import detect_patterns_node
from app.agent.nodes.fetch_schema import fetch_schema_node
from app.agent.nodes.generate_explain_output import generate_explain_output_node
from app.agent.nodes.generate_levelup import generate_levelup_node
from app.agent.nodes.generate_rewrite import generate_rewrite_node
from app.agent.nodes.parse_query import parse_query_node
from app.agent.nodes.run_explain import run_explain_node
from app.agent.nodes.verify_rewrite import verify_rewrite_node
from app.agent.state import SQLAgentState


def _route_after_patterns(state: SQLAgentState) -> str:
    mode = state.get("mode", "explain")
    if mode == "explain":
        return "generate_explain_output"
    if mode == "levelup":
        return "generate_levelup"
    return "fetch_schema"


def _route_after_explain(state: SQLAgentState) -> str:
    if state.get("mode") == "optimize":
        return "generate_rewrite"
    return "generate_explain_output"


def _route_after_verify(state: SQLAgentState) -> str:
    if state.get("verified_valid", False):
        return END
    attempts = state.get("verification_attempts", 0)
    max_retries = state.get("max_retries", 2)
    if attempts > max_retries:
        return END
    return "generate_rewrite"


def build_sql_agent_graph():
    """Construct and compile the multi-layer SQL Mentor LangGraph workflow."""
    graph = StateGraph(SQLAgentState)

    graph.add_node("parse_query", parse_query_node)
    graph.add_node("compute_complexity", compute_complexity_node)
    graph.add_node("detect_patterns", detect_patterns_node)
    graph.add_node("fetch_schema", fetch_schema_node)
    graph.add_node("run_explain", run_explain_node)
    graph.add_node("generate_explain_output", generate_explain_output_node)
    graph.add_node("generate_rewrite", generate_rewrite_node)
    graph.add_node("verify_rewrite", verify_rewrite_node)
    graph.add_node("generate_levelup", generate_levelup_node)

    graph.add_edge(START, "parse_query")
    graph.add_edge("parse_query", "compute_complexity")
    graph.add_edge("compute_complexity", "detect_patterns")

    graph.add_conditional_edges(
        "detect_patterns",
        _route_after_patterns,
        {
            "generate_explain_output": "generate_explain_output",
            "generate_levelup": "generate_levelup",
            "fetch_schema": "fetch_schema",
        },
    )

    graph.add_edge("fetch_schema", "run_explain")
    graph.add_conditional_edges(
        "run_explain",
        _route_after_explain,
        {
            "generate_explain_output": "generate_explain_output",
            "generate_rewrite": "generate_rewrite",
        },
    )

    graph.add_edge("generate_rewrite", "verify_rewrite")
    graph.add_conditional_edges(
        "verify_rewrite",
        _route_after_verify,
        {
            "generate_rewrite": "generate_rewrite",
            END: END,
        },
    )

    graph.add_edge("generate_explain_output", END)
    graph.add_edge("generate_levelup", END)

    return graph.compile()


sql_agent_graph = build_sql_agent_graph()
