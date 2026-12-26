import pytest
from app.store import Store


def test_public_intake_quota_allows_limit_then_blocks(tmp_path):
    store = Store(tmp_path / "limits.sqlite3")
    assert store.consume_public_intake_quota("client-a", 120, 60, 2) == (True, 0)
    assert store.consume_public_intake_quota("client-a", 121, 60, 2) == (True, 0)
    allowed, retry_after = store.consume_public_intake_quota("client-a", 122, 60, 2)
    assert allowed is False
    assert retry_after == 58


def test_public_intake_quota_separates_clients_and_windows(tmp_path):
    store = Store(tmp_path / "limits.sqlite3")
    assert store.consume_public_intake_quota("client-a", 120, 60, 1) == (True, 0)
    assert store.consume_public_intake_quota("client-b", 120, 60, 1) == (True, 0)
    assert store.consume_public_intake_quota("client-a", 180, 60, 1) == (True, 0)


def test_public_intake_quota_rejects_invalid_configuration(tmp_path):
    store = Store(tmp_path / "limits.sqlite3")
    with pytest.raises(ValueError):
        store.consume_public_intake_quota("client-a", 120, 0, 1)


def test_public_report_endpoint_returns_retry_after_when_limited(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app, store

    monkeypatch.setattr(store, "consume_public_intake_quota", lambda *args: (False, 37))
    response = TestClient(app).post("/api/reports", json={
        "title": "Blocked public submission",
        "description": "This report should be rejected by the configured quota.",
        "category": "facilities",
        "location_label": "North building",
    })
    assert response.status_code == 429
    assert response.headers["retry-after"] == "37"
