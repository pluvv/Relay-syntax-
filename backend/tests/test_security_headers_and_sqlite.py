from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from app.main import app
from app.store import Store


client = TestClient(app)


def test_browser_security_headers_are_present(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "development")
    monkeypatch.delenv("RELAY_STAFF_TOKENS", raising=False)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=(self)"
    assert "strict-transport-security" not in response.headers


def test_production_adds_hsts_and_private_api_responses_are_not_cached(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_STAFF_TOKENS", '{"relay-security-test-token-long-enough":{"actor":"Security test","role":"viewer"}}')
    health = client.get("/health")
    assert health.headers["strict-transport-security"] == "max-age=31536000"
    response = client.get("/api/reports", headers={"Authorization": "Bearer relay-security-test-token-long-enough"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"


def test_sqlite_store_uses_wal_and_busy_timeout(tmp_path):
    store = Store(tmp_path / "wal-test.sqlite3")
    with store._connect() as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 15000


def test_sqlite_rate_limit_is_atomic_under_concurrent_requests(tmp_path):
    store = Store(tmp_path / "concurrent-limit.sqlite3")
    def consume(_):
        return store.consume_public_intake_quota("same-key", 1_800_000_000, 60, 5)[0]

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(consume, range(24)))
    assert sum(results) == 5
