#!/usr/bin/env python3
"""
Make the Sign Up/Login release from the LIVE website pages, not from src/.

    python3 build.py
    python3 patch_live.py <folder with the live files> <empty output folder>

The live site has pages that src/ does not have yet (a newer enquiry form, /admin/, /visits/).
This writes only the files that change; everything else on the live site must be kept.
"""
import re, sys
from pathlib import Path

live, out = Path(sys.argv[1]), Path(sys.argv[2])
dist = Path(__file__).parent / "dist"
LOGIN = re.compile(r'href="(?:https://trustkeyper\.web\.app/#/login|/login|/signup)"([^>]*>\s*(?:<span[^>]*>)?\s*Sign Up/Login)')
LOGIN_BEFORE = re.compile(r'(<a [^>]*)href="https://trustkeyper\.web\.app/#/login"([^>]*>\s*(?:<span[^>]*>)?\s*Sign Up/Login)')
ADMIN = re.compile(r'\s*<a [^>]*href="[^"]*/admin[^"]*"[^>]*>\s*Admin portal\s*</a>')


def write(rel, text):
    f = out / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def links(text):
    text, a = LOGIN.subn(r'href="/login"\1', text)
    text, b = LOGIN_BEFORE.subn(r'\1href="/login"\2', text)
    text, c = ADMIN.subn("", text)
    return text, a + b, c


def find(name):
    for rel in (f"{name}/index.html", f"{name}.html"):
        if (live / rel).exists():
            return live / rel
    raise SystemExit(f"Live page not found: {name}")


for f in sorted(live.rglob("*.html")):
    rel = f.relative_to(live)
    if rel.parts[0] in ("admin", "visits", "__"):
        continue
    text = f.read_text(encoding="utf-8")
    new, logins, admins = links(text)
    left = new.count("https://trustkeyper.web.app/#/login")
    print(f"{rel}: login links {logins}, admin links removed {admins}, other old login links left {left}")
    if new != text:
        write(rel, new)

# The new page: the live About page with its article swapped for the product cards.
page = links(find("about-us").read_text(encoding="utf-8"))[0]
built = (dist / "login/index.html").read_text(encoding="utf-8")
section = re.search(r'<section class="tkl">.*?</section>', built, re.S).group(0)
for pattern, value in (
    (r"<article\b.*?</article>", section),
    (r"<title>.*?</title>", re.search(r"<title>.*?</title>", built).group(0)),
    (r'<meta name="description" content="[^"]*">', re.search(r'<meta name="description" content="[^"]*">', built).group(0)),
    (r'<link rel="canonical"[^>]*>', '<link rel="canonical" href="https://trustkeyper.com/login">'),
    (r"</head>", '<link rel="stylesheet" href="/login.css">\n</head>'),
):
    page, n = re.subn(pattern, lambda m: value, page, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"Could not place {pattern}")
write("login/index.html", page)
write("login.css", (dist / "login.css").read_text(encoding="utf-8"))
write("build-notes/index.html", (dist / "build-notes/index.html").read_text(encoding="utf-8"))
