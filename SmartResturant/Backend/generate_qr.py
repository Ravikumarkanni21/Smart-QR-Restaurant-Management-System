import os
import socket
import sqlite3
import sys
from pathlib import Path
import qrcode


def get_local_ip():
    """Return this machine's active LAN IPv4 address."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return socket.gethostbyname(socket.gethostname())
    finally:
        sock.close()


def resolve_base_url():
    if len(sys.argv) >= 3 and sys.argv[1] == "--url":
        return sys.argv[2].rstrip("/")

    env_url = os.environ.get("QR_BASE_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")

    return f"http://{get_local_ip()}:5000"


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "restaurant.db"
QR_DIR = BASE_DIR / "qrcodes"
QR_DIR.mkdir(exist_ok=True)

BASE_URL = resolve_base_url()
print(f"Generating QR codes using BASE_URL: {BASE_URL}")

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
try:
    rest = conn.execute(
        "SELECT id, slug, total_tables FROM restaurants ORDER BY id ASC LIMIT 1"
    ).fetchone()
    rest_id = rest["id"] if rest else 1
    slug = rest["slug"] if rest else "default"
    pins = {
        row["table_number"]: row["pin"]
        for row in conn.execute(
            "SELECT table_number, pin FROM table_pins WHERE restaurant_id = ? ORDER BY table_number",
            (rest_id,)
        ).fetchall()
    }
finally:
    conn.close()

if not pins:
    pins = {t: "" for t in range(1, 11)}

for table, pin in pins.items():
    prefix = f"{BASE_URL}/menu" if slug == "default" else f"{BASE_URL}/r/{slug}/menu"
    url = f"{prefix}?table={table}&pin={pin}" if pin else f"{prefix}?table={table}"
    qr = qrcode.make(url)
    output_path = QR_DIR / f"table_{table}.png"
    qr.save(output_path)
    print(f"Table {table}: {url} -> {output_path.name}")
