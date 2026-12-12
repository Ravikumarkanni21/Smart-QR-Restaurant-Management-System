
import sqlite3
from pathlib import Path

# Backend folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Backup folder
BACKUP_DIR = BASE_DIR / "backups"

# Find latest backup
backup_files = sorted(
    BACKUP_DIR.glob("restaurant_backup_*.db"),
    key=lambda file: file.stat().st_mtime,
    reverse=True
)

if not backup_files:
    print("No backup file found!")
    raise SystemExit

backup_path = backup_files[0]

conn = sqlite3.connect(backup_path)

try:
    # Database integrity
    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    print("Backup:", backup_path.name)
    print("Integrity check:", integrity)

    # List tables
    tables = conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
    """).fetchall()

    print("\nDatabase tables:")

    for table in tables:
        print("-", table[0])

    # Count orders
    orders = conn.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    print("\nOrders preserved:", orders)

finally:
    conn.close()
