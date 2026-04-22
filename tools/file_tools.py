import subprocess
import sys
from pathlib import Path
from typing import List


# Directories to skip when navigating the repo
IGNORE_DIRS = {
    ".git", "__pycache__", "venv", ".venv",
    "node_modules", "dist", "build", ".tox",
    ".eggs", ".mypy_cache", ".pytest_cache"
}


def list_files(repo_path: str, extensions: List[str] = None) -> List[str]:
    """
    List all files with given extensions, skipping irrelevant directories.
    Defaults to Python files only.
    Returns paths using forward slashes (works on Windows too).
    """
    if extensions is None:
        extensions = [".py"]

    files = []
    root = Path(repo_path)

    for p in root.rglob("*"):
        # Get path parts relative to repo root
        try:
            relative = p.relative_to(root)
        except ValueError:
            continue

        # Skip ignored directories
        if any(part in IGNORE_DIRS for part in relative.parts):
            continue

        # Skip hidden files and directories
        if any(part.startswith(".") for part in relative.parts):
            continue

        if p.suffix in extensions and p.is_file():
            # Use as_posix() to get forward slashes on Windows
            files.append(relative.as_posix())

    return sorted(files)


def read_file(repo_path: str, file_path: str, max_lines: int = 200) -> str:
    """
    Read a file with line numbers.
    Truncates long files by showing top and bottom with a note in the middle.
    file_path should use forward slashes (e.g. src/flask/app.py)
    """
    # Path() handles both forward and back slashes on Windows
    full_path = Path(repo_path) / Path(file_path)

    if not full_path.exists():
        return f"ERROR: File not found: {file_path}"

    try:
        content = full_path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"ERROR: Could not read {file_path}: {e}"

    lines = content.splitlines()
    total_lines = len(lines)

    if total_lines <= max_lines:
        numbered = [f"{i+1:4d}  {line}" for i, line in enumerate(lines)]
        return "\n".join(numbered)
    else:
        half = max_lines // 2
        top = lines[:half]
        bottom = lines[-half:]
        omitted = total_lines - max_lines

        numbered_top = [f"{i+1:4d}  {line}" for i, line in enumerate(top)]
        notice = [f"\n     ... [{omitted} lines omitted — file has {total_lines} total] ...\n"]
        numbered_bottom = [
            f"{total_lines - half + i + 1:4d}  {line}"
            for i, line in enumerate(bottom)
        ]
        return "\n".join(numbered_top + notice + numbered_bottom)


def search_code(repo_path: str, query: str, max_results: int = 20) -> str:
    """
    Search the codebase for a string or pattern.
    Windows-compatible version using Python's built-in search
    as the primary method, with ripgrep as optional speedup.
    """
    is_windows = sys.platform == "win32"

    # Try ripgrep first if installed (optional but fast)
    try:
        result = subprocess.run(
            [
                "rg",
                "--line-number",
                "--no-heading",
                "--color", "never",
                "-m", str(max_results),
                query,
                "."
            ],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=10,
            shell=is_windows
        )
        output = result.stdout.strip()
        if output:
            return output[:3000]

    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass  # ripgrep not available, use Python fallback below

    # Pure Python fallback — works on ALL platforms including Windows
    # This searches recursively through all .py files
    root = Path(repo_path)
    matches = []
    query_lower = query.lower()

    for py_file in root.rglob("*.py"):
        # Skip ignored directories
        try:
            relative = py_file.relative_to(root)
        except ValueError:
            continue

        if any(part in IGNORE_DIRS for part in relative.parts):
            continue
        if any(part.startswith(".") for part in relative.parts):
            continue

        try:
            lines = py_file.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
        except Exception:
            continue

        for line_num, line in enumerate(lines, start=1):
            if query_lower in line.lower():
                # Format like ripgrep: filepath:linenum:content
                rel_path = relative.as_posix()
                matches.append(f"{rel_path}:{line_num}:{line.strip()}")

                if len(matches) >= max_results:
                    break

        if len(matches) >= max_results:
            break

    if matches:
        return "\n".join(matches)
    return "No matches found."


def get_repo_structure(repo_path: str) -> str:
    """
    Get a high-level overview of the repo — top-level dirs
    and how many Python files are in each.
    """
    root = Path(repo_path)
    structure = []

    for item in sorted(root.iterdir()):
        if item.name.startswith(".") or item.name in IGNORE_DIRS:
            continue

        if item.is_dir():
            py_count = len(list(item.rglob("*.py")))
            if py_count > 0:
                structure.append(f"  {item.name}/  ({py_count} Python files)")
        elif item.suffix == ".py":
            structure.append(f"  {item.name}")

    return "\n".join(structure) if structure else "No Python files found."