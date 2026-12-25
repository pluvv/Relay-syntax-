# Security and safety baseline

## Data handling

- Collect only information needed to process a report.
- Explain who can see submitted reports.
- Keep secrets in environment variables; never commit credentials or real personal data.
- Use synthetic demo records in screenshots and benchmarks.
- Define retention and deletion policy before a real pilot.

## Authorisation

Separate public report submission from staff-only actions. Staff capabilities must be role-checked on the server, not merely hidden in the interface. Consequential actions require an authenticated, authorised human.

## Evidence and AI

- Preserve provenance for submitted and derived evidence.
- Label AI-generated suggestions and confidence.
- Similarity is not proof of common cause.
- Model output cannot directly execute operational actions.
- Validate user-controlled content before rendering.
- Treat uploads and extracted text as untrusted input.

## Auditability

Record status transitions, assignment changes, relationship decisions, investigation edits, and verification decisions with actor and timestamp. Avoid secrets and unnecessary personal data in audit payloads.

## Before a real pilot

Complete threat modelling, dependency review, access-control tests, upload scanning and size limits, backup/restore testing, privacy notice, incident process, and accessibility review. This prototype is not an emergency service.
