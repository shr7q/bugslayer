import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import time
from dotenv import load_dotenv
load_dotenv()

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="BugSlayer",
    page_icon="🗡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Custom CSS ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Syne:wght@400;600;700;800&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #111118;
    --surface2: #1a1a24;
    --border: #2a2a3a;
    --accent: #7c6af7;
    --accent2: #4ade80;
    --accent3: #f472b6;
    --text: #e8e8f0;
    --muted: #6b6b80;
    --danger: #f87171;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Syne', sans-serif !important;
}

[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(ellipse at 20% 0%, rgba(124,106,247,0.08) 0%, transparent 60%),
        radial-gradient(ellipse at 80% 100%, rgba(74,222,128,0.05) 0%, transparent 60%),
        #0a0a0f !important;
}

[data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"] { display: none !important; }
[data-testid="stDecoration"] { display: none !important; }
footer { display: none !important; }
#MainMenu { display: none !important; }
section[data-testid="stSidebar"] { display: none !important; }

h1, h2, h3 {
    font-family: 'Syne', sans-serif !important;
    color: var(--text) !important;
}

.stTextInput > div > div > input {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 13px !important;
    padding: 12px 16px !important;
}

.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(124,106,247,0.2) !important;
}

.stTextInput > label {
    color: var(--muted) !important;
    font-family: 'Syne', sans-serif !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent), #9f8ff7) !important;
    border: none !important;
    border-radius: 8px !important;
    color: white !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    letter-spacing: 0.05em !important;
    padding: 12px 32px !important;
    transition: all 0.2s ease !important;
    width: 100% !important;
}

.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 24px rgba(124,106,247,0.4) !important;
}

.stButton > button:active {
    transform: translateY(0) !important;
}

div[data-testid="stExpander"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    margin-bottom: 8px !important;
}

div[data-testid="stExpander"] summary {
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 13px !important;
}

.stCodeBlock, [data-testid="stCode"] {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}

pre {
    background: var(--surface2) !important;
    border-radius: 8px !important;
    padding: 16px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 12px !important;
    color: var(--text) !important;
}

.stSpinner > div {
    border-top-color: var(--accent) !important;
}

div[data-testid="stMarkdownContainer"] p {
    color: var(--text) !important;
    font-family: 'Syne', sans-serif !important;
}

[data-testid="column"] {
    background: transparent !important;
}

.stSuccess {
    background: rgba(74,222,128,0.1) !important;
    border: 1px solid rgba(74,222,128,0.3) !important;
    border-radius: 8px !important;
}

.stError {
    background: rgba(248,113,113,0.1) !important;
    border: 1px solid rgba(248,113,113,0.3) !important;
    border-radius: 8px !important;
}

.stWarning {
    background: rgba(251,191,36,0.1) !important;
    border: 1px solid rgba(251,191,36,0.3) !important;
    border-radius: 8px !important;
}

div[data-testid="metric-container"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 16px !important;
}

div[data-testid="metric-container"] label {
    color: var(--muted) !important;
    font-family: 'Syne', sans-serif !important;
    font-size: 11px !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
}

.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--border), transparent);
    margin: 24px 0;
}

.pill-file {
    display: inline-block;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 2px 8px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--accent);
    margin: 2px;
}
</style>
""", unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────
st.markdown("""
<div style="padding: 48px 0 32px 0;">
    <div style="display:flex; align-items:center; gap:14px; margin-bottom:8px;">
        <div style="width:40px; height:40px; background:linear-gradient(135deg,#7c6af7,#4ade80);
                    border-radius:10px; display:flex; align-items:center; justify-content:center;
                    font-size:20px;">🗡️</div>
        <h1 style="margin:0; font-size:28px; font-weight:800; letter-spacing:-0.02em;
                   background:linear-gradient(135deg,#e8e8f0,#9f8ff7);
                   -webkit-background-clip:text; -webkit-text-fill-color:transparent;">
            BugSlayer
        </h1>
    </div>
    <p style="color:#6b6b80; font-size:14px; margin:0; font-family:'JetBrains Mono',monospace;
              letter-spacing:0.02em;">
        autonomous bug hunting · reads issues · writes fixes · opens PRs
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)


# ── Input section ─────────────────────────────────────────────
col1, col2 = st.columns([3, 1])

with col1:
    issue_url = st.text_input(
        "GITHUB ISSUE URL",
        placeholder="https://github.com/owner/repo/issues/123",
        key="issue_url"
    )

with col2:
    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    run_clicked = st.button("⚡  Run Agent", key="run_btn")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)


# ── Pipeline visualization ────────────────────────────────────
def render_pipeline_status(statuses: dict):
    nodes = [
        ("issue_parser",       "01  Issue Parser"),
        ("codebase_explorer",  "02  Explorer"),
        ("planner",            "03  Planner"),
        ("fix_writer",         "04  Fix Writer"),
        ("test_executor",      "05  Test Executor"),
        ("pr_creator",         "06  PR Creator"),
    ]
    cols = st.columns(6)
    for i, (node_key, node_label) in enumerate(nodes):
        status = statuses.get(node_key, "idle")
        with cols[i]:
            if status == "idle":
                color, text_color, icon = "#2a2a3a", "#4a4a5a", "○"
            elif status == "running":
                color, text_color, icon = "rgba(124,106,247,0.15)", "#9f8ff7", "◉"
            elif status == "done":
                color, text_color, icon = "rgba(74,222,128,0.1)", "#4ade80", "●"
            elif status == "failed":
                color, text_color, icon = "rgba(248,113,113,0.1)", "#f87171", "✕"
            else:
                color, text_color, icon = "#2a2a3a", "#4a4a5a", "○"

            st.markdown(f"""
            <div style="background:{color}; border:1px solid {color};
                        border-radius:8px; padding:10px 8px; text-align:center;">
                <div style="font-size:16px; margin-bottom:4px;">{icon}</div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:10px;
                            color:{text_color}; line-height:1.3; font-weight:500;">
                    {node_label}
                </div>
            </div>
            """, unsafe_allow_html=True)


# ── Node output renderer ──────────────────────────────────────
def render_node_output(node_name: str, node_state, elapsed: float):
    icons = {
        "issue_parser": "📥", "codebase_explorer": "🔍",
        "planner": "📋", "fix_writer": "✍️",
        "test_executor": "🧪", "pr_creator": "🚀",
    }
    labels = {
        "issue_parser": "Issue Parser", "codebase_explorer": "Codebase Explorer",
        "planner": "Planner", "fix_writer": "Fix Writer",
        "test_executor": "Test Executor", "pr_creator": "PR Creator",
    }
    icon = icons.get(node_name, "◆")
    label = labels.get(node_name, node_name)

    with st.expander(
        f"{icon}  {label}  ·  {elapsed:.1f}s",
        expanded=(node_name in ["test_executor", "pr_creator"])
    ):
        if node_name == "issue_parser":
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"""
                <div style="background:var(--surface2); border-radius:8px;
                            padding:12px 16px; border:1px solid var(--border);">
                    <div style="color:var(--muted); font-size:11px;
                                font-family:'JetBrains Mono',monospace;
                                text-transform:uppercase; letter-spacing:0.08em;
                                margin-bottom:6px;">Issue</div>
                    <div style="font-size:13px; font-weight:600;
                                color:var(--text);">{node_state.issue_title}</div>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                st.markdown(f"""
                <div style="background:var(--surface2); border-radius:8px;
                            padding:12px 16px; border:1px solid var(--border);">
                    <div style="color:var(--muted); font-size:11px;
                                font-family:'JetBrains Mono',monospace;
                                text-transform:uppercase; letter-spacing:0.08em;
                                margin-bottom:6px;">Repository</div>
                    <div style="font-family:'JetBrains Mono',monospace; font-size:12px;
                                color:#7c6af7;">{node_state.repo_url}</div>
                </div>
                """, unsafe_allow_html=True)

        elif node_name == "codebase_explorer":
            if node_state.relevant_files:
                st.markdown(f"""
                <div style="color:var(--muted); font-size:11px;
                            font-family:'JetBrains Mono',monospace;
                            text-transform:uppercase; letter-spacing:0.08em;
                            margin-bottom:10px;">
                    {len(node_state.relevant_files)} relevant files found
                </div>
                """, unsafe_allow_html=True)
                for f in node_state.relevant_files:
                    st.markdown(f"""
                    <div style="background:var(--surface2); border-radius:8px;
                                padding:10px 14px; border:1px solid var(--border);
                                margin-bottom:6px;">
                        <div style="font-family:'JetBrains Mono',monospace; font-size:12px;
                                    color:#7c6af7; margin-bottom:4px;">📄 {f.path}</div>
                        <div style="font-size:12px; color:var(--muted);
                                    line-height:1.5;">{f.relevance_reason}</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("No relevant files found")

        elif node_name == "planner":
            if node_state.fix_plan:
                plan = node_state.fix_plan
                st.markdown(f"""
                <div style="background:var(--surface2); border-radius:8px;
                            padding:14px 16px; border:1px solid var(--border);
                            margin-bottom:8px;">
                    <div style="color:var(--muted); font-size:11px;
                                font-family:'JetBrains Mono',monospace;
                                text-transform:uppercase; letter-spacing:0.08em;
                                margin-bottom:6px;">Root Cause</div>
                    <div style="font-size:13px; color:var(--text);
                                line-height:1.6;">{plan.root_cause}</div>
                </div>
                <div style="background:var(--surface2); border-radius:8px;
                            padding:14px 16px; border:1px solid var(--border);
                            margin-bottom:8px;">
                    <div style="color:var(--muted); font-size:11px;
                                font-family:'JetBrains Mono',monospace;
                                text-transform:uppercase; letter-spacing:0.08em;
                                margin-bottom:6px;">Fix Approach</div>
                    <div style="font-size:13px; color:var(--text);
                                line-height:1.6;">{plan.approach}</div>
                </div>
                <div style="background:var(--surface2); border-radius:8px;
                            padding:14px 16px; border:1px solid var(--border);">
                    <div style="color:var(--muted); font-size:11px;
                                font-family:'JetBrains Mono',monospace;
                                text-transform:uppercase; letter-spacing:0.08em;
                                margin-bottom:8px;">Files to Edit</div>
                    <div>{''.join([f'<span class="pill-file">{f}</span>' for f in plan.files_to_edit])}</div>
                </div>
                """, unsafe_allow_html=True)

        elif node_name == "fix_writer":
            if node_state.patch:
                retry_info = f" · attempt {node_state.retry_count + 1}" if node_state.retry_count > 0 else ""
                st.markdown(f"""
                <div style="color:var(--muted); font-size:11px;
                            font-family:'JetBrains Mono',monospace;
                            text-transform:uppercase; letter-spacing:0.08em;
                            margin-bottom:8px;">
                    Patch · {len(node_state.patch)} chars{retry_info}
                </div>
                """, unsafe_allow_html=True)
                st.code(node_state.patch, language="diff")

        elif node_name == "test_executor":
            if node_state.test_result:
                result = node_state.test_result
                if result.passed:
                    st.markdown(f"""
                    <div style="background:rgba(74,222,128,0.08);
                                border:1px solid rgba(74,222,128,0.25);
                                border-radius:8px; padding:14px 18px;
                                display:flex; align-items:center; gap:12px;">
                        <div style="font-size:24px;">✅</div>
                        <div>
                            <div style="color:#4ade80; font-weight:700;
                                        font-size:14px; margin-bottom:2px;">
                                All tests passed
                            </div>
                            <div style="color:var(--muted); font-size:12px;
                                        font-family:'JetBrains Mono',monospace;">
                                {node_state.retry_count} attempt(s)
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="background:rgba(248,113,113,0.08);
                                border:1px solid rgba(248,113,113,0.25);
                                border-radius:8px; padding:14px 18px;
                                margin-bottom:10px;">
                        <div style="color:#f87171; font-weight:700;
                                    font-size:14px; margin-bottom:8px;">
                            ✕ Tests failed — retrying
                        </div>
                        <div style="font-family:'JetBrains Mono',monospace;
                                    font-size:11px; color:var(--muted);">
                            Attempt {node_state.retry_count} of 3
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    if result.failure_message:
                        st.code(result.failure_message[:500], language="text")
                if result.output:
                    with st.expander("Test output", expanded=False):
                        st.code(result.output[-800:], language="text")

        elif node_name == "pr_creator":
            if node_state.pr_url and "http" in node_state.pr_url:
                st.markdown(f"""
                <div style="background:rgba(124,106,247,0.08);
                            border:1px solid rgba(124,106,247,0.25);
                            border-radius:10px; padding:20px 24px;
                            text-align:center;">
                    <div style="font-size:32px; margin-bottom:8px;">🚀</div>
                    <div style="color:var(--text); font-weight:700;
                                font-size:16px; margin-bottom:6px;">
                        Pull Request Opened
                    </div>
                    <div style="font-family:'JetBrains Mono',monospace;
                                font-size:12px; color:#9f8ff7; margin-bottom:16px;">
                        {node_state.pr_url}
                    </div>
                    <a href="{node_state.pr_url}" target="_blank"
                       style="background:linear-gradient(135deg,#7c6af7,#9f8ff7);
                              color:white; text-decoration:none; padding:10px 24px;
                              border-radius:6px; font-weight:700; font-size:13px;
                              font-family:'Syne',sans-serif; letter-spacing:0.04em;">
                        View on GitHub →
                    </a>
                </div>
                """, unsafe_allow_html=True)
            elif node_state.error:
                st.error(f"PR creation failed: {node_state.error}")


# ── Main run logic ────────────────────────────────────────────
if run_clicked and issue_url:

    # Clear any previous session state when starting a new run
    st.session_state["awaiting_approval"] = False
    st.session_state["pr_url"] = ""
    st.session_state["agent_state"] = None

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    statuses = {
        "issue_parser": "idle", "codebase_explorer": "idle",
        "planner": "idle", "fix_writer": "idle",
        "test_executor": "idle", "pr_creator": "idle",
    }

    pipeline_placeholder = st.empty()
    with pipeline_placeholder.container():
        render_pipeline_status(statuses)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    from agent.state import AgentState
    from agent.nodes.issue_parser import issue_parser_node
    from agent.nodes.codebase_explorer import codebase_explorer_node
    from agent.nodes.planner import planner_node
    from agent.nodes.fix_writer import fix_writer_node
    from agent.nodes.test_executor import test_executor_node

    state = AgentState(issue_url=issue_url)

    def run_node(node_name, node_fn, current_state):
        statuses[node_name] = "running"
        with pipeline_placeholder.container():
            render_pipeline_status(statuses)
        node_start = time.time()
        try:
            result = node_fn(current_state)
            elapsed = time.time() - node_start
            statuses[node_name] = "done"
        except Exception as e:
            elapsed = time.time() - node_start
            statuses[node_name] = "failed"
            with pipeline_placeholder.container():
                render_pipeline_status(statuses)
            st.error(f"Node {node_name} crashed: {e}")
            return current_state, elapsed
        with pipeline_placeholder.container():
            render_pipeline_status(statuses)
        st.session_state["agent_state"] = result
        return result, elapsed

    # Node 1 — Issue Parser
    with st.spinner("Fetching issue from GitHub..."):
        state, elapsed = run_node("issue_parser", issue_parser_node, state)
    render_node_output("issue_parser", state, elapsed)
    if state.error:
        st.error(f"Failed: {state.error}")
        st.stop()

    # Node 2 — Explorer
    with st.spinner("Exploring codebase..."):
        state, elapsed = run_node("codebase_explorer", codebase_explorer_node, state)
    render_node_output("codebase_explorer", state, elapsed)

    # Node 3 — Planner
    with st.spinner("Analyzing root cause..."):
        state, elapsed = run_node("planner", planner_node, state)
    render_node_output("planner", state, elapsed)
    if state.error:
        st.error(f"Planning failed: {state.error}")
        st.stop()

    # Nodes 4+5 — Fix Writer + Test Executor with retry loop
    MAX_RETRIES = 3
    for attempt in range(MAX_RETRIES):
        spinner_msg = "Writing code fix..." if attempt == 0 else f"Rewriting fix (attempt {attempt + 1})..."
        with st.spinner(spinner_msg):
            state, fix_elapsed = run_node("fix_writer", fix_writer_node, state)

        if attempt == 0:
            render_node_output("fix_writer", state, fix_elapsed)
        else:
            st.markdown(f"""
            <div style="background:rgba(124,106,247,0.06);
                        border-left:3px solid #7c6af7;
                        padding:10px 14px; border-radius:0 6px 6px 0;
                        margin:8px 0; font-family:'JetBrains Mono',monospace;
                        font-size:12px; color:#9f8ff7;">
                ↺ Retry {attempt} — revised patch generated
            </div>
            """, unsafe_allow_html=True)
            st.code(state.patch, language="diff")

        if state.error:
            st.error(f"Fix Writer failed: {state.error}")
            break

        with st.spinner("Running tests in Docker sandbox..."):
            state, test_elapsed = run_node("test_executor", test_executor_node, state)
        render_node_output("test_executor", state, test_elapsed)

        if state.test_result and state.test_result.passed:
            break

        if attempt == MAX_RETRIES - 1:
            st.error("Max retries reached — could not fix the issue")
            st.stop()

    # Save state for approval gate
    if state.test_result and state.test_result.passed:
        st.session_state["agent_state"] = state
        st.session_state["awaiting_approval"] = True

elif run_clicked and not issue_url:
    st.warning("Please enter a GitHub issue URL first.")


# ── Approval gate — OUTSIDE run_clicked so it survives reruns ─
if st.session_state.get("awaiting_approval"):
    from agent.nodes.pr_creator import pr_creator_node

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    st.markdown("""
    <div style="background:rgba(251,191,36,0.06);
                border:1px solid rgba(251,191,36,0.2);
                border-radius:10px; padding:16px 20px; margin-bottom:16px;">
        <div style="color:#fbbf24; font-weight:700; font-size:14px;
                    margin-bottom:4px;">⚠  Human Approval Required</div>
        <div style="color:var(--muted); font-size:13px; line-height:1.5;">
            The agent has a passing fix. Review the patch above before
            opening a PR on GitHub.
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns([1, 1])
    with col_a:
        approve = st.button("✅  Approve & Open PR", key="approve_btn")
    with col_b:
        reject = st.button("✕  Reject", key="reject_btn")

    if approve:
        saved_state = st.session_state.get("agent_state")
        if saved_state:
            with st.spinner("Opening pull request on GitHub..."):
                try:
                    final_state = pr_creator_node(saved_state)
                    st.session_state["awaiting_approval"] = False
                    st.session_state["pr_url"] = getattr(final_state, "pr_url", "")
                    st.rerun()
                except Exception as e:
                    st.error(f"PR Creator failed: {e}")
                    st.session_state["awaiting_approval"] = False

    elif reject:
        st.session_state["awaiting_approval"] = False
        st.session_state["agent_state"] = None
        st.rerun()


# ── Show PR result ────────────────────────────────────────────
if st.session_state.get("pr_url") and "http" in st.session_state.get("pr_url", ""):
    pr_url = st.session_state["pr_url"]
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="background:rgba(124,106,247,0.08);
                border:1px solid rgba(124,106,247,0.25);
                border-radius:10px; padding:20px 24px;
                text-align:center;">
        <div style="font-size:32px; margin-bottom:8px;">🚀</div>
        <div style="color:var(--text); font-weight:700;
                    font-size:16px; margin-bottom:6px;">
            Pull Request Opened
        </div>
        <div style="font-family:'JetBrains Mono',monospace;
                    font-size:12px; color:#9f8ff7; margin-bottom:16px;">
            {pr_url}
        </div>
        <a href="{pr_url}" target="_blank"
           style="background:linear-gradient(135deg,#7c6af7,#9f8ff7);
                  color:white; text-decoration:none; padding:10px 24px;
                  border-radius:6px; font-weight:700; font-size:13px;
                  font-family:'Syne',sans-serif; letter-spacing:0.04em;">
            View on GitHub →
        </a>
    </div>
    """, unsafe_allow_html=True)


# ── Empty state ───────────────────────────────────────────────
if (not run_clicked
        and not st.session_state.get("awaiting_approval")
        and not st.session_state.get("pr_url")):
    st.markdown("""
    <div style="text-align:center; padding:60px 0 40px 0;">
        <div style="font-size:48px; margin-bottom:16px; opacity:0.3;">🗡️</div>
        <div style="color:var(--muted); font-size:14px; font-family:'JetBrains Mono',monospace;
                    letter-spacing:0.04em; margin-bottom:8px;">
            paste a github issue url and hit run
        </div>
        <div style="color:#2a2a3a; font-size:12px; font-family:'JetBrains Mono',monospace;">
            the agent will explore the codebase · write a fix · run tests · open a pr
        </div>
    </div>

    <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;
                padding-bottom:40px;">
        <div style="background:var(--surface); border:1px solid var(--border);
                    border-radius:8px; padding:10px 16px; font-size:12px;
                    font-family:'JetBrains Mono',monospace; color:var(--muted);">
            https://github.com/pallets/flask/issues/5513
        </div>
        <div style="background:var(--surface); border:1px solid var(--border);
                    border-radius:8px; padding:10px 16px; font-size:12px;
                    font-family:'JetBrains Mono',monospace; color:var(--muted);">
            https://github.com/pallets/flask/issues/5380
        </div>
    </div>
    """, unsafe_allow_html=True)