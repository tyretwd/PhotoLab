#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if ! .venv/bin/python -c 'import streamlit, numpy, cv2, PIL, rawpy' >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r requirements.txt
fi
export STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
printf '\nOpen http://127.0.0.1:8501 in your browser after startup.\n\n'
exec .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --server.maxUploadSize 250
