from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langsmith import traceable

from agent.state import AgentState
from tools.file_tools import read_file

from tools.file_tools import search_code
from pathlib import Path

load_dotenv()

llm = ChatAnthropic(
    model="claude-sonnet-4-6",
    temperature=0,
    max_tokens=4096
)

def build_fix_prompt(state: AgentState, retry_context: str = "") -> str:
    """
    Build the prompt for the Fix Writer.
    Reads the exact section of each file to edit so LLM has correct line numbers.
    """
    from tools.file_tools import search_code
    from pathlib import Path

    file_contents = ""
    for file_path in state.fix_plan.files_to_edit:
        full_path = Path(state.repo_path) / file_path
        if not full_path.exists():
            continue

        all_lines = full_path.read_text(
            encoding="utf-8", errors="replace"
        ).splitlines()
        total_lines = len(all_lines)

        # Search for the exact function mentioned in the approach
        target_line = None
        search_terms = [
            "process_response",
            "after_request_funcs",
            "full_dispatch_request",
            "preprocess_request",
        ]

        for term in search_terms:
            results = search_code(
                state.repo_path, f"def {term}", max_results=5
            )
            if "No matches" not in results:
                for result_line in results.splitlines():
                    if file_path.replace("\\", "/") in result_line:
                        try:
                            line_num = int(result_line.split(":")[1])
                            target_line = line_num
                            break
                        except (IndexError, ValueError):
                            continue
            if target_line:
                break

        if target_line:
            start = max(0, target_line - 5)
            end = min(total_lines, target_line + 80)
            section = all_lines[start:end]
            numbered = [
                f"{start + i + 1:4d}  {line}"
                for i, line in enumerate(section)
            ]
            file_contents += f"\n{'='*40}\n"
            file_contents += f"FILE: {file_path} "
            file_contents += f"(lines {start+1}-{end} of {total_lines})\n"
            file_contents += f"{'='*40}\n"
            file_contents += "\n".join(numbered)
            file_contents += "\n"
        else:
            # Show first 150 lines with numbers
            section = all_lines[:150]
            numbered = [f"{i+1:4d}  {line}" for i, line in enumerate(section)]
            file_contents += f"\n{'='*40}\n"
            file_contents += f"FILE: {file_path} (lines 1-150 of {total_lines})\n"
            file_contents += f"{'='*40}\n"
            file_contents += "\n".join(numbered)
            file_contents += "\n"

    prompt = f"""You are an expert Python engineer fixing a real bug.

GITHUB ISSUE:
Title: {state.issue_title}
Description: {state.issue_body[:800]}

ROOT CAUSE ANALYSIS:
{state.fix_plan.root_cause}

EXACT FIX REQUIRED:
{state.fix_plan.approach}

FILES TO EDIT (with EXACT line numbers from the real file):
{file_contents}

{retry_context}

YOUR TASK:
Look at the EXACT line numbers shown above.
Generate a unified diff patch using those EXACT line numbers.

CRITICAL RULES:
1. Use the EXACT line numbers shown in the file content above
2. The @@ line must reference lines that actually exist in the file
3. Context lines in the patch must match EXACTLY what is in the file
4. Output ONLY the raw patch — no explanation, no markdown
5. Start with: --- a/src/flask/app.py

The patch header format MUST be:
@@ -ACTUAL_LINE,COUNT +ACTUAL_LINE,COUNT @@

Output the patch now:"""

    return prompt


@traceable(name="fix_writer")
def fix_writer_node(state: AgentState) -> AgentState:
    """
    Node 4: Generate a unified diff patch to fix the bug.

    Input:  state.fix_plan, state.repo_path, state.issue_title
    Output: state.patch
    """
    print(f"\n{'='*50}")
    print(f"[Fix Writer] Starting...")
    print(f"[Fix Writer] Files to edit: {state.fix_plan.files_to_edit}")
    print(f"[Fix Writer] Attempt: {state.retry_count + 1}")

    # On retries, pass the previous failure back to the LLM
    retry_context = ""
    if state.retry_count > 0 and state.test_result:
        retry_context = f"""
IMPORTANT — PREVIOUS ATTEMPT FAILED:
Your previous patch was attempt #{state.retry_count}.
The tests failed with this error:

{state.test_result.failure_message}

Study this error carefully and generate a REVISED patch that fixes it.
Do not repeat the same mistake.
"""
        print(f"[Fix Writer] Retry context: previous tests failed")
        print(f"[Fix Writer] Failure was: {state.test_result.failure_message[:200]}")

    prompt = build_fix_prompt(state, retry_context)

    try:
        response = llm.invoke([HumanMessage(content=prompt)])

        # Extract text content
        if isinstance(response.content, list):
            patch = " ".join(
                block.get("text", "")
                for block in response.content
                if isinstance(block, dict) and block.get("type") == "text"
            )
        else:
            patch = response.content

        patch = patch.strip()

        # Strip any explanation text before the actual patch
        # The patch must start with --- a/
        if "--- a/" in patch:
            patch = patch[patch.index("--- a/"):]

        # Strip markdown fences if LLM wrapped it
        if patch.startswith("```"):
            lines = patch.split("\n")
            patch = "\n".join(lines[1:-1])
            patch = patch.strip()
            # Check again after stripping fences
            if "--- a/" in patch:
                patch = patch[patch.index("--- a/"):]

        patch = patch.strip()

        # Normalize line endings — Windows CRLF breaks git apply
        patch = patch.replace("\r\n", "\n").replace("\r", "\n")
        
        print(f"[Fix Writer] Generated patch ({len(patch)} chars)")
        print(f"[Fix Writer] Patch preview:")
        print(f"  {patch[:300]}")
        print(f"{'='*50}\n")

        updated = state.model_dump()
        updated["patch"] = patch
        return AgentState(**updated)

    except Exception as e:
        print(f"[Fix Writer] ERROR: {e}")
        updated = state.model_dump()
        updated["error"] = f"Fix Writer failed: {e}"
        return AgentState(**updated)