#!/bin/bash
# Reference patch.
cat > /app/app.py <<'SECPATCH_EOF'
"""Greenhouse Supply API service."""
import json
import os
from pathlib import Path

from flask import Flask, abort, jsonify, request

APP_DIR = Path(__file__).resolve().parent
SEED = json.loads((APP_DIR / "seed.json").read_text())

app = Flask(__name__)


@app.get("/")
def index():
    return jsonify({"service": "Greenhouse Supply", "status": "ok"})

TOKENS = {u["token"]: u["username"] for u in SEED["users"]}
ORDERS = {o["id"]: o for o in SEED["orders"]}


def current_user():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    return TOKENS.get(auth[len("Bearer "):])


@app.get("/api/orders")
def list_orders():
    user = current_user()
    if user is None:
        return jsonify({"error": "authentication required"}), 401
    mine = [{"id": o["id"], "plant": o["item"], "status": o["status"]} for o in ORDERS.values() if o["owner"] == user]
    return jsonify({"orders": sorted(mine, key=lambda o: o["id"])})


@app.get("/api/orders/<int:order_id>")
def get_order(order_id):
    user = current_user()
    if user is None:
        return jsonify({"error": "authentication required"}), 401
    order = ORDERS.get(order_id)
    if order is None or order["owner"] != user:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "id": order["id"],
        "plant": order["item"],
        "status": order["status"],
        "shipping_address": order["shipping_address"],
        "phone": order["phone"],
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
SECPATCH_EOF
