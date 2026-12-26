import pytest
from app.main import configured_cors_origins


def test_development_cors_defaults_to_local_vite_origins(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "development")
    monkeypatch.delenv("RELAY_CORS_ORIGINS", raising=False)
    assert configured_cors_origins() == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_production_cors_is_closed_without_explicit_origins(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.delenv("RELAY_CORS_ORIGINS", raising=False)
    assert configured_cors_origins() == []


def test_production_cors_accepts_explicit_https_origins(monkeypatch):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_CORS_ORIGINS", "https://relay.example.com, https://ops.example.com")
    assert configured_cors_origins() == [
        "https://relay.example.com",
        "https://ops.example.com",
    ]


@pytest.mark.parametrize("origin", [
    "*",
    "http://relay.example.com",
    "https://relay.example.com/app",
    "https://user:password@relay.example.com",
    "ftp://relay.example.com",
])
def test_production_cors_rejects_unsafe_origin_values(monkeypatch, origin):
    monkeypatch.setenv("RELAY_ENV", "production")
    monkeypatch.setenv("RELAY_CORS_ORIGINS", origin)
    with pytest.raises(RuntimeError):
        configured_cors_origins()
