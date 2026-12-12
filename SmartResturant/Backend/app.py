from flask import (
    Flask, request, render_template, jsonify,
    redirect, url_for, session, Response
)
from werkzeug.security import check_password_hash, generate_password_hash
import csv
import io
import os
import re
import secrets
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
import sqlite3

frontend_path = Path(__file__).resolve().parent.parent / "frontend"
db_path = Path(__file__).resolve().parent / "restaurant.db"

app = Flask(
    __name__,
    template_folder=str(frontend_path),
    static_folder=str(frontend_path),
    static_url_path="/static"
)


# Security configuration
def get_secret_key():
    env_key = os.environ.get("FLASK_SECRET_KEY")
    if env_key:
        return env_key

    secret_file = Path(__file__).resolve().parent / ".flask_secret"
    if secret_file.exists():
        stored = secret_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored

    generated = secrets.token_hex(32)
    secret_file.write_text(generated, encoding="utf-8")
    return generated


app.config["SECRET_KEY"] = get_secret_key()
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=60)

DEFAULT_ITEM_IMAGE = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=700&q=85"

DEFAULT_MENU_ITEMS = [
    (
        "Veg Burger",
        120,
        "Fast Food",
        "Crispy vegetable patty with fresh veggies and creamy sauce.",
        "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=700&q=85",
        "POPULAR",
    ),
    (
        "Masala Dosa",
        80,
        "South Indian",
        "Golden crispy dosa served with delicious potato masala.",
        "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=700&q=85",
        "CHEF'S PICK",
    ),
    (
        "Butter Iddli",
        60,
        "South Indian",
        "Soft fluffy iddlis tossed in butter, served with chutney.",
        "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=700&q=85",
        "FRESH & HOT",
    ),
    (
        "Paneer Pizza",
        200,
        "Pizza",
        "Cheesy pizza loaded with paneer and fresh toppings.",
        "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=700&q=85",
        "MUST TRY",
    ),
]


def get_db():
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(conn, table_name, column_name, column_def):
    cols = {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in cols:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def generate_pin():
    return f"{secrets.randbelow(9000) + 1000}"


def sync_table_pins(conn, restaurant_id, total_tables):
    existing_rows = conn.execute("""
        SELECT table_number
        FROM table_pins
        WHERE restaurant_id = ?
    """, (restaurant_id,)).fetchall()
    existing_tables = {row["table_number"] for row in existing_rows}

    for table_num in range(1, total_tables + 1):
        if table_num not in existing_tables:
            conn.execute("""
                INSERT INTO table_pins (restaurant_id, table_number, pin)
                VALUES (?, ?, ?)
            """, (restaurant_id, table_num, generate_pin()))

    conn.execute("""
        DELETE FROM table_pins
        WHERE restaurant_id = ? AND table_number > ?
    """, (restaurant_id, total_tables))


def init_app_db():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS restaurants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                tagline TEXT NOT NULL DEFAULT 'RESTAURANT & CAFE',
                total_tables INTEGER NOT NULL DEFAULT 10,
                gst_rate REAL NOT NULL DEFAULT 5.0,
                wifi_name TEXT NOT NULL DEFAULT 'qwerty',
                wifi_password TEXT NOT NULL DEFAULT '741852963',
                upi_id TEXT NOT NULL DEFAULT 'foodies@upi',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            INSERT OR IGNORE INTO restaurants
            (id, slug, name, tagline, total_tables, gst_rate, wifi_name, wifi_password, upi_id)
            VALUES (1, 'default', 'Foodie''s', 'RESTAURANT & CAFE', 10, 5.0, 'qwerty', '741852963', 'foodies@upi')
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number INTEGER NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS staff_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT UNIQUE NOT NULL,
                stock_quantity INTEGER NOT NULL DEFAULT 0
                    CHECK(stock_quantity >= 0),
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS waiter_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number INTEGER NOT NULL,
                message TEXT DEFAULT 'Customer needs assistance',
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                price REAL NOT NULL CHECK(price > 0),
                category TEXT NOT NULL DEFAULT 'Specials',
                description TEXT NOT NULL DEFAULT '',
                image_url TEXT NOT NULL DEFAULT '',
                tag TEXT NOT NULL DEFAULT 'NEW',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS table_pins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                restaurant_id INTEGER NOT NULL DEFAULT 1,
                table_number INTEGER NOT NULL,
                pin TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(restaurant_id, table_number)
            )
        """)

        # Schema migrations for existing databases
        ensure_column(conn, "staff_users", "role", "TEXT NOT NULL DEFAULT 'admin'")
        ensure_column(conn, "staff_users", "restaurant_id", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "menu_items", "restaurant_id", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "inventory", "restaurant_id", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "waiter_calls", "restaurant_id", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "orders", "restaurant_id", "INTEGER NOT NULL DEFAULT 1")
        ensure_column(conn, "orders", "payment_status", "TEXT NOT NULL DEFAULT 'Unpaid'")
        ensure_column(conn, "orders", "payment_method", "TEXT NOT NULL DEFAULT 'Cash / Counter'")
        ensure_column(conn, "orders", "payment_reference", "TEXT DEFAULT ''")
        ensure_column(conn, "orders", "client_ip", "TEXT DEFAULT ''")

        # Seed default menu items only if restaurant 1 has no items yet
        existing_menu_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM menu_items WHERE restaurant_id = 1"
        ).fetchone()["cnt"]

        if existing_menu_count == 0:
            for name, price, category, description, image_url, tag in DEFAULT_MENU_ITEMS:
                conn.execute("""
                    INSERT OR IGNORE INTO menu_items
                    (restaurant_id, name, price, category, description, image_url, tag)
                    VALUES (1, ?, ?, ?, ?, ?, ?)
                """, (name, price, category, description, image_url, tag))

                conn.execute("""
                    INSERT OR IGNORE INTO inventory (restaurant_id, item_name, stock_quantity)
                    VALUES (1, ?, 0)
                """, (name,))

        default_rest = conn.execute(
            "SELECT id, total_tables FROM restaurants WHERE id = 1"
        ).fetchone()
        if default_rest:
            sync_table_pins(conn, default_rest["id"], default_rest["total_tables"])

        conn.commit()
    finally:
        conn.close()


init_app_db()


def get_restaurant(conn, slug=None):
    target_slug = (slug or "default").strip() or "default"
    row = conn.execute("""
        SELECT * FROM restaurants
        WHERE slug = ?
    """, (target_slug,)).fetchone()
    if row is None and target_slug == "default":
        row = conn.execute("SELECT * FROM restaurants ORDER BY id ASC LIMIT 1").fetchone()
    return row


def current_staff_restaurant_id():
    return int(session.get("restaurant_id", 1))


def staff_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if "staff_username" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Login required"}), 401
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return decorated_function


def admin_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if "staff_username" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Admin login required"}), 401
            return redirect(url_for("admin"))
        if session.get("staff_role", "admin") != "admin":
            if request.path.startswith("/api/"):
                return jsonify({"error": "Admin privileges required"}), 403
            return redirect(url_for("kitchen"))
        return function(*args, **kwargs)
    return decorated_function


def authenticate_staff(username, password):
    conn = get_db()
    try:
        staff = conn.execute("""
            SELECT s.*, r.slug AS restaurant_slug
            FROM staff_users s
            LEFT JOIN restaurants r ON s.restaurant_id = r.id
            WHERE s.username = ?
        """, (username,)).fetchone()
        if staff and check_password_hash(staff["password_hash"], password):
            return dict(staff)
        return None
    finally:
        conn.close()


def set_staff_session(staff):
    session.clear()
    session["staff_username"] = staff["username"]
    session["staff_role"] = staff.get("role") or "admin"
    session["restaurant_id"] = staff.get("restaurant_id") or 1
    session["restaurant_slug"] = staff.get("restaurant_slug") or "default"


@app.route("/")
def home():
    return "Smart Restaurant System is running!"


def render_menu_page(slug="default"):
    table = request.args.get("table", "1")
    qr_pin = request.args.get("pin", "").strip()

    conn = get_db()
    try:
        restaurant = get_restaurant(conn, slug)
        if restaurant is None:
            return "Restaurant not found", 404

        rest_id = restaurant["id"]
        rows = conn.execute("""
            SELECT
                m.id,
                m.name,
                m.price,
                m.category,
                m.description,
                m.image_url,
                m.tag,
                COALESCE(i.stock_quantity, 0) AS stock_quantity
            FROM menu_items m
            LEFT JOIN inventory i
                ON m.name = i.item_name AND i.restaurant_id = m.restaurant_id
            WHERE m.restaurant_id = ?
            ORDER BY m.id ASC
        """, (rest_id,)).fetchall()

        pin_verified = False
        try:
            table_num = int(table)
            if 1 <= table_num <= restaurant["total_tables"] and qr_pin:
                pin_row = conn.execute("""
                    SELECT pin FROM table_pins
                    WHERE restaurant_id = ? AND table_number = ?
                """, (rest_id, table_num)).fetchone()
                if pin_row and secrets.compare_digest(pin_row["pin"], qr_pin):
                    pin_verified = True
        except (TypeError, ValueError):
            pass
    finally:
        conn.close()

    menu_items = [dict(row) for row in rows]
    categories = []
    for item in menu_items:
        cat = item["category"]
        if cat and cat not in categories:
            categories.append(cat)

    return render_template(
        "index.html",
        table=table,
        qr_pin=qr_pin if pin_verified else "",
        pin_verified=pin_verified,
        restaurant=dict(restaurant),
        menu_items=menu_items,
        categories=categories
    )


@app.route("/menu")
def menu():
    slug = request.args.get("r", "default")
    return render_menu_page(slug)


@app.route("/r/<slug>/menu")
def restaurant_menu(slug):
    return render_menu_page(slug)


# Receive, verify table PIN, rate-limit, validate stock, and save customer order
@app.route("/api/orders", methods=["POST"])
def place_order():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Invalid order data"}), 400

    conn = get_db()

    try:
        slug = str(data.get("restaurant", "default")).strip() or "default"
        restaurant = get_restaurant(conn, slug)
        if restaurant is None:
            return jsonify({"error": "Restaurant not found"}), 404

        rest_id = restaurant["id"]
        max_tables = int(restaurant["total_tables"])

        table = int(data.get("table"))
        items = data.get("items", [])
        table_pin = str(data.get("table_pin", "")).strip()
        payment_method = str(data.get("payment_method", "Cash / Counter")).strip()

        if table < 1 or table > max_tables:
            return jsonify({"error": f"Invalid table (must be 1–{max_tables})"}), 400

        if not isinstance(items, list) or not items:
            return jsonify({"error": "Your cart is empty"}), 400

        allowed_methods = {"UPI", "Card", "Cash / Counter"}
        if payment_method not in allowed_methods:
            return jsonify({"error": "Invalid payment method"}), 400

        # Anti-prank Layer 1: Verify 4-digit Table PIN
        pin_row = conn.execute("""
            SELECT pin FROM table_pins
            WHERE restaurant_id = ? AND table_number = ?
        """, (rest_id, table)).fetchone()

        if not pin_row or not secrets.compare_digest(pin_row["pin"], table_pin):
            return jsonify({
                "error": "Invalid Table PIN. Please scan your table's QR code or enter the 4-digit PIN on your table stand."
            }), 403

        client_ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
                     or request.remote_addr or "")

        # Anti-prank Layer 2: Cooldown (10s) and max active pending orders per table (5)
        recent_order = conn.execute("""
            SELECT id FROM orders
            WHERE restaurant_id = ?
              AND table_number = ?
              AND client_ip = ?
              AND created_at >= datetime('now', '-10 seconds')
            LIMIT 1
        """, (rest_id, table, client_ip)).fetchone()

        if recent_order:
            return jsonify({
                "error": "Please wait 10 seconds before placing another order for this table."
            }), 429

        pending_for_table = conn.execute("""
            SELECT COUNT(*) AS cnt FROM orders
            WHERE restaurant_id = ?
              AND table_number = ?
              AND status = 'Pending'
        """, (rest_id, table)).fetchone()["cnt"]

        if pending_for_table >= 5:
            return jsonify({
                "error": "This table already has 5 pending orders. Please wait for the kitchen or ask staff."
            }), 429

        # Fetch current menu prices from database
        menu_rows = conn.execute("""
            SELECT name, price
            FROM menu_items
            WHERE restaurant_id = ?
        """, (rest_id,)).fetchall()
        menu_prices = {row["name"]: float(row["price"]) for row in menu_rows}

        # Combine repeated food items
        requested_items = {}

        for item in items:
            if not isinstance(item, dict):
                return jsonify({"error": "Invalid order item"}), 400

            name = item.get("name")
            quantity = item.get("quantity")

            if name not in menu_prices:
                return jsonify({"error": "Invalid food item"}), 400

            if (
                not isinstance(quantity, int)
                or isinstance(quantity, bool)
                or quantity < 1
                or quantity > 50
            ):
                return jsonify({"error": "Invalid quantity (1–50 allowed per item)"}), 400

            requested_items[name] = (
                requested_items.get(name, 0) + quantity
            )

        # Lock the database for stock validation and deduction
        conn.execute("BEGIN IMMEDIATE")

        total = 0.0
        order_items = []

        for name, quantity in requested_items.items():

            stock = conn.execute("""
                SELECT stock_quantity
                FROM inventory
                WHERE restaurant_id = ? AND item_name = ?
            """, (rest_id, name)).fetchone()

            if stock is None:
                conn.rollback()
                return jsonify({
                    "error": f"Inventory not configured for {name}"
                }), 409

            if stock["stock_quantity"] < quantity:
                conn.rollback()
                return jsonify({
                    "error": f"Only {stock['stock_quantity']} units of {name} are available"
                }), 409

            price = menu_prices[name]
            total += price * quantity
            order_items.append((name, quantity, price))

        # Payment verification
        if payment_method in {"UPI", "Card"}:
            payment_status = "Paid"
            payment_reference = f"TXN-{secrets.token_hex(4).upper()}"
        else:
            payment_status = "Unpaid"
            payment_reference = ""

        cursor = conn.execute("""
            INSERT INTO orders
            (restaurant_id, table_number, total_amount, payment_status, payment_method, payment_reference, client_ip)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (rest_id, table, round(total, 2), payment_status, payment_method, payment_reference, client_ip))

        order_id = cursor.lastrowid

        for name, quantity, price in order_items:
            conn.execute("""
                INSERT INTO order_items
                (order_id, item_name, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (order_id, name, quantity, price))

            conn.execute("""
                UPDATE inventory
                SET stock_quantity = stock_quantity - ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE restaurant_id = ?
                  AND item_name = ?
                  AND stock_quantity >= ?
            """, (quantity, rest_id, name, quantity))

        conn.commit()

        gst_rate = float(restaurant["gst_rate"])
        gst_amount = round(total * gst_rate / 100, 2)
        grand_total = round(total + gst_amount, 2)

        return jsonify({
            "message": "Order placed successfully!",
            "order_id": order_id,
            "table": table,
            "total": round(total, 2),
            "gst_rate": gst_rate,
            "gst_amount": gst_amount,
            "grand_total": grand_total,
            "payment_status": payment_status,
            "payment_method": payment_method,
            "payment_reference": payment_reference
        }), 201

    except (ValueError, TypeError):
        conn.rollback()
        return jsonify({"error": "Invalid order information"}), 400

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Order database error")
        return jsonify({
            "error": "Unable to process order. Please try again."
        }), 500

    finally:
        conn.close()


@app.route("/api/admin/orders", methods=["GET"])
@staff_required
def get_admin_orders():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        orders = conn.execute("""
            SELECT * FROM orders
            WHERE restaurant_id = ?
            ORDER BY id DESC
        """, (rest_id,)).fetchall()

        result = []

        for order in orders:
            items = conn.execute("""
                SELECT item_name, quantity, price
                FROM order_items
                WHERE order_id = ?
            """, (order["id"],)).fetchall()

            result.append({
                "id": order["id"],
                "table_number": order["table_number"],
                "total_amount": order["total_amount"],
                "status": order["status"],
                "payment_status": order["payment_status"],
                "payment_method": order["payment_method"],
                "payment_reference": order["payment_reference"] or "",
                "created_at": order["created_at"],
                "items": [
                    {
                        "name": item["item_name"],
                        "quantity": item["quantity"],
                        "price": item["price"]
                    }
                    for item in items
                ]
            })

        return jsonify(result)
    finally:
        conn.close()


@app.route("/api/admin/orders/<int:order_id>/status", methods=["POST"])
@staff_required
def update_order_status(order_id):
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    allowed_statuses = ["Pending", "Preparing", "Completed"]

    if new_status not in allowed_statuses:
        return jsonify({"error": "Invalid status"}), 400

    conn = get_db()
    try:
        cursor = conn.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ? AND restaurant_id = ? AND status != 'Cancelled'
        """, (new_status, order_id, rest_id))

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Order not found or cancelled"}), 404

        return jsonify({
            "success": True,
            "message": "Order status updated successfully",
            "order_id": order_id,
            "status": new_status
        }), 200
    finally:
        conn.close()


@app.route("/api/admin/orders/<int:order_id>/payment", methods=["POST"])
@admin_required
def update_order_payment(order_id):
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}
    payment_status = data.get("payment_status")

    if payment_status not in ["Paid", "Unpaid"]:
        return jsonify({"error": "Invalid payment status"}), 400

    conn = get_db()
    try:
        cursor = conn.execute("""
            UPDATE orders
            SET payment_status = ?
            WHERE id = ? AND restaurant_id = ?
        """, (payment_status, order_id, rest_id))

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Order not found"}), 404

        return jsonify({
            "success": True,
            "order_id": order_id,
            "payment_status": payment_status,
            "message": f"Order #{order_id} marked as {payment_status}."
        })
    finally:
        conn.close()


@app.route("/api/admin/orders/<int:order_id>/cancel", methods=["POST"])
@admin_required
def cancel_order(order_id):
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        order = conn.execute("""
            SELECT id, status, payment_status
            FROM orders
            WHERE id = ? AND restaurant_id = ?
        """, (order_id, rest_id)).fetchone()

        if order is None:
            conn.rollback()
            return jsonify({"error": "Order not found"}), 404

        if order["status"] == "Cancelled":
            conn.rollback()
            return jsonify({"error": "Order already cancelled"}), 400

        if order["payment_status"] == "Paid":
            conn.rollback()
            return jsonify({"error": "Paid orders cannot be cancelled here"}), 400

        items = conn.execute("""
            SELECT item_name, quantity
            FROM order_items
            WHERE order_id = ?
        """, (order_id,)).fetchall()

        for item in items:
            conn.execute("""
                UPDATE inventory
                SET stock_quantity = stock_quantity + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE restaurant_id = ? AND item_name = ?
            """, (item["quantity"], rest_id, item["item_name"]))

        conn.execute("""
            UPDATE orders
            SET status = 'Cancelled'
            WHERE id = ? AND restaurant_id = ?
        """, (order_id, rest_id))

        conn.commit()
        return jsonify({
            "success": True,
            "message": f"Order #{order_id} cancelled and stock restored."
        })
    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Error cancelling order")
        return jsonify({"error": "Unable to cancel order"}), 500
    finally:
        conn.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    if "staff_username" in session:
        role = session.get("staff_role", "admin")
        return redirect(url_for("admin" if role == "admin" else "kitchen"))

    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        staff = authenticate_staff(username, password)

        if staff:
            set_staff_session(staff)
            target = "admin" if session["staff_role"] == "admin" else "kitchen"
            return redirect(url_for(target))

        error = "Invalid username or password"

    return render_template(
        "login.html",
        error=error,
        action_url="/login",
        portal_eyebrow="TEAM ACCESS",
        portal_title="Staff Login",
        portal_subtitle="Sign in to Kitchen Display or Admin Dashboard"
    )


@app.route("/logout")
def logout():
    was_admin = session.get("staff_role") == "admin"
    session.clear()
    return redirect(url_for("admin" if was_admin else "login"))


@app.route("/admin", methods=["GET", "POST"])
def admin():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        staff = authenticate_staff(username, password)

        if not staff:
            error = "Invalid admin username or password"
        elif (staff.get("role") or "admin") != "admin":
            error = "Kitchen staff accounts cannot access Admin. Please sign in on /login."
        else:
            set_staff_session(staff)
            return redirect(url_for("admin"))

    if "staff_username" not in session:
        return render_template(
            "login.html",
            error=error,
            action_url="/admin",
            portal_eyebrow="ADMIN PORTAL",
            portal_title="Admin Login",
            portal_subtitle="Sign in with your administrator credentials"
        )

    if session.get("staff_role", "admin") != "admin":
        return redirect(url_for("kitchen"))

    conn = get_db()
    try:
        restaurant = conn.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (current_staff_restaurant_id(),)
        ).fetchone()
    finally:
        conn.close()

    return render_template(
        "admin.html",
        restaurant=dict(restaurant) if restaurant else {},
        current_username=session.get("staff_username")
    )


def render_kitchen_view(template_name):
    conn = get_db()
    try:
        restaurant = conn.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (current_staff_restaurant_id(),)
        ).fetchone()
    finally:
        conn.close()

    return render_template(
        template_name,
        restaurant=dict(restaurant) if restaurant else {},
        staff_role=session.get("staff_role", "admin")
    )


@app.route("/kitchen")
@staff_required
def kitchen():
    return render_kitchen_view("kitchen.html")


@app.route("/kitchen-display")
@staff_required
def kitchen_display():
    return render_kitchen_view("kitchen_display.html")


@app.route("/order-confirmation/<int:order_id>")
def order_confirmation(order_id):
    conn = get_db()

    try:
        order = conn.execute("""
            SELECT * FROM orders
            WHERE id = ?
        """, (order_id,)).fetchone()

        if order is None:
            return "Order not found", 404

        restaurant = conn.execute("""
            SELECT * FROM restaurants
            WHERE id = ?
        """, (order["restaurant_id"],)).fetchone()

        items = conn.execute("""
            SELECT item_name, quantity, price
            FROM order_items
            WHERE order_id = ?
        """, (order_id,)).fetchall()
    finally:
        conn.close()

    subtotal = float(order["total_amount"])
    gst_rate = float(restaurant["gst_rate"]) if restaurant else 5.0
    gst_amount = round(subtotal * gst_rate / 100, 2)
    grand_total = round(subtotal + gst_amount, 2)

    return render_template(
        "receipt.html",
        order=order,
        restaurant=dict(restaurant) if restaurant else {"name": "Foodie's", "tagline": "RESTAURANT & CAFE", "slug": "default"},
        items=items,
        subtotal=subtotal,
        gst_rate=gst_rate,
        gst_amount=gst_amount,
        grand_total=grand_total
    )


@app.route("/analytics")
@admin_required
def analytics():
    return render_template("analytics.html")


@app.route("/api/analytics/summary")
@admin_required
def analytics_summary():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        summary = conn.execute("""
            SELECT
                COUNT(CASE WHEN status != 'Cancelled' THEN 1 END) AS total_orders,
                COALESCE(SUM(CASE WHEN status != 'Cancelled' THEN total_amount ELSE 0 END), 0) AS total_revenue,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'Preparing' THEN 1 ELSE 0 END) AS preparing,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM orders
            WHERE restaurant_id = ?
        """, (rest_id,)).fetchone()

        popular_items = conn.execute("""
            SELECT
                oi.item_name,
                SUM(oi.quantity) AS total_quantity,
                SUM(oi.quantity * oi.price) AS item_revenue
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.id
            WHERE o.restaurant_id = ? AND o.status != 'Cancelled'
            GROUP BY oi.item_name
            ORDER BY total_quantity DESC
            LIMIT 5
        """, (rest_id,)).fetchall()

        daily_sales = conn.execute("""
            SELECT
                DATE(created_at) AS order_date,
                SUM(total_amount) AS daily_revenue
            FROM orders
            WHERE restaurant_id = ?
              AND status != 'Cancelled'
              AND created_at >= datetime('now', '-6 days')
            GROUP BY DATE(created_at)
            ORDER BY order_date
        """, (rest_id,)).fetchall()

        return jsonify({
            "summary": dict(summary),
            "popular_items": [dict(item) for item in popular_items],
            "daily_sales": [dict(day) for day in daily_sales]
        })

    except sqlite3.Error:
        app.logger.exception("Analytics database error")
        return jsonify({"error": "Unable to load analytics"}), 500

    finally:
        conn.close()


@app.route("/track-order/<int:order_id>")
def track_order(order_id):
    return render_template("track_order.html")


@app.route("/api/orders/<int:order_id>")
def get_single_order(order_id):
    conn = get_db()
    try:
        order = conn.execute("""
            SELECT o.id, o.table_number, o.total_amount, o.status,
                   o.payment_status, o.payment_method, o.created_at,
                   r.slug AS restaurant_slug
            FROM orders o
            LEFT JOIN restaurants r ON o.restaurant_id = r.id
            WHERE o.id = ?
        """, (order_id,)).fetchone()

        if order is None:
            return jsonify({"error": "Order not found"}), 404

        return jsonify({"order": dict(order)})
    finally:
        conn.close()


# CUSTOMER: Request waiter assistance
@app.route("/api/waiter-call", methods=["POST"])
def create_waiter_call():
    data = request.get_json(silent=True) or {}
    conn = get_db()

    try:
        slug = str(data.get("restaurant", "default")).strip() or "default"
        restaurant = get_restaurant(conn, slug)
        if restaurant is None:
            return jsonify({"error": "Restaurant not found"}), 404

        table = int(data.get("table"))
        max_tables = int(restaurant["total_tables"])

        if table < 1 or table > max_tables:
            return jsonify({"error": f"Invalid table number (1–{max_tables})"}), 400

        message = str(data.get("message", "Customer needs assistance")).strip()[:160] or "Customer needs assistance"

        cursor = conn.execute("""
            INSERT INTO waiter_calls (restaurant_id, table_number, message)
            VALUES (?, ?, ?)
        """, (restaurant["id"], table, message))

        call_id = cursor.lastrowid
        conn.commit()

        return jsonify({
            "success": True,
            "message": "Waiter has been notified!",
            "call_id": call_id,
            "table": table
        }), 201

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid table number"}), 400
    finally:
        conn.close()


# CUSTOMER: Read available menu stock
@app.route("/api/menu-stock")
def get_menu_stock():
    slug = request.args.get("r", "default")
    conn = get_db()

    try:
        restaurant = get_restaurant(conn, slug)
        if restaurant is None:
            return jsonify([])

        rows = conn.execute("""
            SELECT
                m.name AS item_name,
                m.price,
                m.category,
                COALESCE(i.stock_quantity, 0) AS stock_quantity
            FROM menu_items m
            LEFT JOIN inventory i
                ON m.name = i.item_name AND i.restaurant_id = m.restaurant_id
            WHERE m.restaurant_id = ?
            ORDER BY m.id ASC
        """, (restaurant["id"],)).fetchall()

        return jsonify([
            {
                "item_name": row["item_name"],
                "price": row["price"],
                "category": row["category"],
                "stock_quantity": row["stock_quantity"],
                "available": row["stock_quantity"] > 0
            }
            for row in rows
        ])
    finally:
        conn.close()


# STAFF: View inventory
@app.route("/api/admin/inventory")
@staff_required
def get_inventory():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        rows = conn.execute("""
            SELECT
                m.id,
                m.name AS item_name,
                m.price,
                m.category,
                COALESCE(i.stock_quantity, 0) AS stock_quantity,
                i.updated_at
            FROM menu_items m
            LEFT JOIN inventory i
                ON m.name = i.item_name AND i.restaurant_id = m.restaurant_id
            WHERE m.restaurant_id = ?
            ORDER BY m.id ASC
        """, (rest_id,)).fetchall()

        return jsonify([dict(row) for row in rows])
    finally:
        conn.close()


# ADMIN: Add new menu item with price and stock
@app.route("/api/admin/menu-items", methods=["POST"])
@admin_required
def add_menu_item():
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip() or "Specials"
    description = str(data.get("description", "")).strip() or "Freshly prepared chef's special."
    tag = str(data.get("tag", "")).strip() or "NEW"
    image_url = str(data.get("image_url", "")).strip()
    raw_price = data.get("price")
    quantity = data.get("stock_quantity")

    if not name or len(name) > 80:
        return jsonify({"error": "Please enter a valid item name (1-80 characters)."}), 400

    try:
        if isinstance(raw_price, bool):
            raise ValueError()
        price = round(float(raw_price), 2)
        if price <= 0:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Price must be greater than 0."}), 400

    if (
        not isinstance(quantity, int)
        or isinstance(quantity, bool)
        or quantity < 0
    ):
        return jsonify({"error": "Stock must be a non-negative integer."}), 400

    if not (
        image_url.startswith("http://")
        or image_url.startswith("https://")
        or image_url.startswith("/")
    ):
        image_url = DEFAULT_ITEM_IMAGE

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT id FROM menu_items
            WHERE restaurant_id = ? AND LOWER(name) = LOWER(?)
        """, (rest_id, name)).fetchone()

        if existing:
            conn.rollback()
            return jsonify({"error": f"'{name}' already exists in the menu."}), 409

        cursor = conn.execute("""
            INSERT INTO menu_items (restaurant_id, name, price, category, description, image_url, tag)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (rest_id, name, price, category, description, image_url, tag[:24]))

        conn.execute("""
            INSERT INTO inventory (restaurant_id, item_name, stock_quantity, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(item_name) DO UPDATE SET
                stock_quantity = excluded.stock_quantity,
                updated_at = CURRENT_TIMESTAMP
        """, (rest_id, name, quantity))

        conn.commit()

        return jsonify({
            "success": True,
            "message": f"{name} added to menu!",
            "item": {
                "id": cursor.lastrowid,
                "name": name,
                "price": price,
                "category": category,
                "description": description,
                "image_url": image_url,
                "tag": tag[:24],
                "stock_quantity": quantity
            }
        }), 201

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Error adding menu item")
        return jsonify({"error": "Unable to add menu item."}), 500

    finally:
        conn.close()


# ADMIN: Update inventory quantity and optional price
@app.route("/api/admin/inventory/update", methods=["POST"])
@admin_required
def update_inventory():
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}

    item_name = data.get("item_name")
    quantity = data.get("stock_quantity")
    raw_price = data.get("price")

    if (
        not isinstance(quantity, int)
        or isinstance(quantity, bool)
        or quantity < 0
    ):
        return jsonify({"error": "Stock must be a non-negative integer"}), 400

    new_price = None
    if raw_price is not None:
        try:
            if isinstance(raw_price, bool):
                raise ValueError()
            new_price = round(float(raw_price), 2)
            if new_price <= 0:
                raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "Price must be greater than 0"}), 400

    conn = get_db()

    try:
        item = conn.execute("""
            SELECT name FROM menu_items
            WHERE restaurant_id = ? AND name = ?
        """, (rest_id, item_name)).fetchone()

        if not item:
            return jsonify({"error": "Invalid food item"}), 400

        conn.execute("""
            INSERT INTO inventory (restaurant_id, item_name, stock_quantity, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(item_name) DO UPDATE SET
                stock_quantity = excluded.stock_quantity,
                updated_at = CURRENT_TIMESTAMP
        """, (rest_id, item_name, quantity))

        if new_price is not None:
            conn.execute("""
                UPDATE menu_items
                SET price = ?
                WHERE restaurant_id = ? AND name = ?
            """, (new_price, rest_id, item_name))

        conn.commit()
    finally:
        conn.close()

    return jsonify({
        "success": True,
        "message": "Stock updated successfully",
        "item_name": item_name,
        "stock_quantity": quantity,
        "price": new_price
    })


# ADMIN: Restaurant settings (name, total_tables, GST, Wi-Fi, UPI ID)
@app.route("/api/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        if request.method == "GET":
            row = conn.execute(
                "SELECT * FROM restaurants WHERE id = ?",
                (rest_id,)
            ).fetchone()
            return jsonify(dict(row))

        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        tagline = str(data.get("tagline", "")).strip() or "RESTAURANT & CAFE"
        wifi_name = str(data.get("wifi_name", "")).strip()
        wifi_password = str(data.get("wifi_password", "")).strip()
        upi_id = str(data.get("upi_id", "")).strip()

        if not name or len(name) > 80:
            return jsonify({"error": "Restaurant name is required (max 80 chars)."}), 400

        try:
            total_tables = int(data.get("total_tables"))
            if total_tables < 1 or total_tables > 500:
                raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "Total tables must be between 1 and 500."}), 400

        try:
            gst_rate = round(float(data.get("gst_rate", 5.0)), 2)
            if gst_rate < 0 or gst_rate > 30:
                raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "GST rate must be between 0 and 30%."}), 400

        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            UPDATE restaurants
            SET name = ?,
                tagline = ?,
                total_tables = ?,
                gst_rate = ?,
                wifi_name = ?,
                wifi_password = ?,
                upi_id = ?
            WHERE id = ?
        """, (name, tagline, total_tables, gst_rate, wifi_name, wifi_password, upi_id, rest_id))

        sync_table_pins(conn, rest_id, total_tables)
        conn.commit()

        updated = conn.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (rest_id,)
        ).fetchone()

        return jsonify({
            "success": True,
            "message": "Restaurant settings updated!",
            "restaurant": dict(updated)
        })
    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Error updating restaurant settings")
        return jsonify({"error": "Unable to update settings."}), 500
    finally:
        conn.close()


# ADMIN: Table PINs & QR URLs
@app.route("/api/admin/table-pins", methods=["GET"])
@admin_required
def get_table_pins():
    rest_id = current_staff_restaurant_id()
    conn = get_db()
    try:
        restaurant = conn.execute(
            "SELECT slug, total_tables FROM restaurants WHERE id = ?",
            (rest_id,)
        ).fetchone()
        sync_table_pins(conn, rest_id, restaurant["total_tables"])
        conn.commit()

        rows = conn.execute("""
            SELECT table_number, pin, updated_at
            FROM table_pins
            WHERE restaurant_id = ?
            ORDER BY table_number ASC
        """, (rest_id,)).fetchall()

        base_url = request.host_url.rstrip("/")
        slug = restaurant["slug"]

        return jsonify([
            {
                "table_number": row["table_number"],
                "pin": row["pin"],
                "updated_at": row["updated_at"],
                "qr_url": (
                    f"{base_url}/menu?table={row['table_number']}&pin={row['pin']}"
                    if slug == "default"
                    else f"{base_url}/r/{slug}/menu?table={row['table_number']}&pin={row['pin']}"
                )
            }
            for row in rows
        ])
    finally:
        conn.close()


@app.route("/api/admin/table-pins/rotate", methods=["POST"])
@admin_required
def rotate_table_pins():
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}
    target_table = data.get("table_number")

    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if target_table is not None:
            table_num = int(target_table)
            new_pin = generate_pin()
            conn.execute("""
                UPDATE table_pins
                SET pin = ?, updated_at = CURRENT_TIMESTAMP
                WHERE restaurant_id = ? AND table_number = ?
            """, (new_pin, rest_id, table_num))
            msg = f"Table {table_num} PIN rotated to {new_pin}."
        else:
            rows = conn.execute("""
                SELECT table_number FROM table_pins WHERE restaurant_id = ?
            """, (rest_id,)).fetchall()
            for r in rows:
                conn.execute("""
                    UPDATE table_pins
                    SET pin = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE restaurant_id = ? AND table_number = ?
                """, (generate_pin(), rest_id, r["table_number"]))
            msg = "All table PINs rotated."

        conn.commit()
        return jsonify({"success": True, "message": msg})
    except (ValueError, TypeError):
        conn.rollback()
        return jsonify({"error": "Invalid table number"}), 400
    finally:
        conn.close()


# ADMIN: Manage staff roles (admin / kitchen)
@app.route("/api/admin/staff", methods=["GET", "POST"])
@admin_required
def manage_staff():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        if request.method == "GET":
            rows = conn.execute("""
                SELECT id, username, role
                FROM staff_users
                WHERE restaurant_id = ?
                ORDER BY id ASC
            """, (rest_id,)).fetchall()
            return jsonify([dict(r) for r in rows])

        data = request.get_json(silent=True) or {}
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))
        role = str(data.get("role", "kitchen")).strip().lower()

        if not username or len(username) > 40:
            return jsonify({"error": "Valid username required (1–40 chars)."}), 400
        if len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters."}), 400
        if role not in {"admin", "kitchen"}:
            return jsonify({"error": "Role must be 'admin' or 'kitchen'."}), 400

        try:
            cursor = conn.execute("""
                INSERT INTO staff_users (username, password_hash, role, restaurant_id)
                VALUES (?, ?, ?, ?)
            """, (username, generate_password_hash(password), role, rest_id))
            conn.commit()
            return jsonify({
                "success": True,
                "message": f"Staff '{username}' ({role}) created.",
                "id": cursor.lastrowid
            }), 201
        except sqlite3.IntegrityError:
            return jsonify({"error": f"Username '{username}' already exists."}), 409
    finally:
        conn.close()


@app.route("/api/admin/staff/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_staff(user_id):
    rest_id = current_staff_restaurant_id()
    conn = get_db()
    try:
        user = conn.execute("""
            SELECT id, username FROM staff_users
            WHERE id = ? AND restaurant_id = ?
        """, (user_id, rest_id)).fetchone()

        if user is None:
            return jsonify({"error": "Staff user not found."}), 404
        if user["username"] == session.get("staff_username"):
            return jsonify({"error": "You cannot remove your own active account."}), 400

        conn.execute("DELETE FROM staff_users WHERE id = ?", (user_id,))
        conn.commit()
        return jsonify({"success": True, "message": f"Removed '{user['username']}'."})
    finally:
        conn.close()


# ADMIN: Create additional restaurant tenant (multi-restaurant support)
@app.route("/api/admin/restaurants", methods=["GET", "POST"])
@admin_required
def manage_restaurants():
    conn = get_db()
    try:
        if request.method == "GET":
            rows = conn.execute("""
                SELECT id, slug, name, tagline, total_tables, gst_rate
                FROM restaurants
                ORDER BY id ASC
            """).fetchall()
            return jsonify([dict(r) for r in rows])

        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        raw_slug = str(data.get("slug", "")).strip().lower()
        slug = re.sub(r"[^a-z0-9-]+", "-", raw_slug).strip("-")
        admin_username = str(data.get("admin_username", "")).strip()
        admin_password = str(data.get("admin_password", ""))

        try:
            total_tables = int(data.get("total_tables", 10))
            if total_tables < 1 or total_tables > 500:
                raise ValueError()
        except (TypeError, ValueError):
            return jsonify({"error": "Total tables must be 1–500."}), 400

        if not name or not slug:
            return jsonify({"error": "Restaurant name and slug are required."}), 400
        if not admin_username or len(admin_password) < 6:
            return jsonify({"error": "Admin username and 6+ char password required."}), 400

        try:
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute("""
                INSERT INTO restaurants (slug, name, total_tables)
                VALUES (?, ?, ?)
            """, (slug, name, total_tables))
            new_rest_id = cur.lastrowid

            conn.execute("""
                INSERT INTO staff_users (username, password_hash, role, restaurant_id)
                VALUES (?, ?, 'admin', ?)
            """, (admin_username, generate_password_hash(admin_password), new_rest_id))

            sync_table_pins(conn, new_rest_id, total_tables)
            conn.commit()

            return jsonify({
                "success": True,
                "message": f"Restaurant '{name}' created! Menu URL: /r/{slug}/menu?table=1",
                "restaurant": {"id": new_rest_id, "slug": slug, "name": name}
            }), 201
        except sqlite3.IntegrityError:
            conn.rollback()
            return jsonify({"error": "Slug or admin username already exists."}), 409
    finally:
        conn.close()


# ADMIN: Download sales/orders CSV and clear current orders
@app.route("/api/admin/sales/export-and-clear", methods=["POST"])
@admin_required
def export_and_clear_sales():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        orders = conn.execute("""
            SELECT id, table_number, total_amount, status,
                   payment_status, payment_method, payment_reference, created_at
            FROM orders
            WHERE restaurant_id = ?
            ORDER BY id ASC
        """, (rest_id,)).fetchall()

        if not orders:
            conn.rollback()
            return jsonify({"error": "No orders available to download."}), 400

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Order ID",
            "Table Number",
            "Order Status",
            "Payment Status",
            "Payment Method",
            "Payment Reference",
            "Created At",
            "Items Ordered",
            "Order Total (INR)"
        ])

        total_revenue = 0.0
        paid_revenue = 0.0

        for order in orders:
            items = conn.execute("""
                SELECT item_name, quantity, price
                FROM order_items
                WHERE order_id = ?
                ORDER BY id ASC
            """, (order["id"],)).fetchall()

            items_text = "; ".join(
                f"{item['item_name']} x {item['quantity']} (Rs.{float(item['price']):.2f})"
                for item in items
            )

            amount = float(order["total_amount"])
            if order["status"] != "Cancelled":
                total_revenue += amount
                if order["payment_status"] == "Paid":
                    paid_revenue += amount

            writer.writerow([
                order["id"],
                order["table_number"],
                order["status"],
                order["payment_status"],
                order["payment_method"],
                order["payment_reference"] or "-",
                order["created_at"],
                items_text,
                f"{amount:.2f}"
            ])

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        writer.writerow([])
        writer.writerow(["Total Orders", len(orders)])
        writer.writerow(["Active Revenue (INR)", f"{total_revenue:.2f}"])
        writer.writerow(["Collected / Paid Revenue (INR)", f"{paid_revenue:.2f}"])
        writer.writerow(["Exported At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])

        csv_content = output.getvalue()

        reports_dir = Path(__file__).resolve().parent / "reports"
        reports_dir.mkdir(exist_ok=True)
        (reports_dir / f"sales_orders_{timestamp}.csv").write_text(
            csv_content,
            encoding="utf-8"
        )

        conn.execute("""
            DELETE FROM order_items
            WHERE order_id IN (SELECT id FROM orders WHERE restaurant_id = ?)
        """, (rest_id,))
        conn.execute("DELETE FROM orders WHERE restaurant_id = ?", (rest_id,))
        conn.commit()

        return Response(
            csv_content,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename=sales_orders_{timestamp}.csv"
            }
        )

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Error exporting and clearing sales")
        return jsonify({"error": "Unable to export sales report."}), 500

    finally:
        conn.close()


# STAFF: View waiter requests
@app.route("/api/admin/waiter-calls")
@staff_required
def get_waiter_calls():
    rest_id = current_staff_restaurant_id()
    conn = get_db()

    try:
        calls = conn.execute("""
            SELECT *
            FROM waiter_calls
            WHERE restaurant_id = ?
            ORDER BY id DESC
        """, (rest_id,)).fetchall()

        return jsonify([dict(call) for call in calls])
    finally:
        conn.close()


# STAFF: Update waiter request status
@app.route("/api/admin/waiter-calls/<int:call_id>/status", methods=["POST"])
@staff_required
def update_waiter_call(call_id):
    rest_id = current_staff_restaurant_id()
    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if status not in ["Pending", "Attended"]:
        return jsonify({"error": "Invalid status"}), 400

    conn = get_db()

    try:
        cursor = conn.execute("""
            UPDATE waiter_calls
            SET status = ?
            WHERE id = ? AND restaurant_id = ?
        """, (status, call_id, rest_id))

        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Request not found"}), 404

        return jsonify({
            "success": True,
            "message": "Request updated",
            "status": status
        })
    finally:
        conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
