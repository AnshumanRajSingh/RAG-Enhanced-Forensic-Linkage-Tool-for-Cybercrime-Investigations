# RAG-Enhanced Forensic Linkage Tool for Cybercrime Investigations

A lightweight, portable **Smart Offline Mode** forensic dashboard built with Streamlit, Pandas, and FPDF2. No local LLM servers (like Ollama), Neo4j, or Qdrant instances are required to run it.

## Tech Stack
- **UI:** Streamlit (`streamlit>=1.32.0`)
- **Data Processing:** Pandas (`pandas>=2.0.0`)
- **PDF Reporting:** FPDF2 (`fpdf2>=2.7.0`)

## Quick Start (From Scratch)

Make sure **Git** and **Python 3** are installed, then run:

```bash
# 1. Clone the repository
git clone [https://github.com/AnshumanRajSingh/RAG-Enhanced-Forensic-Linkage-Tool-for-Cybercrime-Investigations.git](https://github.com/AnshumanRajSingh/RAG-Enhanced-Forensic-Linkage-Tool-for-Cybercrime-Investigations.git)

# 2. Enter the project folder
cd RAG-Enhanced-Forensic-Linkage-Tool-for-Cybercrime-Investigations

# 3. Install lightweight dependencies
pip install -r requirements.txt

# 4. Run the dashboard
python -m streamlit run src/dashboard_app.py

The dashboard will open automatically in your browser (usually at http://localhost:8501).

(Optional) If you prefer a virtual environment, run python -m venv venv and activate it (venv\Scripts\activate on Windows or source venv/bin/activate on macOS/Linux) before Step 3.

Sample Evidence
The sample_evidence/ folder includes ready-to-test files:

crypto_ledger_dump.csv

seized_telegram_chat.txt

ssh_auth_server.log

Updating & Troubleshooting
Pull latest changes: git pull origin main

Windows command not found: If pip or python isn't recognized, try python -m pip install -r requirements.txt or py -m streamlit run src/dashboard_app.py.