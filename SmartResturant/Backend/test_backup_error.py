from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "missing_test.db"

if not DB_PATH.exists():
    print("Test passed: missing database detected.")
else:
    print("Test database exists.")