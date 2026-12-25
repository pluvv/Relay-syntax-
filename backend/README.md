# RELAY API

Python 3.11+ recommended.

## PowerShell setup

    cd backend
    py -m venv .venv
    .\\.venv\\Scripts\\Activate.ps1
    python -m pip install -r requirements.txt
    $env:RELAY_DB_PATH = "$PWD\\relay-dev.sqlite3"
    python -m uvicorn app.main:app --reload

Open http://127.0.0.1:8000/docs for the API reference.

## Tests

    python -m pytest -q

## Synthetic relationship benchmark

    python -m benchmarks.run_relationship_benchmark

The benchmark uses a tiny, hand-labelled synthetic dataset to exercise the lexical baseline. Its metrics are a plumbing check, not evidence of real-world performance. Expand and independently label the dataset before making accuracy claims.

**Security warning:** status endpoints currently use a demo operator identity and are not authenticated. Do not expose this API publicly until authentication, role enforcement, rate limiting, and deployment hardening are implemented.
