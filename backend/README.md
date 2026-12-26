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

The script only seeds an empty database, creates five explicitly synthetic campus reports plus two sample work orders, and labels all records as synthetic.

## Tests

    python -m pytest -q

## Synthetic relationship benchmark

    python -m benchmarks.run_relationship_benchmark

The benchmark uses a tiny, hand-labelled synthetic dataset to exercise the lexical baseline. Its metrics are a plumbing check, not evidence of real-world performance. Expand and independently label the dataset before making accuracy claims.

## Staff authentication and roles

The API supports environment-configured bearer tokens. Configure tokens before using production mode; never commit them.

PowerShell example (creates one coordinator token in the current shell):

    $token = py -c "import secrets; print(secrets.token_urlsafe(32))"
    $env:RELAY_STAFF_TOKENS = "{`"$token`":{`"actor`":`"Demo Coordinator`",`"role`":`"coordinator`"}}"
    $env:RELAY_ENV = "production"

Start the API in that same PowerShell window. In the web operations header, paste the generated token and choose CONNECT. The browser stores it in localStorage; SIGN OUT clears it from that browser.

RELAY_STAFF_TOKENS is a JSON object mapping each opaque token (32–256 characters) to an actor and one role: admin, coordinator, operator, verifier, or viewer. Multiple staff tokens can be configured. Each profile may include an optional `expires_at` ISO-8601 timestamp; it must include an explicit timezone, for example `2027-01-01T00:00:00Z`. Expired tokens are rejected and omitted from the staff directory. Tokens without `expires_at` remain valid until removed from configuration. Remove a token from the environment configuration and restart the API to revoke it. Use a secret manager and HTTPS in a real deployment.

When RELAY_ENV=production, staff endpoints fail closed if no token configuration exists. In development, a demo administrator is used if no tokens are configured. Public report creation remains unauthenticated and is protected by the SQLite-backed rate limit documented below.

Role boundaries:
- viewer: read cases, work orders and audit history.
- operator: read, progress reports and manage work orders.
- coordinator: operator capabilities plus relationship decisions and verification.
- verifier: read records and record evidence-gated verification.
- admin: all staff capabilities.

This prototype has an environment-derived staff directory, but not database-managed user accounts, password login, mandatory token expiry, MFA or a central session revocation service. Optional token expiry is checked on each authenticated request. Do not expose it publicly without HTTPS, secret management, rate limiting, monitoring, backup/recovery and security review.

## Case register export

- `GET /api/exports/reports.csv` downloads a coordinator/admin-only case register.
- Optional `status` query parameter filters by a known report lifecycle status.
- Export fields are intentionally limited to identifiers, title, category, location, status, timestamps and explicitly recorded coordinates. Report descriptions, evidence content and audit details are excluded.
- Untrusted text cells beginning with spreadsheet formula characters are neutralised. The response is marked as an attachment and uses no-store caching.

Treat exported files as sensitive operational data. Store and share them only through approved channels.

## Investigation and review endpoints

- `GET /api/reports/{report_id}/related` returns lexical similarity candidates.
- `GET /api/reports/{report_id}/investigation` returns SENTINEL v0 signals, evidence notes, limitations, and a heuristic score that is explicitly not a probability.
- `POST /api/reports/{report_id}/relationships/{candidate_id}/review` records a human decision (`related` or `not_related`) with a required rationale. Original reports remain separate.
- `GET /api/reports/{report_id}/relationships` returns review decisions involving that report.
- `GET /api/reports/{report_id}/evidence` lists private evidence metadata.
- `POST /api/reports/{report_id}/evidence` accepts JPEG, PNG or PDF files up to 8 MB, checks declared media type against a file signature, stores files outside the public web root, and records uploader, size and SHA-256 in the audit history.
- `GET /api/evidence/{evidence_id}/download` streams an attachment only to an authenticated staff role, after checking the stored SHA-256 digest.
- `POST /api/reports/{report_id}/verify` records a verification description and optional evidence IDs. Photo-reference verification requires a linked image; document-reference verification requires a linked PDF. The generic status endpoint cannot bypass this gate.

In development without configured staff tokens, endpoints use a demo administrator identity. In production mode with staff tokens configured, the API enforces role checks and records the configured actor. Uploaded files are stored privately on the API host and linked to the report by metadata and SHA-256. A hash supports integrity comparison, not authenticity. The prototype does not perform malware scanning, OCR, content moderation, cloud replication, retention enforcement or backup automation; secure those before real deployment. Do not expose the prototype publicly without the remaining deployment controls.


## Work-order coordination

- `POST /api/reports/{report_id}/work-orders` creates an action against an existing report.
- `GET /api/reports/{report_id}/work-orders` lists actions for a report.
- `GET /api/work-orders` lists all actions and supports `status`, `assignee` (case-insensitive substring), and `overdue=true` filters. Queue items include parent report title and location.
- `GET /api/work-orders/{order_id}` retrieves one action.
- `PATCH /api/work-orders/{order_id}` updates its title, instructions, free-text assignee, or due date.
- `POST /api/work-orders/{order_id}/status` records a controlled status transition with a required note.

Work-order events are written to the parent report's audit history. Allowed progression is open → in progress → completed, with an in-progress task also able to become blocked and later resume. Terminal completed/cancelled tasks cannot be silently reopened. Completing an action does not verify its parent report.

New work orders can be assigned to configured staff identities using assignee_id. Legacy free-text labels remain supported but are not authenticated assignments. In production mode, API actions are protected by configured staff roles; in development mode without tokens, the demo administrator is enabled. Public intake has a basic SQLite-backed fixed-window rate limit; this is not bot detection or a WAF.


## Public intake abuse protection

Unauthenticated report creation uses a SQLite-backed fixed-window quota keyed by an HMAC of the direct network peer address. Defaults are 5 submissions per 60-second window per peer. Rejected requests receive HTTP 429 and a `Retry-After` header. Configure `RELAY_PUBLIC_RATE_LIMIT_MAX_REQUESTS` and `RELAY_PUBLIC_RATE_LIMIT_WINDOW_SECONDS` (window 1–86400 seconds; limit 1–1000).

Set `RELAY_PUBLIC_RATE_LIMIT_SECRET` to a long random secret in every production environment. Production mode refuses public submissions if it is missing. Do not use raw IP addresses as database keys. The API intentionally ignores arbitrary `X-Forwarded-For` headers; if deployed behind a reverse proxy, configure trusted-proxy handling at the deployment layer before relying on per-client limits. The quota is shared across API workers using the same SQLite database, but a distributed deployment with separate databases needs a shared rate-limit service. This is a basic abuse barrier, not bot detection, CAPTCHA, content moderation or a substitute for WAF/monitoring.


## Staff directory and assignment identities

Each configured bearer-token profile may include a stable `staff_id`. If omitted, RELAY derives a slug from the actor label for backwards compatibility. IDs must be unique. `GET /api/staff` returns configured staff identities and assignability without exposing tokens. Only active configured admin, coordinator and operator identities may receive work orders; viewer and verifier roles are not operational assignees. Create or update work orders with `assignee_id`; the display label is resolved server-side. Legacy free-text assignees remain accepted for backwards compatibility and are not authenticated identities.

`GET /api/staff/workload` reports active, blocked and overdue assigned work per configured identity, plus active unassigned work and legacy free-text-labelled work as separate counts. It is descriptive workload visibility, not an automatic performance score or assignment algorithm. The directory is environment-configured rather than database-managed: add or remove a token profile and restart the API. This does not add password login, MFA, token expiry or per-user revocation.


## In-app assignment notifications

When an operator, coordinator or admin assigns a work order to another configured staff member, RELAY creates a recipient-scoped in-app notification. Reassigning an existing work order notifies both the new recipient and the previous authenticated assignee. When work is blocked or marked complete, configured coordinators and admins (other than the acting user) receive a hand-off notification. A staff member can read only their own inbox; attempts to access another person's notification return 404. Notifications can be listed with `GET /api/notifications`, filtered to unread items with `?unread_only=true`, and marked read with `PATCH /api/notifications/{notification_id}/read`. The operations desk displays the signed-in staff member's latest assignment notifications. This is an in-app inbox only: no email, SMS, browser push or guaranteed real-time delivery is provided.


## Operations attention feed

`GET /api/operations/attention` returns a staff-authenticated summary of report status counts, active reports not updated within a configurable window, and overdue active work orders with parent report and location context. The `stale_after_hours` query parameter defaults to 72 and accepts 1–720. Staleness is measured from the report's last update; overdue work is measured against its due timestamp. Completed and cancelled work orders are excluded. These are queue-attention signals, not contractual SLA breaches, causal findings or staff performance ratings. The endpoint is a backend feed; the operations desk still needs a dedicated visual treatment for these signals.


## Browser origin policy (CORS)

Development defaults to the local Vite origins `http://localhost:5173` and `http://127.0.0.1:5173`. Production defaults to no allowed browser origins until `RELAY_CORS_ORIGINS` is explicitly configured as a comma-separated list of exact HTTPS origins, for example `https://relay.example.org,https://ops.example.org`. Wildcards, paths and non-HTTPS production origins are rejected. CORS is a browser boundary, not authentication; staff endpoints still require valid bearer tokens.


## API hardening and SQLite concurrency

API responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, a restrictive referrer policy and a permissions policy disabling camera/microphone access. API responses are marked `Cache-Control: no-store` and `Pragma: no-cache`. Production responses add HSTS; only enable production mode when the service is reached through HTTPS (including a correctly configured TLS-terminating reverse proxy).

SQLite uses WAL journaling and a 15-second busy timeout to improve behaviour under concurrent reads and writes. This is still a single-node SQLite deployment pattern, not a substitute for a managed multi-node database. Backups must account for SQLite WAL state; use SQLite's online backup mechanism or a coordinated checkpoint/backup process rather than copying only the main database file while it is live.

Configured staff bearer tokens must be 32–256 characters with no whitespace. Display actor labels are limited to 80 characters. Use cryptographically random tokens, one per person, and rotate them by replacing the environment configuration. Set an explicit timezone-aware `expires_at` on every profile as an operational policy; expiry is optional in the current prototype. There is no MFA, self-service revocation or central account lifecycle.


## Consistent database backup

From the `backend` directory, run:

```powershell
py -m scripts.backup_db --output .\\backups\\relay-manual.sqlite3
```

The utility uses SQLite's online backup API, checks the resulting database integrity, and refuses to overwrite an existing file. If `--source` is omitted it uses `RELAY_DB_PATH` (or `relay-local.sqlite3`). The utility backs up the database only; it does not include files in `RELAY_EVIDENCE_DIR`. Back up that private evidence directory separately using an approved secure backup process. Test restoration regularly before relying on backups.

To restore a backup into a **new** database file without overwriting an existing file:

```powershell
py -m scripts.restore_db --source .\\backups\\relay-manual.sqlite3 --output .\\relay-restored.sqlite3
```

This checks the restored database integrity. It deliberately does not replace the active database automatically. Validate the restored reports and separately restore the matching evidence directory before changing `RELAY_DB_PATH`.


## Private evidence backup and restore

Create a SHA-256-verified archive of the evidence files referenced by the configured database:

```powershell
py -m scripts.evidence_backup backup --output .\\backups\\relay-evidence.zip
```

Restore the archive into a **new, empty** directory:

```powershell
py -m scripts.evidence_backup restore --archive .\\backups\\relay-evidence.zip --output-dir .\\relay-evidence-restored
```

The archive manifest is built from the database's evidence records. Backup checks every source file against its recorded size and SHA-256. Restore validates the archive manifest, exact file set, size and SHA-256 before making the new directory visible. Existing destinations are never intentionally overwritten. Keep the database and evidence backups from the same coordinated backup point; the evidence archive does not contain report metadata. Store both backups encrypted and separately from the live service. Test the complete restore procedure before relying on it.


The coordinator-only `GET /api/work-orders/{order_id}/assignment-suggestions` endpoint ranks eligible staff by active, blocked and overdue assignments. It does not assign work. The response explicitly requires a coordinator to confirm skills, availability and location before manually assigning the work order.


## SENTINEL conversational API

The optional conversational layer uses an OpenAI-compatible Chat Completions endpoint. Configure these values in the API process or hosting secret manager:

- `SENTINEL_AI_API_KEY`: provider secret; required to enable replies.
- `SENTINEL_AI_BASE_URL`: HTTPS provider API base URL, default `https://api.openai.com/v1`.
- `SENTINEL_AI_MODEL`: provider model identifier, default `gpt-4.1-mini`.

Never put the provider key in the frontend, GitHub repository, Pages variables, or a public issue. Keep it only in the backend host's secret manager. `GET /api/sentinel/status` reports availability and model name without exposing credentials. `POST /api/sentinel/chat` requires a valid RELAY staff bearer token and accepts a bounded conversation history. The service has a per-process 12-message/minute limit per staff identity. This in-memory limit is a basic abuse control and is not shared across multiple API instances.

The model has no function tools and cannot read private case data or mutate RELAY records. It is instructed to distinguish observations, evidence and hypotheses and to leave consequential decisions to staff. Responses are generated externally by the configured provider and should be treated as advisory, not verified facts. The service does not persist chat history. Configure `RELAY_CORS_ORIGINS` to include the exact HTTPS origin of the deployed frontend.
