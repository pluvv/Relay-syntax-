# Deployment readiness checklist

RELAY is currently a hackathon prototype. This checklist is a deployment planning aid, not a certification that the application is production-safe.

## Configuration

- [ ] Set `RELAY_ENV=production`.
- [ ] Generate unique high-entropy bearer tokens for each staff member; never reuse the example token.
- [ ] Supply a unique stable `staff_id`, display actor and least-privilege role for every configured token.
- [ ] Store `RELAY_STAFF_TOKENS` and `RELAY_PUBLIC_RATE_LIMIT_SECRET` in the hosting platform's secret manager, not in Git or a committed environment file.
- [ ] Set `RELAY_CORS_ORIGINS` to exact HTTPS frontend origins. Do not use wildcard origins.
- [ ] Set explicit persistent paths for `RELAY_DB_PATH` and `RELAY_EVIDENCE_DIR`.
- [ ] Confirm the reference template in `backend/.env.example` is not being mistaken for an automatically loaded dotenv file; the API reads process environment variables.

## Network and identity

- [ ] Terminate TLS at a maintained reverse proxy or hosting platform.
- [ ] Configure trusted-proxy handling before using forwarded client addresses for rate limiting; RELAY intentionally ignores arbitrary `X-Forwarded-For`.
- [ ] Restrict database and evidence directories to the API service account.
- [ ] Add token expiry, per-user revocation, MFA and an account lifecycle process before real institutional use.
- [ ] Add monitoring and alerting for repeated 401/403/429/5xx responses and failed evidence integrity checks.

## Data protection and recovery

- [ ] Decide retention periods for reports, evidence, audit events and notifications.
- [ ] Implement malware scanning and content inspection for uploaded files.
- [ ] Use encrypted storage and encrypted backups for the database and evidence directory.
- [x] Create and integrity-check consistent SQLite database backups.
- [x] Restore a database backup to a new path without overwriting existing data.
- [x] Create a manifest-based evidence archive and restore it to a new directory with SHA-256 verification.
- [ ] Encrypt and store database/evidence backups separately from the live service.
- [ ] Test a coordinated full restore of matching database and evidence backups.
- [ ] Define incident response, access review and data-subject request procedures.
- [ ] Complete a privacy and security review with the institution operating the service.

## Operational validation

- [ ] Run the full backend test suite and browser E2E suite against the release candidate.
- [ ] Test with multiple real staff roles and confirm each role's permitted and denied actions.
- [ ] Test concurrent public submissions and rate-limit behaviour behind the actual proxy.
- [ ] Test evidence upload, download, tamper detection and restore from backup.
- [ ] Perform keyboard-only and screen-reader accessibility checks.
- [ ] Validate geographic coordinates against an authoritative source before using proximity signals operationally.
- [ ] Pilot with synthetic data first; obtain approval before processing real campus reports.
- [ ] Publish a clear statement that RELAY is not an emergency dispatch or life-safety response service.

## Current known gaps

- Staff identities are environment-configured static bearer tokens, not managed user accounts.
- Tokens do not expire automatically and there is no MFA or self-service revocation.
- Evidence files are not malware-scanned or encrypted by RELAY.
- Retention enforcement and scheduled backup automation are not implemented; database and evidence backup/restore utilities are manual and require a coordinated restore drill.
- Public intake rate limiting is a basic fixed-window barrier, not CAPTCHA, bot detection or a WAF.
- The relationship benchmark is small and synthetic; it does not establish real-world accuracy.
- Geographic coordinates are recorded with provenance supplied by staff; RELAY does not independently verify them.
- CI runs mocked browser workflow tests plus a live browser-to-API public-intake persistence test against a temporary local API; it does not test a deployed production environment.

Do not remove these limitations from public-facing documentation until the corresponding controls are implemented and tested.
