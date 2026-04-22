import os
import subprocess
import tempfile
from pathlib import Path


"""
Git Tools:

This module provides utility functions for managing a local Git repository
during the SWE agent pipeline. It handles all Git operations needed to go
from a fresh clone to a committed fix ready for a Pull Request.

Functions overview:
- clone_repo:      Clones a GitHub repository into a temporary directory.
                   Used at the start of the pipeline to get a local copy of the code.
- create_branch:   Creates and checks out a new branch in the cloned repo.
                   Used before applying any fixes to keep changes isolated.
- apply_patch:     Applies a unified diff patch to the repo files.
                   First does a dry run to validate the patch, then applies it.
                   Used by the Fix Writer node to write code changes to disk.
- commit_changes:  Stages all modified files and creates a Git commit.
                   Used after a patch is successfully applied and tests pass.
- reset_repo:      Resets the repo to a clean state by checking out main,
                   hard resetting, and removing untracked files.
                   Used between retry attempts when a fix attempt fails.
"""


def clone_repo(repo_url: str) -> str:
    """
    Clone a GitHub repo to a temp directory.
    Returns the local path where it was cloned.
    """
    tmp_dir = tempfile.mkdtemp(prefix="swe_agent_")
    print(f"[git_tools] Cloning {repo_url} to {tmp_dir}...")

    result = subprocess.run(
        ["git", "clone", "--depth", "1", repo_url, tmp_dir],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(f"Git clone failed: {result.stderr}")

    print(f"[git_tools] Clone successful.")
    return tmp_dir


def create_branch(repo_path: str, branch_name: str) -> None:
    """Create and checkout a new branch in the repo."""
    result = subprocess.run(
        ["git", "checkout", "-b", branch_name],
        cwd=repo_path,
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"Branch creation failed: {result.stderr}")

def apply_direct_edit(repo_path: str, file_path: str,
                      old_text: str, new_text: str) -> bool:
    """
    Directly edit a file by replacing old_text with new_text.
    More reliable than git apply on Windows for simple changes.
    """
    from pathlib import Path
    full_path = Path(repo_path) / file_path
    if not full_path.exists():
        print(f"[git_tools] File not found: {file_path}")
        return False

    content = full_path.read_text(encoding="utf-8")

    if old_text not in content:
        print(f"[git_tools] Target text not found in {file_path}")
        return False

    new_content = content.replace(old_text, new_text, 1)
    full_path.write_text(new_content, encoding="utf-8", newline="\n")
    print(f"[git_tools] Direct edit applied to {file_path}")
    return True

def apply_patch(repo_path: str, patch: str) -> bool:
    """
    Apply a unified diff patch to the repo.
    Tries git apply first, then falls back to Python direct edit.
    Returns True if successful, False if patch is malformed.
    """
    patch_file = Path(repo_path) / "agent.patch"

    # Normalize line endings to Unix style
    patch = patch.replace("\r\n", "\n").replace("\r", "\n")
    patch_file.write_text(patch, encoding="utf-8", newline="\n")

    # Try git apply with whitespace tolerance
    check = subprocess.run(
        ["git", "apply", "--check", "--ignore-whitespace",
         "--ignore-space-change", str(patch_file)],
        cwd=repo_path,
        capture_output=True,
        text=True
    )

    if check.returncode == 0:
        # Dry run passed — actually apply it
        result = subprocess.run(
            ["git", "apply", "--ignore-whitespace",
             "--ignore-space-change", str(patch_file)],
            cwd=repo_path,
            capture_output=True,
            text=True
        )
        patch_file.unlink(missing_ok=True)
        if result.returncode == 0:
            return True
        print(f"[git_tools] git apply failed: {result.stderr}")
        return False

    # git apply failed — try Python direct edit as fallback
    print(f"[git_tools] git apply failed, trying direct edit...")
    patch_file.unlink(missing_ok=True)

    try:
        applied = _apply_patch_python(repo_path, patch)
        if applied:
            print(f"[git_tools] Direct edit succeeded")
            return True
    except Exception as e:
        print(f"[git_tools] Direct edit failed: {e}")

    return False


def _apply_patch_python(repo_path: str, patch: str) -> bool:
    """
    Parse a unified diff and apply it directly using Python string operations.
    Fallback for when git apply fails due to line ending issues on Windows.
    """
    import re
    from pathlib import Path

    # Parse the patch to extract file path, old lines, new lines
    lines = patch.split("\n")

    # Find the file being patched
    target_file = None
    for line in lines:
        if line.startswith("+++ b/"):
            target_file = line[6:].strip()
            break

    if not target_file:
        print("[git_tools] Could not parse target file from patch")
        return False

    full_path = Path(repo_path) / target_file
    if not full_path.exists():
        print(f"[git_tools] Target file not found: {target_file}")
        return False

    # Read the file
    content = full_path.read_text(encoding="utf-8")
    file_lines = content.splitlines()

    # Parse hunks from the patch
    old_lines = []
    new_lines = []
    in_hunk = False

    for line in lines:
        if line.startswith("@@"):
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if line.startswith("--- ") or line.startswith("+++ "):
            continue
        if line.startswith("-"):
            old_lines.append(line[1:])
        elif line.startswith("+"):
            new_lines.append(line[1:])
        elif line.startswith(" "):
            old_lines.append(line[1:])
            new_lines.append(line[1:])

    if not old_lines:
        print("[git_tools] No changes found in patch")
        return False

    # Build old and new text blocks
    old_text = "\n".join(old_lines)
    new_text = "\n".join(new_lines)

    print(f"[git_tools] Looking for:\n{old_text}")
    print(f"[git_tools] Replacing with:\n{new_text}")

    # Try exact match first
    if old_text in content:
        new_content = content.replace(old_text, new_text, 1)
        full_path.write_text(new_content, encoding="utf-8", newline="\n")
        return True

    # Try with stripped lines (ignore indentation differences)
    content_stripped = "\n".join(l.strip() for l in file_lines)
    old_stripped = "\n".join(l.strip() for l in old_lines)

    if old_stripped in content_stripped:
        # Find which lines to replace by matching stripped content
        old_len = len(old_lines)
        for i in range(len(file_lines) - old_len + 1):
            chunk = [l.strip() for l in file_lines[i:i+old_len]]
            if chunk == [l.strip() for l in old_lines]:
                # Replace these lines with new_lines
                file_lines[i:i+old_len] = new_lines
                new_content = "\n".join(file_lines)
                if not new_content.endswith("\n"):
                    new_content += "\n"
                full_path.write_text(
                    new_content, encoding="utf-8", newline="\n"
                )
                return True

    print("[git_tools] Could not find matching lines to replace")
    return False


def commit_changes(repo_path: str, message: str) -> None:
    """Stage all changes and create a commit."""
    subprocess.run(
        ["git", "add", "-A"],
        cwd=repo_path,
        check=True,
        capture_output=True
    )
    subprocess.run(
        ["git", "commit", "-m", message],
        cwd=repo_path,
        check=True,
        capture_output=True
    )


def reset_repo(repo_path: str) -> None:
    """
    Reset the repo to a clean state.
    Used between retry attempts in the test executor.
    """
    subprocess.run(
        ["git", "checkout", "main"],
        cwd=repo_path,
        capture_output=True
    )
    subprocess.run(
        ["git", "reset", "--hard"],
        cwd=repo_path,
        capture_output=True
    )
    subprocess.run(
        ["git", "clean", "-fd"],
        cwd=repo_path,
        capture_output=True
    )