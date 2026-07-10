import streamlit as st
import json
from dotenv import load_dotenv
import os

from levels import LEVELS, SCENARIOS
from examiner import grade_prompt
from runner import run_student_prompt

load_dotenv()

# Page config
st.set_page_config(page_title="Prompt Doctor", layout="wide")

# Initialize session state
if "level" not in st.session_state:
    st.session_state.level = 1
if "domain" not in st.session_state:
    st.session_state.domain = list(SCENARIOS.keys())[0]
if "scenario" not in st.session_state:
    st.session_state.scenario = None
if "submitted_prompt" not in st.session_state:
    st.session_state.submitted_prompt = ""
if "verdict" not in st.session_state:
    st.session_state.verdict = None
if "live_output" not in st.session_state:
    st.session_state.live_output = ""
if "cleared_levels" not in st.session_state:
    st.session_state.cleared_levels = set()
if "revision_count" not in st.session_state:
    st.session_state.revision_count = 0
if "all_scenarios" not in st.session_state:
    st.session_state.all_scenarios = {}
if "used_scenarios" not in st.session_state:
    st.session_state.used_scenarios = set()

def pick_new_scenario(domain, level):
    """Pick a random unseen scenario for this domain+level combo."""
    key = (domain, level)
    if key not in st.session_state.all_scenarios:
        st.session_state.all_scenarios[key] = {
            "pool": list(SCENARIOS.get(domain, {}).get(f"level_{level}", [])),
            "index": 0
        }
    pool = st.session_state.all_scenarios[key]["pool"]
    idx = st.session_state.all_scenarios[key]["index"]
    if not pool:
        # Fallback to default levels.py format
        return get_default_scenario(domain, level)
    scenario = pool[idx % len(pool)]
    st.session_state.all_scenarios[key]["index"] = idx + 1
    return scenario

def get_default_scenario(domain, level):
    """Return scenario from levels.py LEVELS format."""
    level_data = LEVELS.get(level, {})
    return {
        "task": level_data.get("task", ""),
        "sample_input": level_data.get("sample_input", ""),
        "sample_output": level_data.get("sample_output", ""),
        "principles": level_data.get("principles", {})
    }

def get_current_scenario():
    domain = st.session_state.domain
    level = st.session_state.level
    key = (domain, level)
    if st.session_state.scenario is None or key != getattr(st.session_state, "_last_key", None):
        st.session_state.scenario = pick_new_scenario(domain, level)
        st.session_state._last_key = key
        st.session_state.verdict = None
        st.session_state.live_output = ""
        st.session_state.submitted_prompt = ""
        st.session_state.revision_count = 0
    return st.session_state.scenario

def on_domain_change():
    st.session_state.scenario = None
    st.session_state.verdict = None
    st.session_state.live_output = ""
    st.session_state.submitted_prompt = ""
    st.session_state.revision_count = 0

def on_submit():
    prompt = st.session_state.prompt_input.strip()
    if not prompt:
        st.error("Please write a prompt before submitting.")
        return
    domain = st.session_state.domain
    level = st.session_state.level
    scenario = st.session_state.scenario

    st.session_state.submitted_prompt = prompt
    st.session_state.revision_count += 1

    # Run the student's prompt on the sample input
    live_output = run_student_prompt(prompt, scenario["sample_input"])
    st.session_state.live_output = live_output

    # Grade with the examiner
    level_data = LEVELS.get(level, {})
    principles = scenario.get("principles", level_data.get("principles", {}))
    verdict = grade_prompt(level, prompt, domain, live_output, principles, scenario)
    st.session_state.verdict = verdict

    # Check pass
    if verdict and verdict.get("verdict") == "pass":
        st.session_state.cleared_levels.add(level)
        if level < 5:
            st.session_state.level = level + 1
            st.session_state.scenario = None

# ─────────────────────────────────────────────
# LAYOUT
# ─────────────────────────────────────────────

st.title("🩺 Prompt Doctor")
st.caption("The prompt that grades prompts. Diagnose. Revise. Advance.")

col_left, col_right = st.columns([1, 1], gap="large")

# ── LEFT PANEL ──
with col_left:
    st.subheader("📋 Prompt Editor")

    # Domain picker
    domains = list(SCENARIOS.keys())
    selected_domain = st.selectbox(
        "Choose your domain",
        domains,
        index=domains.index(st.session_state.domain),
        key="domain_selector",
        on_change=on_domain_change,
    )
    if selected_domain != st.session_state.domain:
        st.session_state.domain = selected_domain
        on_domain_change()

    # Level tracker
    level = st.session_state.level
    cols = st.columns(5)
    for i in range(1, 6):
        with cols[i - 1]:
            if i in st.session_state.cleared_levels:
                st.success(f"Lvl {i} ✅")
            elif i == level:
                st.info(f"Lvl {i} ▶")
            else:
                st.markdown(f"**Lvl {i}** 🔒")

    st.divider()

    # Current scenario
    scenario = get_current_scenario()
    level_data = LEVELS.get(level, {})
    st.markdown(f"### Level {level}: {level_data.get('name', '')}")
    st.markdown(f"**Task:** {scenario.get('task', level_data.get('task', ''))}")
    st.markdown("📄 **Sample Input:**")
    st.code(scenario.get("sample_input", level_data.get("sample_input", "")), language="text")
    
    # Show expected example output prominently
    sample_output = scenario.get("sample_output", level_data.get("sample_output", ""))
    if sample_output:
        st.markdown("🎯 **Expected Output (for the above input):**")
        st.success(sample_output)

    # Prompt editor
    st.markdown("**Your Prompt:**")
    st.text_area(
        "Write your prompt here...",
        height=250,
        key="prompt_input",
        placeholder="e.g., You are a legal assistant. Summarize the contract..."
    )

    if st.button("🚀 Submit Prompt", use_container_width=True, type="primary"):
        on_submit()

    st.caption(f"Revisions this level: {st.session_state.revision_count}")

# ── RIGHT PANEL ──
with col_right:
    st.subheader("🔍 Examiner Verdict")

    if st.session_state.verdict is None:
        st.info("Submit a prompt to receive your verdict.")
    else:
        verdict = st.session_state.verdict
        principles = verdict.get("principles", [])

        # Verdict header
        verdict_str = verdict.get("verdict", "revise")
        if verdict_str == "pass":
            st.success("✅ PASS — All principles satisfied! Level advancing...")
        else:
            st.warning("🔄 REVISE — Some principles need work.")

        # Per-principle breakdown
        st.markdown("### Principle Checks")
        for p in principles:
            name = p.get("name", "unknown")
            passed = p.get("pass", False)
            weakness = p.get("weakness", "")
            question = p.get("question", "")
            icon = "✅" if passed else "❌"
            color = "green" if passed else "red"
            st.markdown(f"**{icon} {name}**")
            if not passed:
                st.markdown(f"> **Weakness:** _{weakness}_")
                st.markdown(f"> 💡 **Question:** {question}")

        # Live output
        st.divider()
        st.markdown("### 🤖 Live Model Output")
        if st.session_state.live_output:
            with st.expander("View output", expanded=True):
                st.code(st.session_state.live_output, language="text")
        else:
            st.caption("No output yet.")

        # Full verdict JSON (expandable)
        with st.expander("Raw Verdict JSON"):
            st.json(verdict)

# ── SIDEBAR: Domain-specific information ──
with st.sidebar:
    st.markdown("## 🩺 Prompt Doctor")
    st.caption("The prompt that grades prompts.")
    st.divider()
    st.markdown("### How it works")
    st.markdown("""
1. **Pick a domain** — each domain has unique scenarios
2. **Read the level task** — requirements escalate at each rung
3. **Write your prompt** — your words, no templates
4. **The examiner grades it** — per-principle ✓/✗
5. **Revise & resubmit** — fix weak spots
6. **Advance** — pass all principles to unlock the next level
    """)
    st.divider()
    st.markdown("### The One Rule")
    st.info("The examiner never writes or rewrites your prompt. It diagnoses. You cure.")
    st.divider()
    st.markdown(f"**Cleared Levels:** {len(st.session_state.cleared_levels)}/5")
    st.markdown(f"**Current Level:** {level}")
    if st.session_state.revision_count > 0:
        st.markdown(f"**Total Revisions:** {st.session_state.revision_count}")