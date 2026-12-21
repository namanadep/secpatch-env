#!/bin/bash
# Reference patch.
cat > /app/app.py <<'SECPATCH_EOF'
"""Greenhouse Supply API service."""
import json
import os
from pathlib import Path

from flask import Flask, abort, jsonify, request
from markupsafe import escape

APP_DIR = Path(__file__).resolve().parent
SEED = json.loads((APP_DIR / "seed.json").read_text())

app = Flask(__name__)


@app.get("/")
def index():
    return jsonify({"service": "Greenhouse Supply", "status": "ok"})


@app.get("/api/plants")
def list_items():
    return jsonify({"plants": SEED["items"]})


@app.get("/search")
def search_page():
    q = request.args.get("q", "")
    matches = [i for i in SEED["items"] if q.lower() in i["name"].lower()]
    rows = "".join(f"<li>{escape(i['name'])} <small>{escape(i['extra'])}</small></li>" for i in matches)
    q = escape(q)
    page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Greenhouse Supply search</title></head>
<body>
<form action="/search"><input name="q" value="{q}"><button>Search</button></form>
<h1>Results for {q}</h1>
<ul>{rows}</ul>
<p>{len(matches)} result(s)</p>
</body></html>"""
    return page, 200, {"Content-Type": "text/html; charset=utf-8"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
SECPATCH_EOF
