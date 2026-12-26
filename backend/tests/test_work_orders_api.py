from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_report():
    response = client.post("/api/reports", json={
        "title": "Work order parent report",
        "description": "A sufficiently detailed synthetic report for a work order.",
        "category": "Facilities",
        "location_label": "Test building level one",
    })
    assert response.status_code == 201
    return response.json()


def make_order(report_id):
    return client.post(f"/api/reports/{report_id}/work-orders", json={
        "title": "Inspect and repair leaking pipe",
        "description": "Inspect the pipe joint, isolate the leak and document the repair.",
        "assignee": "Facilities team",
        "due_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
    })


def test_work_order_creation_listing_and_parent_link():
    report = make_report()
    created = make_order(report["id"])
    assert created.status_code == 201
    order = created.json()
    assert order["report_id"] == report["id"]
    assert order["assignee"] == "Facilities team"
    assert client.get(f"/api/reports/{report['id']}/work-orders").json()[0]["id"] == order["id"]
    assert any(item["id"] == order["id"] for item in client.get("/api/work-orders").json())


def test_work_order_assignment_and_due_date_can_be_updated():
    report = make_report()
    order = make_order(report["id"]).json()
    response = client.patch(f"/api/work-orders/{order['id']}", json={
        "assignee": "Electrical team",
        "due_at": None,
    })
    assert response.status_code == 200
    assert response.json()["assignee"] == "Electrical team"
    assert response.json()["due_at"] is None


def test_work_order_status_transitions_and_audit_history():
    report = make_report()
    order = make_order(report["id"]).json()
    started = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "Technician has accepted the task."
    })
    assert started.status_code == 200
    completed = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "completed", "note": "Repair completed and area cleaned."
    })
    assert completed.status_code == 200
    audit = client.get(f"/api/reports/{report['id']}/audit").json()
    assert any(item["event_type"] == "work_order.created" for item in audit)
    assert any(item["event_type"] == "work_order.status_changed" for item in audit)


def test_completed_work_order_cannot_be_reopened():
    report = make_report()
    order = make_order(report["id"]).json()
    client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "Work accepted by the team."
    })
    client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "completed", "note": "Work completed and checked."
    })
    rejected = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "Trying to reopen a closed task."
    })
    assert rejected.status_code == 409


def test_work_order_requires_existing_parent_report():
    import uuid
    response = client.post(f"/api/reports/{uuid.uuid4()}/work-orders", json={
        "title": "Inspect the reported fault",
        "description": "Inspect the issue and document the next action.",
    })
    assert response.status_code == 404


def test_work_order_cannot_be_created_for_verified_report():
    report = make_report()
    client.post(f"/api/reports/{report['id']}/status", json={
        "status": "under_review", "note": "Coordinator begins review."
    })
    client.post(f"/api/reports/{report['id']}/status", json={
        "status": "accepted", "note": "Report accepted for action."
    })
    client.post(f"/api/reports/{report['id']}/status", json={
        "status": "in_progress", "note": "Work has started."
    })
    client.post(f"/api/reports/{report['id']}/status", json={
        "status": "awaiting_verification", "note": "Work is ready for verification."
    })
    client.post(f"/api/reports/{report['id']}/verify", json={
        "evidence_kind": "on_site_inspection",
        "evidence_details": "An on-site inspection confirmed the reported issue has been addressed."
    })
    response = make_order(report["id"])
    assert response.status_code == 409


def test_work_order_title_cannot_be_cleared():
    report = make_report()
    order = make_order(report["id"]).json()
    response = client.patch(f"/api/work-orders/{order['id']}", json={"title": None})
    assert response.status_code == 422


def test_blocked_work_order_can_resume_with_audited_transitions():
    report = make_report()
    order = make_order(report["id"]).json()
    blocked = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "blocked", "note": "A required replacement part is unavailable."
    })
    assert blocked.status_code == 409
    client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "Technician has started the assigned task."
    })
    blocked = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "blocked", "note": "The repair requires a replacement component."
    })
    assert blocked.status_code == 200
    resumed = client.post(f"/api/work-orders/{order['id']}/status", json={
        "status": "in_progress", "note": "The replacement component has arrived."
    })
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "in_progress"


def test_unknown_work_order_returns_not_found():
    import uuid
    response = client.get(f"/api/work-orders/{uuid.uuid4()}")
    assert response.status_code == 404


def test_empty_work_order_patch_is_rejected():
    report = make_report()
    order = make_order(report["id"]).json()
    response = client.patch(f"/api/work-orders/{order['id']}", json={})
    assert response.status_code == 422


def test_global_queue_includes_parent_context_and_supports_filters():
    report = make_report()
    order = make_order(report["id"]).json()
    queue = client.get("/api/work-orders")
    assert queue.status_code == 200
    item = next(row for row in queue.json() if row["id"] == order["id"])
    assert item["report_title"] == report["title"]
    assert item["location_label"] == report["location_label"]
    assert any(row["id"] == order["id"] for row in client.get("/api/work-orders", params={"status":"open"}).json())
    assert any(row["id"] == order["id"] for row in client.get("/api/work-orders", params={"assignee":"FACILITIES"}).json())
    assert not any(row["id"] == order["id"] for row in client.get("/api/work-orders", params={"status":"completed"}).json())


def test_overdue_filter_excludes_completed_work():
    report = make_report()
    response = client.post(f"/api/reports/{report['id']}/work-orders", json={
        "title":"Inspect overdue equipment",
        "description":"Inspect the equipment and document its condition.",
        "due_at":(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
    })
    assert response.status_code == 201
    order = response.json()
    assert any(row["id"] == order["id"] for row in client.get("/api/work-orders", params={"overdue":"true"}).json())
    client.post(f"/api/work-orders/{order['id']}/status", json={
        "status":"in_progress", "note":"Technician started the overdue task."
    })
    client.post(f"/api/work-orders/{order['id']}/status", json={
        "status":"completed", "note":"Task completed and inspected."
    })
    assert not any(row["id"] == order["id"] for row in client.get("/api/work-orders", params={"overdue":"true"}).json())


def test_staff_directory_never_exposes_tokens_and_assigns_by_stable_id(monkeypatch):
    import json
    token = "relay-staff-directory-token-with-more-than-24-characters"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        token: {"staff_id": "operator-17", "actor": "Morgan Lee", "role": "operator"}
    }))
    directory = client.get("/api/staff", headers={"Authorization": f"Bearer {token}"})
    assert directory.status_code == 200
    assert directory.json() == [{"staff_id": "operator-17", "actor": "Morgan Lee", "role": "operator", "assignable": True, "demo": False}]
    assert token not in directory.text


def test_work_order_assignment_requires_active_assignable_staff(monkeypatch):
    import json
    operator_token = "relay-operator-assign-token-with-more-than-24-characters"
    viewer_token = "relay-viewer-assign-token-with-more-than-24-characters"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        operator_token: {"staff_id": "operator-17", "actor": "Morgan Lee", "role": "operator"},
        viewer_token: {"staff_id": "viewer-02", "actor": "Read Only", "role": "viewer"}
    }))
    report = make_report()
    headers = {"Authorization": f"Bearer {operator_token}"}
    created = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Inspect the north stairwell",
        "description": "Inspect the north stairwell and record the repair findings.",
        "assignee_id": "operator-17"
    })
    assert created.status_code == 201
    assert created.json()["assignee_id"] == "operator-17"
    assert created.json()["assignee"] == "Morgan Lee"
    rejected = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Inspect the south stairwell",
        "description": "Inspect the south stairwell and record the repair findings.",
        "assignee_id": "viewer-02"
    })
    assert rejected.status_code == 422


def test_workload_endpoint_counts_active_blocked_and_overdue_assignments(monkeypatch):
    import json
    from datetime import datetime, timedelta, timezone
    token = "relay-workload-operator-token-with-more-than-24-characters"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        token: {"staff_id": "operator-18", "actor": "Alex Rivera", "role": "operator"}
    }))
    report = make_report()
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Inspect the west stairwell",
        "description": "Inspect the west stairwell and document any repair work.",
        "assignee_id": "operator-18",
        "due_at": (datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
    })
    order = created.json()
    assert created.status_code == 201
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=headers, json={
        "status": "in_progress", "note": "Operator has accepted the inspection."
    }).status_code == 200
    assert client.post(f"/api/work-orders/{order['id']}/status", headers=headers, json={
        "status": "blocked", "note": "Access equipment is not currently available."
    }).status_code == 200
    workload = client.get("/api/staff/workload", headers=headers).json()
    member = next(item for item in workload["staff"] if item["staff_id"] == "operator-18")
    assert member["active_work_orders"] == 1
    assert member["blocked_work_orders"] == 1
    assert member["overdue_work_orders"] == 1


def test_staff_ids_must_be_unique_in_configuration(monkeypatch):
    import json
    first = "relay-duplicate-staff-token-one-with-more-than-24"
    second = "relay-duplicate-staff-token-two-with-more-than-24"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        first: {"staff_id": "same-person", "actor": "Alex One", "role": "operator"},
        second: {"staff_id": "same-person", "actor": "Alex Two", "role": "operator"}
    }))
    response = client.get("/api/staff")
    assert response.status_code == 503


def test_workload_separates_legacy_owner_labels_from_unassigned_work(monkeypatch):
    import json
    token = "relay-legacy-workload-token-more-than-24-characters"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        token: {"staff_id": "ops-legacy-test", "actor": "Legacy Test Operator", "role": "operator"}
    }))
    headers = {"Authorization": f"Bearer {token}"}
    before = client.get("/api/staff/workload", headers=headers).json()
    report = make_report()
    response = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Inspect legacy assigned equipment",
        "description": "Inspect this equipment and record the condition for the site team.",
        "assignee": "Facilities contractor"
    })
    assert response.status_code == 201
    after = client.get("/api/staff/workload", headers=headers).json()
    assert after["legacy_labelled_active_work_orders"] == before["legacy_labelled_active_work_orders"] + 1
    assert after["unassigned_active_work_orders"] == before["unassigned_active_work_orders"]

def test_assignment_suggestions_rank_by_workload_and_require_coordinator(monkeypatch):
    import json
    coordinator_token = "relay-coordinator-suggestions-token-strong-2026"
    operator_token = "relay-operator-suggestions-token-strong-2026"
    viewer_token = "relay-viewer-suggestions-token-strong-2026"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        coordinator_token: {"staff_id": "coord-suggest", "actor": "Case Coordinator", "role": "coordinator"},
        operator_token: {"staff_id": "operator-busy", "actor": "Busy Operator", "role": "operator"},
        viewer_token: {"staff_id": "viewer-suggest", "actor": "Read Only", "role": "viewer"}
    }))
    headers = {"Authorization": f"Bearer {coordinator_token}"}
    report = make_report()
    busy = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Existing assigned task",
        "description": "An existing active task used to test workload ranking.",
        "assignee_id": "operator-busy"
    })
    target = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "New task needing an owner",
        "description": "A new task that needs a coordinator-approved staff assignment."
    })
    assert busy.status_code == 201 and target.status_code == 201

    denied_operator = client.get(
        f"/api/work-orders/{target.json()['id']}/assignment-suggestions",
        headers={"Authorization": f"Bearer {operator_token}"}
    )
    denied_viewer = client.get(
        f"/api/work-orders/{target.json()['id']}/assignment-suggestions",
        headers={"Authorization": f"Bearer {viewer_token}"}
    )
    assert denied_operator.status_code == 403
    assert denied_viewer.status_code == 403

    response = client.get(
        f"/api/work-orders/{target.json()['id']}/assignment-suggestions",
        headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["suggestions"][0]["staff_id"] == "coord-suggest"
    assert data["suggestions"][1]["staff_id"] == "operator-busy"
    assert data["suggestions"][1]["active_work_orders"] == 1
    assert "confirm skills, availability and location" in data["suggestions"][1]["reason"]
    assert "must confirm suitability" in data["notice"]


def test_assignment_suggestions_exclude_current_assignee_and_closed_work(monkeypatch):
    import json
    token = "relay-coordinator-suggestions-closed-strong-2026"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        token: {"staff_id": "coord-closed", "actor": "Closing Coordinator", "role": "coordinator"},
        "relay-operator-suggestions-closed-strong-2026": {
            "staff_id": "operator-closed", "actor": "Assigned Operator", "role": "operator"
        }
    }))
    headers = {"Authorization": f"Bearer {token}"}
    report = make_report()
    created = client.post(f"/api/reports/{report['id']}/work-orders", headers=headers, json={
        "title": "Assigned maintenance task",
        "description": "A task used to verify assignment suggestion exclusions.",
        "assignee_id": "operator-closed"
    })
    order = created.json()
    response = client.get(f"/api/work-orders/{order['id']}/assignment-suggestions", headers=headers)
    assert response.status_code == 200
    assert all(item["staff_id"] != "operator-closed" for item in response.json()["suggestions"])
    completed = client.post(f"/api/work-orders/{order['id']}/status", headers=headers, json={
        "status": "in_progress", "note": "Work started for the exclusion test."
    })
    assert completed.status_code == 200
    completed = client.post(f"/api/work-orders/{order['id']}/status", headers=headers, json={
        "status": "completed", "note": "Work completed for the exclusion test."
    })
    assert completed.status_code == 200
    closed_suggestions = client.get(f"/api/work-orders/{order['id']}/assignment-suggestions", headers=headers)
    assert closed_suggestions.status_code == 409
