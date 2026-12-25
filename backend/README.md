# RELAY API

Python 3.11+ recommended.

PowerShell setup:

    cd backend
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    $env:RELAY_DB_PATH = "$PWD\relay-dev.sqlite3"
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/docs for the API reference.

Run tests with:

    python -m pytest -q

**Security warning:** status endpoints currently use a demo operator identity and are not authenticated. Do not expose this API publicly until authentication, role enforcement, rate limiting, and deployment hardening are implemented.
