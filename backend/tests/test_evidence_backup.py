import hashlib
import json
import sqlite3
from uuid import uuid4

import pytest

from scripts.evidence_backup import backup_evidence, restore_evidence


def make_fixture(tmp_path):
    database = tmp_path / "relay.sqlite3"
    evidence_dir = tmp_path / "private-evidence"
    evidence_dir.mkdir()
    evidence_id = str(uuid4())
    report_id = str(uuid4())
    storage_name = f"{evidence_id}.png"
    payload = bytes.fromhex("89504e470d0a1a0a") + b"synthetic-evidence"
    (evidence_dir / storage_name).write_bytes(payload)
    record = {
        "id": evidence_id,
        "report_id": report_id,
        "original_name": "inspection.png",
        "media_type": "image/png",
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "uploaded_by": "Test Operator",
    }
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE evidence_records (id TEXT PRIMARY KEY, report_id TEXT, payload TEXT, storage_name TEXT)")
        db.execute("INSERT INTO evidence_records VALUES (?, ?, ?, ?)",
                   (evidence_id, report_id, json.dumps(record), storage_name))
    return database, evidence_dir, payload, storage_name


def test_evidence_backup_and_restore_verify_hashes(tmp_path):
    database, evidence_dir, payload, storage_name = make_fixture(tmp_path)
    archive = backup_evidence(database, evidence_dir, tmp_path / "evidence.zip")
    restored = restore_evidence(archive, tmp_path / "restored-evidence")
    assert (restored / storage_name).read_bytes() == payload
    with pytest.raises(FileExistsError):
        restore_evidence(archive, restored)


def test_evidence_backup_refuses_modified_source_file(tmp_path):
    database, evidence_dir, _, storage_name = make_fixture(tmp_path)
    (evidence_dir / storage_name).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="integrity"):
        backup_evidence(database, evidence_dir, tmp_path / "evidence.zip")
    assert not (tmp_path / "evidence.zip").exists()


def test_evidence_restore_rejects_archive_tampering_and_cleans_partial_output(tmp_path):
    database, evidence_dir, _, _ = make_fixture(tmp_path)
    archive = backup_evidence(database, evidence_dir, tmp_path / "evidence.zip")
    damaged = tmp_path / "damaged.zip"
    damaged.write_bytes(archive.read_bytes()[:-12])
    destination = tmp_path / "restore-target"
    with pytest.raises(Exception):
        restore_evidence(damaged, destination)
    assert not destination.exists()
    assert not (tmp_path / ".restore-target.restore-tmp").exists()


def test_evidence_backup_requires_database_and_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        backup_evidence(tmp_path / "missing.sqlite3", tmp_path, tmp_path / "out.zip")
