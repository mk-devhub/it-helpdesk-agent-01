#!/usr/bin/env bash
set -e

echo "=== Acme Corp Synthetic IT Helpdesk & Access Concierge ==="

# Initialize Virtualenv if not present
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
else
    source .venv/bin/activate
fi

# Seed synthetic database
echo "Initializing synthetic SQLite database..."
PYTHONPATH=. python mcp_tools/synthetic_db.py

# Run verification tests
echo "Running Golden Dataset Automated Evals..."
PYTHONPATH=. pytest -v evals/test_agent_evals.py

# Start Server
echo "Starting FastAPI server on port 8080..."
PYTHONPATH=. uvicorn server.main:app --host 0.0.0.0 --port 8080 --reload
