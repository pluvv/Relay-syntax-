import json
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
COORDINATOR = "relay-geo-coordinator-token-long-enough"
VIEWER = "relay-geo-viewer-token-long-enough"


def staff(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", json.dumps({
        COORDINATOR: {"actor": "Geo Coordinator", "role": "coordinator"},
        VIEWER: {"actor": "Geo Viewer", "role": "viewer"}
    }))


def report():
    return client.post("/api/reports", json={
        "title": "Coordinate capture test",
        "description": "A synthetic report used to test location provenance.",
        "category": "Facilities",
        "location_label": "Test building, ground floor"
    }).json()


def test_coordinator_can_record_coordinates_and_map_feed_uses_only_recorded_points(monkeypatch):
    staff(monkeypatch)
    created = report()
    headers = {"Authorization": f"Bearer {COORDINATOR}"}
    empty = client.get("/api/locations", headers=headers)
    assert empty.status_code == 200
    assert all(item["report_id"] != created["id"] for item in empty.json())
    response = client.patch(f"/api/reports/{created['id']}/location", headers=headers, json={
        "latitude": 30.9010, "longitude": 75.8573, "accuracy_m": 8,
        "method": "manual_gps", "source_note": "Coordinates captured on site using a GPS-enabled device."
    })
    assert response.status_code == 200
    updated = response.json()
    assert updated["latitude"] == 30.901
    assert updated["longitude"] == 75.8573
    assert updated["location_method"] == "manual_gps"
    mapped = client.get("/api/locations", headers=headers)
    assert mapped.status_code == 200
    point = next(item for item in mapped.json() if item["report_id"] == created["id"])
    assert point["method"] == "manual_gps"
    audit = client.get(f"/api/reports/{created['id']}/audit", headers=headers).json()
    assert any(item["event_type"] == "report.location_recorded" and "Coordinates captured on site" in item["detail"] and "latitude=30.901" in item["detail"] for item in audit)


def test_viewer_cannot_change_location_and_invalid_coordinates_are_rejected(monkeypatch):
    staff(monkeypatch)
    created = report()
    headers = {"Authorization": f"Bearer {VIEWER}"}
    payload = {"latitude": 30.9, "longitude": 75.8, "method": "manual_gps",
               "source_note": "Coordinates captured from an onsite GPS reading."}
    denied = client.patch(f"/api/reports/{created['id']}/location", headers=headers, json=payload)
    assert denied.status_code == 403
    coord_headers = {"Authorization": f"Bearer {COORDINATOR}"}
    invalid = client.patch(f"/api/reports/{created['id']}/location", headers=coord_headers,
                           json={**payload, "latitude": 190})
    assert invalid.status_code == 422
    assert all(item["report_id"] != created["id"] for item in client.get("/api/locations", headers=coord_headers).json())

def test_proximity_endpoint_returns_nearby_pairs_without_claiming_shared_cause(monkeypatch):
    staff(monkeypatch)
    headers = {"Authorization": f"Bearer {COORDINATOR}"}
    first, second, distant = report(), report(), report()
    coordinates = [
        (first, 30.9010, 75.8570),
        (second, 30.9010, 75.8575),
        (distant, 30.9100, 75.8700),
    ]
    for item, latitude, longitude in coordinates:
        response = client.patch(f"/api/reports/{item['id']}/location", headers=headers, json={
            "latitude": latitude, "longitude": longitude, "method": "manual_gps",
            "source_note": "Synthetic GPS coordinate for proximity algorithm testing."
        })
        assert response.status_code == 200
    result = client.get("/api/locations/proximity?radius_m=100", headers=headers)
    assert result.status_code == 200
    payload = result.json()
    assert payload["method"] == "haversine-distance-v1"
    assert "does not establish a shared incident" in payload["notice"]
    assert any({pair["first"]["report_id"], pair["second"]["report_id"]} == {first["id"], second["id"]}
               for pair in payload["pairs"])
    assert all(distant["id"] not in {pair["first"]["report_id"], pair["second"]["report_id"]}
               for pair in payload["pairs"])
    assert client.get("/api/locations/proximity?radius_m=5", headers=headers).status_code == 422
