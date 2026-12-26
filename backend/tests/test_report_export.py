import csv
import io

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
COORDINATOR_TOKEN = "c" * 40
VIEWER_TOKEN = "v" * 40


def configure_tokens(monkeypatch):
    monkeypatch.setenv("RELAY_STAFF_TOKENS", (
        '{"' + COORDINATOR_TOKEN + '":{"actor":"Coordinator","role":"coordinator","staff_id":"coord-01"},'
        '"' + VIEWER_TOKEN + '":{"actor":"Viewer","role":"viewer","staff_id":"view-01"}}'
    ))
    monkeypatch.delenv("RELAY_ENV", raising=False)


def test_coordinator_can_export_minimal_case_register(monkeypatch):
    configure_tokens(monkeypatch)
    created = client.post("/api/reports", json={
        "title": "Routine light inspection",
        "description": "Private narrative should not appear in register export.",
        "category": "electrical",
        "location_label": "Library",
    })
    assert created.status_code == 201

    response = client.get("/api/exports/reports.csv",
                          headers={"Authorization": f"Bearer {COORDINATOR_TOKEN}"})
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert 'attachment; filename="relay-case-register.csv"' in response.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    exported = next(row for row in rows if row["report_id"] == created.json()["id"])
    assert exported["title"] == "Routine light inspection"
    assert "description" not in exported
    assert "Private narrative" not in response.text
    assert response.headers["cache-control"] == "no-store"


def test_csv_export_is_role_gated(monkeypatch):
    configure_tokens(monkeypatch)
    response = client.get("/api/exports/reports.csv",
                          headers={"Authorization": f"Bearer {VIEWER_TOKEN}"})
    assert response.status_code == 403


def test_csv_export_rejects_unknown_status(monkeypatch):
    configure_tokens(monkeypatch)
    response = client.get("/api/exports/reports.csv?status=not-a-status",
                          headers={"Authorization": f"Bearer {COORDINATOR_TOKEN}"})
    assert response.status_code == 422


def test_csv_export_neutralises_spreadsheet_formulas(monkeypatch):
    configure_tokens(monkeypatch)
    created = client.post("/api/reports", json={
        "title": "=HYPERLINK(\"https://example.invalid\",\"click\")",
        "description": "Formula injection test",
        "category": "facilities",
        "location_label": "  +SUM(1,1)",
    })
    assert created.status_code == 201
    response = client.get("/api/exports/reports.csv",
                          headers={"Authorization": f"Bearer {COORDINATOR_TOKEN}"})
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    exported = next(row for row in rows if row["report_id"] == created.json()["id"])
    assert exported["title"].startswith("'=")
    assert exported["location"].startswith("'") and exported["location"].lstrip("' ").startswith("+")


def test_csv_export_can_filter_by_status(monkeypatch):
    configure_tokens(monkeypatch)
    created = client.post("/api/reports", json={
        "title": "Filterable report", "description": "A sufficiently detailed test description.", "category": "facilities",
        "location_label": "East block",
    })
    assert created.status_code == 201
    response = client.get("/api/exports/reports.csv?status=received",
                          headers={"Authorization": f"Bearer {COORDINATOR_TOKEN}"})
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert all(row["status"] == "received" for row in rows)
    assert any(row["report_id"] == created.json()["id"] for row in rows)
