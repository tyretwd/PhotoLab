# PhotoLab 1.1.0 — free AI setup

1. Sign in at https://aistudio.google.com/apikey and create an API key in a project on the **Free** tier. Check https://aistudio.google.com/rate-limit and https://aistudio.google.com/usage. Do not attach paid billing, add credit or upgrade. Free eligibility and actual limits vary. Confirm your selected model has free access.
2. Open your existing GitHub PhotoLab repository. Use Add file → Upload files, and upload `app.py`, `brand.py`, `ai_coach.py`, `ai_workspace.py`, `requirements.txt`, `README.md`, `AI_SETUP.md` from this release. If upgrading from earlier than 1.0.0, also upload `engine.py`, `colorlab.py`, `wheel.py`, `coach.py`, `launch.command` and the theme `.streamlit/config.toml`. Commit to the deployed branch (usually main). Never upload a real key or .venv. Optionally add the included `.gitignore`.
3. Open https://share.streamlit.io/, choose your existing app → Settings → Secrets. Add these top-level entries (replace placeholders, preserve unrelated existing secrets):

```toml
GEMINI_API_KEY = "PASTE_YOUR_OWN_KEY"
AI_ACCESS_CODE = "REPLACE_WITH_A_LONG_PRIVATE_CODE"
AI_DAILY_LIMIT = 30
AI_MINUTE_LIMIT = 4
```

Choose a unique code at least 12 characters long, preferably 20+ random characters; do not publish it. Save. Streamlit rebuilds after GitHub commits; reboot if needed. Your URL and entrypoint app.py stay the same.
4. Open your site, upload a JPEG, pick your editor and style, select AI coach, enter the private access code, consent to Google processing, and click Analyze photograph. Try the Economy model if eligible. Follow-ups need a critique with matching settings; they are text-only by default. Match a reference and Review an edit accept a second JPEG. Download results as Markdown.
5. The default limits are **app-defined guardrails, not Google's quotas**. Check your free project limits for both models before raising them; use a combined conservative cap and do not exceed provider limits. The app counts attempts (including failed calls), shares the cap across sessions in one process, caches matching successful requests in your session only, and never automatically retries or switches models. Restarts reset the app counter; Google's limits are authoritative. Limits are not billing enforcement: stay on an unbilled free-tier project. On a 429, wait for the relevant minute or daily limit to reset; daily quota resets midnight Pacific. No paid model or tool is invoked. 403 can mean free-tier eligibility/verification; do not enable billing to resolve it. If a model isn't available, use the other only if its free allowance is confirmed, or continue with standard analysis.
6. For public deployment, preferably make the Streamlit app private (Settings → Sharing) or keep the AI access code secret. Standard tools can remain public; the passcode is a lightweight access gate, not a full authentication system. Uploaded images are processed on the Streamlit host. Only explicit AI actions send resized sRGB JPEG(s) and limited technical metadata/notes to Gemini; original RAW, filename and GPS EXIF are omitted. Google may use free-tier inputs/outputs to improve products. Do not upload sensitive or confidential photos. Cache is session-only and clears on session loss; the process quota counter contains no photo data.

## Troubleshooting
- Missing AI tab: confirm app.py and both AI Python files were committed to the branch Streamlit deploys.
- Missing configuration: confirm the exact secret names and the 12-character minimum.
- 401/403: check the key, project eligibility and access. Do not paste the key into support chats.
- 404: model availability or endpoint may have changed; verify the model in AI Studio.
- 429: actual Google quota/rate limit, or temporary overload; app pauses new calls briefly and offers standard tools. No automatic retries.
- 5xx/network: provider outage or network problem. Try later, not repeatedly.
- DNG memory issue: export a JPEG or use local version for technical tools. Gemini sees the rendered preview, not RAW sensor data.

## Local testing
`python -m unittest test_ai_coach.py` tests the API payload, privacy fields, caching keys and quota behavior with mocked HTTP. No API key is required. Live calls and macOS/Streamlit deployment are not tested by these unit tests.
