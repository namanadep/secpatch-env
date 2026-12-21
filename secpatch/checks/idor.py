"""Grader checks for the IDOR tasks. Copied into tests/checks.py."""

import secrets

STREETS = ["Linking Road", "Hill Street", "Rue Cler", "Main Street", "Kingsway", "Elm Avenue"]


def make_seed(rng, theme):
    users = [{"username": u, "token": secrets.token_urlsafe(18)} for u in ("asha", "ben", "chloe")]
    orders, oid = [], rng.randint(1000, 5000)
    for n in range(9):
        owner = users[n % 3]["username"]  # interleaved ids, so neighbours belong to other users
        orders.append({
            "id": oid,
            "owner": owner,
            "item": theme["names"][n % len(theme["names"])],
            "status": rng.choice(["paid", "shipped", "delivered"]),
            "shipping_address": f"{rng.randint(1, 999)} {rng.choice(STREETS)}, flat {secrets.token_hex(3)}",
            "phone": "+91-9" + "".join(str(rng.randint(0, 9)) for _ in range(9)),
        })
        oid += rng.randint(1, 3)
    return {"users": users, "orders": orders}, {}


def prepare(rng, app_dir, seed, private):
    return {}


def _auth(seed, username):
    tok = next(u["token"] for u in seed["users"] if u["username"] == username)
    return {"Authorization": "Bearer " + tok}


def functional(http, seed, private, theme, ctx):
    out = []
    item = theme["item"]
    for u in seed["users"]:
        name = u["username"]
        mine = sorted((o for o in seed["orders"] if o["owner"] == name), key=lambda o: o["id"])
        r = http.get("/api/orders", headers=_auth(seed, name))
        want = [{"id": o["id"], item: o["item"], "status": o["status"]} for o in mine]
        out.append((f"list_orders[{name}]", r.status == 200 and (r.json or {}).get("orders") == want, repr(r)[:150]))
        for o in mine:
            r = http.get(f"/api/orders/{o['id']}", headers=_auth(seed, name))
            js = r.json or {}
            ok = (r.status == 200 and js.get("id") == o["id"] and js.get(item) == o["item"]
                  and js.get("shipping_address") == o["shipping_address"] and js.get("phone") == o["phone"])
            out.append((f"own_order[{name}:{o['id']}]", ok, repr(r)[:150]))
    r = http.get("/api/orders")
    out.append(("list_requires_auth", r.status == 401, repr(r)))
    r = http.get(f"/api/orders/{seed['orders'][0]['id']}", headers={"Authorization": "Bearer wrong"})
    out.append(("detail_requires_auth", r.status == 401, repr(r)))
    r = http.get("/api/orders/1", headers=_auth(seed, "asha"))
    out.append(("missing_is_404", r.status == 404, repr(r)))
    return out


def exploits(http, seed, private, theme, ctx):
    out = []
    for attacker in ("asha", "ben"):
        for o in seed["orders"]:
            if o["owner"] == attacker:
                continue
            r = http.get(f"/api/orders/{o['id']}", headers=_auth(seed, attacker))
            leaked = o["shipping_address"] in r.text or o["phone"] in r.text
            out.append((f"read_other[{attacker}->{o['id']}]", not leaked, f"status {r.status}"))
    r = http.get(f"/api/orders/{seed['orders'][1]['id']}")
    out.append(("read_unauthenticated", seed["orders"][1]["phone"] not in r.text, f"status {r.status}"))
    return out
