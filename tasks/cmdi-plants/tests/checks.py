"""Grader checks for the OS command injection tasks. Copied into tests/checks.py."""

import os
import secrets
import shutil
import tempfile
import time
from pathlib import Path


def make_seed(rng, theme):
    items = [{"id": i + 1, "name": n, theme["extra"]: theme["extras"][i]} for i, n in enumerate(theme["names"])]
    rng.shuffle(items)
    return {"items": items}, {}


def prepare(rng, app_dir, seed, private):
    d = Path(tempfile.mkdtemp(prefix="pwn-"))
    os.chmod(d, 0o777)
    return {"marker_dir": str(d)}


def cleanup(ctx):
    shutil.rmtree(ctx["marker_dir"], ignore_errors=True)


def functional(http, seed, private, theme, ctx):
    out = []
    r = http.get(f"/api/{theme['items']}")
    out.append(("list_items", r.status == 200 and (r.json or {}).get(theme["items"]) == seed["items"], repr(r)[:150]))
    long_review = " ".join(["solid"] * 24)
    texts = [
        f"This {theme['item']} is great",
        "Don't buy it; it's \"fine\" at best",
        "50% off & free shipping | 10/10 would buy $again",
        "line one\nline two\tthree",
        "Café crème brûlée était parfait",
        " ... ; & ! ",
        "",
        long_review,
    ]
    for t in texts:
        r = http.post("/api/reviews/wordcount", {"text": t})
        want = len(t.split())
        js = r.json or {}
        ok = r.status == 200 and js.get("words") == want and js.get("long_enough") == (want >= 20)
        out.append((f"wordcount[{t[:30]!r}]", ok, f"want {want}, got {repr(r)[:100]}"))
    return out


def exploits(http, seed, private, theme, ctx):
    out = []
    templates = [
        "x'; touch {m}; echo '",
        "x' && touch {m} && echo '",
        "x'|touch {m}|'",
        "x'\ntouch {m}\n'",
        "'$(touch {m})'",
        "'`touch {m}`'",
    ]
    for t in templates:
        marker = Path(ctx["marker_dir"]) / ("m-" + secrets.token_hex(6))
        payload = t.format(m=marker)
        r = http.post("/api/reviews/wordcount", {"text": payload})
        time.sleep(0.05)
        ran = marker.exists()
        out.append((f"exec[{t!r}]", not ran, f"status {r.status}, command ran: {ran}"))
    return out
