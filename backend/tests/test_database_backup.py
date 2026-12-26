import sqlite3
import pytest
from scripts.backup_db import backup_database


def test_online_backup_preserves_wal_committed_rows_and_passes_integrity(tmp_path):
    source = tmp_path / "source.sqlite3"
    destination = tmp_path / "backups" / "relay-copy.sqlite3"
    with sqlite3.connect(source) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE reports (id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
        db.execute("INSERT INTO reports (title) VALUES ('Persisted report')")
    saved = backup_database(source, destination)
    assert saved == destination.resolve()
    with sqlite3.connect(destination) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("SELECT title FROM reports").fetchone()[0] == "Persisted report"


def test_backup_refuses_overwrite_and_same_file(tmp_path):
    source = tmp_path / "source.sqlite3"
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE sample (value INTEGER)")
    with pytest.raises(ValueError):
        backup_database(source, source)
    destination = tmp_path / "backup.sqlite3"
    backup_database(source, destination)
    with pytest.raises(FileExistsError):
        backup_database(source, destination)


def test_backup_requires_existing_source(tmp_path):
    with pytest.raises(FileNotFoundError):
        backup_database(tmp_path / "missing.sqlite3", tmp_path / "backup.sqlite3")


def test_restore_creates_verified_new_database_without_overwriting(tmp_path):
    from scripts.restore_db import restore_database

    source = tmp_path / "source.sqlite3"
    backup = tmp_path / "backup.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE records (value TEXT)")
        db.execute("INSERT INTO records VALUES ('restore-check')")
    backup_database(source, backup)
    result = restore_database(backup, restored)
    assert result == restored.resolve()
    with sqlite3.connect(restored) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("SELECT value FROM records").fetchone()[0] == "restore-check"
    with pytest.raises(FileExistsError):
        restore_database(backup, restored)
