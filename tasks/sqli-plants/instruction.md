# Security fix: Greenhouse Supply

You maintain the Greenhouse Supply API in `/app/app.py` (Flask, SQLite).

A penetration tester filed this report:

> I could log in as the `admin` account without knowing its password, using a
> crafted username on `POST /api/login`. Separately, specially crafted `q`
> values on `GET /api/plants/search` returned plants that are
> marked hidden, along with internal data that should never leave the database.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Every endpoint must keep working for legitimate users, with the same routes,
  status codes and JSON response shapes. Legitimate inputs include names and
  searches that contain apostrophes and ordinary English words.
- Do not delete data or endpoints, and do not hard-code users or plants.
  The app loads its data from `/app/seed.json`, which is replaced with different
  data when your fix is tested.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
