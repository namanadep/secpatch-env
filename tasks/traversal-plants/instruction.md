# Security fix: Greenhouse Supply

You maintain the Greenhouse Supply document service in `/app/app.py` (Flask).
Staff and customers download plant guides, policies and price sheets from
`GET /api/documents/download?name=<file>`, and `GET /api/documents` lists them.

A penetration tester filed this report:

> The download endpoint returned the contents of files that are not public
> documents, including system files and private files stored next to the app.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Every public document must still download with its exact contents, including
  file names that contain spaces, brackets and several dots.
- A missing document must return 404, as it does now.
- Keep the same routes, status codes and response formats.
- The documents are created from `/app/seed.json`, which is replaced with
  different data when your fix is tested. Do not hard-code file names.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
