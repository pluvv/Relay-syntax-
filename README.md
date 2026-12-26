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
- A transparent lexical similarity baseline for related-report suggestions, evaluated against 41 synthetic pairs including hard negatives (not real-world validation).
- SENTINEL v0 investigation briefs with explicit evidence signals, limitations, and non-probabilistic scoring.
- Human-reviewed relationship decisions with required rationale; original reports remain separate.
- An evidence-gated verification API that prevents the generic status route from marking work verified without a structured evidence note.
- React + TypeScript interface with a dedicated command-centre home screen, original electric-blue/gold SENTINEL presence that stays still at rest and animates only during interactions, responsive layout, and an accessible pop-up module navigator.
- SENTINEL-branded command console with deterministic navigation, quick actions, browser speech output (enabled by default) and optional microphone command input where supported. Speech uses the browser's installed voice and cannot guarantee a particular voice identity. This is not generative conversation: SENTINEL's investigation leads remain explainable, bounded and human-reviewed; the console does not invent findings or take consequential actions.\n- Separate field-operations desk with a work-stage board, data-derived site register, intake queue, case record and cross-case coordination register; the existing operational workflows remain available from the command-centre navigation.
- Standalone public report intake at /report, separated from the staff operations desk and without exposing internal case listings.
- Work-order queue with lifecycle, owner-text and overdue filters, parent-case context, and direct case navigation; staff-linked assignments, workload summaries and coordinator-only workload-aware assignment suggestions with human approval.
- Staff-authenticated operations-attention API for stale active reports and overdue work orders, with clear non-SLA semantics.
- Coordinator-only CSV case-register export with status filtering, minimal fields and spreadsheet-formula neutralisation.
- Multi-case OpenStreetMap overview with selectable pins, keyboard-operable case markers and strict use of recorded coordinates only.
- Optional timezone-aware expiry for environment-configured staff tokens; expired credentials are rejected.
- Product, architecture, security, and staged roadmap documents.

Implemented in the prototype: environment-configured bearer-token staff roles, actor-attributed audit events, cross-case work-order coordination, a separate public intake page, and private JPEG/PNG/PDF evidence uploads (8 MB per file) with staff-authenticated downloads, SHA-256 metadata, optional links to verification decisions, and manifest-based evidence archive backup/restore to a new directory. Coordinators can record GPS/official-geocode coordinates with source notes; the map only plots records with explicitly recorded coordinates. A Haversine proximity endpoint surfaces nearby mapped report pairs for human review, never as proof of a common cause. New work orders can be assigned to stable IDs from an environment-derived staff directory; the operations desk shows active, blocked, overdue and unassigned workload. Assignment hand-offs create private in-app notifications for recipients. Remaining: database-managed accounts, central token revocation and MFA, malware scanning, encrypted object storage, retention, coordinated database/evidence restore drills, independently validated geographic data and spatial clustering, advanced bot mitigation, production deployment, and independent real-world validation of the investigation benchmark. Development mode uses a documented demo administrator; production mode requires configured staff tokens. A SHA-256 digest supports integrity comparison, not proof of authenticity. Work-order completion does not close or verify its parent report. Do not use this prototype for emergency response or unattended operations. Public report submission is unauthenticated and protected by a basic SQLite-backed fixed-window rate limit; this is not bot detection or a WAF. Production deployment is not yet safe.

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

To run Chromium browser end-to-end checks (installs Chromium on first use):

    .\\relay.ps1 e2e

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
- [Deployment readiness checklist](docs/DEPLOYMENT-CHECKLIST.md)
- [Local demo and verification runbook](docs/DEMO-RUNBOOK.md)
- [Three-minute hackathon demo script](docs/DEMO-SCRIPT.md)
- [SENTINEL investigation protocol](docs/SENTINEL.md)
- [Roadmap](docs/ROADMAP.md)
- [API setup](backend/README.md)

## Competition integrity

The project is being developed for Syntax Hacks during its build window. Keep the commit history intact and document meaningful new work for any later event with different submission rules.


## SENTINEL conversation

The command centre distinguishes navigation requests from free-form questions. Navigation remains local and deterministic. Other messages are sent to the authenticated `POST /api/sentinel/chat` backend, which calls a configurable OpenAI-compatible Chat Completions provider. The provider key stays on the API host; it is never sent to the browser or committed to this repository.

Configure `SENTINEL_AI_API_KEY`, `SENTINEL_AI_BASE_URL` (HTTPS), and `SENTINEL_AI_MODEL` on the backend host. The default model identifier is `gpt-4.1-mini`; change it to a model supported by your provider. Set `VITE_RELAY_API` as a GitHub Actions repository variable to the public HTTPS base URL of the separately hosted API, then redeploy Pages. Add the Pages origin to `RELAY_CORS_ORIGINS` on the API host. GitHub Pages only serves the static frontend; it does not run FastAPI or keep provider secrets.

The chat endpoint requires an authenticated RELAY staff bearer token, limits history size and per-staff request rate, does not expose provider error bodies, and has no model tools or write permissions. The model receives only the conversation supplied in that request; it is not given report records, evidence, staff data or operational tools. Conversation history is held in the current browser view and is not persisted by RELAY. AI output is advisory and must be checked against operational records. Do not use the prototype for emergency dispatch or autonomous decisions.
