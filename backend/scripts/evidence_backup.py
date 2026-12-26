"""Integrity-checked backup and restore for RELAY's private evidence directory.

Archives contain only files referenced by the evidence_records table plus a
manifest. Restore always targets a new, empty directory and never overwrites.
"""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from uuid import UUID

MAX_FILE_BYTES = 8 * 1024 * 1024
MANIFEST = "relay-evidence-manifest.json"


def _records(database: Path) -> list[dict]:
    with sqlite3.connect(f"file:{database.resolve().as_posix()}?mode=ro", uri=True, timeout=30) as db:
        rows = db.execute("SELECT payload, storage_name FROM evidence_records ORDER BY rowid").fetchall()
    records = []
    for payload, storage_name in rows:
        item = json.loads(payload)
        records.append({
            "id": item["id"],
            "report_id": item["report_id"],
            "original_name": item["original_name"],
            "media_type": item["media_type"],
            "size_bytes": item["size_bytes"],
            "sha256": item["sha256"],
            "uploaded_by": item["uploaded_by"],
            "storage_name": storage_name,
        })
    return records


def backup_evidence(database: str | Path, evidence_dir: str | Path, output: str | Path) -> Path:
    database, root, output = Path(database).resolve(), Path(evidence_dir).resolve(), Path(output).resolve()
    if not database.is_file():
        raise FileNotFoundError(f"Database does not exist: {database}")
    if not root.is_dir():
        raise FileNotFoundError(f"Evidence directory does not exist: {root}")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite evidence backup: {output}")
    records = _records(database)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {"format": 1, "files": records}
    fd, temp_name = tempfile.mkstemp(prefix=".relay-evidence-", suffix=".zip", dir=output.parent)
    os.close(fd)
    temp = Path(temp_name)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST, json.dumps(manifest, sort_keys=True, indent=2))
            for record in records:
                name = record["storage_name"]
                if not re.fullmatch(r"[0-9a-fA-F-]{36}\.(jpg|png|pdf)", name):
                    raise ValueError(f"Unsafe evidence storage name in database: {name}")
                original_path = root / name
                if original_path.is_symlink():
                    raise ValueError(f"Evidence symlinks are not accepted: {name}")
                path = original_path.resolve()
                if path.parent != root or not path.is_file():
                    raise FileNotFoundError(f"Evidence file is missing or unsafe: {name}")
                data = path.read_bytes()
                if len(data) != record["size_bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                    raise ValueError(f"Evidence integrity check failed before backup: {name}")
                archive.writestr(f"files/{name}", data)
        with zipfile.ZipFile(temp, "r") as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"Evidence archive CRC check failed: {bad}")
        # Hard-link publication is atomic and fails if another process created output.
        try:
            os.link(temp, output)
        except FileExistsError:
            raise FileExistsError(f"Refusing to overwrite evidence backup: {output}")
        temp.unlink(missing_ok=True)
    except Exception:
        temp.unlink(missing_ok=True)
        raise
    return output


def restore_evidence(archive_path: str | Path, destination: str | Path) -> Path:
    archive_path, destination = Path(archive_path).resolve(), Path(destination).resolve()
    if not archive_path.is_file():
        raise FileNotFoundError(f"Evidence backup does not exist: {archive_path}")
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite evidence directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.parent / f".{destination.name}.restore-tmp"
    if temp.exists():
        raise FileExistsError(f"Temporary restore path already exists: {temp}")
    temp.mkdir()
    try:
        with zipfile.ZipFile(archive_path, "r") as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or MANIFEST not in names:
                raise ValueError("Evidence archive has duplicate entries or no manifest")
            manifest = json.loads(archive.read(MANIFEST))
            if manifest.get("format") != 1 or not isinstance(manifest.get("files"), list):
                raise ValueError("Unsupported evidence archive manifest")
            expected = {MANIFEST}
            for record in manifest["files"]:
                name = record["storage_name"]
                if not re.fullmatch(r"[0-9a-fA-F-]{36}\.(jpg|png|pdf)", name):
                    raise ValueError("Manifest contains an unsafe evidence filename")
                entry = f"files/{name}"
                expected.add(entry)
                if entry not in names:
                    raise ValueError(f"Evidence archive is missing {name}")
                data = archive.read(entry)
                if len(data) > MAX_FILE_BYTES or len(data) != record["size_bytes"]:
                    raise ValueError(f"Evidence size check failed for {name}")
                if hashlib.sha256(data).hexdigest() != record["sha256"]:
                    raise ValueError(f"Evidence hash check failed for {name}")
                (temp / name).write_bytes(data)
            if set(names) != expected:
                raise ValueError("Evidence archive contains unexpected files")
            if archive.testzip():
                raise ValueError("Evidence archive CRC check failed")
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite evidence directory: {destination}")
        temp.replace(destination)
    except Exception:
        import shutil
        shutil.rmtree(temp, ignore_errors=True)
        raise
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up or restore RELAY evidence files with SHA-256 verification.")
    sub = parser.add_subparsers(dest="command", required=True)
    backup = sub.add_parser("backup")
    backup.add_argument("--database", default=os.getenv("RELAY_DB_PATH", "relay-local.sqlite3"))
    backup.add_argument("--evidence-dir", default=os.getenv("RELAY_EVIDENCE_DIR", "relay-private-evidence"))
    backup.add_argument("--output", required=True)
    restore = sub.add_parser("restore")
    restore.add_argument("--archive", required=True)
    restore.add_argument("--output-dir", required=True)
    args = parser.parse_args()
    if args.command == "backup":
        result = backup_evidence(args.database, args.evidence_dir, args.output)
        print(f"Evidence backup created and verified: {result}")
    else:
        result = restore_evidence(args.archive, args.output_dir)
        print(f"Evidence restored and SHA-256 verified: {result}")
    print("Restore the matching database backup too; evidence files alone do not recreate report metadata.")


if __name__ == "__main__":
    main()
