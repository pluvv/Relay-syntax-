# RELAY local demo runbook

This is a repeatable local demonstration using synthetic campus data. Do not use real personal or sensitive data.

## 1. Install

From PowerShell:

    git clone https://github.com/pluvv/Relay-syntax-.git C:\RELAY
    cd C:\RELAY
    .\relay.ps1 setup

## 2. Seed synthetic records

Run before starting the API, from the repository root:

    .\relay.ps1 seed

This creates five synthetic reports and two work orders in an empty local SQLite database. The seed command refuses to add duplicates if reports already exist.

## 3. Start the API and web app

PowerShell window 1:

    cd C:\RELAY
    .\relay.ps1 api

PowerShell window 2:

    cd C:\RELAY
    .\relay.ps1 web

Open http://localhost:5173. The local development API uses a documented demo administrator when no staff tokens are configured. Open http://localhost:5173/report to test public intake. API documentation is at http://127.0.0.1:8000/docs.

## 4. Demonstration sequence

1. Open the operations desk and inspect the five synthetic reports.
2. Select the two north-block reports. Review the related-report suggestions and SENTINEL signals; explain that these are leads, not proof of a shared cause.
3. Inspect the two seeded work orders in the coordination queue. Start one, block it, resume it, and complete it. Explain that completing a work order does not verify the parent report.
4. Create a new synthetic report from the public intake page at /report. Return to the operations desk and refresh to see the new record.
5. Select a report and, as the demo coordinator, record a GPS coordinate with a source note and optional accuracy. The geographic register should then show it; open the case map and confirm the pin. Do not use guessed coordinates in the demo.
6. Move a report through review, acceptance and in-progress stages until it awaits verification.
7. Attach a synthetic JPEG, PNG or PDF (maximum 8 MB) in the case evidence register. The file is stored outside the public web root. Download requires a staff token or the local demo identity.
8. For photo-reference verification, select an attached image. For document-reference verification, select an attached PDF. Enter the written findings and submit verification. Inspect the audit history to see the actor, file name and SHA-256 digest reference.
9. Try the same verification without selecting the required matching attachment; the API should reject it.

## 5. Verify locally

    .\relay.ps1 test

This runs the backend test suite, the small synthetic relationship benchmark, and the frontend production build.

## 6. Production-mode role smoke test

Generate a coordinator token in a PowerShell window:

    $token = py -c "import secrets; print(secrets.token_urlsafe(32))"
    $env:RELAY_STAFF_TOKENS = "{`"$token`":{`"actor`":`"Demo Coordinator`",`"role`":`"coordinator`"}}"
    $env:RELAY_ENV = "production"

Start the API in that same window, connect the token in the operations header, and test an authorised coordinator action. To test a viewer, change the role to viewer and restart the API. Viewer actions must not create work orders or upload evidence. Use separate, securely generated tokens for each staff role; never paste real tokens into screenshots, commits or chat.

## Known limitations

- Static bearer tokens have no expiry, MFA or managed revocation service.
- Public intake is unauthenticated and has no rate limiting yet.
- Evidence is stored on the local filesystem. Malware scanning, encryption at rest, retention/deletion, storage quotas and tested backups are not implemented.
- File signature checks are basic type checks, not malware detection or authenticity validation.
- Assignees are free-text labels, not linked to authenticated staff accounts.
- Maps, notifications, production hosting and real-world model evaluation are not implemented.
- The demo data and relationship benchmark are synthetic. Do not claim real-world accuracy or operational readiness.
