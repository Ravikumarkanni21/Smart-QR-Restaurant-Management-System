
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "restaurant.db"

initial_stock = {
    "Veg Burger": 20,
    "Butter Iddli": 30,
    "Masala Dosa": 15,
    "Paneer Pizza": 10
}

conn = sqlite3.connect(DB_PATH)

conn.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT UNIQUE NOT NULL,
        stock_quantity INTEGER NOT NULL DEFAULT 0
            CHECK(stock_quantity >= 0),
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
""")

for item_name, quantity in initial_stock.items():
    conn.execute("""
        INSERT OR IGNORE INTO inventory
        (item_name, stock_quantity)
        VALUES (?, ?)
    """, (item_name, quantity))

conn.commit()
conn.close()

print("Inventory table created successfully!")
print("Initial stock added without overwriting existing stock.")
