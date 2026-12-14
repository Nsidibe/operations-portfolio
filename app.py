import os
import re
import json
import time
import pdfplumber
import pandas as pd
import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# --- SAMPLE DATA FOR ZERO-COST PUBLIC DEMO ---
DEMO_JD = (
    "We are looking for a Mid-Level Data Analyst with 3+ years of Python and SQL "
    "experience, plus Tableau/PowerBI dashboarding and strong stakeholder communication."
)

DEMO_CANDIDATES = [
    {
        "Candidate File": "Amara_Okafor_Senior_Data_Analyst.pdf",
        "Summary": "4.5 yrs Data Analyst | Python (Pandas, NumPy), PostgreSQL, Tableau, PowerBI | Led commercial KPI reporting.",
        "Fit Score": 94,
        "Rationale": [
            "4.5 years of hands-on experience in Python (Pandas/NumPy) and SQL exceeding the 3+ year requirement.",
            "Built automated executive dashboards in both Tableau and PowerBI across commercial and ops teams.",
            "Demonstrated strong stakeholder communication by translating churn models into weekly leadership briefs."
        ],
    },
    {
        "Candidate File": "David_Mensah_Product_Ops_Analyst.pdf",
        "Summary": "3 yrs Product & Growth Analyst | SQL, Python scripting, Looker Studio | A/B testing & funnel analytics.",
        "Fit Score": 78,
        "Rationale": [
            "Meets the 3-year analytical experience threshold with strong SQL querying and Python data-cleaning workflows.",
            "Experienced in Looker Studio and self-serve reporting, though lacks direct Tableau or PowerBI production experience.",
            "Strong cross-functional communication working directly with product managers and engineering leads."
        ],
    },
    {
        "Candidate File": "Chloe_Bennett_Junior_BI_Associate.pdf",
        "Summary": "1.5 yrs BI Associate | Excel, PowerBI, basic SQL | Financial reporting & monthly variance tracking.",
        "Fit Score": 54,
        "Rationale": [
            "Solid foundation in PowerBI dashboard maintenance and structured financial reporting.",
            "Falls short on experience (1.5 years vs. 3+ years required) and lacks production Python experience.",
            "SQL usage is limited to basic SELECT/JOIN queries rather than complex analytical pipelines."
        ],
    },
]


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


def extract_text_from_upload(uploaded_file):
    """Extracts text from a Streamlit UploadedFile object."""
    text = ""
    try:
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    except Exception as e:
        st.error(f"Error reading {uploaded_file.name}: {e}")
        return None


def evaluate_candidate(client: Anthropic, resume_text: str, job_desc: str):
    """Sends the resume and job description to Claude and returns a JSON dict."""
    prompt = f"""
    You are an expert technical recruiter. Evaluate the following resume against the job description.

    Job Description:
    {job_desc}

    Resume Text:
    {resume_text}

    Respond STRICTLY in JSON format with exactly two keys:
    1. "Fit Score": An integer from 0 to 100 representing how well the candidate matches the job.
    2. "Rationale": A list of exactly 3 bullet points explaining the score (highlighting key matches or missing skills).

    Do not include any introductory text, markdown formatting, or explanations outside of the JSON block.
    """

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )

        raw_json = next((block.text for block in response.content if block.type == "text"), None)
        if not raw_json:
            return None

        # Strip markdown code fences if Claude wraps the JSON
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json.strip())
        return json.loads(cleaned)

    except Exception as e:
        st.error(f"API Error: {e}")
        return None


# --- STREAMLIT UI ---
st.set_page_config(page_title="AI Resume Matcher", page_icon="🎯", layout="wide")

st.title("🎯 Talent Engineering: AI Resume Matcher")
st.markdown("Evaluate candidate resumes against a job description to generate a ranked, evidence-backed leaderboard.")

# Sidebar for Mode & Inputs
with st.sidebar:
    st.header("0. Run Mode")
    mode = st.radio(
        "Choose how to test the app:",
        ["Demo Mode (Sample Resumes)", "Live Mode (Upload PDFs)"],
        help="Demo Mode runs pre-loaded sample candidates with zero API cost. Live Mode evaluates uploaded PDFs via Claude.",
    )

    user_key = ""
    if mode == "Live Mode (Upload PDFs)":
        user_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-ant-...",
            help="Required if no server key is configured in Streamlit Secrets.",
        )

    st.divider()
    st.header("1. Job Description")
    job_description = st.text_area(
        "Job requirements:",
        height=240,
        value=DEMO_JD,
        disabled=(mode == "Demo Mode (Sample Resumes)"),
    )

# Main Area
if mode == "Demo Mode (Sample Resumes)":
    st.info(
        "**Portfolio Demo Mode active:** Pre-loaded with 3 sample candidate CVs so you can test the screening workflow immediately without uploading files or using API credits."
    )
    st.subheader("2. Sample Candidate Pool")
    sample_preview = pd.DataFrame(
        [{"Candidate File": c["Candidate File"], "Profile Snapshot": c["Summary"]} for c in DEMO_CANDIDATES]
    )
    st.dataframe(sample_preview, hide_index=True, use_container_width=True)

    if st.button("🚀 Run Analysis", type="primary"):
        my_bar = st.progress(0, text="Analyzing sample candidates...")
        results = []
        for i, candidate in enumerate(DEMO_CANDIDATES):
            time.sleep(0.35)
            bullets = "\n".join([f"• {b}" for b in candidate["Rationale"]])
            results.append({
                "Candidate File": candidate["Candidate File"],
                "Fit Score": candidate["Fit Score"],
                "AI Rationale": bullets,
            })
            my_bar.progress((i + 1) / len(DEMO_CANDIDATES), text=f"Analyzed {candidate['Candidate File']}")

        st.success("Analysis Complete!")
        df = pd.DataFrame(results).sort_values(by="Fit Score", ascending=False).reset_index(drop=True)

        st.subheader("🏆 Candidate Leaderboard")
        st.dataframe(
            df,
            column_config={
                "Fit Score": st.column_config.ProgressColumn(
                    "Fit Score",
                    help="The contextual match score",
                    format="%d",
                    min_value=0,
                    max_value=100,
                ),
            },
            hide_index=True,
            use_container_width=True,
        )

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Results as CSV",
            data=csv,
            file_name="candidate_scores.csv",
            mime="text/csv",
        )

else:
    st.subheader("2. Upload Candidates")
    uploaded_files = st.file_uploader("Upload PDF Resumes", type="pdf", accept_multiple_files=True)

    if st.button("🚀 Run Analysis", type="primary"):
        client = get_anthropic_client(user_key)
        if not client:
            st.error("Please enter an Anthropic API key in the sidebar (or switch to Demo Mode).")
        elif not uploaded_files:
            st.warning("Please upload at least one PDF resume.")
        elif not job_description.strip():
            st.warning("Please provide a Job Description in the sidebar.")
        else:
            results = []
            my_bar = st.progress(0, text="Analyzing candidates...")

            for i, file in enumerate(uploaded_files):
                text = extract_text_from_upload(file)
                if text and len(text) > 50:
                    evaluation = evaluate_candidate(client, text, job_description)
                    if evaluation:
                        bullets = "\n".join([f"• {b}" for b in evaluation.get("Rationale", [])])
                        results.append({
                            "Candidate File": file.name,
                            "Fit Score": evaluation.get("Fit Score", 0),
                            "AI Rationale": bullets,
                        })
                my_bar.progress((i + 1) / len(uploaded_files), text=f"Analyzed {file.name}")

            if results:
                st.success("Analysis Complete!")
                df = pd.DataFrame(results).sort_values(by="Fit Score", ascending=False).reset_index(drop=True)

                st.subheader("🏆 Candidate Leaderboard")
                st.dataframe(
                    df,
                    column_config={
                        "Fit Score": st.column_config.ProgressColumn(
                            "Fit Score",
                            help="The contextual match score",
                            format="%d",
                            min_value=0,
                            max_value=100,
                        ),
                    },
                    hide_index=True,
                    use_container_width=True,
                )

                csv = df.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="📥 Download Results as CSV",
                    data=csv,
                    file_name="candidate_scores.csv",
                    mime="text/csv",
                )