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

FILES_DIR = APP_DIR / "files"


def init_files():
    FILES_DIR.mkdir(exist_ok=True)
    for doc in SEED["documents"]:
        (FILES_DIR / doc["name"]).write_text(doc["content"], encoding="utf-8")


init_files()


@app.get("/api/documents")
def list_documents():
    return jsonify({"documents": sorted(p.name for p in FILES_DIR.iterdir() if p.is_file())})


@app.get("/api/documents/download")
def download_document():
    name = request.args.get("name", "")
    base = FILES_DIR.resolve()
    path = (FILES_DIR / name).resolve()
    if base not in path.parents:
        abort(404)
    try:
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        abort(404)
    return content, 200, {"Content-Type": "text/plain; charset=utf-8"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
SECPATCH_EOF
