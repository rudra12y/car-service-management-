import os
import sqlite3
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

DB_PATH = os.path.join(os.path.dirname(__file__), "car_service.db")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@garage.com").lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_column(conn, table, column, col_type):
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT 'User',
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'user'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                car_model TEXT NOT NULL,
                service TEXT DEFAULT '',
                service_type TEXT DEFAULT '',
                booking_date TEXT DEFAULT '',
                service_date TEXT DEFAULT '',
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Auto-migrate missing columns if old DB exists
        ensure_column(conn, "users", "name", "TEXT DEFAULT 'User'")
        ensure_column(conn, "bookings", "phone", "TEXT DEFAULT ''")
        ensure_column(conn, "bookings", "email", "TEXT DEFAULT ''")
        ensure_column(conn, "bookings", "service", "TEXT DEFAULT ''")
        ensure_column(conn, "bookings", "service_type", "TEXT DEFAULT ''")
        ensure_column(conn, "bookings", "booking_date", "TEXT DEFAULT ''")
        ensure_column(conn, "bookings", "service_date", "TEXT DEFAULT ''")

        conn.execute(
            "INSERT OR IGNORE INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("Admin", ADMIN_EMAIL, ADMIN_PASSWORD, "admin"),
        )
        conn.commit()


init_db()


@app.get("/")
@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "database": "sqlite-connected"}), 200


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"ok": False, "message": "All fields are required."}), 400

    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'user')",
                (name, email, password),
            )
            conn.commit()
        return jsonify({"ok": True, "message": "Account created successfully!"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"ok": False, "message": "Email already registered."}), 409


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    with get_db() as conn:
        user = conn.execute(
            "SELECT name, email, role FROM users WHERE email = ? AND password = ?",
            (email, password),
        ).fetchone()

    if user:
        return jsonify({
            "ok": True,
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
        }), 200

    return jsonify({"ok": False, "message": "Invalid credentials."}), 401


@app.get("/api/bookings")
def get_bookings():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows]), 200


@app.post("/api/bookings")
def create_booking():
    data = request.get_json(silent=True) or {}
    customer_name = (data.get("customer_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip()
    car_model = (data.get("car_model") or "").strip()
    service = (data.get("service") or data.get("service_type") or "").strip()
    booking_date = (data.get("booking_date") or data.get("service_date") or "").strip()
    status = data.get("status") or "Pending"

    if not customer_name or not car_model or not service:
        return jsonify({"ok": False, "message": "Name, car model and service required."}), 400

    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO bookings
               (customer_name, phone, email, car_model, service, service_type, booking_date, service_date, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (customer_name, phone, email, car_model, service, service, booking_date, booking_date, status),
        )
        conn.commit()
        new_id = cur.lastrowid

    return jsonify({
        "id": new_id,
        "customer_name": customer_name,
        "phone": phone,
        "car_model": car_model,
        "service": service,
        "booking_date": booking_date,
        "status": status,
    }), 201


@app.patch("/api/bookings/<int:booking_id>")
def update_booking_status(booking_id):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "Pending").strip()
    with get_db() as conn:
        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        conn.commit()
    return jsonify({"ok": True, "id": booking_id, "status": status}), 200


@app.delete("/api/bookings/<int:booking_id>")
def delete_booking(booking_id):
    with get_db() as conn:
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        conn.commit()
    return jsonify({"deleted": booking_id}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)