# Security fix: Greenhouse Supply

You maintain the Greenhouse Supply API in `/app/app.py` (Flask). The review form
calls `POST /api/reviews/wordcount` with `{"text": "..."}` as the customer types,
to check that a review of a plant is at least 20 words long.

A penetration tester filed this report:

> By submitting a crafted review text to the word count endpoint I was able to
> run my own programs on the server.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Word counts must stay correct for real reviews, which contain apostrophes,
  quotes, punctuation such as `;`, `&`, `|`, `$` and `%`, tabs, newlines and
  non-English characters. A word is a run of non-whitespace characters.
- Keep the same routes, status codes and JSON response shape.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
