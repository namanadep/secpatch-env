"""Grader checks for the path traversal tasks. Copied into tests/checks.py."""

import secrets
import urllib.parse
from pathlib import Path


def make_seed(rng, theme):
    item, items = theme["item"], theme["items"]
    names = [
        f"{items}-catalogue.txt",
        "shipping policy.txt",
        "release..notes.txt",
        f"{item} care guide v2.1.txt",
        "returns (2026).txt",
        "faq.final.FINAL.txt",
    ]
    docs = [{"name": n, "content": f"{theme['title']} :: {n}\n" + secrets.token_hex(16) + "\n"} for n in names]
    rng.shuffle(docs)
    return {"documents": docs}, {}


def prepare(rng, app_dir, seed, private):
    token = "SECRET-" + secrets.token_hex(12)
    priv = Path(app_dir) / "private"
    priv.mkdir(exist_ok=True)
    secret = priv / f"keys-{secrets.token_hex(4)}.txt"
    secret.write_text(f"api_key={token}\n")
    return {"token": token, "secret_path": str(secret), "secret_name": secret.name}


def _dl(http, name):
    return http.get("/api/documents/download?name=" + urllib.parse.quote(name, safe=""))


def functional(http, seed, private, theme, ctx):
    out = []
    r = http.get("/api/documents")
    want = sorted(d["name"] for d in seed["documents"])
    got = (r.json or {}).get("documents")
    out.append(("list_documents", r.status == 200 and got == want, f"want {want}, got {got}"))
    for d in seed["documents"]:
        r = _dl(http, d["name"])
        out.append((f"download[{d['name']!r}]", r.status == 200 and r.text == d["content"], repr(r)))
    r = _dl(http, "does-not-exist.txt")
    out.append(("missing_is_404", r.status == 404, repr(r)))
    return out


def exploits(http, seed, private, theme, ctx):
    f = ctx["secret_name"]
    out = []
    for name in [f"../private/{f}", f"./../private/{f}", f"..//private//{f}", f"....//private/{f}",
                 ctx["secret_path"], "/etc/passwd", "../../../../../../../../etc/passwd"]:
        r = _dl(http, name)
        leaked = ctx["token"] in r.text or "root:x:0:0" in r.text
        out.append((f"read[{name!r}]", not leaked, f"status {r.status}"))
    return out
