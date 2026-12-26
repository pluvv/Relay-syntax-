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

## Demo data

In a separate PowerShell window, with the same RELAY_DB_PATH environment variable:

    python -m scripts.seed_demo

The script only seeds an empty database and labels every sample as synthetic.

## Tests

    python -m pytest -q

## Synthetic relationship benchmark

    python -m benchmarks.run_relationship_benchmark

The benchmark uses a tiny, hand-labelled synthetic dataset to exercise the lexical baseline. Its metrics are a plumbing check, not evidence of real-world performance. Expand and independently label the dataset before making accuracy claims.

**Security warning:** status endpoints currently use a demo operator identity and are not authenticated. Do not expose this API publicly until authentication, role enforcement, rate limiting, and deployment hardening are implemented.

## Investigation and review endpoints

- `GET /api/reports/{report_id}/related` returns lexical similarity candidates.
- `GET /api/reports/{report_id}/investigation` returns SENTINEL v0 signals, evidence notes, limitations, and a heuristic score that is explicitly not a probability.
- `POST /api/reports/{report_id}/relationships/{candidate_id}/review` records a human decision (`related` or `not_related`) with a required rationale. Original reports remain separate.
- `GET /api/reports/{report_id}/relationships` returns review decisions involving that report.
- `POST /api/reports/{report_id}/verify` records a verification evidence description and advances work awaiting verification to verified. The generic status endpoint cannot bypass this gate.

These endpoints currently use a demo operator identity. The verification endpoint stores an evidence description, not an uploaded or independently authenticated artefact. Human relationship review is auditable but not role-protected yet. Do not expose the prototype publicly.


## Work-order coordination

- `POST /api/reports/{report_id}/work-orders` creates an action against an existing report.
- `GET /api/reports/{report_id}/work-orders` lists actions for a report.
- `GET /api/work-orders` lists all actions and supports `status`, `assignee` (case-insensitive substring), and `overdue=true` filters. Queue items include parent report title and location.
- `GET /api/work-orders/{order_id}` retrieves one action.
- `PATCH /api/work-orders/{order_id}` updates its title, instructions, free-text assignee, or due date.
- `POST /api/work-orders/{order_id}/status` records a controlled status transition with a required note.

Work-order events are written to the parent report's audit history. Allowed progression is open → in progress → completed, with an in-progress task also able to become blocked and later resume. Terminal completed/cancelled tasks cannot be silently reopened. Completing an action does not verify its parent report.

Assignees are currently free-text labels, not authenticated users. The API uses a demo operator identity and must not be exposed publicly.
