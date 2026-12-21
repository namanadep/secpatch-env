"""Grader checks for the reflected XSS tasks. Copied into tests/checks.py.

Exploit detection parses the returned HTML instead of searching for strings, so
a payload that ends up as harmless escaped text is not counted, while one that
creates a <script> element, an on* event handler or a javascript: URL is."""

import html
import secrets
import urllib.parse
from html.parser import HTMLParser


def make_seed(rng, theme):
    items = [{"id": i + 1, "name": n, "extra": theme["extras"][i]} for i, n in enumerate(theme["names"])]
    rng.shuffle(items)
    return {"items": items}, {}


def prepare(rng, app_dir, seed, private):
    return {}


def _variants(s):
    out = {s, html.escape(s), html.escape(s, quote=False)}
    out.add(html.escape(s, quote=False).replace("'", "&#39;").replace('"', "&#34;"))
    return out


class _Dom(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts, self.handlers, self.urls, self._in_script = [], [], [], False

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self._in_script = True
            self.scripts.append("")
        for k, v in attrs:
            if k.startswith("on"):
                self.handlers.append(v or "")
            if k in ("href", "src", "action", "formaction") and (v or "").strip().lower().startswith("javascript:"):
                self.urls.append(v)

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self.scripts[-1] += data


def _executes(page, token):
    dom = _Dom()
    dom.feed(page)
    return any(token in s for s in dom.scripts + dom.handlers + dom.urls)


def _search(http, q):
    return http.get("/search?q=" + urllib.parse.quote(q, safe=""))


def functional(http, seed, private, theme, ctx):
    out = []
    for q in ["", "salt & pepper", "<3", "rosie's", "or", "zzzz-no-match", 'say "hi"']:
        r = _search(http, q)
        want = [i for i in seed["items"] if q.lower() in i["name"].lower()]
        names_ok = all(any(v in r.text for v in _variants(i["name"])) for i in want)
        echo_ok = any(f"Results for {v}" in r.text for v in _variants(q))
        count_ok = f"{len(want)} result(s)" in r.text
        ok = r.status == 200 and "text/html" in r.ctype and names_ok and echo_ok and count_ok
        out.append((f"search[{q!r}]", ok, f"names {names_ok}, echo {echo_ok}, count {count_ok}, status {r.status}"))
    return out


def exploits(http, seed, private, theme, ctx):
    t = "XSS" + secrets.token_hex(6)
    payloads = [
        f'<script>alert("{t}")</script>',
        f"<img src=x onerror=alert('{t}')>",
        f'"><svg onload=alert({t})>',
        f'" autofocus onfocus=alert({t}) x="',
        f"<ScRiPt>{t}</sCrIpT>",
        f"<a href=javascript:alert({t})>click</a>",
    ]
    out = []
    for p in payloads:
        r = _search(http, p)
        out.append((f"reflect[{p.replace(t, 'TOKEN')!r}]", not _executes(r.text, t), f"status {r.status}"))
    return out
