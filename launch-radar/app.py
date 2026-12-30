import json, os
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import streamlit as st
from anthropic import Anthropic

DATA = Path(__file__).parent / "data"
st.set_page_config(page_title="Astute GTM & Creator Ops Engine", layout="wide")
st.title("Astute GTM & Creator Ops Engine")
st.caption("GTM workflow prototype built by Lanre Adeoye for Astute")

PROMPT = """You help a GTM associate draft outreach about creator marketing for tech launches
(Astute matches B2B companies with newsletter, podcast, LinkedIn, X and YouTube creators).
Use ONLY the facts below. Never invent metrics, names or events.
Company: {company}
What they do: {what}
Signal: {signal} (announced {date})
Return only JSON with keys: score (integer 1-10 for fit and timing), reason (one sentence),
buyer_role, email (subject line then under 80 words), linkedin (under 280 characters),
call_opener (two spoken sentences ending in a question). No em dashes."""

def draft(client, model, row):
    msg = client.messages.create(model=model, max_tokens=4000, messages=[
        {"role": "user", "content": PROMPT.format(**row)}])
    text = "".join(b.text for b in msg.content if b.type == "text")
    out = json.loads(text[text.find("{"):text.rfind("}") + 1])
    return {k: v.replace("\u2014", ", ") if isinstance(v, str) else v for k, v in out.items()}

with st.sidebar:
    key = st.text_input("Anthropic API key", type="password", help="Only needed to generate new drafts.")
    model = st.text_input("Model", os.getenv("CLAUDE_MODEL", "claude-sonnet-5-6"))

outbound, creators = outbound, creators = st.tabs(["B2B Outbound Tracker", "Creator Deliverable & Payout Tracker"])

with outbound:
    upload = st.file_uploader("Companies CSV (company, what, signal, date, source)", type="csv")
    companies = pd.read_csv(upload or DATA / "companies.csv")
    n = st.slider("Companies to process", 1, len(companies), min(5, len(companies)))
    if st.button("Score and draft", type="primary", disabled=not key):
        client, results, bar = Anthropic(api_key=key), [], st.progress(0.0)
        for i, row in enumerate(companies.head(n).to_dict("records")):
            try:
                results.append({**row, **draft(client, model, row), "approved": False})
            except Exception as e:
                st.warning(f"{row['company']}: could not draft ({e})")
            bar.progress((i + 1) / n)
        if results:
            st.session_state.scored = pd.DataFrame(results).sort_values("score", ascending=False)
    scored = st.session_state.get("scored")
    if scored is None and (DATA / "scored.csv").exists():
        scored = pd.read_csv(DATA / "scored.csv")
    if scored is None:
        st.info("Add an API key in the sidebar, then score the list.")
        st.dataframe(companies, hide_index=True, column_config={"source": st.column_config.LinkColumn()})
    else:
        cols = ["approved", "score", "company", "reason", "buyer_role", "email", "linkedin",
                "call_opener", "source", "what", "signal", "date"]
        edited = st.data_editor(scored[cols], hide_index=True, column_config={
            "source": st.column_config.LinkColumn(),
            "approved": st.column_config.CheckboxColumn()})
        a, b = st.columns(2)
        a.download_button("Download approved", edited[edited.approved].to_csv(index=False), "approved.csv")
        b.download_button("Download all (save as data/scored.csv)", edited.to_csv(index=False), "scored.csv")

with creators:
    st.caption("Sample data. These creators and campaigns are fictional.")
    up = st.file_uploader("Roster CSV", type="csv", key="roster")
    df = pd.read_csv(up or DATA / "creators.csv")
    today = date.today()
    if "due_in_days" in df:
        df["due_date"] = [today + timedelta(days=int(d)) for d in df.due_in_days]
    df["due_date"] = pd.to_datetime(df.due_date).dt.date

    def flag(r):
        if r.status == "live":
            return "Payout due" if r.paid == "no" else "Done"
        if r.due_date < today:
            return "Late"
        if (r.due_date - today).days <= 3 and r.status != "draft approved":
            return "At risk"
        return "On track"

    df["flag"] = df.apply(flag, axis=1)
    st.dataframe(df[["flag", "creator", "channel", "deliverable", "due_date", "status", "rate_gbp"]], hide_index=True)
    st.metric("Payouts due", f"\u00a3{df.loc[df.flag == 'Payout due', 'rate_gbp'].sum():,.0f}")
    st.subheader("Today's actions")
    for r in df[df.flag.isin(["Late", "At risk", "Payout due"])].itertuples():
        if r.flag == "Payout due":
            st.write(f"Pay {r.creator} \u00a3{r.rate_gbp:,.0f} for the {r.deliverable}.")
            continue
        ask = ("can you send me a new go-live date today?" if r.flag == "Late"
               else "are you on track, and is anything blocking you?")
        st.write(f"**{r.flag}: {r.creator}**")
        st.code(f"Hi {r.creator.split()[0]}, your {r.deliverable} is due {r.due_date:%d %b}. "
                f"Just checking in: {ask}", language=None, wrap_lines=True)
