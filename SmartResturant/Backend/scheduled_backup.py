
import sqlite3
import logging
from pathlib import Path
from datetime import datetime

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "restaurant.db"

BACKUP_DIR = BASE_DIR / "backups"
BACKUP_DIR.mkdir(exist_ok=True)

LOG_PATH = BACKUP_DIR / "backup.log"

# Configure backup logging
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def create_backup():

    source = None
    destination = None
    backup_path = None

    try:
        if not DB_PATH.exists():
            raise FileNotFoundError(
                f"Database not found: {DB_PATH}"
            )

        # Create timestamped backup
        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_path = (
            BACKUP_DIR /
            f"restaurant_backup_{timestamp}.db"
        )

        # Connect to original and backup databases
        source = sqlite3.connect(DB_PATH)
        destination = sqlite3.connect(backup_path)

        # Safely copy database
        source.backup(destination)

        destination.commit()

        # Verify backup integrity
        integrity = destination.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(
                f"Backup integrity failed: {integrity}"
            )

        # Count preserved orders
        order_count = destination.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        size = backup_path.stat().st_size

        logging.info(
            "Backup successful: %s | Orders: %s | Size: %s bytes",
            backup_path.name,
            order_count,
            size
        )

        print("Backup completed successfully!")
        print("Backup file:", backup_path.name)
        print("Integrity:", integrity)
        print("Orders preserved:", order_count)
        print("Backup size:", size, "bytes")

        return True

    except Exception:
        logging.exception("Database backup failed")
        print("Backup failed. Check backup.log.")
        return False

    finally:
        if source is not None:
            source.close()

        if destination is not None:
            destination.close()

    # This section is reached after successful backup
    # only if execution returns normally.


def remove_old_backups(keep=14):

    backups = sorted(
        BACKUP_DIR.glob("restaurant_backup_*.db"),
        key=lambda file: file.stat().st_mtime,
        reverse=True
    )

    for old_backup in backups[keep:]:
        old_backup.unlink()
        logging.info("Removed old backup: %s", old_backup.name)


if __name__ == "__main__":

    success = create_backup()

    if success:
        remove_old_backups(keep=14)
        print("Backup retention completed.")
    else:
        raise SystemExit(1)
