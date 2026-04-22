from pydantic import BaseModel, Field
from typing import Optional, List

"""
Agent State Schema:

This module defines the shared data model (state) that flows through the SWE agent pipeline.
It tracks everything the agent knows at each stage: the GitHub issue being fixed, the relevant
files found in the codebase, the fix plan, the code patch, test results, and the final PR URL.
Each node in the agent graph reads from and writes to this single state object.
"""

class FileContext(BaseModel):
    path: str
    content: str
    relevance_reason: str


class FixPlan(BaseModel):
    root_cause: str
    files_to_edit: List[str]
    approach: str
    expected_test_outcome: str


class TestResult(BaseModel):
    passed: bool
    output: str
    failure_message: Optional[str] = None
    tests_run: int = 0


class AgentState(BaseModel):
    # Input
    issue_url: str = ""

    # Populated by Issue Parser
    repo_url: str = ""
    repo_path: str = ""
    issue_title: str = ""
    issue_body: str = ""

    # Populated by Explorer
    relevant_files: List[FileContext] = Field(default_factory=list)

    # Populated by Planner
    fix_plan: Optional[FixPlan] = None

    # Populated by Fix Writer
    patch: str = ""

    # Populated by Test Executor
    test_result: Optional[TestResult] = None
    retry_count: int = 0

    # Populated by PR Creator
    pr_url: str = ""

    # Control flags
    error: str = ""
    human_approved: bool = False