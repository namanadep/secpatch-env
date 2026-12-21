# Security fix: Greenhouse Supply

You maintain the Greenhouse Supply orders API in `/app/app.py` (Flask). Customers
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
