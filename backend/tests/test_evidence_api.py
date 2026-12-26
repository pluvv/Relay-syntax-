
import hashlib
import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app, EVIDENCE_DIR

client = TestClient(app)
TOKEN = "relay-evidence-test-token-more-than-24-characters"


def setup_staff(monkeypatch, role="coordinator"):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        TOKEN: {"actor": "Evidence reviewer", "role": role}
    }))


def create_report():
    return client.post("/api/reports", json={
        "title": "Evidence storage test report",
        "description": "A report created to test private evidence storage.",
        "category": "Facilities",
        "location_label": "Evidence test building"
    }).json()


def test_evidence_upload_is_private_audited_and_download_requires_staff(monkeypatch, tmp_path):
    setup_staff(monkeypatch)
    monkeypatch.setattr("app.main.EVIDENCE_DIR", tmp_path)
    report = create_report()
    payload = b"\x89PNG\r\n\x1a\n" + b"synthetic-image-content"
    response = client.post(
        f"/api/reports/{report['id']}/evidence",
        headers={"Authorization": f"Bearer {TOKEN}"},
        files={"file": ("../../inspection.png", payload, "image/png")}
    )
    assert response.status_code == 201
    record = response.json()
    assert record["original_name"] == "inspection.png"
    assert record["size_bytes"] == len(payload)
    assert record["sha256"] == hashlib.sha256(payload).hexdigest()
    assert record["uploaded_by"] == "Evidence reviewer"
    assert list(tmp_path.iterdir())
    listing = client.get(f"/api/reports/{report['id']}/evidence", headers={"Authorization": f"Bearer {TOKEN}"})
    assert listing.status_code == 200 and listing.json()[0]["id"] == record["id"]
    denied = client.get(f"/api/evidence/{record['id']}/download")
    assert denied.status_code == 401
    downloaded = client.get(f"/api/evidence/{record['id']}/download", headers={"Authorization": f"Bearer {TOKEN}"})
    assert downloaded.status_code == 200 and downloaded.content == payload
    audit = client.get(f"/api/reports/{report['id']}/audit", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    assert any(event["event_type"] == "evidence.uploaded" and "SHA-256" in event["detail"] for event in audit)


def test_evidence_rejects_mismatched_type_and_unsupported_formats(monkeypatch, tmp_path):
    setup_staff(monkeypatch)
    monkeypatch.setattr("app.main.EVIDENCE_DIR", tmp_path)
    report = create_report()
    headers = {"Authorization": f"Bearer {TOKEN}"}
    mismatch = client.post(f"/api/reports/{report['id']}/evidence", headers=headers,
                           files={"file": ("fake.png", b"not-a-png", "image/png")})
    assert mismatch.status_code == 415
    unsupported = client.post(f"/api/reports/{report['id']}/evidence", headers=headers,
                              files={"file": ("script.txt", b"hello world", "text/plain")})
    assert unsupported.status_code == 415
    assert not list(tmp_path.iterdir())


def test_viewer_cannot_upload_evidence(monkeypatch, tmp_path):
    setup_staff(monkeypatch, "viewer")
    monkeypatch.setattr("app.main.EVIDENCE_DIR", tmp_path)
    report = create_report()
    response = client.post(f"/api/reports/{report['id']}/evidence",
                           headers={"Authorization": f"Bearer {TOKEN}"},
                           files={"file": ("photo.png", b"\x89PNG\r\n\x1a\n" + b"sample", "image/png")})
    assert response.status_code == 403
    assert not list(tmp_path.iterdir())
