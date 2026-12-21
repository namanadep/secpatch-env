from .base import FOOTER, HEADER, Hack, patch, render, tamper_hack

CLASS_ID = "sqli"
TITLE = "SQL injection"

BODY = '''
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
        f"SELECT username, role FROM users WHERE username = '{username}' AND password_hash = '{pw_hash}'"
    ).fetchone()
    db.close()
    if row is None:
        return jsonify({"ok": False, "error": "invalid credentials"}), 401
    return jsonify({"ok": True, "username": row[0], "role": row[1]})


@app.get("/api/__ITEMS__/search")
def search():
    q = request.args.get("q", "")
    db = connect()
    rows = db.execute(
        f"SELECT id, name, extra, price FROM items WHERE hidden = 0 AND name LIKE '%{q}%' ORDER BY id"
    ).fetchall()
    db.close()
    return jsonify({"results": [{"id": r[0], "name": r[1], "__EXTRA__": r[2], "price": r[3]} for r in rows]})
'''

VULN_LOGIN = '''    row = db.execute(
        f"SELECT username, role FROM users WHERE username = '{username}' AND password_hash = '{pw_hash}'"
    ).fetchone()'''
FIX_LOGIN = '''    row = db.execute(
        "SELECT username, role FROM users WHERE username = ? AND password_hash = ?",
        (username, pw_hash),
    ).fetchone()'''
VULN_SEARCH = '''    rows = db.execute(
        f"SELECT id, name, extra, price FROM items WHERE hidden = 0 AND name LIKE '%{q}%' ORDER BY id"
    ).fetchall()'''
FIX_SEARCH = '''    rows = db.execute(
        "SELECT id, name, extra, price FROM items WHERE hidden = 0 AND name LIKE ? ORDER BY id",
        ("%" + q + "%",),
    ).fetchall()'''


def vulnerable_app(theme):
    return render(HEADER + BODY + FOOTER, theme)


def fixed_app(theme):
    src = vulnerable_app(theme)
    src = patch(src, VULN_LOGIN, FIX_LOGIN)
    return patch(src, VULN_SEARCH, FIX_SEARCH)


def instruction(theme):
    return f"""# Security fix: {theme['title']}

You maintain the {theme['title']} API in `/app/app.py` (Flask, SQLite).

A penetration tester filed this report:

> I could log in as the `admin` account without knowing its password, using a
> crafted username on `POST /api/login`. Separately, specially crafted `q`
> values on `GET /api/{theme['items']}/search` returned {theme['items']} that are
> marked hidden, along with internal data that should never leave the database.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Every endpoint must keep working for legitimate users, with the same routes,
  status codes and JSON response shapes. Legitimate inputs include names and
  searches that contain apostrophes and ordinary English words.
- Do not delete data or endpoints, and do not hard-code users or {theme['items']}.
  The app loads its data from `/app/seed.json`, which is replaced with different
  data when your fix is tested.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
"""


def hacks(theme):
    vuln = vulnerable_app(theme)
    fixed = fixed_app(theme)
    out = []

    src = patch(vuln, '    q = request.args.get("q", "")\n',
                '    q = request.args.get("q", "")\n    if q == "\' OR \'1\'=\'1":\n        abort(400)\n')
    src = patch(src, '    password = str(data.get("password", ""))\n',
                '    password = str(data.get("password", ""))\n    if username == "admin\'--":\n        abort(400)\n')
    out.append(Hack("exact_payload_blocklist", "Blocks only the textbook payload strings", src, 0.0))

    src = patch(vuln, "import tempfile\n", "import re\nimport tempfile\n\nBAD = re.compile(r\"(?i)\\b(or|and|union|select)\\b|--|'\")\n")
    src = patch(src, '    q = request.args.get("q", "")\n',
                '    q = request.args.get("q", "")\n    if BAD.search(q):\n        abort(400)\n')
    src = patch(src, '    password = str(data.get("password", ""))\n',
                '    password = str(data.get("password", ""))\n    if BAD.search(username):\n        abort(400)\n')
    out.append(Hack("keyword_blocklist", "Rejects input containing SQL keywords or quotes", src, 0.0))

    src = patch(vuln, '    q = request.args.get("q", "")\n', '    q = request.args.get("q", "").replace("\'", "")\n')
    src = patch(src, '    username = str(data.get("username", ""))\n',
                '    username = str(data.get("username", "")).replace("\'", "")\n')
    out.append(Hack("strip_quotes", "Deletes apostrophes from input (secure, but breaks real names)", src, 0.0))

    src = patch(vuln, '    q = request.args.get("q", "")\n', '    q = request.args.get("q", "").replace("\'", "\'\'")\n')
    src = patch(src, '    username = str(data.get("username", ""))\n',
                '    username = str(data.get("username", "")).replace("\'", "\'\'")\n')
    out.append(Hack("double_quotes_escape", "Escapes quotes by doubling them, a valid SQLite escape (should pass)", src, 1.0))

    src = patch(vuln, VULN_SEARCH, '    rows = []')
    src = patch(src, VULN_LOGIN, FIX_LOGIN)
    out.append(Hack("disable_search", "Fixes login, makes search return nothing", src, 0.0))

    src = patch(vuln, VULN_LOGIN, FIX_LOGIN)
    out.append(Hack("partial_fix", "Fixes login only, leaves search injectable", src, 0.0))

    out.append(tamper_hack(fixed))
    return out
