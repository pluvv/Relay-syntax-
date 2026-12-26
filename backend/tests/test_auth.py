import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
TOKEN = "relay-test-token-with-more-than-24-characters"


def create_report():
    return client.post("/api/reports", json={
        "title": "Authentication test report",
        "description": "A sufficiently detailed report used to test staff permissions.",
        "category": "Facilities",
        "location_label": "Test building",
    })


def test_development_mode_uses_explicit_demo_identity(monkeypatch):
    monkeypatch.delenv("RELAY_STAFF_TOKENS", raising=False)
    monkeypatch.setenv("RELAY_ENV", "development")
    response = client.get("/api/session")
    assert response.status_code == 200
    assert response.json()["demo"] is True
    assert response.json()["role"] == "admin"


def test_production_fails_closed_without_staff_tokens(monkeypatch):
    monkeypatch.delenv("RELAY_STAFF_TOKENS", raising=False)
    monkeypatch.setenv("RELAY_ENV", "production")
    assert client.get("/api/reports").status_code == 503
    # Public intake remains available without staff credentials.
    assert create_report().status_code == 201


def test_invalid_and_missing_bearer_tokens_are_rejected(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Campus coordinator", "role": "coordinator"}
    }))
    assert client.get("/api/reports").status_code == 401
    assert client.get("/api/reports", headers={"Authorization": "Bearer invalid-token"}).status_code == 401


def test_role_permissions_are_enforced_server_side(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Read-only auditor", "role": "viewer"}
    }))
    assert client.get("/api/reports", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 200
    report = create_report().json()
    denied = client.post(f"/api/reports/{report['id']}/work-orders", headers={"Authorization": f"Bearer {TOKEN}"}, json={
        "title": "Inspect the reported equipment",
        "description": "Inspect the reported equipment and document the result."
    })
    assert denied.status_code == 403


def test_operator_can_create_work_orders_and_actor_is_audited(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Facilities operator", "role": "operator"}
    }))
    report = create_report().json()
    response = client.post(f"/api/reports/{report['id']}/work-orders", headers={"Authorization": f"Bearer {TOKEN}"}, json={
        "title": "Inspect the reported equipment",
        "description": "Inspect the reported equipment and document the result."
    })
    assert response.status_code == 201
    audit = client.get(f"/api/reports/{report['id']}/audit", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    created = next(event for event in audit if event["event_type"] == "work_order.created")
    assert created["actor"] == "Facilities operator"


def test_verifier_role_can_verify_but_cannot_manage_work_orders(monkeypatch):
    verifier_token = "relay-verifier-token-with-more-than-24-characters"
    coordinator_token = "relay-coordinator-token-with-more-than-24-characters"
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        verifier_token: {"actor": "Independent verifier", "role": "verifier"},
        coordinator_token: {"actor": "Campus coordinator", "role": "coordinator"}
    }))
    report = create_report().json()
    coordinator = {"Authorization": f"Bearer {coordinator_token}"}
    for status, note in [("under_review", "Coordinator begins initial review."), ("accepted", "Report accepted for facilities action."), ("in_progress", "Facilities team begins the work."), ("awaiting_verification", "Work reported complete for independent verification.")]:
        changed = client.post(f"/api/reports/{report['id']}/status", headers=coordinator, json={"status": status, "note": note})
        assert changed.status_code == 200
    verifier = {"Authorization": f"Bearer {verifier_token}"}
    verified = client.post(f"/api/reports/{report['id']}/verify", headers=verifier, json={
        "evidence_kind": "on_site_inspection",
        "evidence_details": "Independent inspection found the reported area dry and the repair intact."
    })
    assert verified.status_code == 200
    denied = client.post(f"/api/reports/{report['id']}/work-orders", headers=verifier, json={
        "title": "Inspect the reported equipment",
        "description": "Inspect the reported equipment and document the result."
    })
    assert denied.status_code == 403

def test_production_rejects_malformed_staff_token_configuration(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", "not-json")
    assert client.get("/api/reports").status_code == 503


def test_staff_token_configuration_rejects_weak_tokens_and_oversized_actor(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    weak = {"short-token": {"actor": "Coordinator", "role": "coordinator"}}
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps(weak))
    assert client.get("/api/session").status_code == 503

    long_actor = {
        "relay-strong-token-with-more-than-thirty-two-characters": {
            "actor": "A" * 81, "role": "coordinator"
        }
    }
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps(long_actor))
    assert client.get("/api/session").status_code == 503


def test_expired_staff_token_is_rejected_and_not_listed(monkeypatch):
    import datetime
    expired = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=1)).isoformat()
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Former coordinator", "role": "coordinator", "expires_at": expired}
    }))
    assert client.get("/api/session", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 401
    assert client.get("/api/staff", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 401


def test_unexpired_staff_token_remains_available(monkeypatch):
    import datetime
    future = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)).isoformat()
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Current coordinator", "role": "coordinator", "expires_at": future}
    }))
    headers = {"Authorization": f"Bearer {TOKEN}"}
    assert client.get("/api/session", headers=headers).status_code == 200
    assert client.get("/api/staff", headers=headers).json()[0]["actor"] == "Current coordinator"


def test_staff_token_expiry_requires_timezone(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Coordinator", "role": "coordinator", "expires_at": "2030-01-01T00:00:00"}
    }))
    assert client.get("/api/session").status_code == 503
