# Roadmap

RELAY is being built as a human-led operations system. The interface should make work, places, evidence and accountability visible. Intelligence is an assistive capability inside that workflow—not the product's identity.

## Milestone 0 — foundation
- [x] Product direction and evidence-first principles
- [x] FastAPI service and SQLite persistence
- [x] Report intake, listing and status transitions
- [x] Audit events for status changes
- [x] Backend tests in GitHub Actions

## Milestone 1 — credible case workflow
- [x] Explainable lexical related-report baseline
- [x] SENTINEL v0 investigation brief with limitations
- [x] Human relationship decisions with required rationale
- [x] Relationship decisions written to the audit history
- [x] Verification endpoint requires a structured evidence description
- [ ] Authenticated staff identities and role-based permissions
- [ ] Actual evidence-file upload, retention and review
- [ ] Work orders, owners, due dates and hand-offs

## Milestone 2 — operations workspace
- [x] Editorial field-operations interface
- [x] Work-stage filters for incoming, review, accepted, in-motion and verification
- [x] Data-derived site register and location filtering
- [x] Case detail, related leads, human review and case history
- [ ] Geographic map using verified coordinates (not guessed pins)
- [ ] Time-range filtering and workload ownership
- [ ] Accessible public reporting flow
- [ ] Repeatable seeded campus scenario and guided demo
- [ ] End-to-end browser tests and accessibility checks

## Milestone 3 — measured intelligence
- [x] Small synthetic relationship-pair benchmark
- [x] Precision, recall and F1 reporting for the baseline
- [ ] Expand and independently label a representative dataset
- [ ] Compare lexical, rules-based and model-assisted approaches
- [ ] Evaluate false-positive cost, reviewer disagreement and abstention
- [ ] Publish failure cases and calibration results

## Later adaptations
- **Cosmo:** campus pilot and student/facilities feedback.
- **Twilio:** real-time voice intake and status using the required Twilio product.
- **Nebius:** measured model-assisted investigation using Nebius infrastructure.

## Release gates

The current repository is a hackathon prototype, not a production operations system. Authentication, role enforcement, secure evidence storage, privacy review, backup/recovery, abuse controls, and real-world validation are release blockers. A UI control or successful build alone does not make a workflow complete.

Do not mark a checkbox complete until implementation and reproducible test evidence exist.
