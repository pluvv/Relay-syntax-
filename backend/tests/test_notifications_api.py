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
