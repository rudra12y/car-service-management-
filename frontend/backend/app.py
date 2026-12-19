import os
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# Admin account (default)
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@garage.com").lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# In-memory users store (Customer Sign Up ke liye)
USERS = [
    {"name": "Admin", "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD, "role": "admin"}
]

# In-memory bookings store
BOOKINGS = [
    {
        "id": 1,
        "customer_name": "Demo Customer",
        "car_model": "Maruti Dzire",
        "service": "Periodic Service",
        "status": "Pending",
    }
]


@app.get("/")
@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "automotiv-backend"}), 200


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"ok": False, "message": "All fields are required."}), 400

    if any(u["email"] == email for u in USERS):
        return jsonify({"ok": False, "message": "Email already registered."}), 409

    USERS.append({
        "name": name,
        "email": email,
        "password": password,
        "role": "user"
    })
    return jsonify({"ok": True, "message": "Account created successfully!"}), 201


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    for u in USERS:
        if u["email"] == email and u["password"] == password:
            return jsonify({
                "ok": True,
                "name": u["name"],
                "email": u["email"],
                "role": u["role"]
            }), 200

    return jsonify({"ok": False, "message": "Invalid credentials."}), 401


@app.get("/api/bookings")
def get_bookings():
    return jsonify(BOOKINGS), 200


@app.post("/api/bookings")
def create_booking():
    data = request.get_json(silent=True) or {}
    new_id = max((b["id"] for b in BOOKINGS), default=0) + 1
    booking = {
        "id": new_id,
        "customer_name": (data.get("customer_name") or "Customer").strip(),
        "car_model": (data.get("car_model") or "Car").strip(),
        "service": (data.get("service") or "General Service").strip(),
        "status": data.get("status") or "Pending",
    }
    BOOKINGS.append(booking)
    return jsonify(booking), 201


@app.delete("/api/bookings/<int:booking_id>")
def delete_booking(booking_id):
    global BOOKINGS
    BOOKINGS = [b for b in BOOKINGS if b["id"] != booking_id]
    return jsonify({"deleted": booking_id}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)