from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langsmith import traceable

from agent.state import AgentState, FixPlan

load_dotenv()

llm = ChatAnthropic(
    model="claude-sonnet-4-6",
    temperature=0,
    max_tokens=4096
)

# This tells the LLM exactly what JSON structure to return
parser = PydanticOutputParser(pydantic_object=FixPlan)

PLANNER_PROMPT = ChatPromptTemplate.from_template("""
You are a senior Python engineer analyzing a bug report.

GITHUB ISSUE:
Title: {issue_title}
Description: {issue_body}

RELEVANT FILES FROM THE CODEBASE:
{file_contents}

YOUR TASK:
Analyze the issue and the relevant files carefully, then create a 
structured fix plan.

{format_instructions}

Be very specific:
- root_cause: Explain exactly WHY the bug occurs, not just what the symptom is
- files_to_edit: List only the files that need code changes (use forward slashes)
- approach: Describe exactly what code change to make and where
- expected_test_outcome: Describe what tests should pass after the fix

Do not suggest adding new test files. Only describe changes to existing source files.
""")


@traceable(name="planner")
def planner_node(state: AgentState) -> AgentState:
    """
    Node 3: Analyze relevant files and create a structured FixPlan.

    Input:  state.relevant_files, state.issue_title, state.issue_body
    Output: state.fix_plan
    """
    print(f"\n{'='*50}")
    print(f"[Planner] Starting analysis...")
    print(f"[Planner] Issue: '{state.issue_title}'")
    print(f"[Planner] Analyzing {len(state.relevant_files)} file(s)...")

    # Build file contents string — cap each file to avoid token overflow
    file_contents = ""
    for fc in state.relevant_files:
        file_contents += f"\n{'─'*40}\n"
        file_contents += f"FILE: {fc.path}\n"
        file_contents += f"WHY RELEVANT: {fc.relevance_reason}\n"
        file_contents += f"{'─'*40}\n"
        # Cap at 3000 chars per file to stay within token limits
        file_contents += fc.content[:3000]
        file_contents += "\n"

    if not file_contents:
        print(f"[Planner] ERROR: No relevant files to analyze")
        updated = state.model_dump()
        updated["error"] = "No relevant files found by Explorer"
        return AgentState(**updated)

    # Build the chain and invoke it
    chain = PLANNER_PROMPT | llm | parser

    try:
        fix_plan = chain.invoke({
            "issue_title": state.issue_title,
            "issue_body": state.issue_body[:1500],
            "file_contents": file_contents,
            "format_instructions": parser.get_format_instructions(),
        })
    except Exception as e:
        print(f"[Planner] ERROR: {e}")
        updated = state.model_dump()
        updated["error"] = f"Planner failed: {e}"
        return AgentState(**updated)

    print(f"\n[Planner] ── Fix Plan ──────────────────────")
    print(f"[Planner] Root cause:    {fix_plan.root_cause}")
    print(f"[Planner] Files to edit: {fix_plan.files_to_edit}")
    print(f"[Planner] Approach:      {fix_plan.approach}")
    print(f"[Planner] Expected test: {fix_plan.expected_test_outcome}")
    print(f"{'='*50}\n")

    updated = state.model_dump()
    updated["fix_plan"] = fix_plan.model_dump()
    return AgentState(**updated)