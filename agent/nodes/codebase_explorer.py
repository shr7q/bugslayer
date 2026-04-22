import json
import re
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langsmith import traceable

from agent.state import AgentState, FileContext
from tools.file_tools import list_files, read_file, search_code, get_repo_structure
from pathlib import Path

load_dotenv()

llm = ChatAnthropic(
    model="claude-haiku-4-5-20251001",
    temperature=0,
    max_tokens=4096
)


# ── Tool definitions ──────────────────────────────────────────
@tool
def tool_get_repo_structure(repo_path: str) -> str:
    """
    Get a high level overview of the repository structure.
    Shows top level directories and how many Python files are in each.
    Use this FIRST to understand the codebase layout.
    """
    return get_repo_structure(repo_path)


@tool
def tool_list_files(repo_path: str) -> str:
    """
    List all Python files in the repository.
    Returns file paths using forward slashes.
    """
    files = list_files(repo_path)
    if not files:
        return "No Python files found."
    return "\n".join(files[:60])


@tool
def tool_read_file(repo_path: str, file_path: str) -> str:
    """
    Read the contents of a specific file with line numbers.
    Long files are automatically truncated.
    """
    return read_file(repo_path, file_path)


@tool
def tool_search_code(repo_path: str, query: str) -> str:
    """
    Search for a function name, class name, or string across all Python files.
    Returns file paths with line numbers.
    """
    return search_code(repo_path, query, max_results=15)

@tool
def tool_read_file_section(repo_path: str, file_path: str, start_line: int, end_line: int) -> str:
    """
    Read a specific section of a file between start_line and end_line.
    Use this instead of tool_read_file when you know which lines you need.
    Much more efficient for large files like app.py.
    """
    full_path = Path(repo_path) / Path(file_path)
    if not full_path.exists():
        return f"ERROR: File not found: {file_path}"
    lines = full_path.read_text(encoding="utf-8", errors="replace").splitlines()
    # Clamp to valid range
    start = max(0, start_line - 1)
    end = min(len(lines), end_line)
    section = lines[start:end]
    numbered = [f"{start_line + i:4d}  {line}" for i, line in enumerate(section)]
    return "\n".join(numbered)

EXPLORER_TOOLS = [
    tool_get_repo_structure,
    tool_list_files,
    tool_read_file,
    tool_read_file_section,
    tool_search_code
]

# ── Helper: extract text from response.content ────────────────

def extract_text_from_content(content) -> str:
    """
    Handles cases where response.content is either a plain string
    or a list of content blocks (text + tool_use blocks).
    Returns just the text portion as a plain string.
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        return "\n".join(text_parts)
    return str(content)


# ── Node function ─────────────────────────────────────────────
@traceable(name="codebase_explorer")
def codebase_explorer_node(state: AgentState) -> AgentState:
    """
    Node 2: Explore the codebase and find files relevant to the issue.

    Input:  state.repo_path, state.issue_title, state.issue_body
    Output: state.relevant_files (list of FileContext objects)
    """
    print(f"\n{'='*50}")
    print(f"[Explorer] Starting codebase exploration...")
    print(f"[Explorer] Issue: '{state.issue_title}'")

    # Bind tools to the LLM using modern tool-calling API
    llm_with_tools = llm.bind_tools(EXPLORER_TOOLS)

    system_prompt = f"""You are an expert code explorer helping to find files
relevant to a GitHub issue.

GITHUB ISSUE:
Title: {state.issue_title}
Description: {state.issue_body[:2000]}

REPOSITORY PATH: {state.repo_path}

YOUR GOAL:
Find the 2-4 Python files most relevant to fixing this issue.

INSTRUCTIONS:
1. Start by calling tool_get_repo_structure to understand the layout
2. Use tool_search_code to search for key terms from the issue title
3. Use tool_read_file_section to read SPECIFIC LINE RANGES of large files
   Example: if you find a function at line 992, read lines 980 to 1060
4. Use tool_read_file only for small files under 100 lines
5. NEVER call tool_read_file on the same file twice
6. NEVER call tool_read_file on files larger than 100 lines — use tool_read_file_section
7. Stop exploring once you have identified the relevant files
8. Do NOT exceed 8 tool calls total

When you are done, output ONLY a JSON list in this exact format:

[
  {{
    "path": "src/flask/app.py",
    "relevance_reason": "Contains full_dispatch_request where before_request is called"
  }},
  {{
    "path": "src/flask/sansio/app.py",
    "relevance_reason": "Contains before_request_funcs registration logic"
  }}
]

Use forward slashes in all file paths (e.g. src/flask/app.py not src\\\\flask\\\\app.py).
Output the JSON list and nothing else after it."""

    messages = [HumanMessage(content=system_prompt)]
    file_contexts = []
    max_iterations = 10
    iteration = 0
    output = ""
    response = None

    # ── Agentic loop ──────────────────────────────────────────
    while iteration < max_iterations:
        iteration += 1
        print(f"\n[Explorer] Iteration {iteration}...")

        response = llm_with_tools.invoke(messages)
        messages.append(response)

        # No tool calls — LLM is done, extract its final text
        if not response.tool_calls:
            print(f"[Explorer] LLM finished exploring.")
            output = extract_text_from_content(response.content)
            break

        # Execute each tool the LLM requested
        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            tool_id   = tool_call["id"]

            print(f"[Explorer] Calling: {tool_name}")
            print(f"[Explorer] Args:    {tool_args}")

            # Find and run the matching tool
            tool_result = "Tool not found."
            for t in EXPLORER_TOOLS:
                if t.name == tool_name:
                    try:
                        tool_result = t.invoke(tool_args)
                    except Exception as e:
                        tool_result = f"Tool error: {e}"
                    break

            preview = str(tool_result)[:200].replace("\n", " ")
            print(f"[Explorer] Result:  {preview}...")

            # Add tool result to message history
            messages.append(ToolMessage(
                content=str(tool_result),
                tool_call_id=tool_id
            ))

    else:
        # Hit max iterations — extract whatever content we have
        if response is not None:
            output = extract_text_from_content(
                response.content if hasattr(response, "content") else ""
            )
        print(f"[Explorer] Hit max iterations limit.")

    print(f"\n[Explorer] Final output:\n{output}\n")

    # ── Parse JSON from the LLM's final output ────────────────
    try:
        match = re.search(r'\[.*\]', output, re.DOTALL)
        if match:
            raw_list = json.loads(match.group())
            for item in raw_list:
                path = item.get("path", "").replace("\\", "/")
                reason = item.get("relevance_reason", "")
                if not path:
                    continue
                content = read_file(state.repo_path, path)
                if "ERROR" in content:
                    print(f"[Explorer] Skipping {path} — file not found")
                    continue
                file_contexts.append(FileContext(
                    path=path,
                    content=content,
                    relevance_reason=reason
                ))
                print(f"[Explorer] Found: {path}")
                print(f"           Why:  {reason}")
        else:
            print(f"[Explorer] WARNING: No JSON list found in output.")
    except Exception as e:
        print(f"[Explorer] WARNING: Could not parse JSON output: {e}")

    # ── Fallback: if parsing failed, add known relevant files ─
    if not file_contexts:
        print(f"[Explorer] Fallback: manually adding likely relevant files...")
        fallback_files = [
            ("src/flask/app.py",
             "Main Flask app file containing request dispatch logic"),
            ("src/flask/sansio/app.py",
             "Contains before_request_funcs and request hook registration"),
        ]
        for fallback_path, fallback_reason in fallback_files:
            content = read_file(state.repo_path, fallback_path)
            if "ERROR" not in content:
                file_contexts.append(FileContext(
                    path=fallback_path,
                    content=content,
                    relevance_reason=fallback_reason
                ))
                print(f"[Explorer] Added fallback: {fallback_path}")

    print(f"\n[Explorer] Total files found: {len(file_contexts)}")
    print(f"{'='*50}\n")

    updated = state.model_dump()
    updated["relevant_files"] = [fc.model_dump() for fc in file_contexts]
    return AgentState(**updated)