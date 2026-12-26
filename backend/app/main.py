from uuid import UUID
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .domain import Report, ReportCreate, StatusChange, VerificationSubmission, RelationshipReviewCreate, ReportStatus, validate_transition
from .matching import suggest_related
from .sentinel import investigate
from .store import Store

app = FastAPI(title="RELAY API", version="0.2.0", description="Evidence-led operational reporting prototype")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
store = Store()


@app.get("/health")
def health():
    return {"status": "ok", "service": "relay-api"}


@app.post("/api/reports", response_model=Report, status_code=201)
def submit_report(payload: ReportCreate):
    return store.create_report(payload)


@app.get("/api/reports", response_model=list[Report])
def list_reports():
    return store.list_reports()


@app.get("/api/reports/{report_id}", response_model=Report)
def get_report(report_id: UUID):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@app.get("/api/reports/{report_id}/related")
def related_reports(report_id: UUID):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    candidates = suggest_related(report, store.list_reports())
    return {
        "source_report_id": str(report.id),
        "method": "lexical-jaccard-v1",
        "notice": "Suggestions indicate textual similarity, not a verified shared cause.",
        "suggestions": [item.__dict__ for item in candidates],
    }


@app.get("/api/reports/{report_id}/investigation")
def investigation_brief(report_id: UUID):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return investigate(report, store.list_reports())


@app.get("/api/reports/{report_id}/relationships")
def relationship_reviews(report_id: UUID):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.relationship_reviews_for(report_id)


@app.post("/api/reports/{report_id}/relationships/{candidate_id}/review")
def review_relationship(report_id: UUID, candidate_id: UUID, payload: RelationshipReviewCreate):
    if report_id == candidate_id:
        raise HTTPException(status_code=400, detail="A report cannot be related to itself")
    if store.get_report(report_id) is None or store.get_report(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Both reports must exist")
    return store.review_relationship(report_id, candidate_id, payload.decision, payload.rationale)


@app.get("/api/reports/{report_id}/audit")
def get_audit(report_id: UUID):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.audit_for(report_id)


@app.post("/api/reports/{report_id}/verify", response_model=Report)
def verify_report(report_id: UUID, payload: VerificationSubmission):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.AWAITING_VERIFICATION:
        raise HTTPException(status_code=409, detail="Only work awaiting verification can be verified")
    note = f"Verification evidence ({payload.evidence_kind}): {payload.evidence_details}"
    return store.change_status(report, ReportStatus.VERIFIED, note, actor="demo-verifier")


@app.post("/api/reports/{report_id}/status", response_model=Report)
def update_status(report_id: UUID, payload: StatusChange):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if payload.status == ReportStatus.VERIFIED:
        raise HTTPException(status_code=409, detail="Use the verification endpoint and provide evidence details")
    try:
        validate_transition(report.status, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    # Demo actor only: staff authentication and role checks are release blockers.
    return store.change_status(report, payload.status, payload.note, actor="demo-operator")
