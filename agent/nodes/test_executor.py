import subprocess
from pathlib import Path
from dotenv import load_dotenv
from langsmith import traceable

from agent.state import AgentState, TestResult
from tools.git_tools import apply_patch, create_branch, reset_repo
from tools.docker_tools import run_tests_in_sandbox

load_dotenv()


def find_test_path(repo_path: str, fix_plan) -> str:
    """
    Find the most relevant test directory to run.
    For large repos like astropy, run only the relevant subdirectory
    instead of the entire test suite.
    """
    if not fix_plan or not fix_plan.files_to_edit:
        return "tests/"

    # Get the first file being edited
    # e.g. astropy/io/ascii/rst.py → astropy/io/ascii/tests/
    edited_file = fix_plan.files_to_edit[0]
    parts = Path(edited_file).parts

    # Walk up the directory tree looking for a tests/ subdirectory
    for i in range(len(parts), 0, -1):
        candidate = str(Path(*parts[:i]) / "tests")
        full = Path(repo_path) / candidate
        if full.exists() and full.is_dir():
            print(f"[Test Executor] Using test path: {candidate}")
            return candidate

    # Fallback to top-level tests/
    print(f"[Test Executor] Using fallback test path: tests/")
    return "tests/"


@traceable(name="test_executor")
def test_executor_node(state: AgentState) -> AgentState:
    """
    Node 5: Apply the patch and run tests inside Docker.

    Input:  state.patch, state.repo_path, state.retry_count
    Output: state.test_result, state.retry_count (incremented)
    """
    print(f"\n{'='*50}")
    print(f"[Test Executor] Starting...")
    print(f"[Test Executor] Attempt: {state.retry_count + 1}")
    print(f"[Test Executor] Patch size: {len(state.patch)} chars")

    # Create a fresh branch for this attempt
    branch = f"swe-agent-fix-attempt-{state.retry_count + 1}"
    print(f"[Test Executor] Creating branch: {branch}")

    try:
        create_branch(state.repo_path, branch)
    except Exception as e:
        # Branch may already exist on retry — that's fine
        print(f"[Test Executor] Branch note: {e}")

    # Apply the patch
    print(f"[Test Executor] Applying patch...")
    patch_applied = apply_patch(state.repo_path, state.patch)

    if not patch_applied:
        print(f"[Test Executor] Patch failed to apply cleanly")
        test_result = TestResult(
            passed=False,
            output="Patch failed to apply with git apply.",
            failure_message=(
                "The patch did not apply cleanly. "
                "The diff format may be wrong or the line numbers "
                "may not match the current file. "
                "Generate a new patch with correct line numbers."
            )
        )
        updated = state.model_dump()
        updated["test_result"] = test_result.model_dump()
        updated["retry_count"] = state.retry_count + 1
        return AgentState(**updated)

    print(f"[Test Executor] Patch applied successfully")

    # Find the most relevant test directory
    test_path = find_test_path(state.repo_path, state.fix_plan)

    # Run tests inside Docker sandbox
    print(f"[Test Executor] Running tests in Docker ({test_path})...")
    result = run_tests_in_sandbox(
        state.repo_path,
        timeout=300,
        test_path=test_path
    )

    test_result = TestResult(
        passed=result["passed"],
        output=result["output"],
        failure_message=result.get("failure_message")
    )

    if test_result.passed:
        print(f"[Test Executor] ALL TESTS PASSED")
    else:
        print(f"[Test Executor] TESTS FAILED")
        print(f"[Test Executor] Failure preview:")
        if test_result.failure_message:
            print(f"  {test_result.failure_message[:300]}")

        # Reset the repo so next retry starts clean
        print(f"[Test Executor] Resetting repo for next attempt...")
        reset_repo(state.repo_path)

    print(f"{'='*50}\n")

    updated = state.model_dump()
    updated["test_result"] = test_result.model_dump()
    updated["retry_count"] = state.retry_count + 1
    return AgentState(**updated)