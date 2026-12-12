
import sqlite3
from pathlib import Path
from getpass import getpass
from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent / "restaurant.db"

username = input("Enter admin username: ").strip()
password = getpass("Create admin password: ")
confirm_password = getpass("Confirm password: ")

if not username:
    print("Username cannot be empty.")
elif len(password) < 8:
    print("Password must contain at least 8 characters.")
elif password != confirm_password:
    print("Passwords do not match.")
else:
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS staff_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    try:
        conn.execute("""
            INSERT INTO staff_users (username, password_hash)
            VALUES (?, ?)
        """, (username, generate_password_hash(password)))

        conn.commit()
        print("Admin account created successfully!")

    except sqlite3.IntegrityError:
        print("This username already exists.")

    finally:
        conn.close()
