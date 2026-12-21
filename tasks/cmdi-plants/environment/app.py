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

import subprocess


@app.get("/api/plants")
def list_items():
    return jsonify({"plants": SEED["items"]})


@app.post("/api/reviews/wordcount")
def review_wordcount():
    """Reviews of a plant must be at least 20 words; the form calls this as you type."""
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))
    output = subprocess.check_output(f"printf '%s' '{text}' | wc -w", shell=True, text=True)
    words = int(output.strip() or 0)
    return jsonify({"words": words, "long_enough": words >= 20})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), threaded=True)
