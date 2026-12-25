# Architecture

## Shape

RELAY starts as a modular monolith: a small, testable service is easier to reason about than a premature fleet of agents.

- **Experience:** public report intake and internal operations workspace.
- **API:** validation, use-case orchestration, stable response schemas.
- **Domain:** reports, evidence, relationships, investigations, work items, verification, audit events.
- **Intelligence:** deterministic matching first; replaceable model-assisted enrichers later.
- **Persistence:** relational records and append-only audit history.

## Core entities

- **Report:** original submission; never silently overwritten as a duplicate.
- **Evidence:** attachment or observation with source and verification state.
- **Relationship:** proposed link between reports, with method, score, and explanation.
- **Investigation:** human-reviewable hypotheses and supporting evidence.
- **Work item:** assigned action with owner, status, and due date.
- **Verification:** evidence and reviewer decision supporting or rejecting resolution.
- **Audit event:** who did what, when, and to which record.

## Trust boundaries

User input, extracted media content, and model output are untrusted. The API validates every transition. A similarity score can suggest a relationship but cannot merge reports, assign blame, verify evidence, or close a case.

## Release sequence

1. Report intake and listing.
2. Similarity suggestions with transparent reasons.
3. Investigation workspace and human decisions.
4. Work assignment and status history.
5. Resolution evidence and verification.
6. Operational metrics and benchmark harness.

Local SQLite supports zero-cost development. Production-like deployments should use PostgreSQL; spatial queries can move to PostGIS. AI, telephony, and notification providers stay behind adapters.
