from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_report_lifecycle_and_audit():
    payload = {"title": "Water near north stairwell", "description": "The floor is wet near the north stairwell landing.", "category": "facilities", "location_label": "North block, level 2"}
    created = client.post("/api/reports", json=payload)
    assert created.status_code == 201
    report = created.json()
    report_id = report["id"]
    assert report["status"] == "received"
    moved = client.post(f"/api/reports/{report_id}/status", json={"status": "under_review", "note": "Coordinator reviewing report"})
    assert moved.status_code == 200
    assert moved.json()["status"] == "under_review"
    audit = client.get(f"/api/reports/{report_id}/audit")
    assert [event["event_type"] for event in audit.json()] == ["report.created", "report.status_changed"]


def test_invalid_transition_is_rejected():
    created = client.post("/api/reports", json={"title": "Broken light in library", "description": "The ceiling light is not working.", "category": "electrical", "location_label": "Library, first floor"}).json()
    response = client.post(f"/api/reports/{created['id']}/status", json={"status": "verified", "note": "Trying to skip workflow"})
    assert response.status_code == 409


def test_missing_report_is_404():
    response = client.get("/api/reports/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
