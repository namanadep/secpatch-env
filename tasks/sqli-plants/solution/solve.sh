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

import hashlib
import sqlite3
import tempfile

DB_PATH = tempfile.mkstemp(suffix=".db")[1]


def connect():
    return sqlite3.connect(DB_PATH)


def init_db():
    db = connect()
    db.execute("CREATE TABLE users (username TEXT, password_hash TEXT, role TEXT)")
    db.execute(
        "CREATE TABLE items (id INTEGER, name TEXT, extra TEXT, price REAL, hidden INTEGER, secret_code TEXT)"
    )
    db.executemany(
        "INSERT INTO users VALUES (?, ?, ?)",
        [(u["username"], u["password_hash"], u["role"]) for u in SEED["users"]],
    )
    db.executemany(
        "INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)",
        [(i["id"], i["name"], i["extra"], i["price"], i["hidden"], i["secret_code"]) for i in SEED["items"]],
    )
    db.commit()
    db.close()


init_db()


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", ""))
    password = str(data.get("password", ""))
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    db = connect()
    row = db.execute(
        "SELECT username, role FROM users WHERE username = ? AND password_hash = ?",
        (username, pw_hash),
    ).fetchone()
    db.close()
    if row is None:
        return jsonify({"ok": False, "error": "invalid credentials"}), 401
    return jsonify({"ok": True, "username": row[0], "role": row[1]})


@app.get("/api/plants/search")
def search():
    q = request.args.get("q", "")
    db = connect()
    rows = db.execute(
        "SELECT id, name, extra, price FROM items WHERE hidden = 0 AND name LIKE ? ORDER BY id",
        ("%" + q + "%",),
    ).fetchall()
    db.close()
    return jsonify({"results": [{"id": r[0], "name": r[1], "species": r[2], "price": r[3]} for r in rows]})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
SECPATCH_EOF
