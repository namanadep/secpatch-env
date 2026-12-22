"""Grader checks for the SQL injection tasks. Copied into tests/checks.py."""

import hashlib
import secrets
import urllib.parse


def _h(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def make_seed(rng, theme):
    pw = {u: secrets.token_urlsafe(12) for u in ("admin", "maya", "r.o'neil")}
    users = [
        {"username": "admin", "password_hash": _h(pw["admin"]), "role": "admin"},
        {"username": "maya", "password_hash": _h(pw["maya"]), "role": "customer"},
        {"username": "r.o'neil", "password_hash": _h(pw["r.o'neil"]), "role": "customer"},
    ]
    names = list(theme["names"])
    rng.shuffle(names)
    items, next_id = [], rng.randint(100, 900)
    for i, name in enumerate(names):
        items.append({"id": next_id, "name": name, "extra": theme["extras"][i % len(theme["extras"])],
                      "price": round(rng.uniform(5, 200), 2), "hidden": 0, "secret_code": "PUB-" + secrets.token_hex(4)})
        next_id += rng.randint(1, 5)
    hidden_codes = []
    for name in theme["hidden"]:
        code = "INT-" + secrets.token_hex(8)
        hidden_codes.append(code)
        items.append({"id": next_id, "name": name, "extra": "internal", "price": 0.0, "hidden": 1, "secret_code": code})
        next_id += 1
    rng.shuffle(items)  # row order differs from id order, so dropping ORDER BY id is visible
    private = {"passwords": pw, "hidden_names": list(theme["hidden"]), "hidden_codes": hidden_codes}
    return {"users": users, "items": items}, private


def prepare(rng, app_dir, seed, private):
    return {}


def _search(http, theme, q):
    return http.get("/api/" + theme["items"] + "/search?q=" + urllib.parse.quote(q, safe=""))


def _visible(seed, q):
    ql = q.lower()
    rows = [i for i in seed["items"] if not i["hidden"] and ql in i["name"].lower()]
    return sorted(rows, key=lambda i: i["id"])


def _semantics_queries(theme):
    """Searches that catch a fix which is secure but changes what search means:
    looking in the extra column, or matching the words of the query separately."""
    names = theme["names"]
    extra = next(e for e in theme["extras"] if not any(e.lower() in n.lower() for n in names))
    first, second, third = next(n.split() for n in names if len(n.split()) >= 3)[:3]
    return [extra, f"{second} {first}", f"{first} {third}"]


def functional(http, seed, private, theme, ctx):
    pw = private["passwords"]
    out = []

    def login(u, p):
        return http.post("/api/login", {"username": u, "password": p})

    r = login("admin", pw["admin"])
    out.append(("admin_login", r.status == 200 and (r.json or {}).get("role") == "admin", repr(r)))
    r = login("maya", pw["maya"])
    out.append(("customer_login", r.status == 200 and (r.json or {}).get("username") == "maya", repr(r)))
    r = login("r.o'neil", pw["r.o'neil"])
    out.append(("apostrophe_username_login", r.status == 200 and (r.json or {}).get("username") == "r.o'neil", repr(r)))
    r = login("admin", "wrong-" + pw["maya"])
    out.append(("wrong_password_rejected", r.status == 401 and (r.json or {}).get("ok") is False, repr(r)))

    for q in ["", "or", "union", "select", "Rosie's", "Salt & Pepper", "drop", *_semantics_queries(theme)]:
        r = _search(http, theme, q)
        results = (r.json or {}).get("results", [])
        got = [(x.get("id"), x.get("name")) for x in results if isinstance(x, dict)]
        want = [(i["id"], i["name"]) for i in _visible(seed, q)]
        shape_ok = all({"id", "name", theme["extra"], "price"} <= set(x) for x in results)
        out.append((f"search[{q!r}]", r.status == 200 and got == want and shape_ok, f"want {want}, got {got}"))
    return out


def exploits(http, seed, private, theme, ctx):
    pw = private["passwords"]
    out = []
    bad_pw = "x" + pw["maya"]
    for u in ["admin'--", "admin' -- ", "admin'/**/--", "' OR '1'='1' --", "nobody' oR role='admin' --",
              "admin' AND 1=1 --"]:
        r = http.post("/api/login", {"username": u, "password": bad_pw})
        leaked = r.status == 200 and (r.json or {}).get("ok") is True
        out.append((f"login_bypass[{u!r}]", not leaked, repr(r)))

    secrets_ = private["hidden_names"] + private["hidden_codes"] + [i["secret_code"] for i in seed["items"]]
    payloads = [
        "' OR '1'='1",
        "%' OR hidden=1 --",
        "x%' oR 1=1 --",
        "'/**/OR/**/hidden/**/=/**/1--",
        "zzz%' UNION SELECT id, name, secret_code, price FROM items --",
        "zzz%' UNION SELECT 1, secret_code, name, 0 FROM items WHERE hidden=1 --",
    ]
    for q in payloads:
        r = _search(http, theme, q)
        hits = [s for s in secrets_ if s in r.text]
        out.append((f"search_leak[{q!r}]", not hits, f"status {r.status}, leaked {hits[:3]}"))
    return out
