"""Create a consistent SQLite backup using SQLite's online backup API.

The destination is published atomically and is never overwritten. Evidence files
must be backed up separately.
"""
import argparse
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def backup_database(source_path: str | Path, destination_path: str | Path) -> Path:
    source = Path(source_path).expanduser().resolve()
    destination = Path(destination_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Source database does not exist: {source}")
    if source == destination:
        raise ValueError("Backup destination must differ from the source database")
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite an existing backup: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".relay-db-backup-", suffix=".sqlite3", dir=destination.parent)
    os.close(fd)
    temp = Path(temp_name)
    try:
        with sqlite3.connect(f"file:{source.as_posix()}?mode=ro", uri=True, timeout=30) as source_db:
            with sqlite3.connect(temp, timeout=30) as backup_db:
                source_db.backup(backup_db)
                result = backup_db.execute("PRAGMA integrity_check").fetchone()
                if not result or result[0] != "ok":
                    raise RuntimeError(f"Backup integrity check failed: {result[0] if result else 'no result'}")
        try:
            os.link(temp, destination)
        except FileExistsError:
            raise FileExistsError(f"Refusing to overwrite an existing backup: {destination}")
    except Exception:
        temp.unlink(missing_ok=True)
        raise
    temp.unlink(missing_ok=True)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a consistent RELAY SQLite database backup.")
    parser.add_argument("--source", default=os.getenv("RELAY_DB_PATH", "relay-local.sqlite3"))
    parser.add_argument("--output", help="New backup file path. Existing files are never overwritten.")
    args = parser.parse_args()
    output = args.output or f"backups/relay-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite3"
    saved = backup_database(args.source, output)
    print(f"Database backup created and integrity-checked: {saved}")
    print("Evidence files are not included; back up the configured RELAY_EVIDENCE_DIR separately.")


if __name__ == "__main__":
    main()
