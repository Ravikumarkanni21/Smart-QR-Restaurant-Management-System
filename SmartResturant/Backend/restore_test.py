
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BACKUP_DIR = BASE_DIR / "backups"

# Find latest backup
backup_files = sorted(
    BACKUP_DIR.glob("restaurant_backup_*.db"),
    key=lambda file: file.stat().st_mtime,
    reverse=True
)

if not backup_files:
    print("No backup available!")
    raise SystemExit

backup_path = backup_files[0]

# Separate test database
restore_path = BASE_DIR / "restaurant_restore_test.db"

source = sqlite3.connect(backup_path)
destination = sqlite3.connect(restore_path)

try:
    source.backup(destination)

    integrity = destination.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    order_count = destination.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    print("Restore completed!")
    print("Integrity:", integrity)
    print("Orders recovered:", order_count)
    print("Restored database:", restore_path)

finally:
    source.close()
    destination.close()
