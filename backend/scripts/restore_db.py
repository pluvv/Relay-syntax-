"""Restore a SQLite backup to a new database path without overwriting data."""
import argparse
from pathlib import Path
from scripts.backup_db import backup_database


def restore_database(source_path: str | Path, destination_path: str | Path) -> Path:
    """Restore a backup to a new path and verify its integrity; never overwrite."""
    return backup_database(source_path, destination_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Restore a RELAY SQLite backup to a new database file.")
    parser.add_argument("--source", required=True, help="Existing backup database.")
    parser.add_argument("--output", required=True, help="New database path; existing files are never overwritten.")
    args = parser.parse_args()
    restored = restore_database(Path(args.source), Path(args.output))
    print(f"Restored database created and integrity-checked: {restored}")
    print("This does not restore evidence files. Restore the matching private evidence backup separately.")
    print("Validate the restored database and evidence set before pointing RELAY at this path.")


if __name__ == "__main__":
    main()
