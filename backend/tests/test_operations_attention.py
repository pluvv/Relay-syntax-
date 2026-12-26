from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_report(title: str):
    response = client.post("/api/reports", json={
        "title": title,
        "description": "A sufficiently detailed report for the operations attention queue.",
        "category": "Facilities",
        "location_label": "North campus building",
    })
    assert response.status_code == 201
    return response.json()


def test_attention_queue_reports_overdue_active_work_with_parent_context():
    report = create_report("Attention queue overdue work test")
    response = client.post(f"/api/reports/{report['id']}/work-orders", json={
        "title": "Inspect overdue water valve",
        "description": "Inspect the valve, document the condition and record next steps.",
        "due_at": (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat(),
    })
    assert response.status_code == 201
    order = response.json()

    queue = client.get("/api/operations/attention")
    assert queue.status_code == 200
    data = queue.json()
    assert data["overdue_active_work_orders"] >= 1
    match = next(item for item in data["overdue_work_orders"]
                 if item["work_order_id"] == order["id"])
    assert match["report_id"] == report["id"]
    assert match["report_title"] == report["title"]
    assert match["location_label"] == report["location_label"]
    assert match["hours_overdue"] >= 3.9
    assert "not contractual SLA breaches" in data["notice"]


def test_attention_queue_excludes_completed_work_orders():
    report = create_report("Attention queue completed work test")
    response = client.post(f"/api/reports/{report['id']}/work-orders", json={
        "title": "Complete overdue equipment inspection",
        "description": "Inspect the equipment and document the completed work.",
        "due_at": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
    })
    assert response.status_code == 201
    order = response.json()
    started = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "Inspection has started."
    })
    assert started.status_code == 200
    completed = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "completed", "note": "Inspection completed and documented."
    })
    assert completed.status_code == 200

    queue = client.get("/api/operations/attention").json()
    assert not any(item["work_order_id"] == order["id"]
                   for item in queue["overdue_work_orders"])


def test_attention_queue_validates_staleness_window():
    assert client.get("/api/operations/attention", params={"stale_after_hours": 0}).status_code == 422
    assert client.get("/api/operations/attention", params={"stale_after_hours": 721}).status_code == 422
    valid = client.get("/api/operations/attention", params={"stale_after_hours": 24})
    assert valid.status_code == 200
    assert valid.json()["stale_after_hours"] == 24
