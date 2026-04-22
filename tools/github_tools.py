import os
from github import Github

"""
GitHub Tools:
This module provides two utility functions for interacting with the GitHub API:

1. fetch_github_issue: Takes a GitHub issue URL and retrieves the issue details
   (title, body, issue number) along with the repository information (owner, repo name, 
   clone URL). Used by the Issue Parser node at the start of the agent pipeline.

2. create_pull_request: Takes a local cloned repo path and branch name, then 
   automatically detects the GitHub remote, and creates a Pull Request with the 
   provided title and body. Used by the PR Creator node at the end of the pipeline.

Both functions authenticate using the GITHUB_TOKEN environment variable.
"""

def fetch_github_issue(issue_url: str) -> dict:
    parts = issue_url.rstrip("/").split("/")
    owner = parts[-4]
    repo_name = parts[-3]
    issue_num = int(parts[-1])

    g = Github(os.getenv("GITHUB_TOKEN"))
    repo = g.get_repo(f"{owner}/{repo_name}")
    issue = repo.get_issue(issue_num)

    # Get your GitHub username from the token
    me = g.get_user()
    my_username = me.login

    # Use your fork if it exists, otherwise use original repo
    try:
        g.get_repo(f"{my_username}/{repo_name}")
        fork_url = f"https://github.com/{my_username}/{repo_name}.git"
        print(f"[github_tools] Using your fork: {fork_url}")
    except Exception:
        fork_url = f"https://github.com/{owner}/{repo_name}.git"
        print(f"[github_tools] No fork found, using original: {fork_url}")

    return {
        "repo_url": fork_url,
        "repo_name": repo_name,
        "issue_title": issue.title,
        "issue_body": issue.body or "",
        "issue_number": issue_num,
        "owner": my_username,
    }


def create_pull_request(
    repo_path: str,
    branch: str,
    title: str,
    body: str
) -> str:
    """
    Create a PR from your fork against the original upstream repo.
    Returns the PR URL.
    """
    import subprocess

    g = Github(os.getenv("GITHUB_TOKEN"))
    me = g.get_user()
    my_username = me.login

    # Get original repo name from git remote
    remote = subprocess.check_output(
        ["git", "remote", "get-url", "origin"],
        cwd=repo_path
    ).decode().strip()

    clean = remote.replace(".git", "")
    parts = clean.replace("https://", "").split("/")
    # Remove token if present (token@github.com/owner/repo)
    if "@" in parts[0]:
        parts = parts[1:]
    repo_name = parts[-1]

    # Create PR on the ORIGINAL repo (pallets/flask)
    # from your fork's branch (your_username:branch)
    original_repo = g.get_repo(f"pallets/{repo_name}")

    pr = original_repo.create_pull(
        title=title,
        body=body,
        head=f"{my_username}:{branch}",
        base="main"
    )
    return pr.html_url