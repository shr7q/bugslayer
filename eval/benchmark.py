import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time
import os
from dotenv import load_dotenv
load_dotenv()

from datasets import load_dataset
from agent.state import AgentState
from agent.nodes.issue_parser import issue_parser_node
from agent.nodes.codebase_explorer import codebase_explorer_node
from agent.nodes.planner import planner_node
from agent.nodes.fix_writer import fix_writer_node
from agent.nodes.test_executor import test_executor_node


def run_benchmark(n_issues: int = 10) -> dict:
    """
    Run the agent on the first N issues from SWE-bench Lite.
    Saves results to eval/results.json.
    """
    print(f"\n{'='*60}")
    print(f"SWE-BENCH EVALUATION — {n_issues} issues")
    print(f"{'='*60}\n")

    # Load SWE-bench Lite dataset
    print("Loading SWE-bench Lite dataset...")
    dataset = load_dataset(
        "princeton-nlp/SWE-bench_Lite",
        split="test"
    )
    print(f"Dataset loaded: {len(dataset)} total issues")
    print(f"Sample instance fields: {list(dataset[0].keys())}")
    print(f"Sample instance_id: {dataset[0]['instance_id']}")
    print(f"Sample repo: {dataset[0]['repo']}")
    print(f"Running on first {n_issues} issues\n")

    results = []
    resolved = 0
    MAX_RETRIES = 3

    for i, instance in enumerate(dataset):
        if i >= n_issues:
            break

        instance_id = instance["instance_id"]
        repo = instance["repo"]

        # SWE-bench encodes issue number in instance_id
        # Format is: owner__repo-ISSUENUMBER
        # e.g. astropy__astropy-12907 → issue 12907
        try:
            issue_number = instance_id.split("-")[-1]
            int(issue_number)  # validate it's a number
        except (ValueError, IndexError):
            print(f"[{i+1}/{n_issues}] {instance_id} — skipping (can't parse issue number)")
            continue

        issue_url = f"https://github.com/{repo}/issues/{issue_number}"

        print(f"[{i+1}/{n_issues}] {instance_id}")
        print(f"  URL: {issue_url}")

        start_time = time.time()
        passed = False
        error_msg = ""
        retries_used = 0

        try:
            # Run the pipeline
            state = AgentState(issue_url=issue_url)

            state = issue_parser_node(state)
            if state.error:
                raise Exception(f"Issue parser: {state.error}")

            state = codebase_explorer_node(state)

            state = planner_node(state)
            if state.error:
                raise Exception(f"Planner: {state.error}")

            # Fix Writer + Test Executor with retry loop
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
            print(f"  ERROR: {error_msg}")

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
            "instance_id": instance_id,
            "repo": repo,
            "issue_url": issue_url,
            "resolved": passed,
            "retries": retries_used,
            "time_sec": elapsed,
            "error": error_msg,
        })

        # Save after each issue so you don't lose progress
        os.makedirs("eval", exist_ok=True)
        with open("eval/results.json", "w") as f:
            json.dump({
                "total_run": len(results),
                "resolved": resolved,
                "resolution_rate": round(resolved / len(results) * 100, 1),
                "results": results
            }, f, indent=2)

        print()

    # Final summary
    rate = round(resolved / len(results) * 100, 1) if results else 0

    print(f"{'='*60}")
    print(f"FINAL RESULTS")
    print(f"{'='*60}")
    print(f"Issues run:       {len(results)}")
    print(f"Resolved:         {resolved}")
    print(f"Resolution rate:  {rate}%")
    print(f"Results saved to: eval/results.json")
    print(f"{'='*60}\n")

    return {
        "total_run": len(results),
        "resolved": resolved,
        "resolution_rate": rate,
        "results": results
    }


def print_results_summary():
    """Print a summary of saved results."""
    try:
        with open("eval/results.json") as f:
            data = json.load(f)

        print(f"\n{'='*60}")
        print(f"SAVED RESULTS SUMMARY")
        print(f"{'='*60}")
        print(f"Issues run:      {data['total_run']}")
        print(f"Resolved:        {data['resolved']}")
        print(f"Resolution rate: {data['resolution_rate']}%")
        print(f"\nPer-issue breakdown:")
        for r in data["results"]:
            status = "✓" if r["resolved"] else "✗"
            print(f"  {status}  {r['instance_id']:<45} {r['time_sec']}s")
        print(f"{'='*60}\n")

    except FileNotFoundError:
        print("No results file found. Run the benchmark first.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "summary":
        print_results_summary()
    else:
        # Start with 5 issues — fast to run, gives you a real number
        # Change to 20 once you confirm it works
        n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
        run_benchmark(n_issues=n)