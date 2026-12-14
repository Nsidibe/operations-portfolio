import os
import time
import streamlit as st
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# --- SAMPLE TICKETS & PRE-COMPUTED DEMO OUTPUTS ---
DEMO_TICKETS = {
    "Urgent Double Charge & Locked Account (Critical)": {
        "ticket": (
            "I was charged twice for my subscription this month and I need a refund "
            "immediately! My account is locked and I am losing money."
        ),
        "output": """### 🏷️ Classification
* **Primary Category:** Billing & Account Access
* **Urgency:** Critical

### 🔀 Routing
Route to **Tier-2 Billing & Account Recovery Specialists** because duplicate payment capture combined with a locked production account carries immediate churn and chargeback risk.

### ✉️ Draft Response
Hi [Name],

I am very sorry that you were charged twice this month and are currently locked out of your account. I understand how disruptive this is, and I am prioritizing this right away.

I have flagged your account for immediate unlock and initiated a review of the duplicate charge so we can process your refund as quickly as possible. You will receive a confirmation email within [Timeframe, e.g., 2 hours] once your access is restored and the refund is issued.

Thank you for your patience while we get this resolved.

Best regards,  
[Agent Name]  
Customer Operations Team""",
    },
    "SSO Login Failure After Team Upgrade (High)": {
        "ticket": (
            "We upgraded to the Business plan this morning and enabled SAML SSO, "
            "but now none of our 18 team members can log in. We have a client workshop in an hour."
        ),
        "output": """### 🏷️ Classification
* **Primary Category:** Login & Authentication (SSO)
* **Urgency:** High

### 🔀 Routing
Route to **Enterprise Technical Support (Identity & Access)** because a misconfigured SAML SSO setup is blocking an entire workspace ahead of a time-sensitive client session.

### ✉️ Draft Response
Hi [Name],

Thank you for reaching out, and I am sorry your team is locked out right before your client workshop.

I have escalated this to our Identity & Access engineering team to inspect your SAML SSO configuration immediately. In the meantime, workspace owners can sign in via the emergency fallback login link at [Fallback URL] so your team is not blocked for your session.

We will follow up shortly with an update on the SSO fix.

Best regards,  
[Agent Name]  
Customer Operations Team""",
    },
    "CSV Export Feature Request (Low)": {
        "ticket": (
            "Love the new analytics dashboard! Quick question: is there any way to schedule "
            "weekly CSV exports to email automatically instead of downloading them manually?"
        ),
        "output": """### 🏷️ Classification
* **Primary Category:** Feature Request / Product Feedback
* **Urgency:** Low

### 🔀 Routing
Route to **Product Operations & Customer Insights** because the user is praising an existing feature and requesting an enhancement rather than reporting a broken workflow.

### ✉️ Draft Response
Hi [Name],

Thank you for the kind note about the new analytics dashboard!

Automated weekly CSV email exports are not available just yet, as exports currently need to be triggered manually from the dashboard. I have logged your request with our Product team so they can factor it into upcoming reporting improvements.

Please let me know if there is anything else I can help with in the meantime.

Best regards,  
[Agent Name]  
Customer Operations Team""",
    },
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
st.set_page_config(page_title="Support Triage System", page_icon="🎫", layout="wide")
st.title("🎫 Automated Support Ticket Triage")
st.markdown("Instantly classify incoming customer queries, route them to the right team, and generate a draft response.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("0. Run Mode")
    mode = st.radio(
        "Choose how to test the app:",
        ["Demo Mode (Sample Tickets)", "Live Mode (Custom Ticket & AI)"],
        help="Demo Mode runs pre-loaded support scenarios with zero API cost. Live Mode triages any pasted ticket via Claude.",
    )

    user_key = ""
    if mode == "Live Mode (Custom Ticket & AI)":
        user_key = st.text_input(
            "Anthropic API Key",
            type="password",
            placeholder="sk-ant-...",
            help="Required if no server key is configured in Streamlit Secrets.",
        )

# --- MAIN UI ---
if mode == "Demo Mode (Sample Tickets)":
    st.info(
        "**Portfolio Demo Mode active:** Pre-loaded with 3 realistic customer support scenarios so you can test classification, routing, and draft replies immediately with zero API cost."
    )
    selected_scenario = st.selectbox("Choose a sample incoming ticket:", list(DEMO_TICKETS.keys()))
    ticket_text = st.text_area(
        "Incoming Customer Ticket:",
        value=DEMO_TICKETS[selected_scenario]["ticket"],
        height=130,
        disabled=True,
    )

    if st.button("🚀 Triage & Route Ticket", type="primary"):
        with st.spinner("Analyzing ticket severity and routing..."):
            time.sleep(0.7)
            result = DEMO_TICKETS[selected_scenario]["output"]

        st.success("Ticket successfully triaged!")
        st.markdown(result)
        st.download_button(
            label="📥 Download Triage Report (.md)",
            data=result.encode("utf-8"),
            file_name="ticket_triage_report.md",
            mime="text/markdown",
        )

else:
    st.info(
        "💡 **Example ticket to paste:** 'I was charged twice for my subscription this month and I need a refund immediately! My account is locked and I am losing money.'"
    )
    ticket_text = st.text_area("Paste Incoming Customer Ticket:", height=150)

    if st.button("🚀 Triage & Route Ticket", type="primary"):
        client = get_anthropic_client(user_key)
        if not client:
            st.error("Please enter an Anthropic API key in the sidebar (or switch to Demo Mode).")
        elif not ticket_text.strip():
            st.warning("Please paste a ticket to analyze.")
        else:
            with st.spinner("Analyzing ticket severity and routing..."):
                prompt = f"""
                You are an expert Customer Operations AI. Analyze the following customer support ticket.

                Customer Ticket:
                "{ticket_text}"

                Provide your response in exactly three sections using Markdown formatting:

                ### 🏷️ Classification
                State the Primary Category (e.g., Billing, Technical, Feedback, Login Issue) and the Urgency (Low, Medium, High, Critical).

                ### 🔀 Routing
                State which specific department this should be routed to, and give a 1-sentence reason why.

                ### ✉️ Draft Response
                Write a professional, empathetic first-touch email response addressing the customer's issue. Leave placeholders like [Name] where appropriate.
                """

                try:
                    response = client.messages.create(
                        model="claude-haiku-4-5-20251001",
                        max_tokens=1000,
                        messages=[{"role": "user", "content": prompt}],
                    )

                    result = next((block.text for block in response.content if block.type == "text"), None)

                    if result:
                        st.success("Ticket successfully triaged!")
                        st.markdown(result)
                        st.download_button(
                            label="📥 Download Triage Report (.md)",
                            data=result.encode("utf-8"),
                            file_name="ticket_triage_report.md",
                            mime="text/markdown",
                        )
                    else:
                        st.error("Failed to generate triage report.")

                except Exception as e:
                    st.error(f"API Error: {e}")