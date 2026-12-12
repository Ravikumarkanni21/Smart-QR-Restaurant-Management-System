import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "restaurant.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Check which tables and columns exist before creating indexes
def create_index_if_possible(table, index_name, columns):
    table_info = cursor.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    existing_columns = {row[1] for row in table_info}

    if not table_info or not set(columns).issubset(existing_columns):
        print(f"Skipped {index_name}: table or columns not found.")
        return

    column_sql = ", ".join(columns)

    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS {index_name} "
        f"ON {table} ({column_sql})"
    )

    print(f"Index ready: {index_name}")


# Frequently used database lookups
create_index_if_possible(
    "orders",
    "idx_orders_created_at",
    ["created_at"]
)

create_index_if_possible(
    "order_items",
    "idx_order_items_order_id",
    ["order_id"]
)

create_index_if_possible(
    "waiter_calls",
    "idx_waiter_calls_status_created",
    ["status", "created_at"]
)

conn.commit()

print("\nDatabase indexes:")
indexes = cursor.execute("""
    SELECT name, tbl_name
    FROM sqlite_master
    WHERE type = 'index'
      AND name NOT LIKE 'sqlite_%'
    ORDER BY tbl_name, name
""").fetchall()

for index in indexes:
    print(index)

conn.close()

print("\nDatabase optimization setup completed!")