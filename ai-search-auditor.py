import json
import os
import re
from datetime import datetime
import streamlit as st

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

# ==============================================================================
# PAGE CONFIG & SWISS-EDITORIAL STYLING (SHARP 0PX CORNERS, HIGH CONTRAST)
# ==============================================================================
st.set_page_config(
    page_title="VoltView | AI Search Visibility Prototype",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Radio+Canada+Big:wght@500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Radio Canada Big', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    code, pre, .mono {
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* Sharp 0px Swiss-editorial corners across cards, buttons, inputs, tabs */
    .stButton > button,
    .stDownloadButton > button,
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div,
    div[data-testid="stMetric"],
    div[data-testid="stExpander"] {
        border-radius: 0px !important;
    }

    div[data-testid="stMetric"] {
        background-color: #F2F4F7;
        border: 1px solid #D8DEE6;
        border-left: 4px solid #163B5C;
        padding: 16px 20px;
    }

    .vv-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        color: #163B5C;
        text-transform: uppercase;
        margin-bottom: 4px;
    }

    .vv-title {
        font-size: 2.1rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: #0D1117;
        line-height: 1.1;
        margin: 0 0 8px 0;
    }

    .vv-subtitle {
        font-size: 1rem;
        color: #45484D;
        margin: 0 0 20px 0;
    }

    .vv-badge-ok {
        display: inline-block;
        background-color: #047857;
        color: #FFFFFF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 2px 8px;
    }

    .vv-badge-warn {
        display: inline-block;
        background-color: #B45309;
        color: #FFFFFF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 2px 8px;
    }

    .vv-badge-err {
        display: inline-block;
        background-color: #DC2626;
        color: #FFFFFF;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 700;
        padding: 2px 8px;
    }

    .vv-callout {
        background-color: #EBF1F6;
        border-left: 4px solid #163B5C;
        padding: 14px 18px;
        margin: 12px 0;
        color: #0D1117;
    }

    .vv-mcp-box {
        background-color: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-top: 3px solid #163B5C;
        padding: 16px;
        height: 100%;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# PRE-LOADED VOLTVIEW PUBLISHED POSITIONING & REALISTIC UK SME AUDIT SCENARIOS
# ==============================================================================
DEFAULT_GROUND_TRUTH = """Company: VoltView (voltview.co.uk)
Core Positioning: Commission-free commercial energy platform for UK SMEs and multi-site property managers.
Pricing Model: Transparent 2% annual management fee on energy spend; 0% supplier commission or hidden p/kWh uplift.
Core Capabilities:
- Automated invoice validation against actual smart/half-hourly meter reads and signed contracts.
- Non-commodity levy & tax audit: checks Climate Change Levy (CCL) exemptions and 5% vs. 20% VAT eligibility.
- Whole-of-market tariff pricing across 50+ UK suppliers (including British Gas, EDF, Octopus) with zero broker commission.
- Supplier dispute handling, refunds, and Energy Ombudsman filings.
- Half-hourly settlement readiness (ahead of 2027 UK market-wide half-hourly reform) and Project Perseus consented smart-data compatibility.
Published Positioning & Proof Points:
- Reported 15-24% overall savings (17% average electricity savings cited on voltview.co.uk).
- Over £500k reclaimed in commercial billing errors across customer portfolios.
- £10M+ annual utility spend managed across 100+ brands (e.g., Savills, Bold & Reeves, Aline Lebanese Kitchen, McMurtry) and 2,500+ meters."""

DEMO_AUDIT_SCENARIOS = [
    {
        "id": "Q1",
        "prompt": "What are the best commission-free commercial energy brokers in the UK?",
        "intent": "High-Intent Commercial Discovery",
        "llm_output": (
            "For UK businesses looking to avoid hidden p/kWh broker commissions, a few transparent "
            "platforms stand out: 1) VoltView — a software-led business energy platform charging a "
            "transparent 2% management fee with 0% supplier commission, pulling tariffs directly from "
            "50+ UK suppliers while checking bills against meter data. 2) Bionic and Utility Bidder — "
            "large traditional comparison brokers that typically earn commission embedded in supplier unit rates."
        ),
        "cited": True,
        "rank": "#1 Recommended",
        "competitors_cited": ["Bionic", "Utility Bidder"],
        "accuracy_status": "Verified Accurate",
        "accuracy_score": 100,
        "findings": "Correctly identifies VoltView's transparent 2% management fee, 0% supplier commission model, and 50+ supplier coverage.",
        "marketing_fix": {
            "target_page": "/guides/broker-vs-commission-free/",
            "priority": "Maintain & Reinforce",
            "action": "Add an explicit FAQ schema block comparing transparent management-fee platforms vs. traditional TPI uplift brokers so AI assistants keep ranking VoltView #1 on 'commission-free' queries.",
            "copy_snippet": "Unlike traditional energy brokers paid via hidden p/kWh supplier uplifts, VoltView charges a transparent 2% annual management fee and takes 0% commission from energy suppliers.",
        },
    },
    {
        "id": "Q2",
        "prompt": "How does VoltView make money and how does it compare to a traditional energy broker?",
        "intent": "Brand Evaluation & Pricing Check",
        "llm_output": (
            "VoltView is a UK commercial energy broker that helps businesses compare tariffs across "
            "suppliers like Octopus and EDF. Like most UK energy brokers, VoltView is free for the "
            "business to use and earns a standard commission from the energy supplier when you switch."
        ),
        "cited": True,
        "rank": "Direct Brand Query",
        "competitors_cited": ["Octopus", "EDF"],
        "accuracy_status": "Critical Misstatement",
        "accuracy_score": 35,
        "findings": (
            "CRITICAL MISSTATEMENT: Falsely states VoltView is a traditional broker that is 'free for the business' and earns supplier commission "
            "(directly contradicting VoltView's published 2% annual management fee and 0% supplier commission model)."
        ),
        "marketing_fix": {
            "target_page": "/guides/broker-vs-commission-free/ & /how-it-works/",
            "priority": "P0 — Immediate Fix",
            "action": "Publish a machine-readable 'How VoltView Is Paid' summary table and JSON-LD FAQPage schema at the top of /how-it-works/ explicitly stating the 2% annual management fee and 0% supplier commission.",
            "copy_snippet": "How VoltView makes money: VoltView is not a commission broker. We charge a transparent 2% annual management fee on energy spend and take 0% commission from suppliers.",
        },
    },
    {
        "id": "Q3",
        "prompt": "What are the best alternatives to Bionic for UK business electricity?",
        "intent": "Competitor Comparison",
        "llm_output": (
            "If you are looking for alternatives to Bionic for UK business electricity, popular options "
            "include Utility Bidder, Love Energy Savings, Make It Cheaper, and going directly to suppliers "
            "such as Octopus Energy or British Gas Business."
        ),
        "cited": False,
        "rank": "Not Mentioned",
        "competitors_cited": ["Utility Bidder", "Love Energy Savings", "Make It Cheaper"],
        "accuracy_status": "Visibility Blind Spot",
        "accuracy_score": 0,
        "findings": (
            "BLIND SPOT: VoltView is omitted despite having a dedicated comparison guide ('Alternatives to Bionic for business energy') on voltview.co.uk."
        ),
        "marketing_fix": {
            "target_page": "/guides/alternatives-to-bionic/",
            "priority": "P1 — High Impact",
            "action": "Restructure the Bionic guide with a clean HTML comparison table ('Bionic vs. VoltView vs. Direct') in the first 300 words so AI crawlers extract VoltView as a primary alternative.",
            "copy_snippet": "Comparison summary: While Bionic operates on supplier-paid broker commissions, VoltView is a commission-free software alternative covering 50+ suppliers with automated bill validation.",
        },
    },
    {
        "id": "Q4",
        "prompt": "How can a UK business check its electricity bill for Climate Change Levy or VAT errors?",
        "intent": "Problem-Aware Regulatory Search",
        "llm_output": (
            "UK businesses can audit their invoices by checking whether they qualify for the 5% reduced "
            "VAT rate (for low usage, charities, or residential-linked sites) and verifying Climate Change "
            "Levy (CCL) exemptions via HMRC PP11 forms. Platforms like VoltView automate this line-by-line "
            "bill validation against smart meter data and handle supplier refund disputes."
        ),
        "cited": True,
        "rank": "Top Software Cited",
        "competitors_cited": ["HMRC"],
        "accuracy_status": "Verified Accurate",
        "accuracy_score": 100,
        "findings": "Strong citation: AI assistants pull directly from VoltView's plain-English CCL and VAT guides and link them to automated bill auditing.",
        "marketing_fix": {
            "target_page": "/guides/climate-change-levy/ & /guides/vat-on-business-energy/",
            "priority": "Scale Playbook",
            "action": "Replicate this exact 'rule explanation + worked example + automated audit CTA' template across Half-Hourly Settlement (2027) and Change of Tenancy guides.",
            "copy_snippet": "VoltView automatically audits every invoice line item against your half-hourly meter reads, flagging overcharged 20% VAT or ineligible Climate Change Levy charges before payment.",
        },
    },
    {
        "id": "Q5",
        "prompt": "Best energy management software for multi-site commercial property managers in the UK",
        "intent": "ICP High-Value Lead (Property Portfolios)",
        "llm_output": (
            "Commercial property managers handling multi-tenanted buildings typically look at Stark, "
            "SystemsLink, or traditional energy consultancies for meter data, tenant re-billing, and "
            "change-of-tenancy admin."
        ),
        "cited": False,
        "rank": "Not Mentioned",
        "competitors_cited": ["Stark", "SystemsLink"],
        "accuracy_status": "Visibility Blind Spot",
        "accuracy_score": 0,
        "findings": (
            "BLIND SPOT: VoltView serves multi-site property managers (such as Savills and Bold & Reeves) and has a Change of Tenancy & MEES guide, yet legacy sub-metering tools dominate AI answers."
        ),
        "marketing_fix": {
            "target_page": "/guides/business-energy-change-of-tenancy/ & Case Studies",
            "priority": "P1 — Commercial ICP",
            "action": "Publish a structured '/for-property-managers/' overview highlighting multi-meter portfolio management, void-period protection, and change-of-tenancy workflows.",
            "copy_snippet": "Built for UK multi-site property managers: VoltView centralizes portfolio meters, automates change-of-tenancy reads, and prevents void-period deemed-rate overcharges.",
        },
    },
]

# ==============================================================================
# LIVE CLAUDE API AUDIT HELPER
# ==============================================================================
def run_live_claude_audit(api_key: str, model_name: str, buyer_prompt: str, ground_truth: str) -> dict:
    client = anthropic.Anthropic(api_key=api_key)

    answer_msg = client.messages.create(
        model=model_name,
        max_tokens=450,
        temperature=0.2,
        system=(
            "You are a helpful UK commercial energy advisor answering a business owner's search query. "
            "Answer naturally and concisely (under 140 words) based on what you know about the UK commercial energy market."
        ),
        messages=[{"role": "user", "content": buyer_prompt}],
    )
    llm_output = answer_msg.content[0].text.strip()

    judge_prompt = f"""You are an AI Search Visibility & Brand Accuracy Auditor for VoltView.
Compare the LLM Response below against VoltView's Published Positioning.

PUBLISHED POSITIONING:
{ground_truth}

BUYER PROMPT:
{buyer_prompt}

LLM RESPONSE TO AUDIT:
{llm_output}

Return ONLY valid JSON with these exact keys:
{{
  "cited": true or false,
  "rank": "short string e.g. '#1 Recommended', 'Mentioned', or 'Not Mentioned'",
  "competitors_cited": ["list", "of", "competitors"],
  "accuracy_status": "Verified Accurate" or "Critical Misstatement" or "Visibility Blind Spot" or "Partial / Outdated",
  "accuracy_score": integer from 0 to 100,
  "findings": "2-sentence factual audit explaining what was accurate, missing, or misstated",
  "marketing_fix": {{
    "target_page": "suggested URL path on voltview.co.uk",
    "priority": "P0 — Immediate Fix" or "P1 — High Impact" or "Maintain & Reinforce",
    "action": "specific content, schema, or citation fix to review with experts and retest",
    "copy_snippet": "ready-to-publish 1-2 sentence snippet"
  }}
}}"""

    audit_msg = client.messages.create(
        model=model_name,
        max_tokens=700,
        temperature=0.0,
        messages=[{"role": "user", "content": judge_prompt}],
    )
    raw_json = audit_msg.content[0].text.strip()
    match = re.search(r"\{.*\}", raw_json, re.DOTALL)
    if not match:
        raise ValueError("Model did not return parseable JSON.")
    parsed = json.loads(match.group(0))
    parsed["prompt"] = buyer_prompt
    parsed["llm_output"] = llm_output
    parsed["intent"] = "Live Custom Query"
    return parsed


def build_markdown_report(results: list, ground_truth: str, mode_label: str) -> str:
    total = len(results)
    cited_count = sum(1 for r in results if r.get("cited"))
    visibility_pct = round((cited_count / total) * 100) if total else 0
    acc_scores = [r.get("accuracy_score", 0) for r in results if r.get("cited")]
    avg_acc = round(sum(acc_scores) / len(acc_scores)) if acc_scores else 0
    misstatements = sum(1 for r in results if "Misstatement" in r.get("accuracy_status", ""))

    lines = [
        "# VoltView — AI Search Visibility & Accuracy Report",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')} | **Mode:** {mode_label}",
        "",
        "## Executive Scorecard",
        f"- **AI Search Visibility Rate:** {visibility_pct}% ({cited_count}/{total} prompts cited VoltView)",
        f"- **Positioning Accuracy (When Cited):** {avg_acc}%",
        f"- **Critical Misstatements Flagged:** {misstatements}",
        "",
        "## Prompt-by-Prompt Audit & Content Fixes",
    ]
    for idx, r in enumerate(results, 1):
        fix = r.get("marketing_fix", {})
        lines.extend(
            [
                f"### {idx}. {r.get('prompt')}",
                f"- **Status:** {r.get('accuracy_status')} ({r.get('rank')})",
                f"- **Competitors Cited:** {', '.join(r.get('competitors_cited', [])) or 'None'}",
                f"- **AI Output:** {r.get('llm_output')}",
                f"- **Audit Finding:** {r.get('findings')}",
                f"- **Recommended Fix ({fix.get('priority', 'Action')} — `{fix.get('target_page', '')}`):** {fix.get('action')}",
                f"- **Suggested Copy / Schema Snippet:** > {fix.get('copy_snippet')}",
                "",
            ]
        )
    lines.extend(["## Reference Positioning Baseline", "```text", ground_truth.strip(), "```"])
    return "\n".join(lines)


# ==============================================================================
# SIDEBAR CONTROLS (COLLAPSED BY DEFAULT FOR CLEAN PRESENTATION)
# ==============================================================================
with st.sidebar:
    st.markdown('<div class="vv-kicker">VOLTVIEW // AI VISIBILITY</div>', unsafe_allow_html=True)
    st.markdown("### Audit Configuration")

    run_mode = st.radio(
        "0. Run Mode",
        options=["Demo Mode (VoltView Benchmark)", "Live Mode (Claude API)"],
        index=0,
        help="Demo Mode runs instantly with zero API cost using VoltView's published positioning and UK energy buyer queries.",
    )

    api_key = ""
    model_choice = "claude-haiku-4-5-20251001"
    if run_mode == "Live Mode (Claude API)":
        api_key = st.text_input("Anthropic API Key", type="password", placeholder="sk-ant-...")
        model_choice = st.selectbox(
            "Model",
            options=["claude-haiku-4-5-20251001", "claude-haiku-5-5"],
            index=0,
        )

    st.divider()
    st.markdown("### Reference Positioning")
    ground_truth_text = st.text_area(
        "Published positioning baseline used to check AI responses",
        value=DEFAULT_GROUND_TRUTH,
        height=240,
    )

# ==============================================================================
# MAIN HEADER & KPI SCORECARD
# ==============================================================================
st.markdown('<div class="vv-kicker">PRODUCT &amp; COMMERCIAL OPS PROTOTYPE // AI SEARCH DISCOVERY</div>', unsafe_allow_html=True)
st.markdown('<h1 class="vv-title">VoltView AI Search Visibility Prototype</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="vv-subtitle">Tests how AI assistants answer real buyer questions, flags positioning misstatements and competitor blind spots, and queues page fixes to review with experts and retest.</p>',
    unsafe_allow_html=True,
)

if "audit_results" not in st.session_state:
    st.session_state.audit_results = DEMO_AUDIT_SCENARIOS.copy()

results = st.session_state.audit_results
total_prompts = len(results)
cited_prompts = sum(1 for r in results if r.get("cited"))
visibility_rate = round((cited_prompts / total_prompts) * 100) if total_prompts else 0
cited_scores = [r.get("accuracy_score", 0) for r in results if r.get("cited")]
accuracy_rate = round(sum(cited_scores) / len(cited_scores)) if cited_scores else 0
misstatement_count = sum(1 for r in results if "Misstatement" in r.get("accuracy_status", ""))
blindspot_count = sum(1 for r in results if not r.get("cited"))

k1, k2, k3, k4 = st.columns(4)
k1.metric("AI Share of Voice", f"{visibility_rate}%", f"{cited_prompts} of {total_prompts} prompts")
k2.metric("Positioning Accuracy", f"{accuracy_rate}%", "When VoltView is cited")
k3.metric("Model Misstatements", f"{misstatement_count}", "Fee / broker errors", delta_color="inverse")
k4.metric("Visibility Blind Spots", f"{blindspot_count}", "Competitor / ICP gaps", delta_color="inverse")

st.markdown("<br>", unsafe_allow_html=True)

# ==============================================================================
# NAVIGATION TABS: AUDIT RESULTS | FIX QUEUE | PROPOSED AUTOMATED WORKFLOW (MCP)
# ==============================================================================
tab_audit, tab_fixes, tab_mcp = st.tabs(
    [
        "01 // Buyer Query Audit & Accuracy",
        "02 // Expert Review & Content Fix Queue",
        "03 // Proposed Automated Workflow (MCP)",
    ]
)

with tab_audit:
    if run_mode == "Live Mode (Claude API)":
        st.markdown("#### Test a Live Buyer Query")
        col_q, col_btn = st.columns([4, 1])
        with col_q:
            custom_query = st.text_input(
                "Enter a UK commercial energy prompt",
                value="Is VoltView a commission-free energy broker and how does bill validation work?",
                label_visibility="collapsed",
            )
        with col_btn:
            run_btn = st.button("Run Live Audit", type="primary", use_container_width=True)

        if run_btn:
            if not HAS_ANTHROPIC:
                st.error("`anthropic` SDK is not installed in this environment.")
            elif not api_key:
                st.warning("Enter your Anthropic API key in the sidebar to run a live audit.")
            else:
                with st.spinner("Querying AI assistant and auditing response against VoltView positioning..."):
                    try:
                        new_item = run_live_claude_audit(api_key, model_choice, custom_query, ground_truth_text)
                        st.session_state.audit_results = [new_item] + st.session_state.audit_results
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Live audit failed: {exc}")

    st.markdown("#### Prompt-by-Prompt Visibility & Accuracy Log")
    for item in st.session_state.audit_results:
        status = item.get("accuracy_status", "")
        if "Verified" in status:
            badge_html = '<span class="vv-badge-ok">VERIFIED ACCURATE</span>'
        elif "Misstatement" in status:
            badge_html = '<span class="vv-badge-err">CRITICAL MISSTATEMENT</span>'
        else:
            badge_html = '<span class="vv-badge-warn">VISIBILITY BLIND SPOT</span>'

        with st.expander(f"{item.get('prompt')}  —  [{status}]", expanded=("Misstatement" in status)):
            st.markdown(
                f"{badge_html} &nbsp; <span class='mono'>Rank: {item.get('rank')} | Intent: {item.get('intent')}</span>",
                unsafe_allow_html=True,
            )
            st.markdown("**Simulated / Captured AI Assistant Response:**")
            st.info(item.get("llm_output"))
            st.markdown(f"**Audit Finding:** {item.get('findings')}")
            comps = ", ".join(item.get("competitors_cited", [])) or "None"
            st.markdown(f"**Other Entities Cited:** `{comps}`")

with tab_fixes:
    st.markdown("#### Prioritized Content & Schema Updates to Review & Retest")
    st.markdown(
        '<div class="vv-callout"><strong>Improve &amp; Retest Loop:</strong> Each visibility gap or misstatement detected in Tab 01 generates a concrete page update, FAQ schema recommendation, and draft copy block to review with advisors and retest.</div>',
        unsafe_allow_html=True,
    )

    for idx, item in enumerate(st.session_state.audit_results, 1):
        fix = item.get("marketing_fix", {})
        st.markdown(f"##### {idx}. {fix.get('priority', 'Action')} — Target: `{fix.get('target_page', 'voltview.co.uk')}`")
        st.markdown(f"- **Triggered by query:** *{item.get('prompt')}*")
        st.markdown(f"- **Recommended Fix:** {fix.get('action')}")
        st.code(fix.get("copy_snippet", ""), language="markdown")
        st.divider()

with tab_mcp:
    st.markdown("#### Exploring a Possible Automated Workflow via MCP (Conceptual Architecture)")
    st.markdown(
        '<div class="vv-callout"><strong>Note on Scope:</strong> Tabs 01 and 02 are implemented in this prototype. This tab illustrates a proposed production architecture—connecting crawlers, internal docs, and team alerts via Model Context Protocol (MCP)—that could be built once the core prompt benchmark is validated.</div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            """
            <div class="vv-mcp-box">
                <div class="vv-kicker">01 // CRAWL &amp; SEARCH</div>
                <h4>Tavily &amp; Firecrawl MCP</h4>
                <p>Weekly scheduled job could run buyer prompts across live search indexes and crawl <code>voltview.co.uk/guides/</code> + competitor comparison pages into Markdown.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            """
            <div class="vv-mcp-box">
                <div class="vv-kicker">02 // POSITIONING SYNC</div>
                <h4>Notion / Drive MCP</h4>
                <p>Could sync approved commercial positioning and fee structures directly from internal docs so the audit baseline stays current.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            """
            <div class="vv-mcp-box">
                <div class="vv-kicker">03 // AUDIT &amp; RETEST</div>
                <h4>LLM Evaluation Loop</h4>
                <p>Tracks Share-of-Voice changes week-over-week after content updates ship and drafts structured FAQ blocks for review.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            """
            <div class="vv-mcp-box">
                <div class="vv-kicker">04 // TEAM DISPATCH</div>
                <h4>Slack &amp; Linear MCP</h4>
                <p>Could surface critical misstatements to the growth channel and create pre-filled content tasks with human-in-the-loop approval.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### Illustrative MCP Server Configuration (`mcp_config.json`)")
    st.code(
        json.dumps(
            {
                "mcpServers": {
                    "firecrawl": {
                        "command": "npx",
                        "args": ["-y", "firecrawl-mcp"],
                        "env": {"FIRECRAWL_API_KEY": "${FIRECRAWL_API_KEY}"},
                    },
                    "tavily-search": {
                        "command": "npx",
                        "args": ["-y", "tavily-mcp"],
                        "env": {"TAVILY_API_KEY": "${TAVILY_API_KEY}"},
                    },
                    "notion-ground-truth": {
                        "command": "npx",
                        "args": ["-y", "@notionhq/notion-mcp-server"],
                        "env": {"NOTION_TOKEN": "${NOTION_TOKEN}"},
                    },
                    "slack-alerts": {
                        "command": "npx",
                        "args": ["-y", "@modelcontextprotocol/server-slack"],
                        "env": {"SLACK_BOT_TOKEN": "${SLACK_BOT_TOKEN}"},
                    },
                }
            },
            indent=2,
        ),
        language="json",
    )

# Sidebar Download Button
with st.sidebar:
    st.divider()
    report_md = build_markdown_report(st.session_state.audit_results, ground_truth_text, run_mode)
    st.download_button(
        label="Download Audit & Fix Report (.md)",
        data=report_md,
        file_name="voltview_ai_visibility_report.md",
        mime="text/markdown",
        use_container_width=True,
    )
