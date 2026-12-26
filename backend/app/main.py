from uuid import UUID, uuid4
from pathlib import Path
import hashlib
import hmac
import os
import re
import math
from urllib.parse import urlsplit
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
import csv
import io
from .domain import (
    Report, ReportCreate, StatusChange, VerificationSubmission, RelationshipReviewCreate,
    ReportStatus, validate_transition, WorkOrder, WorkOrderCreate, WorkOrderUpdate,
    WorkOrderStatusChange, WorkOrderStatus, validate_work_order_transition, EvidenceRecord, LocationUpdate, StaffNotification,
)
from .matching import suggest_related
from .sentinel import investigate
from .store import Store
from .auth import current_staff, require_roles, staff_directory
from .chat import router as sentinel_chat_router

MAX_EVIDENCE_BYTES = 8 * 1024 * 1024
EVIDENCE_DIR = Path(os.getenv("RELAY_EVIDENCE_DIR", "relay-private-evidence")).resolve()
ALLOWED_EVIDENCE = {"image/jpeg": (".jpg", b"\xff\xd8\xff"), "image/png": (".png", b"\x89PNG\r\n\x1a\n"), "application/pdf": (".pdf", b"%PDF-")}

def configured_cors_origins() -> list[str]:
    """Resolve exact browser origins; production deployments must opt in explicitly."""
    configured = os.getenv("RELAY_CORS_ORIGINS", "").strip()
    production = os.getenv("RELAY_ENV", "development").lower() == "production"
    if not configured:
        return [] if production else ["http://localhost:5173", "http://127.0.0.1:5173"]
    origins = []
    for raw_origin in configured.split(","):
        origin = raw_origin.strip()
        parsed = urlsplit(origin)
        if (not origin or origin == "*" or parsed.scheme not in {"http", "https"}
                or not parsed.netloc or parsed.path or parsed.query or parsed.fragment
                or parsed.username or parsed.password):
            raise RuntimeError("RELAY_CORS_ORIGINS must contain exact http(s) origins without paths or wildcards")
        if production and parsed.scheme != "https":
            raise RuntimeError("Production CORS origins must use HTTPS")
        if origin in origins:
            continue
        origins.append(origin)
    return origins


app = FastAPI(title="RELAY API", version="0.3.0", description="Evidence-led operational reporting prototype")
app.add_middleware(
    CORSMiddleware,
    allow_origins=configured_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "Authorization"],
)
store = Store()
app.include_router(sentinel_chat_router)


@app.middleware("http")
async def security_response_headers(request: Request, call_next):
    """Apply conservative browser and caching headers to every API response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self)")
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    if os.getenv("RELAY_ENV", "development").lower() == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


@app.get("/api/session")
def session(staff: dict = Depends(current_staff)):
    return staff


@app.get("/api/staff")
def list_staff(staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    return staff_directory()


@app.get("/api/staff/workload")
def staff_workload(staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    members = staff_directory()
    orders = store.list_work_orders()
    now = datetime.now(timezone.utc)
    workload = []
    for member in members:
        assigned = [order for order in orders if order.assignee_id == member["staff_id"]]
        active = [order for order in assigned if order.status.value in {"open", "in_progress", "blocked"}]
        overdue = []
        for order in active:
            if order.due_at:
                due = order.due_at if order.due_at.tzinfo else order.due_at.replace(tzinfo=timezone.utc)
                if due < now:
                    overdue.append(order)
        workload.append({**member, "active_work_orders": len(active),
                         "blocked_work_orders": sum(order.status.value == "blocked" for order in active),
                         "overdue_work_orders": len(overdue)})
    active_unowned = [order for order in orders if order.assignee_id is None and not order.assignee and order.status.value in {"open", "in_progress", "blocked"}]
    legacy_labelled = [order for order in orders if order.assignee_id is None and order.assignee and order.status.value in {"open", "in_progress", "blocked"}]
    return {"staff": workload, "unassigned_active_work_orders": len(active_unowned),
            "legacy_labelled_active_work_orders": len(legacy_labelled),
            "notice": "Workload counts are descriptive, not an automatic performance or capacity judgement. Legacy free-text owner labels are not authenticated assignments."}



@app.get("/api/operations/attention")
def operations_attention(stale_after_hours: int = 72,
                         staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    """Return transparent queue-pressure signals for staff review, not automated SLA judgements."""
    if stale_after_hours < 1 or stale_after_hours > 720:
        raise HTTPException(status_code=422, detail="stale_after_hours must be between 1 and 720")
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=stale_after_hours)
    active_report_statuses = {
        ReportStatus.RECEIVED, ReportStatus.UNDER_REVIEW, ReportStatus.ACCEPTED,
        ReportStatus.IN_PROGRESS, ReportStatus.AWAITING_VERIFICATION, ReportStatus.REOPENED,
    }
    reports = store.list_reports()
    stale_reports = []
    for report in reports:
        if report.status not in active_report_statuses:
            continue
        updated = report.updated_at if report.updated_at.tzinfo else report.updated_at.replace(tzinfo=timezone.utc)
        if updated < cutoff:
            stale_reports.append({
                "report_id": str(report.id), "title": report.title,
                "location_label": report.location_label, "status": report.status.value,
                "last_updated_at": updated.isoformat(),
                "hours_since_update": round((now - updated).total_seconds() / 3600, 1),
            })
    stale_reports.sort(key=lambda item: item["hours_since_update"], reverse=True)
    report_lookup = {str(report.id): report for report in reports}
    active_work_statuses = {WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS, WorkOrderStatus.BLOCKED}
    overdue_work_orders = []
    for order in store.list_work_orders():
        if order.status not in active_work_statuses or order.due_at is None:
            continue
        due = order.due_at if order.due_at.tzinfo else order.due_at.replace(tzinfo=timezone.utc)
        if due < now and str(order.report_id) in report_lookup:
            parent = report_lookup[str(order.report_id)]
            overdue_work_orders.append({
                "work_order_id": str(order.id), "report_id": str(order.report_id),
                "title": order.title, "status": order.status.value,
                "assignee": order.assignee, "assignee_id": order.assignee_id,
                "due_at": due.isoformat(),
                "hours_overdue": round((now - due).total_seconds() / 3600, 1),
                "report_title": parent.title, "location_label": parent.location_label,
            })
    overdue_work_orders.sort(key=lambda item: item["hours_overdue"], reverse=True)
    status_counts = {status.value: sum(report.status == status for report in reports)
                     for status in ReportStatus}
    return {
        "generated_at": now.isoformat(),
        "stale_after_hours": stale_after_hours,
        "active_reports": sum(report.status in active_report_statuses for report in reports),
        "stale_active_reports": len(stale_reports),
        "overdue_active_work_orders": len(overdue_work_orders),
        "report_status_counts": status_counts,
        "stale_reports": stale_reports,
        "overdue_work_orders": overdue_work_orders,
        "notice": "These are queue-attention signals based on last-updated and due timestamps. They are not contractual SLA breaches, root-cause findings or staff performance ratings.",
    }


@app.get("/api/notifications")
def list_notifications(unread_only: bool = False, staff: dict = Depends(current_staff)):
    items = store.notifications_for(staff["staff_id"], unread_only=unread_only)
    return {"items": items, "unread_count": len(store.notifications_for(staff["staff_id"], unread_only=True))}


@app.patch("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id: UUID, staff: dict = Depends(current_staff)):
    item = store.mark_notification_read(notification_id, staff["staff_id"])
    if item is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return item


@app.get("/health")
def health():
    return {"status": "ok", "service": "relay-api"}


def _csv_safe(value):
    """Neutralise spreadsheet formula prefixes in untrusted text fields."""
    text = "" if value is None else str(value)
    probe = text.lstrip(" \t\r\n")
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


@app.get("/api/exports/reports.csv")
def export_reports_csv(status: str | None = None,
                       staff: dict = Depends(require_roles("coordinator"))):
    """Export a minimal case register; descriptions and evidence are deliberately excluded."""
    if status is not None and status not in {item.value for item in ReportStatus}:
        raise HTTPException(status_code=422, detail="Unknown report status")
    reports = store.list_reports()
    if status is not None:
        reports = [report for report in reports if report.status.value == status]
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(["report_id", "title", "category", "location", "status",
                     "created_at", "updated_at", "latitude", "longitude"])
    for report in reports:
        writer.writerow([
            str(report.id), _csv_safe(report.title), _csv_safe(report.category),
            _csv_safe(report.location_label), report.status.value,
            report.created_at.isoformat(), report.updated_at.isoformat(),
            report.latitude if report.latitude is not None else "",
            report.longitude if report.longitude is not None else "",
        ])
    return Response(
        content="\ufeff" + output.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="relay-case-register.csv"',
                 "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.post("/api/reports", response_model=Report, status_code=201)
def submit_report(payload: ReportCreate, request: Request):
    # Do not trust X-Forwarded-For unless a separately configured trusted-proxy
    # layer has normalised it. Direct peer address is the safe default.
    peer = request.client.host if request.client else "unknown"
    secret = os.getenv("RELAY_PUBLIC_RATE_LIMIT_SECRET", "")
    if not secret:
        if os.getenv("RELAY_ENV", "development").lower() == "production":
            raise HTTPException(status_code=503, detail="Public intake rate-limit secret is not configured")
        secret = "relay-development-rate-limit-key-change-before-deployment"
    client_key = hmac.new(secret.encode("utf-8"), peer.encode("utf-8"), hashlib.sha256).hexdigest()
    try:
        window_seconds = int(os.getenv("RELAY_PUBLIC_RATE_LIMIT_WINDOW_SECONDS", "60"))
        max_requests = int(os.getenv("RELAY_PUBLIC_RATE_LIMIT_MAX_REQUESTS", "5"))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail="Public intake rate-limit configuration is invalid") from exc
    if not 1 <= window_seconds <= 86400 or not 1 <= max_requests <= 1000:
        raise HTTPException(status_code=503, detail="Public intake rate-limit configuration is out of range")
    allowed, retry_after = store.consume_public_intake_quota(
        client_key, int(datetime.now(timezone.utc).timestamp()), window_seconds, max_requests
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="Too many reports submitted. Please wait before trying again.",
                            headers={"Retry-After": str(retry_after)})
    return store.create_report(payload)


@app.get("/api/reports", response_model=list[Report])
def list_reports(staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    return store.list_reports()


@app.get("/api/reports/{report_id}", response_model=Report)
def get_report(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report



@app.patch("/api/reports/{report_id}/location", response_model=Report)
def record_report_location(report_id: UUID, payload: LocationUpdate,
                           staff: dict = Depends(require_roles("coordinator"))):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.update_report_location(report, payload.latitude, payload.longitude,
                                        payload.accuracy_m, payload.method,
                                        payload.source_note, actor=staff["actor"])



def geographic_distance_m(lat_a: float, lon_a: float, lat_b: float, lon_b: float) -> float:
    earth_radius_m = 6371000
    phi_a, phi_b = math.radians(lat_a), math.radians(lat_b)
    delta_phi = math.radians(lat_b - lat_a)
    delta_lambda = math.radians(lon_b - lon_a)
    haversine = math.sin(delta_phi / 2) ** 2 + math.cos(phi_a) * math.cos(phi_b) * math.sin(delta_lambda / 2) ** 2
    return 2 * earth_radius_m * math.asin(min(1.0, math.sqrt(haversine)))


@app.get("/api/locations/proximity")
def location_proximity(radius_m: float = 100,
                       staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    if radius_m < 10 or radius_m > 1000:
        raise HTTPException(status_code=422, detail="Proximity radius must be between 10 and 1000 metres")
    points = [report for report in store.list_reports()
              if report.latitude is not None and report.longitude is not None]
    pairs = []
    for index, first in enumerate(points):
        for second in points[index + 1:]:
            distance = geographic_distance_m(first.latitude, first.longitude,
                                             second.latitude, second.longitude)
            if distance <= radius_m:
                pairs.append({
                    "first": {"report_id": str(first.id), "title": first.title,
                              "location_label": first.location_label, "status": first.status.value},
                    "second": {"report_id": str(second.id), "title": second.title,
                               "location_label": second.location_label, "status": second.status.value},
                    "distance_m": round(distance, 1), "radius_m": radius_m
                })
    pairs.sort(key=lambda item: item["distance_m"])
    return {
        "method": "haversine-distance-v1", "radius_m": radius_m,
        "notice": "Geographic proximity is a review lead only. It does not establish a shared incident, cause or responsibility.",
        "pairs": pairs
    }


@app.get("/api/locations")
def list_mapped_locations(staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    return [{
        "report_id": str(report.id), "title": report.title,
        "location_label": report.location_label, "status": report.status.value,
        "latitude": report.latitude, "longitude": report.longitude,
        "accuracy_m": report.location_accuracy_m, "method": report.location_method,
        "source_note": report.location_source_note, "updated_at": report.updated_at.isoformat()
    } for report in store.list_reports() if report.latitude is not None and report.longitude is not None]


@app.get("/api/reports/{report_id}/related")
def related_reports(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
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
def investigation_brief(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return investigate(report, store.list_reports())


@app.get("/api/reports/{report_id}/relationships")
def relationship_reviews(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.relationship_reviews_for(report_id)


@app.post("/api/reports/{report_id}/relationships/{candidate_id}/review")
def review_relationship(report_id: UUID, candidate_id: UUID, payload: RelationshipReviewCreate, staff: dict = Depends(require_roles("coordinator"))):
    if report_id == candidate_id:
        raise HTTPException(status_code=400, detail="A report cannot be related to itself")
    if store.get_report(report_id) is None or store.get_report(candidate_id) is None:
        raise HTTPException(status_code=404, detail="Both reports must exist")
    return store.review_relationship(report_id, candidate_id, payload.decision, payload.rationale, actor=staff['actor'])


@app.get("/api/reports/{report_id}/audit")
def get_audit(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.audit_for(report_id)


@app.post("/api/reports/{report_id}/work-orders", response_model=WorkOrder, status_code=201)
def create_work_order(report_id: UUID, payload: WorkOrderCreate, staff: dict = Depends(require_roles("operator", "coordinator"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    parent = store.get_report(report_id)
    if parent.status in {ReportStatus.VERIFIED, ReportStatus.REJECTED}:
        raise HTTPException(status_code=409, detail="Closed reports cannot receive new work orders")
    if payload.assignee_id is not None:
        member = next((item for item in staff_directory() if item["staff_id"] == payload.assignee_id), None)
        if member is None or not member["assignable"]:
            raise HTTPException(status_code=422, detail="Assignee must be an active operator, coordinator or admin")
        payload = payload.model_copy(update={"assignee": member["actor"]})
    created = store.create_work_order(report_id, payload, actor=staff['actor'])
    if created.assignee_id and created.assignee_id != staff["staff_id"]:
        store.create_notification(StaffNotification(
            recipient_staff_id=created.assignee_id, actor=staff["actor"], kind="work_assigned",
            title="New work assigned", body=f"{created.title} was assigned to you.",
            report_id=report_id, work_order_id=created.id
        ))
    return created


@app.get("/api/reports/{report_id}/work-orders", response_model=list[WorkOrder])
def report_work_orders(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.list_work_orders(report_id)


@app.get("/api/work-orders")
def list_work_orders(status: str | None = None, assignee: str | None = None, assignee_id: str | None = None, overdue: bool = False, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    orders = store.list_work_orders()
    now = datetime.now(timezone.utc)
    if status:
        orders = [order for order in orders if order.status.value == status]
    if assignee:
        needle = assignee.casefold()
        orders = [order for order in orders if needle in (order.assignee or "").casefold()]
    if assignee_id:
        orders = [order for order in orders if order.assignee_id == assignee_id]
    if overdue:
        def is_overdue(order):
            if not order.due_at or order.status.value in {"completed", "cancelled"}:
                return False
            due = order.due_at if order.due_at.tzinfo else order.due_at.replace(tzinfo=timezone.utc)
            return due < now
        orders = [order for order in orders if is_overdue(order)]
    reports = {str(report.id): report for report in store.list_reports()}
    return [
        {**order.model_dump(mode="json"),
         "report_title": reports[str(order.report_id)].title,
         "location_label": reports[str(order.report_id)].location_label}
        for order in orders if str(order.report_id) in reports
    ]


@app.get("/api/work-orders/{order_id}/assignment-suggestions")
def work_order_assignment_suggestions(
    order_id: UUID,
    staff: dict = Depends(require_roles("coordinator")),
):
    """Rank eligible staff by transparent workload signals; never assigns automatically."""
    order = store.get_work_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Work order not found")
    if order.status.value in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail="Closed work orders cannot be reassigned")
    now = datetime.now(timezone.utc)
    orders = store.list_work_orders()
    suggestions = []
    for member in staff_directory():
        if not member["assignable"] or member["staff_id"] == order.assignee_id:
            continue
        assigned = [
            item for item in orders
            if item.assignee_id == member["staff_id"]
            and item.status.value in {"open", "in_progress", "blocked"}
        ]
        overdue_count = 0
        blocked_count = 0
        for item in assigned:
            if item.status.value == "blocked":
                blocked_count += 1
            if item.due_at:
                due = item.due_at if item.due_at.tzinfo else item.due_at.replace(tzinfo=timezone.utc)
                if due < now:
                    overdue_count += 1
        suggestions.append({
            "staff_id": member["staff_id"],
            "actor": member["actor"],
            "role": member["role"],
            "active_work_orders": len(assigned),
            "blocked_work_orders": blocked_count,
            "overdue_work_orders": overdue_count,
            "reason": (
                f"{len(assigned)} active assignment(s), {blocked_count} blocked, "
                f"{overdue_count} overdue. Workload indicators only; confirm skills, availability and location."
            ),
        })
    suggestions.sort(key=lambda item: (
        item["active_work_orders"], item["overdue_work_orders"],
        item["blocked_work_orders"], item["actor"].casefold(), item["staff_id"]
    ))
    return {
        "work_order_id": str(order.id),
        "suggestions": suggestions,
        "notice": "Suggestions are workload-based prompts, not capacity or competence assessments. A coordinator must confirm suitability and assign manually.",
    }


@app.get("/api/work-orders/{order_id}", response_model=WorkOrder)
def get_work_order(order_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    order = store.get_work_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Work order not found")
    return order


@app.patch("/api/work-orders/{order_id}", response_model=WorkOrder)
def update_work_order(order_id: UUID, payload: WorkOrderUpdate, staff: dict = Depends(require_roles("operator", "coordinator"))):
    order = store.get_work_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Work order not found")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one work-order field must be supplied")
    if any(changes.get(field, "missing") is None for field in ("title", "description")):
        raise HTTPException(status_code=422, detail="Title and description cannot be cleared")
    if "assignee_id" in changes:
        if payload.assignee_id is None:
            payload = payload.model_copy(update={"assignee": None})
        else:
            member = next((item for item in staff_directory() if item["staff_id"] == payload.assignee_id), None)
            if member is None or not member["assignable"]:
                raise HTTPException(status_code=422, detail="Assignee must be an active operator, coordinator or admin")
            payload = payload.model_copy(update={"assignee": member["actor"]})
    elif "assignee" in changes:
        payload = payload.model_copy(update={"assignee_id": None})
    updated = store.update_work_order(order, payload, actor=staff['actor'])
    if updated.assignee_id and updated.assignee_id != order.assignee_id and updated.assignee_id != staff["staff_id"]:
        store.create_notification(StaffNotification(
            recipient_staff_id=updated.assignee_id, actor=staff["actor"], kind="work_reassigned",
            title="Work order assigned to you", body=f"{updated.title} was assigned to you.",
            report_id=updated.report_id, work_order_id=updated.id
        ))
    if order.assignee_id and order.assignee_id != updated.assignee_id and order.assignee_id != staff["staff_id"]:
        new_owner = updated.assignee or "no longer assigned to an individual"
        store.create_notification(StaffNotification(
            recipient_staff_id=order.assignee_id, actor=staff["actor"], kind="work_reassigned_away",
            title="Work reassigned", body=f"{updated.title} was reassigned to {new_owner}.",
            report_id=updated.report_id, work_order_id=updated.id
        ))
    return updated


@app.post("/api/work-orders/{order_id}/status", response_model=WorkOrder)
def change_work_order_status(order_id: UUID, payload: WorkOrderStatusChange, staff: dict = Depends(require_roles("operator", "coordinator"))):
    order = store.get_work_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Work order not found")
    try:
        validate_work_order_transition(order.status, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    updated = store.change_work_order_status(order, payload.status, payload.note, actor=staff['actor'])
    if payload.status in {WorkOrderStatus.BLOCKED, WorkOrderStatus.COMPLETED}:
        notification_kind = "work_blocked" if payload.status == WorkOrderStatus.BLOCKED else "work_completed"
        notification_title = "Work is blocked" if payload.status == WorkOrderStatus.BLOCKED else "Work marked complete"
        notification_body = (f"{updated.title} is blocked and needs coordinator attention."
                             if payload.status == WorkOrderStatus.BLOCKED
                             else f"{updated.title} is marked complete and awaits separate report verification.")
        for member in staff_directory():
            if member["role"] in {"coordinator", "admin"} and member["staff_id"] != staff["staff_id"]:
                store.create_notification(StaffNotification(
                    recipient_staff_id=member["staff_id"], actor=staff["actor"],
                    kind=notification_kind, title=notification_title, body=notification_body,
                    report_id=updated.report_id, work_order_id=updated.id
                ))
    return updated


@app.post("/api/reports/{report_id}/verify", response_model=Report)
def verify_report(report_id: UUID, payload: VerificationSubmission, staff: dict = Depends(require_roles("verifier", "coordinator"))):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.AWAITING_VERIFICATION:
        raise HTTPException(status_code=409, detail="Only work awaiting verification can be verified")
    if len(set(payload.evidence_ids)) != len(payload.evidence_ids):
        raise HTTPException(status_code=422, detail="Evidence references must be unique")
    linked = []
    for evidence_id in payload.evidence_ids:
        stored = store.evidence_file(evidence_id)
        if stored is None or stored[0].report_id != report_id:
            raise HTTPException(status_code=422, detail="Every referenced evidence file must belong to this report")
        linked.append(stored[0])
    if payload.evidence_kind == "photo_reference" and not any(item.media_type.startswith("image/") for item in linked):
        raise HTTPException(status_code=422, detail="Photo-reference verification requires an attached image selected as evidence")
    if payload.evidence_kind == "document_reference" and not any(item.media_type == "application/pdf" for item in linked):
        raise HTTPException(status_code=422, detail="Document-reference verification requires an attached PDF selected as evidence")
    references = "; ".join(f"{item.original_name} [SHA-256 {item.sha256}]" for item in linked)
    note = f"Verification evidence ({payload.evidence_kind}): {payload.evidence_details}"
    if references:
        note += f" | Attached files: {references}"
    return store.change_status(report, ReportStatus.VERIFIED, note, actor=staff["actor"])


@app.post("/api/reports/{report_id}/status", response_model=Report)
def update_status(report_id: UUID, payload: StatusChange, staff: dict = Depends(require_roles("operator", "coordinator"))):
    report = store.get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if payload.status == ReportStatus.VERIFIED:
        raise HTTPException(status_code=409, detail="Use the verification endpoint and provide evidence details")
    try:
        validate_transition(report.status, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    # The authenticated staff actor is preserved in the audit trail.
    return store.change_status(report, payload.status, payload.note, actor=staff["actor"])

@app.get("/api/reports/{report_id}/evidence", response_model=list[EvidenceRecord])
def list_evidence(report_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return store.evidence_for(report_id)


@app.post("/api/reports/{report_id}/evidence", response_model=EvidenceRecord, status_code=201)
async def upload_evidence(report_id: UUID, file: UploadFile = File(...),
                          staff: dict = Depends(require_roles("operator", "coordinator", "verifier"))):
    if store.get_report(report_id) is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if not file.filename:
        raise HTTPException(status_code=422, detail="A filename is required")
    content = await file.read(MAX_EVIDENCE_BYTES + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=422, detail="Empty evidence files are not accepted")
    if len(content) > MAX_EVIDENCE_BYTES:
        raise HTTPException(status_code=413, detail="Evidence files must be 8 MB or smaller")
    media_type = file.content_type or ""
    if media_type not in ALLOWED_EVIDENCE:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG and PDF evidence files are accepted")
    extension, signature = ALLOWED_EVIDENCE[media_type]
    if not content.startswith(signature):
        raise HTTPException(status_code=415, detail="File contents do not match the declared evidence type")
    safe_name = re.sub(r"[^A-Za-z0-9._ -]", "_", file.filename.replace("\\", "/").split("/")[-1]).strip(" .")[:180]
    if not safe_name:
        safe_name = "evidence" + extension
    evidence_id = uuid4()
    storage_name = f"{evidence_id}{extension}"
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    destination = EVIDENCE_DIR / storage_name
    try:
        destination.write_bytes(content)
        record = EvidenceRecord(report_id=report_id, original_name=safe_name, media_type=media_type,
                                size_bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                                uploaded_by=staff["actor"], id=evidence_id)
        store.add_evidence(record, storage_name)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return record


@app.get("/api/evidence/{evidence_id}/download")
def download_evidence(evidence_id: UUID, staff: dict = Depends(require_roles("viewer", "operator", "coordinator", "verifier"))):
    stored = store.evidence_file(evidence_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Evidence not found")
    record, storage_name = stored
    path = (EVIDENCE_DIR / storage_name).resolve()
    if path.parent != EVIDENCE_DIR or not path.is_file():
        raise HTTPException(status_code=404, detail="Evidence file is unavailable")
    actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if not hmac.compare_digest(actual_hash, record.sha256):
        raise HTTPException(status_code=409, detail="Evidence integrity check failed; file will not be served")
    return FileResponse(path, media_type=record.media_type, filename=record.original_name,
                        content_disposition_type="attachment")
