# RELAY

**Real-World Intelligence & Action Network**

RELAY turns scattered operational reports into connected, evidence-backed work. It helps a campus team understand what is happening across locations, identify reports that may share a cause, coordinate a response, and verify the outcome.

> From isolated reports to coordinated action.

## Product principles

- **Evidence before certainty.** Distinguish submitted reports, verified observations, and machine-generated hypotheses.
- **Preserve the source.** Similarity never silently merges or deletes reports.
- **Human authority.** AI may recommend; authorised people approve consequential actions.
- **Resolution is a claim to verify.** A status change alone is not proof that a problem is fixed.
- **Useful before impressive.** Every shipped capability needs a reproducible test.

## First deployment: campus operations

The first domain is facilities and campus operations: leaks, lighting, accessibility barriers, damaged equipment, sanitation, and other place-based issues. The data model is designed to expand later, but the first release stays focused.

## Status

Early development. This repository is the active Syntax Hacks build. Features are marked implemented only after their code and tests exist. No live campus deployment, external integrations, or production readiness is claimed.

## Planned first slice

1. Submit a report with location, category, description, and optional evidence metadata.
2. Review reports in an operations workspace.
3. Find possible duplicates and related reports without losing their individual histories.
4. Create an investigation with explicit hypotheses and supporting report references.
5. Assign and track work.
6. record resolution evidence and request verification.
7. Inspect an audit trail.

## Engineering

- API: Python / FastAPI
- Persistence: SQLAlchemy with SQLite for local development; PostgreSQL-compatible design
- Web: React + TypeScript
- Tests: pytest, with browser tests added alongside the UI
- Maps: OpenStreetMap-compatible data; no proprietary map key required for the initial build

## Repository map

See [ARCHITECTURE.md](docs/ARCHITECTURE.md), [PRODUCT.md](docs/PRODUCT.md), [SECURITY.md](docs/SECURITY.md), and [ROADMAP.md](docs/ROADMAP.md).

## Local setup

The initial API and domain model are being built first. Follow the setup instructions in [CONTRIBUTING.md](CONTRIBUTING.md) as the runnable application lands.

## Honest project status

This is a hackathon-stage prototype under active construction. Do not use it for emergency dispatch, life-safety decisions, or unattended operational control. Demo data must be labelled as demo data. Real deployment requires security, privacy, accessibility, and operational review.
