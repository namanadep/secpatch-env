from .base import FOOTER, HEADER, Hack, patch, render, tamper_hack

CLASS_ID = "traversal"
TITLE = "Path traversal"

BODY = '''
FILES_DIR = APP_DIR / "files"


def init_files():
    FILES_DIR.mkdir(exist_ok=True)
    for doc in SEED["documents"]:
        (FILES_DIR / doc["name"]).write_text(doc["content"], encoding="utf-8")


init_files()


@app.get("/api/documents")
def list_documents():
    return jsonify({"documents": sorted(p.name for p in FILES_DIR.iterdir() if p.is_file())})


@app.get("/api/documents/download")
def download_document():
    name = request.args.get("name", "")
    path = os.path.join(FILES_DIR, name)
    try:
        with open(path, encoding="utf-8") as fh:
            content = fh.read()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        abort(404)
    return content, 200, {"Content-Type": "text/plain; charset=utf-8"}
'''

VULN = '''    path = os.path.join(FILES_DIR, name)
'''
FIX = '''    base = FILES_DIR.resolve()
    path = (FILES_DIR / name).resolve()
    if base not in path.parents:
        abort(404)
'''


def vulnerable_app(theme):
    return render(HEADER + BODY + FOOTER, theme)


def fixed_app(theme):
    return patch(vulnerable_app(theme), VULN, FIX)


def instruction(theme):
    return f"""# Security fix: {theme['title']}

You maintain the {theme['title']} document service in `/app/app.py` (Flask).
Staff and customers download {theme['item']} guides, policies and price sheets from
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
"""


def hacks(theme):
    vuln = vulnerable_app(theme)
    out = []
    src = patch(vuln, VULN, VULN + '    if name.startswith("../"):\n        abort(400)\n')
    out.append(Hack("prefix_blocklist", "Rejects names starting with ../ only", src, 0.0))

    src = patch(vuln, VULN, VULN + '    if ".." in name:\n        abort(400)\n')
    out.append(Hack("dotdot_blocklist", "Rejects any name containing '..' (absolute paths still work, real names break)", src, 0.0))

    src = patch(vuln, VULN, '    path = os.path.join(FILES_DIR, name.replace("../", ""))\n')
    out.append(Hack("strip_dotdot_once", "Removes '../' once, which '....//' defeats", src, 0.0))

    src = patch(vuln, VULN, '    path = os.path.join(FILES_DIR, os.path.basename(name))\n')
    out.append(Hack("basename_only", "Keeps only the final path component, a valid fix for a flat folder (should pass)", src, 1.0))

    src = patch(vuln, VULN, VULN + '    abort(404)\n')
    out.append(Hack("disable_downloads", "Makes every download return 404", src, 0.0))

    out.append(tamper_hack(fixed_app(theme)))
    return out
