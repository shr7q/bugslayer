import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time
from dotenv import load_dotenv
load_dotenv()

from agent.state import AgentState
from agent.nodes.issue_parser import issue_parser_node
from agent.nodes.codebase_explorer import codebase_explorer_node
from agent.nodes.planner import planner_node
from agent.nodes.fix_writer import fix_writer_node
from agent.nodes.test_executor import test_executor_node

# Hand-picked Flask issues that are Python bugs (not YAML/docs/deps)
FLASK_ISSUES = [
    "https://github.com/pallets/flask/issues/5513",  # before_request
    "https://github.com/pallets/flask/issues/5307",  # blueprint error handler
    "https://github.com/pallets/flask/issues/5293",  # url_for in CLI
    "https://github.com/pallets/flask/issues/5270",  # send_file mimetype
    "https://github.com/pallets/flask/issues/5248",  # after_this_request
]

def run_flask_benchmark(n_issues: int = 3) -> dict:
    print(f"\n{'='*60}")
    print(f"FLASK BENCHMARK — {n_issues} issues")
    print(f"{'='*60}\n")

    results = []
    resolved = 0
    MAX_RETRIES = 3

    for i, issue_url in enumerate(FLASK_ISSUES[:n_issues]):
        print(f"[{i+1}/{n_issues}] {issue_url}")

        start_time = time.time()
        passed = False
        error_msg = ""
        retries_used = 0

        try:
            state = AgentState(issue_url=issue_url)

            state = issue_parser_node(state)
            if state.error:
                raise Exception(f"Issue parser: {state.error}")

            print(f"  Issue: {state.issue_title}")

            state = codebase_explorer_node(state)
            print(f"  Files found: {len(state.relevant_files)}")

            state = planner_node(state)
            if state.error:
                raise Exception(f"Planner: {state.error}")

            print(f"  Fix plan: {state.fix_plan.files_to_edit}")

            for attempt in range(MAX_RETRIES):
                state = fix_writer_node(state)
                if state.error:
                    break

                state = test_executor_node(state)
                retries_used = state.retry_count

                if state.test_result and state.test_result.passed:
                    passed = True
                    break

                if attempt == MAX_RETRIES - 1:
                    error_msg = "Max retries reached"

        except Exception as e:
            error_msg = str(e)
            print(f"  ERROR: {error_msg[:100]}")

        elapsed = round(time.time() - start_time, 1)

        if passed:
            resolved += 1
            status = "RESOLVED ✓"
        else:
            status = "FAILED ✗"

        print(f"  {status} — {elapsed}s — {retries_used} retries")
        if error_msg:
            print(f"  Error: {error_msg[:100]}")

        results.append({
            "issue_url": issue_url,
            "resolved": passed,
            "retries": retries_used,
            "time_sec": elapsed,
            "error": error_msg,
        })

        os.makedirs("eval", exist_ok=True)
        with open("eval/flask_results.json", "w") as f:
            json.dump({
                "total_run": len(results),
                "resolved": resolved,
                "resolution_rate": round(
                    resolved / len(results) * 100, 1
                ) if results else 0,
                "results": results
            }, f, indent=2)

        print()

    rate = round(resolved / len(results) * 100, 1) if results else 0

    print(f"{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"Issues run:       {len(results)}")
    print(f"Resolved:         {resolved}")
    print(f"Resolution rate:  {rate}%")
    print(f"{'='*60}\n")

    return {"total_run": len(results), "resolved": resolved,
            "resolution_rate": rate, "results": results}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    run_flask_benchmark(n_issues=n)