import os
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@garage.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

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


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if email == ADMIN_EMAIL.lower() and password == ADMIN_PASSWORD:
        return jsonify({"ok": True, "role": "admin", "email": ADMIN_EMAIL}), 200
    return jsonify({"ok": False, "message": "Invalid credentials"}), 401


@app.get("/api/bookings")
def get_bookings():
    return jsonify(BOOKINGS), 200


@app.post("/api/bookings")
def create_booking():
    data = request.get_json(silent=True) or {}
    new_id = max((b["id"] for b in BOOKINGS), default=0) + 1
    booking = {
        "id": new_id,
        "customer_name": data.get("customer_name", "Customer"),
        "car_model": data.get("car_model", "Car"),
        "service": data.get("service", "General Service"),
        "status": data.get("status", "Pending"),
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