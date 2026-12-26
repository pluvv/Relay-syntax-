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
