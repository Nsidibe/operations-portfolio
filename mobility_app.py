import os
import time
import streamlit as st
import pandas as pd
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# --- SAMPLE DATA & PRE-COMPUTED DEMO OUTPUTS ---
DEFAULT_EMPLOYEES = {
    "Employee_ID": ["EMP-001", "EMP-002", "EMP-003"],
    "Name": ["Sarah Connor", "John Smith", "Emily Chen"],
    "Current_Role": ["Junior Data Analyst", "Customer Support Rep", "Marketing Coordinator"],
    "Current_Skills": [
        "Excel, Basic SQL, Tableau, Data Cleaning",
        "Zendesk, Communication, Conflict Resolution, Empathy",
        "SEO, Copywriting, Google Analytics, A/B Testing",
    ],
}

DEMO_TARGET_ROLE = "Data Engineer"
DEMO_TARGET_SKILLS = "Advanced SQL, Python, ETL Pipelines, Snowflake, AWS"

DEMO_ROADMAPS = {
    "Sarah Connor": """### 📊 The Skills Gap
Sarah already has a strong analytical foundation in **Basic SQL, Excel, Tableau, and Data Cleaning**, which covers roughly 40% of the data lifecycle needed for a Data Engineer. However, she lacks production engineering skills—specifically **Advanced SQL (window functions, query optimization), Python scripting, automated ETL pipelines, cloud data warehousing (Snowflake), and AWS infrastructure**.

### 🗺️ 4-Week Upskilling Syllabus
* **Week 1 — Advanced SQL & Data Modeling:** Master CTEs, window functions, indexing, and star-schema dimensional modeling using PostgreSQL.
* **Week 2 — Python for Data Engineering:** Transition from Excel cleaning to automated Python scripts using `pandas`, API ingestion, and error logging.
* **Week 3 — Cloud Warehousing with Snowflake:** Set up a Snowflake sandbox, practice staging data, partitioning, and writing repeatable SQL transformation jobs.
* **Week 4 — End-to-End ETL Pipeline on AWS:** Build a capstone pipeline that extracts raw CSV/API data into AWS S3, transforms it via Python, and loads it into Snowflake on a schedule.""",

    "John Smith": """### 📊 The Skills Gap
John brings strong **stakeholder communication, structured issue triage (Zendesk), and problem-solving** skills, which help when translating business requirements into data schemas. However, transitioning from Customer Support to **Data Engineer** represents a full technical pivot: he currently lacks foundational and production skills across **SQL, Python, ETL pipelines, Snowflake, and AWS**.

### 🗺️ 4-Week Upskilling Syllabus
* **Week 1 — SQL & Relational Database Foundations:** Learn core SQL (`SELECT`, `JOIN`, `GROUP BY`, `WHERE`) and database concepts by querying mock support-ticket datasets.
* **Week 2 — Python Programming Basics:** Learn Python syntax, data structures, and basic file handling (`csv`, `json`, `pandas`) to automate manual data exports.
* **Week 3 — Intro to ETL & Cloud Warehouses (Snowflake):** Understand Extract-Transform-Load workflows and load cleaned datasets into Snowflake tables.
* **Week 4 — AWS Fundamentals & Capstone Project:** Learn core AWS services (S3, IAM basics) and build a simple pipeline that pulls Zendesk-style ticket logs into Snowflake for reporting.""",

    "Emily Chen": """### 📊 The Skills Gap
Emily already understands **event tracking, funnel metrics, and quantitative experimentation (Google Analytics, A/B Testing)**, giving her strong intuition for how downstream teams consume data. To step into a **Data Engineer** role, she needs to build backend technical depth in **Advanced SQL, Python, automated ETL pipelines, Snowflake, and AWS**.

### 🗺️ 4-Week Upskilling Syllabus
* **Week 1 — SQL for Analytics & Engineering:** Move beyond Google Analytics dashboards by writing complex SQL queries, joins, and window functions on raw event logs.
* **Week 2 — Python & API Data Extraction:** Use Python (`requests`, `pandas`) to pull raw marketing and web analytics data from REST APIs and clean it programmatically.
* **Week 3 — Snowflake Warehousing & Transformations:** Load raw marketing event tables into Snowflake and practice building clean, reusable transformation views.
* **Week 4 — Automated ETL on AWS:** Deploy a scheduled Python pipeline using AWS S3 and basic orchestration to feed a live campaign performance table in Snowflake.""",
}


def get_anthropic_client(user_api_key: str | None = None):
    """Resolves API key from user input, Streamlit Secrets, or local .env."""
    api_key = (
        (user_api_key or "").strip()
        or st.secrets.get("ANTHROPIC_API_KEY", "")
        or os.environ.get("ANTHROPIC_API_KEY", "")
    )
    if not api_key:
        return None
    return Anthropic(api_key=api_key)


# --- STREAMLIT UI ---
st.set_page_config(page_title="Internal Mobility Engine", page_icon="🧭", layout="wide")
st.title("🧭 Internal Mobility & Skills Gap Mapper")
st.markdown("Map internal talent to open roles and generate AI-driven upskilling roadmaps.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("0. Run Mode")
    mode = st.radio(
        "Choose how to test the app:",
        ["Demo Mode (Sample Talent Pool)", "Live Mode (Custom Role & AI)"],
        help="Demo Mode runs pre-computed roadmaps for sample employees at zero API cost. Live Mode generates custom roadmaps via Claude.",
    )

    user_key = ""
    if mode == "Live Mode (Custom Role & AI)":
        user_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-ant-...",
            help="Required if no server key is configured in Streamlit Secrets.",
        )

    st.divider()
    st.header("🎯 Target Role")
    target_role = st.text_input(
        "Open Role Title",
        value=DEMO_TARGET_ROLE,
        disabled=(mode == "Demo Mode (Sample Talent Pool)"),
    )
    target_skills = st.text_area(
        "Required Skills",
        value=DEMO_TARGET_SKILLS,
        height=140,
        disabled=(mode == "Demo Mode (Sample Talent Pool)"),
    )

# --- MAIN UI ---
if mode == "Demo Mode (Sample Talent Pool)":
    st.info(
        "**Portfolio Demo Mode active:** Pre-loaded with 3 internal employees mapped against a **Data Engineer** opening so you can test the skills-gap engine immediately with zero API cost."
    )

df_employees = pd.DataFrame(DEFAULT_EMPLOYEES)

st.subheader("Current Talent Pool")
st.dataframe(df_employees, hide_index=True, use_container_width=True)

st.subheader("Map an Employee")
selected_name = st.selectbox("Select an employee to evaluate:", df_employees["Name"])
employee_skills = df_employees.loc[df_employees["Name"] == selected_name, "Current_Skills"].values[0]
employee_role = df_employees.loc[df_employees["Name"] == selected_name, "Current_Role"].values[0]

if st.button("🚀 Calculate Skills Gap & Generate Roadmap", type="primary"):
    if mode == "Demo Mode (Sample Talent Pool)":
        with st.spinner(f"Analyzing gap for {selected_name}..."):
            time.sleep(0.8)
            roadmap = DEMO_ROADMAPS.get(selected_name)

        if roadmap:
            st.success(f"Roadmap Generated for {selected_name} ({employee_role} → {DEMO_TARGET_ROLE})!")
            st.markdown(roadmap)
            st.download_button(
                label="📥 Download Roadmap (.md)",
                data=roadmap.encode("utf-8"),
                file_name=f"{selected_name.lower().replace(' ', '_')}_upskilling_roadmap.md",
                mime="text/markdown",
            )
    else:
        client = get_anthropic_client(user_key)
        if not client:
            st.error("Please enter an Anthropic API key in the sidebar (or switch to Demo Mode).")
        elif not target_role.strip() or not target_skills.strip():
            st.warning("Please enter both a Target Role and Required Skills in the sidebar.")
        else:
            with st.spinner(f"Analyzing gap for {selected_name}..."):
                prompt = f"""
                You are an expert HR Talent Engineer and Career Coach.
                Analyze the gap between this employee's current skills and their target role.

                Employee: {selected_name}
                Current Role: {employee_role}
                Current Skills: {employee_skills}

                Target Role: {target_role}
                Target Skills Required: {target_skills}

                Provide your response in exactly two sections using Markdown formatting:

                ### 📊 The Skills Gap
                Write 2-3 sentences summarizing what they already know and exactly what they are missing.

                ### 🗺️ 4-Week Upskilling Syllabus
                Provide a bulleted 4-week learning plan detailing exactly what they should study each week to bridge the gap.
                """

                try:
                    response = client.messages.create(
                        model="claude-haiku-4-5-20251001",
                        max_tokens=1500,
                        messages=[{"role": "user", "content": prompt}],
                    )

                    result = next((block.text for block in response.content if block.type == "text"), None)

                    if result:
                        st.success(f"Roadmap Generated for {selected_name} ({employee_role} → {target_role})!")
                        st.markdown(result)
                        st.download_button(
                            label="📥 Download Roadmap (.md)",
                            data=result.encode("utf-8"),
                            file_name=f"{selected_name.lower().replace(' ', '_')}_upskilling_roadmap.md",
                            mime="text/markdown",
                        )
                    else:
                        st.error("Failed to generate roadmap.")

                except Exception as e:
                    st.error(f"API Error: {e}")