from langgraph.graph import END, StateGraph

from agent.nodes import (
    build_rag_node,
    fetch_pr_node,
    judge_node,
    post_comments_node,
    review_node,
)
from agent.state import ReviewState


def should_continue(state: ReviewState) -> str:
    if state.get("status") == "error":
        print(f"Pipeline stopped: {state.get('error_message', 'unknown error')}")
        return "end"

    return "continue"


def build_review_graph() -> StateGraph:
    graph = StateGraph(ReviewState)

    graph.add_node("fetch_pr", fetch_pr_node)
    graph.add_node("build_rag", build_rag_node)
    graph.add_node("review", review_node)
    graph.add_node("judge", judge_node)
    graph.add_node("post_comments", post_comments_node)

    graph.set_entry_point("fetch_pr")

    graph.add_conditional_edges(
        "fetch_pr",
        should_continue,
        {
            "continue": "build_rag",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "build_rag",
        should_continue,
        {
            "continue": "review",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "review",
        should_continue,
        {
            "continue": "judge",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "judge",
        should_continue,
        {
            "continue": "post_comments",
            "end": END,
        },
    )

    graph.add_edge("post_comments", END)

    return graph.compile()


review_graph = build_review_graph()