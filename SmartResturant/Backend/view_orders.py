
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "restaurant.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("Using database:", DB_PATH)

cursor.execute("SELECT * FROM orders")
orders = cursor.fetchall()

print("\nALL CUSTOMER ORDERS")

for order in orders:
    print(order)

cursor.execute("SELECT * FROM order_items")
items = cursor.fetchall()

print("\nORDER ITEMS")

for item in items:
    print(item)

conn.close()
