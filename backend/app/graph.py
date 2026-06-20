"""
Graph builder — full pipeline.

Flow:
  START
    → router
    → clarify → END                 if clarification is needed
    → planner → executor → responder → END
"""

from __future__ import annotations

import uuid

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from clarify import clarify_node
from executor import executor_node
from planner import planner_node
from responder import responder_node
from router import route_after_router, router_node
from state import AgentState


def build_graph(checkpointer=None):
    if checkpointer is None:
        checkpointer = MemorySaver()

    graph = StateGraph(AgentState)

    graph.add_node("router", router_node)
    graph.add_node("clarify", clarify_node)
    graph.add_node("planner", planner_node)
    graph.add_node("executor", executor_node)
    graph.add_node("responder", responder_node)

    graph.add_edge(START, "router")

    graph.add_conditional_edges(
        "router",
        route_after_router,
        {
            "clarify": "clarify",
            "planner": "planner",
        },
    )

    graph.add_edge("clarify", END)
    graph.add_edge("planner", "executor")
    graph.add_edge("executor", "responder")
    graph.add_edge("responder", END)

    return graph.compile(checkpointer=checkpointer)


def initial_state(
    user_message: str,
    user_id: str = "test_user",
    session_id: str | None = None,
    uploaded_file: dict | None = None,
) -> AgentState:
    session_id = session_id or str(uuid.uuid4())

    return AgentState(
        user_id=user_id,
        session_id=session_id,
        raw_input=user_message,
        uploaded_file=uploaded_file or {},
        messages=[
            {
                "role": "user",
                "content": user_message,
            }
        ],
        intent="",
        confidence=0.0,
        entities={},
        clarification_needed=False,
        clarification_message=None,
        tool_plan=[],
        tool_results=[],
        final_response="",
    )


if __name__ == "__main__":
    graph = build_graph()
    session_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": f"test_user::{session_id}",
        }
    }

    test_cases = [
        "Show me my unread emails from today",
        "Draft an email to john@acme.com about the project deadline",
        "Create an Instagram image of a mountain sunrise, golden tones",
        "What does our uploaded data retention policy say?",
        "Post to #announcements Slack: Deploy successful",
        "Hey, what can you help me with?",
    ]

    for msg in test_cases:
        print(f"\n{'=' * 65}")
        print(f"INPUT: {msg}")

        result = graph.invoke(
            initial_state(msg, user_id="test_user", session_id=session_id),
            config=config,
        )

        print(f"INTENT: {result.get('intent')}  conf={result.get('confidence', 0):.2f}")
        print(f"PLAN STEPS: {len(result.get('tool_plan', []))}")
        print(f"RESPONSE:\n{result.get('final_response', '')}")