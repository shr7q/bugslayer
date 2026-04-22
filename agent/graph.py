import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agent.state import AgentState
from agent.nodes.issue_parser import issue_parser_node
from agent.nodes.codebase_explorer import codebase_explorer_node
from agent.nodes.planner import planner_node
from agent.nodes.fix_writer import fix_writer_node
from agent.nodes.test_executor import test_executor_node

load_dotenv()

MAX_RETRIES = 3


def should_retry_or_finish(state: AgentState) -> str:
    if state.test_result and state.test_result.passed:
        print(f"[Graph] Tests passed — creating PR")
        return "pr_creator"

    if state.retry_count >= MAX_RETRIES:
        print(f"[Graph] Max retries reached — escalating")
        return "end"

    print(f"[Graph] Tests failed — retrying "
          f"(attempt {state.retry_count}/{MAX_RETRIES})")
    return "fix_writer"


def build_graph():
    """
    Build the complete LangGraph state machine.

    Flow:
    issue_parser
        → codebase_explorer
        → planner
        → fix_writer
        → test_executor
            → fix_writer (if tests fail, up to MAX_RETRIES)
            → END (if tests pass or max retries reached)
    """
    graph = StateGraph(AgentState)

    # ── Register all nodes ────────────────────────────────────
    graph.add_node("issue_parser",       issue_parser_node)
    graph.add_node("codebase_explorer",  codebase_explorer_node)
    graph.add_node("planner",            planner_node)
    graph.add_node("fix_writer",         fix_writer_node)
    graph.add_node("test_executor",      test_executor_node)

    # ── Linear edges ─────────────────────────────────────────
    graph.set_entry_point("issue_parser")
    graph.add_edge("issue_parser",      "codebase_explorer")
    graph.add_edge("codebase_explorer", "planner")
    graph.add_edge("planner",           "fix_writer")
    graph.add_edge("fix_writer",        "test_executor")
    graph.add_node("pr_creator", pr_creator_node)

    # ── Retry loop — the key conditional edge ────────────────
    graph.add_conditional_edges(
    "test_executor",
    should_retry_or_finish,
    {
        "fix_writer":  "fix_writer",
        "pr_creator":  "pr_creator",
        "end":         END,
    }
)
    graph.add_edge("pr_creator", END)

    # ── Compile with memory checkpointing ────────────────────
    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


if __name__ == "__main__":
    app = build_graph()

    print("Running full 5-node pipeline with retry loop...\n")

    initial_state = AgentState(
        issue_url="https://github.com/pallets/flask/issues/5513"
    )

    config = {"configurable": {"thread_id": "bugslayer-test"}}

    result = app.invoke(initial_state, config=config)

    if isinstance(result, dict):
        result = AgentState(**result)

    print("\n" + "="*50)
    print("PIPELINE COMPLETE")
    print("="*50)
    print(f"Issue:       {result.issue_title}")
    print(f"Files found: {len(result.relevant_files)}")
    for f in result.relevant_files:
        print(f"  - {f.path}")

    if result.fix_plan:
        print(f"\nFix Plan:")
        print(f"  Files: {result.fix_plan.files_to_edit}")

    if result.patch:
        print(f"\nPatch ({len(result.patch)} chars):")
        print(result.patch[:300])

    if result.test_result:
        print(f"\nTest Result:")
        print(f"  Passed:  {result.test_result.passed}")
        print(f"  Retries: {result.retry_count}")
        if not result.test_result.passed:
            print(f"  Failure: {result.test_result.failure_message[:200]}")

    print("="*50)