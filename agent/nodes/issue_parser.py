import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langsmith import traceable

from agent.state import AgentState
from tools.github_tools import fetch_github_issue
from tools.git_tools import clone_repo


"""Issue Parser Node
This is the first node in the SWE agent pipeline. It takes a GitHub issue URL
from the agent state and performs two tasks:

1. Fetches the issue details (title, body) from the GitHub API using the
   provided URL, extracting the repository information in the process.

2. Clones the repository locally to a temporary directory so subsequent
   nodes (Explorer, Planner, Fix Writer) can read and modify the code.

If either step fails, it returns early with an error message in the state
so the pipeline can handle it gracefully instead of crashing.

Input:  state.issue_url
Output: state.issue_title, state.issue_body, state.repo_url, state.repo_path
"""


load_dotenv()

llm = ChatAnthropic(
    model="claude-haiku-4-5-20251001",
    temperature=0
)


@traceable(name="issue_parser")
def issue_parser_node(state: AgentState) -> AgentState:
    """
    Node 1: Fetch the GitHub issue and clone the repository.

    Input:  state.issue_url
    Output: state.issue_title, state.issue_body,
            state.repo_url, state.repo_path
    """
    print(f"\n{'='*50}")
    print(f"[Issue Parser] Starting...")
    print(f"[Issue Parser] Fetching: {state.issue_url}")

    # Step 1: Fetch the issue from GitHub
    try:
        issue_data = fetch_github_issue(state.issue_url)
    except Exception as e:
        print(f"[Issue Parser] ERROR fetching issue: {e}")
        updated = state.model_dump()
        updated["error"] = f"Failed to fetch issue: {e}"
        return AgentState(**updated)

    print(f"[Issue Parser] Title:  '{issue_data['issue_title']}'")
    print(f"[Issue Parser] Repo:   {issue_data['repo_url']}")

    # Step 2: Clone the repo
    try:
        repo_path = clone_repo(issue_data["repo_url"])
    except Exception as e:
        print(f"[Issue Parser] ERROR cloning repo: {e}")
        updated = state.model_dump()
        updated["error"] = f"Failed to clone repo: {e}"
        return AgentState(**updated)

    print(f"[Issue Parser] Cloned to: {repo_path}")
    print(f"[Issue Parser] Done.")
    print(f"{'='*50}\n")

    # Merge updates into existing state
    updated = state.model_dump()
    updated["repo_url"] = issue_data["repo_url"]
    updated["repo_path"] = repo_path
    updated["issue_title"] = issue_data["issue_title"]
    updated["issue_body"] = issue_data["issue_body"]
    return AgentState(**updated)