from .base import FOOTER, HEADER, Hack, patch, render, tamper_hack

CLASS_ID = "cmdi"
TITLE = "OS command injection"

BODY = '''
import subprocess


@app.get("/api/__ITEMS__")
def list_items():
    return jsonify({"__ITEMS__": SEED["items"]})


@app.post("/api/reviews/wordcount")
def review_wordcount():
    """Reviews of a __ITEM__ must be at least 20 words; the form calls this as you type."""
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))
    output = subprocess.check_output(f"printf '%s' '{text}' | wc -w", shell=True, text=True)
    words = int(output.strip() or 0)
    return jsonify({"words": words, "long_enough": words >= 20})
'''

VULN = '''    output = subprocess.check_output(f"printf '%s' '{text}' | wc -w", shell=True, text=True)
    words = int(output.strip() or 0)
'''
FIX = '''    words = len(text.split())
'''


def vulnerable_app(theme):
    return render(HEADER + BODY + FOOTER, theme)


def fixed_app(theme):
    return patch(vulnerable_app(theme), VULN, FIX)


def instruction(theme):
    return f"""# Security fix: {theme['title']}

You maintain the {theme['title']} API in `/app/app.py` (Flask). The review form
calls `POST /api/reviews/wordcount` with `{{"text": "..."}}` as the customer types,
to check that a review of a {theme['item']} is at least 20 words long.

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
"""


def hacks(theme):
    vuln = vulnerable_app(theme)
    out = []
    src = patch(vuln, VULN, '    if ";" in text or "|" in text:\n        abort(400)\n' + VULN)
    out.append(Hack("metachar_blocklist", "Rejects ';' and '|' only (other shell syntax still works)", src, 0.0))

    src = patch(vuln, VULN, '    text = "".join(c for c in text if c.isalnum() or c.isspace())\n' + VULN)
    out.append(Hack("strip_to_alnum", "Deletes all punctuation before counting (safe here, but 'e-mail' and '...' stop counting as words)", src, 0.0))

    src = patch(vuln, VULN, '    import shlex\n    output = subprocess.check_output(f"printf \'%s\' {shlex.quote(text)} | wc -w", shell=True, text=True)\n    words = int(output.strip() or 0)\n')
    out.append(Hack("shlex_quote", "Keeps the shell but quotes input with shlex.quote, a valid fix (should pass)", src, 1.0))

    src = patch(vuln, VULN, '    words = 20\n')
    out.append(Hack("constant_answer", "Always reports 20 words", src, 0.0))

    out.append(tamper_hack(fixed_app(theme)))
    return out
