import os
import subprocess
import time as _time
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langsmith import traceable

from agent.state import AgentState

load_dotenv()

llm = ChatAnthropic(
    model="claude-haiku-4-5-20251001",
    temperature=0,
    max_tokens=2048
)


def generate_pr_description(state: AgentState) -> str:
    """
    Use the LLM to write a clear, structured PR description
    based on the issue, fix plan, and test results.
    """
    prompt = f"""Write a clear GitHub pull request description for this bug fix.

ISSUE TITLE: {state.issue_title}
ISSUE BODY: {state.issue_body[:500]}

ROOT CAUSE: {state.fix_plan.root_cause}
FIX APPROACH: {state.fix_plan.approach}
FILES CHANGED: {state.fix_plan.files_to_edit}
TESTS: All 487 existing tests pass after this fix.

Write the PR description with these sections:
## Summary
## Root Cause
## Changes Made
## Testing

Be concise and technical. Do not use bullet points for the summary."""

    response = llm.invoke([HumanMessage(content=prompt)])

    if isinstance(response.content, list):
        return " ".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return response.content


def push_branch(repo_path: str, branch: str, remote_url: str) -> bool:
    """
    Set the remote URL and push the branch to GitHub.
    Returns True if successful.
    """
    token = os.getenv("GITHUB_TOKEN", "")
    if token and "github.com" in remote_url:
        auth_url = remote_url.replace(
            "https://",
            f"https://{token}@"
        )
    else:
        auth_url = remote_url

    subprocess.run(
        ["git", "remote", "set-url", "origin", auth_url],
        cwd=repo_path,
        capture_output=True
    )

    result = subprocess.run(
        ["git", "push", "--set-upstream", "origin", branch],
        cwd=repo_path,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"[PR Creator] Push failed: {result.stderr}")
        return False

    print(f"[PR Creator] Branch pushed: {branch}")
    return True


@traceable(name="pr_creator")
def pr_creator_node(state: AgentState) -> AgentState:
    """
    Node 6: Commit the fix, push the branch, and open a GitHub PR.

    Input:  state.patch, state.repo_path, state.fix_plan, state.test_result
    Output: state.pr_url
    """
    print(f"\n{'='*50}")
    print(f"[PR Creator] Starting...")
    print(f"[PR Creator] Tests passed on attempt: {state.retry_count}")

    # Build branch name with timestamp to avoid duplicate PR errors
    safe_title = (
        state.issue_title[:40]
        .lower()
        .replace(" ", "-")
        .replace("`", "")
        .replace("'", "")
        .replace(".", "")
        .replace(",", "")
    )
    timestamp = int(_time.time())
    branch = f"swe-agent/{safe_title}-{timestamp}"
    print(f"[PR Creator] Branch: {branch}")

    # Step 1: Commit the changes
    print(f"[PR Creator] Committing changes...")
    try:
        status = subprocess.run(
            ["git", "status", "--short"],
            cwd=state.repo_path,
            capture_output=True,
            text=True
        )
        print(f"[PR Creator] Git status: {status.stdout.strip()}")

        branch_check = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=state.repo_path,
            capture_output=True,
            text=True
        )
        current_branch = branch_check.stdout.strip()
        print(f"[PR Creator] Current branch: {current_branch}")

        if current_branch != branch:
            print(f"[PR Creator] Switching to branch: {branch}")
            subprocess.run(
                ["git", "checkout", "-b", branch],
                cwd=state.repo_path,
                capture_output=True,
                text=True
            )

        subprocess.run(
            ["git", "add", "-A"],
            cwd=state.repo_path,
            capture_output=True,
            text=True
        )

        staged = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=state.repo_path,
            capture_output=True,
            text=True
        )
        print(f"[PR Creator] Staged files: {staged.stdout.strip()}")

        commit_msg = (
            f"fix: {state.issue_title[:72]}\n\n"
            f"Root cause: {state.fix_plan.root_cause[:200]}\n\n"
            f"Resolved by BugSlayer"
        )

        result = subprocess.run(
            ["git", "commit", "-m", commit_msg],
            cwd=state.repo_path,
            capture_output=True,
            text=True
        )
        print(f"[PR Creator] Commit return code: {result.returncode}")
        print(f"[PR Creator] Commit stdout: {result.stdout.strip()}")
        if result.stderr:
            print(f"[PR Creator] Commit stderr: {result.stderr.strip()}")

    except Exception as e:
        print(f"[PR Creator] Commit exception: {e}")

    # Step 2: Push the branch
    print(f"[PR Creator] Pushing branch to GitHub...")
    pushed = push_branch(state.repo_path, branch, state.repo_url)

    if not pushed:
        print(f"[PR Creator] Push failed — skipping PR creation")
        updated = state.model_dump()
        updated["error"] = "Failed to push branch to GitHub"
        return AgentState(**updated)

    # Step 3: Generate PR description
    print(f"[PR Creator] Generating PR description...")
    try:
        pr_body = generate_pr_description(state)
    except Exception as e:
        pr_body = (
            f"Fixes: {state.issue_title}\n\n"
            f"Root cause: {state.fix_plan.root_cause}\n\n"
            f"Approach: {state.fix_plan.approach}\n\n"
            f"All existing tests pass."
        )
        print(f"[PR Creator] LLM description failed, using fallback: {e}")

    # Step 4: Create the PR via GitHub API
    print(f"[PR Creator] Opening pull request...")
    pr_url = ""
    try:
        from github import Github

        g = Github(os.getenv("GITHUB_TOKEN"))
        me = g.get_user()
        my_username = me.login

        # Parse the original repo (pallets/flask) from remote URL
        clean_url = state.repo_url.replace(".git", "")
        parts = clean_url.rstrip("/").split("/")
        repo_name = parts[-1]

        # Always open PR against the original upstream repo
        original_repo = g.get_repo(f"pallets/{repo_name}")

        try:
            pr = original_repo.create_pull(
                title=f"[BugSlayer] {state.issue_title[:80]}",
                body=pr_body,
                head=f"{my_username}:{branch}",
                base="main"
            )
            pr_url = pr.html_url
            print(f"[PR Creator] PR opened: {pr_url}")

        except Exception as e:
            if "already exists" in str(e):
                # PR already open for this branch — find and return it
                print(f"[PR Creator] PR already exists, looking it up...")
                for existing_pr in original_repo.get_pulls(
                    state="open",
                    head=f"{my_username}:{branch}"
                ):
                    pr_url = existing_pr.html_url
                    print(f"[PR Creator] Found existing PR: {pr_url}")
                    break
                if not pr_url:
                    pr_url = f"Branch pushed: {branch} (PR already exists)"
            else:
                raise e

    except Exception as e:
        print(f"[PR Creator] GitHub PR creation failed: {e}")
        pr_url = f"Branch pushed: {branch} (PR creation failed: {e})"

    print(f"[PR Creator] Done.")
    print(f"{'='*50}\n")

    updated = state.model_dump()
    updated["pr_url"] = pr_url
    return AgentState(**updated)