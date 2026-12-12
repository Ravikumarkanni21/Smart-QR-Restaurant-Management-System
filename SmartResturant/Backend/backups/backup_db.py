
import sqlite3
from pathlib import Path
from datetime import datetime

# Backend folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Original database
DB_PATH = BASE_DIR / "restaurant.db"

# Backup folder
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_DIR.mkdir(exist_ok=True)

# Timestamped backup
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP_PATH = BACKUP_DIR / f"restaurant_backup_{timestamp}.db"

try:
    source = sqlite3.connect(DB_PATH)
    destination = sqlite3.connect(BACKUP_PATH)

    with destination:
        source.backup(destination)

    source.close()
    destination.close()

    print("Backup completed successfully!")
    print("Backup location:", BACKUP_PATH)
    print("Backup size:", BACKUP_PATH.stat().st_size, "bytes")

except sqlite3.Error as error:
    print("Backup failed:", error)
