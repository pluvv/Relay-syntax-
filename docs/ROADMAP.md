# Roadmap

RELAY is being built as a human-led operations system. The interface should make work, places, evidence and accountability visible. Intelligence is an assistive capability inside that workflow—not the product's identity.

## Milestone 0 — foundation
- [x] Product direction and evidence-first principles
- [x] FastAPI service and SQLite persistence
- [x] Report intake, listing and status transitions
- [x] Audit events for status changes
- [x] Backend tests in GitHub Actions
- [x] Development-only local CORS defaults and explicit HTTPS origin allowlist in production
- [x] API response security headers and no-store caching for API responses
- [x] SQLite WAL journaling and bounded busy timeout for concurrent access

## Milestone 1 — credible case workflow
- [x] Explainable lexical related-report baseline
- [x] SENTINEL v0 investigation brief with limitations
- [x] Human relationship decisions with required rationale
- [x] Relationship decisions written to the audit history
- [x] Verification endpoint requires a structured evidence description
- [x] Environment-configured bearer-token staff identities and server-side role gates
- [x] Minimum token length, token format and bounded staff display-name validation
- [x] Actor attribution for relationship and work-order audit events
- [x] Environment-derived staff directory with stable IDs and token-free read API
- [x] Optional ISO-8601 expiry for configured staff bearer tokens, with expired credentials rejected
- [ ] Database-managed accounts, centrally managed revocation, MFA and token rotation service
- [x] Private JPEG/PNG/PDF evidence upload with size/type checks, authenticated downloads and audit metadata
- [x] Link selected image/PDF evidence to corresponding verification decisions
- [ ] Malware scanning, encrypted object storage and retention policy
- [x] SQLite online backup and restore-to-new-path utilities with integrity checks (database only)
- [x] Manifest-based evidence archive backup and restore-to-new-directory with SHA-256 verification
- [ ] Coordinated database/evidence backup scheduling and full restore drill
- [x] Work orders linked to reports, with instructions, configured staff assignees and due dates (legacy free-text labels retained)
- [x] Controlled work-order progression (open, in progress, blocked, completed, cancelled)
- [x] Work-order changes and hand-offs written to the parent report audit history
- [x] Recipient-scoped assignment, two-sided reassignment, blocked-work and completion notifications
- [x] Assign work orders to configured staff IDs with server-side eligibility checks
- [x] Staff workload summaries for active, blocked, overdue, unassigned and legacy-labelled work
- [x] Coordinator-only workload-aware assignment suggestions with transparent active/blocked/overdue signals and manual approval
- [x] Recipient-scoped in-app notifications for assignment and reassignment

## Milestone 2 — operations workspace
- [x] Editorial field-operations interface
- [x] Work-stage filters for incoming, review, accepted, in-motion and verification
- [x] Data-derived site register and location filtering
- [x] Case detail, related leads, human review and case history
- [x] Coordinator-recorded GPS/official-geocode coordinates with source and accuracy metadata
- [x] Authenticated geographic register and case-level OpenStreetMap view; only reports with explicitly recorded coordinates are mapped
- [x] Haversine proximity leads for mapped report pairs with configurable review radius and explicit non-causal warning
- [x] Multi-case map with selectable pins using only explicitly recorded coordinates
- [ ] Independent coordinate validation, bulk geocoding workflow and spatial clustering
- [x] Dedicated coordination queue across all work orders
- [x] Filter queue by lifecycle state, owner text and overdue status
- [x] Show parent case and reported location alongside each work order
- [ ] Time-range filtering and workload ownership
- [x] Separate public report-intake page, independent of staff authentication
- [x] SQLite-backed public-intake rate limit with HMAC client keys and 429/Retry-After responses
- [x] Browser end-to-end tests for public report submission, rate-limit response and live API persistence
- [x] Keyboard skip navigation and visible focus indicators on public intake and operations desk
- [x] Coordinator/admin case-register CSV export with status filtering, minimised fields and spreadsheet-formula neutralisation
- [ ] Full WCAG contrast, screen-reader and keyboard workflow audit
- [ ] Repeatable seeded campus scenario and guided demo
- [x] Browser tests for public intake success/rate-limit handling and staff assignment flow (API mocked)
- [x] Live browser-to-API integration test for public report persistence and operations-desk visibility
- [ ] Full operations-workflow browser tests and accessibility checks

## Milestone 3 — measured intelligence
- [x] 41-pair synthetic relationship benchmark with hard negatives (author-labelled; not independently validated)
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

The current repository is a hackathon prototype, not a production operations system. Managed staff accounts, token expiry/MFA, production-grade evidence storage, malware scanning, retention and privacy review, backup/recovery, advanced bot mitigation/WAF, and real-world validation are release blockers. A UI control or successful build alone does not make a workflow complete.

Do not mark a checkbox complete until implementation and reproducible test evidence exist.
