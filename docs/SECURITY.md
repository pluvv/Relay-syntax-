# Security and safety baseline

## Data handling

- Collect only information needed to process a report.
- Explain who can see submitted reports.
- Keep secrets in environment variables; never commit credentials or real personal data.
- Use synthetic demo records in screenshots and benchmarks.
- Define retention and deletion policy before a real pilot.

## Authorisation

Separate public report submission from staff-only actions. The API now supports environment-configured bearer tokens and server-side roles (viewer, operator, coordinator, verifier, admin). Production mode fails closed when staff tokens are not configured. Development mode deliberately retains a demo administrator for local testing. Configured staff tokens may include an ISO-8601 `expires_at` timestamp with an explicit timezone; expired credentials are rejected and omitted from the staff directory. Tokens without an expiry remain valid until removed from configuration. This is not a revocation service or MFA; use HTTPS and managed secrets in deployment. Public report submission remains unauthenticated and uses a SQLite-backed fixed-window rate limit keyed by HMAC of the direct peer address. This is a basic abuse barrier, not bot detection, CAPTCHA or WAF. Staff capabilities must be role-checked on the server, not merely hidden in the interface. Consequential actions require an authenticated, authorised human.

## Evidence and AI

- Preserve provenance for submitted and derived evidence.
- Label AI-generated suggestions and confidence.
- Similarity is not proof of common cause.
- Model output cannot directly execute operational actions.
- Validate user-controlled content before rendering.
- Treat uploads and extracted text as untrusted input.

## Auditability

Record status transitions, assignment changes, relationship decisions, investigation edits, and verification decisions with actor and timestamp. Authenticated staff actor labels are carried into relevant audit events. Avoid secrets and unnecessary personal data in audit payloads.

## Before a real pilot

Complete threat modelling, dependency review, rate limiting and abuse controls, token rotation and centrally managed revocation, MFA, malware scanning and stricter upload controls, coordinated database/evidence backup and full restore drill, privacy notice, incident process, and accessibility review. The environment-derived staff directory exposes stable staff IDs without credentials; operational work can be assigned to active operator/coordinator/admin IDs. Recipient-scoped in-app notifications are available for assignments and reassignment. This is not a managed identity system: tokens do not expire, there is no MFA or central revocation, and membership changes require API restart. The prototype now stores JPEG, PNG and PDF evidence files (8 MB limit) outside the public web root, with staff-authenticated downloads, report association, uploader attribution and SHA-256 audit metadata. This is local filesystem storage, not a hardened evidence vault: malware scanning, content inspection, encrypted object storage, retention/deletion policy, scheduled backup automation, encrypted backup storage, coordinated full-restore drills and storage quotas are still required. Manual SQLite and evidence archive backup/restore utilities are available but must be run and verified by an operator. File signature checks are basic type checks, not malware detection. This prototype is not an emergency service.
