# RELAY local demo runbook

This is a repeatable local demonstration using synthetic campus data. Do not use real personal or sensitive data.

## 1. Install

From PowerShell:

    git clone https://github.com/pluvv/Relay-syntax-.git C:\RELAY
    cd C:\RELAY
    .\relay.ps1 setup

## 2. Seed synthetic records

Run before starting the API:

    .\relay.ps1 seed

This creates five synthetic reports and two work orders in an empty local SQLite database. The seed command refuses to add duplicates if reports already exist.

## 3. Start the API and web app

PowerShell window 1:

    cd C:\RELAY
    .\relay.ps1 api

PowerShell window 2:

    cd C:\RELAY
    .\relay.ps1 web

Open http://localhost:5173. The default screen is the RELAY command centre. Its animated core is an interface presence, not a live voice or AI service. The text console currently routes a small set of navigation commands; for example, enter “show me the map” to open geographic intelligence. The Explore pop-up provides direct access to the other modules. In local development with no configured staff tokens, RELAY uses a demo administrator. Open http://localhost:5173/report to test public intake. API documentation is at http://127.0.0.1:8000/docs.

## 4. Demonstration sequence

1. From the command centre, open the operations desk using **Enter operations** or **Explore → Operations desk**. Inspect the five synthetic reports. The **Command centre** return control takes you back to the home screen.
2. Select the two north-block reports. Review related-report suggestions and SENTINEL signals; explain that these are leads, not proof of a shared cause.
3. Inspect the seeded work orders in the coordination queue. Start one, block it, resume it, and complete it. Completing a work order does not verify the parent report.
4. Review the operational attention panel. It separates reports that have not been updated within the selected inactivity window from work orders past their due timestamps. These are triage signals, not contractual SLA breaches or staff performance scores.
5. Create a synthetic report from /report. Return to the command centre, enter the operations desk and refresh to see the new record.
6. Select a report and record a GPS coordinate with a source note and optional accuracy. The geographic register should show it; open the case map and confirm the pin. Do not use guessed coordinates.
7. Move a report through review, acceptance and in-progress stages until it awaits verification.
8. Attach a synthetic JPEG, PNG or PDF (maximum 8 MB) in the case evidence register. The file is stored outside the public web root. Downloads require staff authentication.
9. For photo-reference verification, select an attached image. For document-reference verification, select an attached PDF. Enter written findings and submit verification. Inspect the audit history for the actor and evidence reference.
10. Try verification without selecting the required matching attachment; the API should reject it.
11. As the coordinator, open an active work order and choose **Suggest an owner**. Review active, blocked and overdue counts, then manually assign only after checking skills, availability and location. The suggestion is not an automatic assignment.
12. Create a database backup and a separate evidence archive using the commands in `backend/README.md`; restore each to new paths and verify the restored files before changing any live configuration.

## 5. Test configured staff identities and notifications

For this smoke test, generate two separate tokens and assign stable IDs:

    $coordinator = py -c "import secrets; print(secrets.token_urlsafe(32))"
    $operator = py -c "import secrets; print(secrets.token_urlsafe(32))"
    $expiry = (Get-Date).ToUniversalTime().AddHours(8).ToString("yyyy-MM-ddTHH:mm:ssZ")
    $env:RELAY_STAFF_TOKENS = "{`"$coordinator`":{`"staff_id`":`"coord-01`",`"actor`":`"Demo Coordinator`",`"role`":`"coordinator`",`"expires_at`":`"$expiry`"},`"$operator`":{`"staff_id`":`"ops-01`",`"actor`":`"Demo Operator`",`"role`":`"operator`",`"expires_at`":`"$expiry`"}}"
    $env:RELAY_ENV = "production"
    $env:RELAY_PUBLIC_RATE_LIMIT_SECRET = py -c "import secrets; print(secrets.token_urlsafe(48))"

Restart the API in that same PowerShell window after setting the variables. Connect with the coordinator token in the operations desk. Create a work order and assign it to Demo Operator. Sign out, connect with the operator token, and confirm the assignment appears in the staff inbox. Mark it read. Return to the coordinator identity and inspect the workload summary. When an operator marks work blocked or complete, coordinators/admins receive an in-app hand-off notification. The report itself still requires its own verification workflow.

The directory is derived from configured token profiles; it is not a database-managed user system. Never commit or share the generated tokens. The example rate-limit secret is for this local smoke test only.

## 6. Verify locally

    .\relay.ps1 test
    .\relay.ps1 e2e

The first command runs backend tests, the synthetic relationship benchmark and frontend production build. The second installs Chromium on first use and runs browser end-to-end checks for public intake and staff assignment. The suite includes mocked workflow tests and a live public-intake browser-to-API test in CI. The live test exercises the real FastAPI service and SQLite persistence, but it is not a deployed production environment test.

## Known limitations

- Staff credentials are static bearer tokens. Optional `expires_at` ISO-8601 timestamps with an explicit timezone are enforced, but tokens without an expiry remain valid until removed from configuration. There is no MFA, password login or central revocation service; configuration changes require restarting the API.
- Public intake is unauthenticated and uses a basic SQLite fixed-window rate limit. It is not CAPTCHA, bot detection or a WAF; trusted reverse-proxy handling must be configured separately if deployed behind a proxy.
- Notifications are in-app only. There is no email, SMS, browser push or guaranteed real-time delivery.
- Evidence is stored on the local filesystem. Manual database/evidence backup and restore utilities exist, but scheduled backups, encryption, malware scanning, retention/deletion enforcement, storage quotas and a coordinated full restore drill remain outstanding.
- File signature checks are basic type checks, not malware detection or authenticity validation.
- Coordinates are recorded with a stated source but are not independently validated. There is no bulk geocoding or multi-pin clustering yet.
- Workload-based assignment suggestions rank active, blocked and overdue counts only. They do not know skills, actual availability, shift patterns or travel time; coordinator approval is mandatory.
- The relationship benchmark uses a tiny synthetic dataset. Do not claim real-world accuracy or operational readiness.
- The prototype is not an emergency service and must not be used for unattended operational decisions.


## Production configuration note

The API's CORS allowlist defaults to local Vite origins only in development. In production it allows no browser origins until `RELAY_CORS_ORIGINS` is explicitly set to exact HTTPS frontend origins. See `backend/.env.example` for a reference list of environment variables and `docs/DEPLOYMENT-CHECKLIST.md` for deployment gates. The example file is not automatically loaded by the API; set values in the hosting environment or process manager.
