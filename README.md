# RELAY

**Real-World Intelligence & Action Network**

RELAY turns scattered operational reports into connected, evidence-backed work. It helps a campus team understand what is happening across locations, identify reports that may share a cause, coordinate a response, and verify the outcome.

> From isolated reports to coordinated action.

## What makes RELAY different

A conventional ticketing queue treats every report separately. RELAY keeps each original report intact while suggesting possible relationships, showing the reasons behind those suggestions, and giving people a workflow to investigate, coordinate, and verify. A suggested connection is a lead—not proof of a common cause.

## Current build

This is an active hackathon prototype. The repository currently contains:

- FastAPI backend with SQLite local persistence.
- Report intake, listing, detail, status transitions, and audit history.
- A transparent lexical similarity baseline for related-report suggestions.
- SENTINEL v0 investigation briefs with explicit evidence signals, limitations, and non-probabilistic scoring.
- Human-reviewed relationship decisions with required rationale; original reports remain separate.
- An evidence-gated verification API that prevents the generic status route from marking work verified without a structured evidence note.
- React + TypeScript field-operations desk with a work-stage board, data-derived site register, intake queue, case record and cross-case coordination register.
- Standalone public report intake at /report, separated from the staff operations desk and without exposing internal case listings.
- Work-order queue with status, owner-text and overdue filters, parent-case context, and direct case navigation.
- Product, architecture, security, and staged roadmap documents.

Implemented in the prototype: environment-configured bearer-token staff authentication with server-side roles, actor-attributed work-order and relationship audit events, and a cross-case coordination register. Remaining: managed user accounts, token expiry/MFA, malware-scanned evidence storage and retention controls, real maps, rate limiting, production deployment, and a measured real-world AI benchmark suite. Work-order assignees are currently free-text labels, not authenticated staff accounts. Staff authentication uses static environment-configured tokens rather than a user directory; development mode has a documented demo administrator. Work-order completion does not close or verify the parent report. Verification currently records a structured evidence description only; it does not independently validate an uploaded artefact. Production mode supports verifier-role authentication; development mode uses a documented demo administrator. Do not use this prototype for emergency response or unattended operations. Public report submission is unauthenticated and is not protected by rate limiting; production deployment is not yet safe.

## Run locally

A PowerShell helper is provided for Windows:

    .\\relay.ps1 setup
    .\\relay.ps1 api

In a second PowerShell window:

    .\\relay.ps1 web

To load synthetic records into an empty local database:

    .\\relay.ps1 seed

To run all local checks:

    .\\relay.ps1 test

Manual setup is also available below.

### API (PowerShell)

    cd backend
    py -m venv .venv
    .\\.venv\\Scripts\\Activate.ps1
    python -m pip install -r requirements.txt
    $env:RELAY_DB_PATH = "$PWD\\relay-dev.sqlite3"
    python -m uvicorn app.main:app --reload

API: http://127.0.0.1:8000 · Docs: http://127.0.0.1:8000/docs

### Web (second PowerShell window)

    cd web
    npm install
    npm run dev

Open the local URL printed by Vite (normally http://localhost:5173). The UI uses clearly labelled sample records if the API is offline. Report submission requires the API.

### Tests

    cd backend
    python -m pytest -q

### Production build check

    cd web
    npm run build

## Product principles

- Evidence before certainty.
- Preserve original reports; never silently merge duplicates.
- Human approval for consequential actions.
- Resolution requires credible verification.
- No major feature is complete without reproducible tests.

## Repository guide

- [Interface direction](docs/INTERFACE-DIRECTION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Product brief](docs/PRODUCT.md)
- [Security baseline](docs/SECURITY.md)
- [SENTINEL investigation protocol](docs/SENTINEL.md)
- [Roadmap](docs/ROADMAP.md)
- [API setup](backend/README.md)

## Competition integrity

The project is being developed for Syntax Hacks during its build window. Keep the commit history intact and document meaningful new work for any later event with different submission rules.
