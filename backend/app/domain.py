from __future__ import annotations
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from typing import Literal


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ReportStatus(StrEnum):
    RECEIVED = "received"
    UNDER_REVIEW = "under_review"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    AWAITING_VERIFICATION = "awaiting_verification"
    VERIFIED = "verified"
    REJECTED = "rejected"
    REOPENED = "reopened"


ALLOWED_TRANSITIONS = {
    ReportStatus.RECEIVED: {ReportStatus.UNDER_REVIEW, ReportStatus.REJECTED},
    ReportStatus.UNDER_REVIEW: {ReportStatus.ACCEPTED, ReportStatus.REJECTED},
    ReportStatus.ACCEPTED: {ReportStatus.IN_PROGRESS, ReportStatus.REJECTED},
    ReportStatus.IN_PROGRESS: {ReportStatus.AWAITING_VERIFICATION},
    ReportStatus.AWAITING_VERIFICATION: {ReportStatus.VERIFIED, ReportStatus.REOPENED},
    ReportStatus.VERIFIED: {ReportStatus.REOPENED},
    ReportStatus.REJECTED: {ReportStatus.REOPENED},
    ReportStatus.REOPENED: {ReportStatus.UNDER_REVIEW, ReportStatus.IN_PROGRESS},
}


class WorkOrderStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


WORK_ORDER_TRANSITIONS = {
    WorkOrderStatus.OPEN: {WorkOrderStatus.IN_PROGRESS, WorkOrderStatus.CANCELLED},
    WorkOrderStatus.IN_PROGRESS: {WorkOrderStatus.BLOCKED, WorkOrderStatus.COMPLETED, WorkOrderStatus.CANCELLED},
    WorkOrderStatus.BLOCKED: {WorkOrderStatus.IN_PROGRESS, WorkOrderStatus.CANCELLED},
    WorkOrderStatus.COMPLETED: set(),
    WorkOrderStatus.CANCELLED: set(),
}


class ReportCreate(BaseModel):
    title: str = Field(min_length=5, max_length=120)
    description: str = Field(min_length=10, max_length=4000)
    category: str = Field(min_length=2, max_length=60)
    location_label: str = Field(min_length=2, max_length=180)


class Report(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    title: str
    description: str
    category: str
    location_label: str
    latitude: float | None = None
    longitude: float | None = None
    location_accuracy_m: float | None = None
    location_method: str | None = None
    location_source_note: str | None = None
    status: ReportStatus = ReportStatus.RECEIVED
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class StatusChange(BaseModel):
    status: ReportStatus
    note: str = Field(min_length=3, max_length=500)


class RelationshipReviewCreate(BaseModel):
    decision: Literal["related", "not_related"]
    rationale: str = Field(min_length=20, max_length=1000)


class RelationshipReview(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    source_report_id: UUID
    candidate_report_id: UUID
    decision: Literal["related", "not_related"]
    rationale: str
    actor: str = "demo-operator"
    created_at: datetime = Field(default_factory=utc_now)


class WorkOrderCreate(BaseModel):
    title: str = Field(min_length=5, max_length=140)
    description: str = Field(min_length=10, max_length=3000)
    assignee: str | None = Field(default=None, min_length=2, max_length=120)
    assignee_id: str | None = Field(default=None, min_length=2, max_length=64)
    due_at: datetime | None = None


class WorkOrderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=140)
    description: str | None = Field(default=None, min_length=10, max_length=3000)
    assignee: str | None = Field(default=None, min_length=2, max_length=120)
    assignee_id: str | None = Field(default=None, min_length=2, max_length=64)
    due_at: datetime | None = None


class WorkOrderStatusChange(BaseModel):
    status: WorkOrderStatus
    note: str = Field(min_length=3, max_length=500)


class WorkOrder(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    report_id: UUID
    title: str
    description: str
    assignee: str | None = None
    assignee_id: str | None = None
    due_at: datetime | None = None
    status: WorkOrderStatus = WorkOrderStatus.OPEN
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class VerificationSubmission(BaseModel):
    evidence_kind: Literal["on_site_inspection", "photo_reference", "document_reference", "reporter_follow_up"]
    evidence_details: str = Field(min_length=20, max_length=2000)
    evidence_ids: list[UUID] = Field(default_factory=list, max_length=10)



class EvidenceRecord(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    report_id: UUID
    original_name: str
    media_type: Literal["image/jpeg", "image/png", "application/pdf"]
    size_bytes: int = Field(gt=0, le=8 * 1024 * 1024)
    sha256: str = Field(min_length=64, max_length=64)
    uploaded_by: str
    created_at: datetime = Field(default_factory=utc_now)


class AuditEvent(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    report_id: UUID
    event_type: str
    actor: str
    detail: str
    created_at: datetime = Field(default_factory=utc_now)


def validate_transition(current: ReportStatus, target: ReportStatus) -> None:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Transition not allowed: {current.value} -> {target.value}")


def validate_work_order_transition(current: WorkOrderStatus, target: WorkOrderStatus) -> None:
    if target not in WORK_ORDER_TRANSITIONS[current]:
        raise ValueError(f"Work order transition not allowed: {current.value} -> {target.value}")


class LocationUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, gt=0, le=10000)
    method: Literal["manual_gps", "official_geocode"]
    source_note: str = Field(min_length=10, max_length=500)


class StaffNotification(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    recipient_staff_id: str
    actor: str
    kind: Literal["work_assigned", "work_reassigned", "work_blocked", "work_completed", "work_reassigned_away"]
    title: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=3, max_length=500)
    report_id: UUID
    work_order_id: UUID
    created_at: datetime = Field(default_factory=utc_now)
    read_at: datetime | None = None
