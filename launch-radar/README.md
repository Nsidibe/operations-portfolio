# Launch Radar

Turns funding signals into ranked outreach drafts, and flags creator campaigns that need chasing.

## Run
    pip install -r requirements.txt
    streamlit run app.py

Paste your Anthropic API key in the sidebar. It is not saved.

## Publish
1. Run the list, edit the drafts, download all, save as `data/scored.csv`.
2. Push this folder to GitHub.
3. Deploy `app.py` on Streamlit Community Cloud. Visitors see the saved drafts without a key.

## Limits
- Company data was taken from presspool.ai's 6 to 12 December 2026 funding list. Open each source before use.
- Creator data is fictional.
- Nothing is sent. Do not send drafts in Astute's name without permission.
