
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "restaurant.db"

conn = sqlite3.connect(DB_PATH)

conn.execute("""
    CREATE TABLE IF NOT EXISTS waiter_calls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        table_number INTEGER NOT NULL,
        message TEXT DEFAULT 'Customer needs assistance',
        status TEXT NOT NULL DEFAULT 'Pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

conn.commit()
conn.close()

print("Waiter calls table created successfully!")
