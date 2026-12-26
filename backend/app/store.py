import os
import sqlite3
from pathlib import Path
from uuid import UUID
from .domain import (
    AuditEvent, RelationshipReview, Report, ReportCreate, ReportStatus, utc_now, StaffNotification,
    WorkOrder, WorkOrderCreate, WorkOrderStatus, WorkOrderUpdate, EvidenceRecord,
)


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.getenv("RELAY_DB_PATH", "relay-local.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute("CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS audit_events (id TEXT PRIMARY KEY, report_id TEXT NOT NULL, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS relationship_reviews (id TEXT PRIMARY KEY, source_report_id TEXT NOT NULL, candidate_report_id TEXT NOT NULL, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS work_orders (id TEXT PRIMARY KEY, report_id TEXT NOT NULL, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS evidence_records (id TEXT PRIMARY KEY, report_id TEXT NOT NULL, payload TEXT NOT NULL, storage_name TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS public_intake_limits (client_key TEXT NOT NULL, window_start INTEGER NOT NULL, request_count INTEGER NOT NULL, PRIMARY KEY (client_key, window_start))")
            db.execute("CREATE TABLE IF NOT EXISTS staff_notifications (id TEXT PRIMARY KEY, recipient_staff_id TEXT NOT NULL, payload TEXT NOT NULL)")

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        return db

    def create_report(self, data: ReportCreate) -> Report:
        report = Report(**data.model_dump())
        event = AuditEvent(report_id=report.id, event_type="report.created", actor="public-intake", detail="Report submitted")
        with self._connect() as db:
            db.execute("INSERT INTO reports VALUES (?, ?)", (str(report.id), report.model_dump_json()))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)", (str(event.id), str(report.id), event.model_dump_json()))
        return report

    def list_reports(self) -> list[Report]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM reports ORDER BY rowid DESC").fetchall()
        return [Report.model_validate_json(row["payload"]) for row in rows]

    def get_report(self, report_id: UUID) -> Report | None:
        with self._connect() as db:
            row = db.execute("SELECT payload FROM reports WHERE id = ?", (str(report_id),)).fetchone()
        return Report.model_validate_json(row["payload"]) if row else None


    def update_report_location(self, report: Report, latitude: float, longitude: float,
                               accuracy_m: float | None, method: str, source_note: str,
                               actor: str) -> Report:
        updated = report.model_copy(update={
            "latitude": latitude, "longitude": longitude,
            "location_accuracy_m": accuracy_m, "location_method": method,
            "location_source_note": source_note, "updated_at": utc_now()
        })
        event = AuditEvent(report_id=report.id, event_type="report.location_recorded", actor=actor,
                           detail=f"Coordinates recorded ({method}): latitude={latitude}, longitude={longitude}; accuracy_m={accuracy_m}; source: {source_note}")
        with self._connect() as db:
            db.execute("UPDATE reports SET payload = ? WHERE id = ?",
                       (updated.model_dump_json(), str(report.id)))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(report.id), event.model_dump_json()))
        return updated

    def change_status(self, report: Report, status: ReportStatus, note: str, actor: str) -> Report:
        updated = report.model_copy(update={"status": status, "updated_at": utc_now()})
        event = AuditEvent(report_id=report.id, event_type="report.status_changed", actor=actor,
                           detail=f"{report.status.value} -> {status.value}: {note}")
        with self._connect() as db:
            db.execute("UPDATE reports SET payload = ? WHERE id = ?", (updated.model_dump_json(), str(report.id)))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)", (str(event.id), str(report.id), event.model_dump_json()))
        return updated

    def audit_for(self, report_id: UUID) -> list[AuditEvent]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM audit_events WHERE report_id = ? ORDER BY rowid", (str(report_id),)).fetchall()
        return [AuditEvent.model_validate_json(row["payload"]) for row in rows]

    def review_relationship(self, source_id: UUID, candidate_id: UUID, decision: str, rationale: str, actor: str = "demo-operator") -> RelationshipReview:
        review = RelationshipReview(source_report_id=source_id, candidate_report_id=candidate_id,
                                    decision=decision, rationale=rationale, actor=actor)
        with self._connect() as db:
            db.execute("INSERT INTO relationship_reviews VALUES (?, ?, ?, ?)",
                       (str(review.id), str(source_id), str(candidate_id), review.model_dump_json()))
            event = AuditEvent(report_id=source_id, event_type="relationship.reviewed", actor=actor,
                               detail=f"{decision}: {rationale}")
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(source_id), event.model_dump_json()))
        return review

    def relationship_reviews_for(self, report_id: UUID) -> list[RelationshipReview]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT payload FROM relationship_reviews WHERE source_report_id = ? OR candidate_report_id = ? ORDER BY rowid DESC",
                (str(report_id), str(report_id)),
            ).fetchall()
        return [RelationshipReview.model_validate_json(row["payload"]) for row in rows]

    def create_work_order(self, report_id: UUID, data: WorkOrderCreate, actor: str = "demo-operator") -> WorkOrder:
        order = WorkOrder(report_id=report_id, **data.model_dump())
        assignment = f" Assigned to {order.assignee} [{order.assignee_id}]." if order.assignee_id else (
            f" Legacy owner label: {order.assignee}." if order.assignee else " No owner assigned."
        )
        event = AuditEvent(report_id=report_id, event_type="work_order.created", actor=actor,
                           detail=f"Created work order {order.id}: {order.title}.{assignment}")
        with self._connect() as db:
            db.execute("INSERT INTO work_orders VALUES (?, ?, ?)",
                       (str(order.id), str(report_id), order.model_dump_json()))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(report_id), event.model_dump_json()))
        return order

    def list_work_orders(self, report_id: UUID | None = None) -> list[WorkOrder]:
        with self._connect() as db:
            if report_id:
                rows = db.execute("SELECT payload FROM work_orders WHERE report_id = ? ORDER BY rowid DESC",
                                  (str(report_id),)).fetchall()
            else:
                rows = db.execute("SELECT payload FROM work_orders ORDER BY rowid DESC").fetchall()
        return [WorkOrder.model_validate_json(row["payload"]) for row in rows]

    def get_work_order(self, order_id: UUID) -> WorkOrder | None:
        with self._connect() as db:
            row = db.execute("SELECT payload FROM work_orders WHERE id = ?", (str(order_id),)).fetchone()
        return WorkOrder.model_validate_json(row["payload"]) if row else None

    def update_work_order(self, order: WorkOrder, changes: WorkOrderUpdate, actor: str = "demo-operator") -> WorkOrder:
        patch = changes.model_dump(exclude_unset=True)
        updated = order.model_copy(update={**patch, "updated_at": utc_now()})
        details = []
        if "assignee_id" in patch or "assignee" in patch:
            old_owner = f"{order.assignee or 'Unassigned'} [{order.assignee_id or 'no staff ID'}]"
            new_owner = f"{updated.assignee or 'Unassigned'} [{updated.assignee_id or 'no staff ID'}]"
            details.append(f"owner changed: {old_owner} -> {new_owner}")
        for field in sorted(set(patch) - {"assignee", "assignee_id"}):
            details.append(f"{field} updated")
        event = AuditEvent(report_id=order.report_id, event_type="work_order.updated", actor=actor,
                           detail=f"Work order {order.id} updated: {'; '.join(details) or 'no fields'}")
        with self._connect() as db:
            db.execute("UPDATE work_orders SET payload = ? WHERE id = ?",
                       (updated.model_dump_json(), str(order.id)))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(order.report_id), event.model_dump_json()))
        return updated

    def change_work_order_status(self, order: WorkOrder, status: WorkOrderStatus, note: str,
                                 actor: str = "demo-operator") -> WorkOrder:
        updated = order.model_copy(update={"status": status, "updated_at": utc_now()})
        event = AuditEvent(report_id=order.report_id, event_type="work_order.status_changed", actor=actor,
                           detail=f"Work order {order.id}: {order.status.value} -> {status.value}: {note}")
        with self._connect() as db:
            db.execute("UPDATE work_orders SET payload = ? WHERE id = ?",
                       (updated.model_dump_json(), str(order.id)))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(order.report_id), event.model_dump_json()))
        return updated

    def add_evidence(self, record: EvidenceRecord, storage_name: str) -> EvidenceRecord:
        event = AuditEvent(report_id=record.report_id, event_type="evidence.uploaded",
                           actor=record.uploaded_by,
                           detail=f"Evidence {record.id} uploaded: {record.original_name} ({record.size_bytes} bytes, SHA-256 {record.sha256})")
        with self._connect() as db:
            db.execute("INSERT INTO evidence_records VALUES (?, ?, ?, ?)",
                       (str(record.id), str(record.report_id), record.model_dump_json(), storage_name))
            db.execute("INSERT INTO audit_events VALUES (?, ?, ?)",
                       (str(event.id), str(record.report_id), event.model_dump_json()))
        return record

    def evidence_for(self, report_id: UUID) -> list[EvidenceRecord]:
        with self._connect() as db:
            rows = db.execute("SELECT payload FROM evidence_records WHERE report_id = ? ORDER BY rowid DESC",
                              (str(report_id),)).fetchall()
        return [EvidenceRecord.model_validate_json(row["payload"]) for row in rows]

    def evidence_file(self, evidence_id: UUID):
        with self._connect() as db:
            row = db.execute("SELECT payload, storage_name FROM evidence_records WHERE id = ?",
                             (str(evidence_id),)).fetchone()
        if row is None:
            return None
        return EvidenceRecord.model_validate_json(row["payload"]), row["storage_name"]


    def consume_public_intake_quota(self, client_key: str, now_epoch: int,
                                    window_seconds: int, max_requests: int) -> tuple[bool, int]:
        """Atomically consume one fixed-window public-intake request.

        Returns (allowed, retry_after_seconds). The caller must supply a keyed,
        non-raw client identifier; this table never stores a plain IP address.
        """
        if window_seconds < 1 or max_requests < 1:
            raise ValueError("Rate-limit window and request limit must be positive")
        window_start = (now_epoch // window_seconds) * window_seconds
        retry_after = max(1, window_start + window_seconds - now_epoch)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT request_count FROM public_intake_limits WHERE client_key = ? AND window_start = ?",
                (client_key, window_start),
            ).fetchone()
            if row and row["request_count"] >= max_requests:
                db.commit()
                return False, retry_after
            db.execute(
                """INSERT INTO public_intake_limits (client_key, window_start, request_count)
                   VALUES (?, ?, 1)
                   ON CONFLICT(client_key, window_start)
                   DO UPDATE SET request_count = request_count + 1""",
                (client_key, window_start),
            )
            # Bound table growth without deleting the active window.
            db.execute("DELETE FROM public_intake_limits WHERE window_start < ?",
                       (window_start - (window_seconds * 2),))
            db.commit()
        return True, 0


    def create_notification(self, notification: StaffNotification) -> StaffNotification:
        with self._connect() as db:
            db.execute("INSERT INTO staff_notifications VALUES (?, ?, ?)",
                       (str(notification.id), notification.recipient_staff_id, notification.model_dump_json()))
        return notification

    def notifications_for(self, staff_id: str, unread_only: bool = False) -> list[StaffNotification]:
        with self._connect() as db:
            if unread_only:
                rows = db.execute(
                    "SELECT payload FROM staff_notifications WHERE recipient_staff_id = ? ORDER BY rowid DESC",
                    (staff_id,),
                ).fetchall()
            else:
                rows = db.execute(
                    "SELECT payload FROM staff_notifications WHERE recipient_staff_id = ? ORDER BY rowid DESC",
                    (staff_id,),
                ).fetchall()
        items = [StaffNotification.model_validate_json(row["payload"]) for row in rows]
        return [item for item in items if item.read_at is None] if unread_only else items

    def mark_notification_read(self, notification_id: UUID, staff_id: str) -> StaffNotification | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT payload FROM staff_notifications WHERE id = ? AND recipient_staff_id = ?",
                (str(notification_id), staff_id),
            ).fetchone()
            if row is None:
                return None
            item = StaffNotification.model_validate_json(row["payload"])
            if item.read_at is None:
                item = item.model_copy(update={"read_at": utc_now()})
                db.execute("UPDATE staff_notifications SET payload = ? WHERE id = ? AND recipient_staff_id = ?",
                           (item.model_dump_json(), str(notification_id), staff_id))
        return item
