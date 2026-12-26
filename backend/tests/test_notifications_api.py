from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_assignment_notification_is_private_to_recipient_and_can_be_marked_read(monkeypatch):
    import json
    coordinator_token = "relay-notification-coordinator-token-more-than-24"
    operator_token = "relay-notification-operator-token-more-than-24"
    other_token = "relay-notification-other-operator-token-more-than-24"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        coordinator_token: {"staff_id": "coord-01", "actor": "Campus Coordinator", "role": "coordinator"},
        operator_token: {"staff_id": "ops-01", "actor": "Morgan Lee", "role": "operator"},
        other_token: {"staff_id": "ops-02", "actor": "Alex Rivera", "role": "operator"}
    }))
    report = client.post("/api/reports", json={
        "title": "Notification test report",
        "description": "A detailed report used to test assignment notifications.",
        "category": "Facilities",
        "location_label": "North building",
    }).json()
    coordinator = {"Authorization": f"Bearer {coordinator_token}"}
    created = client.post(f"/api/reports/{report['id']}/work-orders", headers=coordinator, json={
        "title": "Inspect the north corridor",
        "description": "Inspect the north corridor and report the condition found.",
        "assignee_id": "ops-01"
    })
    assert created.status_code == 201
    order = created.json()
    operator = {"Authorization": f"Bearer {operator_token}"}
    other = {"Authorization": f"Bearer {other_token}"}
    inbox = client.get("/api/notifications", headers=operator).json()
    assert inbox["unread_count"] >= 1
    notice = next(item for item in inbox["items"] if item["work_order_id"] == order["id"])
    assert notice["kind"] == "work_assigned"
    assert client.get("/api/notifications", headers=other).json()["unread_count"] == 0
    assert client.patch(f"/api/notifications/{notice['id']}/read", headers=other).status_code == 404
    read = client.patch(f"/api/notifications/{notice['id']}/read", headers=operator)
    assert read.status_code == 200
    assert read.json()["read_at"] is not None
    assert client.get("/api/notifications?unread_only=true", headers=operator).json()["unread_count"] == 0


def test_reassignment_notifies_new_recipient(monkeypatch):
    import json
    coordinator_token = "relay-reassign-coordinator-token-more-than-24"
    first_token = "relay-reassign-first-operator-token-more-than-24"
    second_token = "relay-reassign-second-operator-token-more-than-24"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        coordinator_token: {"staff_id": "coord-02", "actor": "Coordinator", "role": "coordinator"},
        first_token: {"staff_id": "ops-11", "actor": "First Operator", "role": "operator"},
        second_token: {"staff_id": "ops-12", "actor": "Second Operator", "role": "operator"}
    }))
    report = client.post("/api/reports", json={
        "title": "Reassignment notification report",
        "description": "A detailed report used to test reassignment notifications.",
        "category": "Facilities",
        "location_label": "East building",
    }).json()
    coordinator = {"Authorization": f"Bearer {coordinator_token}"}
    created = client.post(f"/api/reports/{report['id']}/work-orders", headers=coordinator, json={
        "title": "Inspect the east corridor",
        "description": "Inspect the east corridor and document the condition found.",
        "assignee_id": "ops-11"
    })
    assert created.status_code == 201
    order = created.json()
    reassigned = client.patch(f"/api/work-orders/{order['id']}", headers=coordinator, json={
        "assignee_id": "ops-12"
    })
    assert reassigned.status_code == 200
    assert reassigned.json()["assignee_id"] == "ops-12"
    second = {"Authorization": f"Bearer {second_token}"}
    inbox = client.get("/api/notifications", headers=second).json()
    notice = next(item for item in inbox["items"] if item["work_order_id"] == order["id"])
    assert notice["kind"] == "work_reassigned"
    assert notice["recipient_staff_id"] == "ops-12"
    first = {"Authorization": f"Bearer {first_token}"}
    old_inbox = client.get("/api/notifications", headers=first).json()
    away_notice = next(item for item in old_inbox["items"] if item["work_order_id"] == order["id"])
    assert away_notice["kind"] == "work_reassigned_away"

    audit = client.get(f"/api/reports/{report['id']}/audit", headers=coordinator).json()
    reassignment_event = next(item for item in audit if item["event_type"] == "work_order.updated")
    assert "First Operator [ops-11] -> Second Operator [ops-12]" in reassignment_event["detail"]



def test_blocked_and_completed_work_notify_coordinators(monkeypatch):
    import json
    coordinator_token = "relay-status-coordinator-token-more-than-24"
    operator_token = "relay-status-operator-token-more-than-24"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        coordinator_token: {"staff_id": "coord-03", "actor": "Duty Coordinator", "role": "coordinator"},
        operator_token: {"staff_id": "ops-21", "actor": "Duty Operator", "role": "operator"}
    }))
    report = client.post("/api/reports", json={
        "title": "Work status notification report",
        "description": "A detailed report used to test coordinator hand-off notifications.",
        "category": "Facilities",
        "location_label": "West building",
    }).json()
    coordinator = {"Authorization": f"Bearer {coordinator_token}"}
    operator = {"Authorization": f"Bearer {operator_token}"}
    order = client.post(f"/api/reports/{report['id']}/work-orders", headers=coordinator, json={
        "title": "Repair the west corridor door",
        "description": "Repair the west corridor door and record the completed work."
    }).json()
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=operator, json={
        "status": "in_progress", "note": "Operator accepted the repair task."
    }).status_code == 200
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=operator, json={
        "status": "blocked", "note": "Replacement parts have not arrived."
    }).status_code == 200
    inbox = client.get("/api/notifications", headers=coordinator).json()
    blocked = next(item for item in inbox["items"] if item["work_order_id"] == order["id"])
    assert blocked["kind"] == "work_blocked"
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=operator, json={
        "status": "in_progress", "note": "Replacement parts have arrived."
    }).status_code == 200
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=operator, json={
        "status": "completed", "note": "Repair is complete and the area is clear."
    }).status_code == 200
    updated_inbox = client.get("/api/notifications", headers=coordinator).json()
    assert any(item["kind"] == "work_completed" and item["work_order_id"] == order["id"] for item in updated_inbox["items"])
