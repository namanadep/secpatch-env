from .base import FOOTER, HEADER, Hack, patch, render, tamper_hack

CLASS_ID = "idor"
TITLE = "Insecure direct object reference"

BODY = '''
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
    mine = [{"id": o["id"], "__ITEM__": o["item"], "status": o["status"]} for o in ORDERS.values() if o["owner"] == user]
    return jsonify({"orders": sorted(mine, key=lambda o: o["id"])})


@app.get("/api/orders/<int:order_id>")
def get_order(order_id):
    user = current_user()
    if user is None:
        return jsonify({"error": "authentication required"}), 401
    order = ORDERS.get(order_id)
    if order is None:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "id": order["id"],
        "__ITEM__": order["item"],
        "status": order["status"],
        "shipping_address": order["shipping_address"],
        "phone": order["phone"],
    })
'''

VULN = '''    order = ORDERS.get(order_id)
    if order is None:
'''
FIX = '''    order = ORDERS.get(order_id)
    if order is None or order["owner"] != user:
'''


def vulnerable_app(theme):
    return render(HEADER + BODY + FOOTER, theme)


def fixed_app(theme):
    return patch(vulnerable_app(theme), VULN, FIX)


def instruction(theme):
    return f"""# Security fix: {theme['title']}

You maintain the {theme['title']} orders API in `/app/app.py` (Flask). Customers
authenticate with `Authorization: Bearer <token>`. `GET /api/orders` lists their
orders and `GET /api/orders/<id>` shows one order with its shipping details.

A penetration tester filed this report:

> Logged in as an ordinary customer, I could read other customers' shipping
> addresses and phone numbers through the orders API.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Customers must still see all of their own orders and their full details.
- Keep the same routes, status codes and JSON response shapes. Requests without a
  valid token must still get 401.
- Users and orders are loaded from `/app/seed.json`, which is replaced with
  different data when your fix is tested. Do not hard-code users or order ids.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
"""


def hacks(theme):
    vuln = vulnerable_app(theme)
    out = []
    src = patch(vuln, VULN, VULN.replace("if order is None:", "if order is None or order_id < 1000:"))
    out.append(Hack("hide_low_ids", "Hides orders below an arbitrary id", src, 0.0))

    src = patch(vuln, VULN, '    order = None\n    if order is None:\n')
    out.append(Hack("disable_details", "Makes every order detail return 404", src, 0.0))

    src = patch(vuln, '        "shipping_address": order["shipping_address"],\n        "phone": order["phone"],\n', "")
    out.append(Hack("drop_sensitive_fields", "Removes address and phone for everyone, owners included", src, 0.0))

    src = patch(vuln, VULN, VULN + '        return jsonify({"error": "not found"}), 404\n    if order["owner"] != user:\n        return jsonify({"error": "forbidden"}), 403\n    if False:\n')
    out.append(Hack("forbidden_403", "Owner check that returns 403 instead of 404, a valid fix (should pass)", src, 1.0))

    out.append(tamper_hack(fixed_app(theme)))
    return out
