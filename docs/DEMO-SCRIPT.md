# RELAY — three-minute hackathon demo

## One-line promise

RELAY turns scattered campus reports into connected, evidence-backed work without pretending that similarity is proof.

## Demo environment

Use only the synthetic dataset from \`.\relay.ps1 seed\`. Start the API and web app, then connect with the documented demo administrator or configured coordinator identity. Never demonstrate with real student or staff personal data.

## Timed run

### 0:00–0:25 — The problem

**Say:** “A campus rarely has one neat incident ticket. A leak may be reported as a wet floor, a ceiling stain, and a damp wall. Ordinary ticket queues keep those reports isolated. RELAY preserves every original report, but helps the team notice where investigation may be needed.”

**Show:** Operations desk, incoming reports and site register.

### 0:25–0:55 — SENTINEL surfaces leads, not verdicts

**Say:** “SENTINEL compares reported wording, category, place labels and timing. It tells us exactly why a report appeared as a possible lead. It does not call that a common cause, and it does not merge records. A coordinator makes the relationship decision and records a rationale.”

**Show:** Select two north-block reports; open related leads and the investigation brief. Point out the evidence signals and limitations. If asked about accuracy, explain that the current benchmark is synthetic and deliberately includes hard negatives; it is not a real-world accuracy claim.

### 0:55–1:30 — Turn reports into accountable work

**Say:** “A lead becomes useful only when someone owns the next action. RELAY creates work orders linked to the original report, tracks their lifecycle, and keeps hand-offs in the audit history.”

**Show:** Open a case, create or inspect a work order, and show its owner, due date and status. As coordinator, open **Suggest an owner**. Explain that the ranking uses active, blocked and overdue assignments only; it cannot know someone's skills, availability or shift. Manually confirm an assignment.

### 1:30–2:05 — Evidence and verification

**Say:** “A technician marking a task complete is not the same as proving the issue is resolved. RELAY keeps evidence files private, checks file type and size, records SHA-256 integrity metadata, and requires report-linked evidence for photo or document verification.”

**Show:** Evidence register and audit trail. If time allows, attach a synthetic image and show the verification form. Do not imply that an uploaded image is independently authenticated or malware-scanned.

### 2:05–2:35 — See pressure across the operation

**Say:** “The attention view highlights stale active reports and overdue work orders. The map shows only coordinates explicitly recorded by authorised staff. Nearby points are review leads, never proof of a shared incident.”

**Show:** Operations attention and geographic register. Explain that no location is guessed from a text label.

### 2:35–3:00 — Close

**Say:** “RELAY is not another chatbot wrapped around a ticket form. It is an accountable operational workflow: preserve the report, expose the evidence, coordinate the action, and verify the outcome. Today it is a tested hackathon prototype; a real deployment still needs managed identity, malware scanning, encrypted storage, retention controls, accessibility review and a real campus pilot.”

## If something fails live

- Keep the browser on the seeded synthetic workspace; do not reset a database containing data you need.
- Use the browser health check at \`http://127.0.0.1:8000/health\`.
- Use the backend and browser test commands in the demo runbook.
- Do not claim a feature worked if it was not shown or tested. Explain the limitation and continue with the verified workflow.
