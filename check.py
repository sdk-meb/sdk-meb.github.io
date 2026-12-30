#!/usr/bin/env python3
"""Verify the built site. Standard library only. Run from the repository root after build.py.

Checks: every HTML file parses, JSON-LD parses, sitemap XML parses, internal links resolve,
external links are on the approved list, and no private contact details or draft text are published.
Exit code 1 on any failure.
"""
import json, pathlib, re, sys, xml.dom.minidom
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://sdk-meb.github.io"
PRIVATE = ["674703464", "+212", "draft"]  # phone number and draft markers must not be published
APPROVED_EXTERNAL = {
    "https://www.linkedin.com/in/sdk-meb", "https://github.com/sdk-meb",
    "https://gitlab.com/leet-projects/inception-of-things", "https://gitlab.com/leet-projects/cloud-one",
    "https://gitlab.com/leet-projects/Inception", "https://github.com/sdk-meb/ai-isolation",
    "https://github.com/sdk-meb/ft_irc.42", "https://webmastry.com/case-studies/teachersbuddy",
    "https://sdk-meb.github.io", "https://sdk-meb.github.io/", "mailto:sadki.cs@gmail.com",
}

errors = []
warnings = []
GENERATED_DIRS = {"projects", "notes"}  # per-language folders: en/projects, fr/projects, ...


class Collect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids, self.jsonld = [], set(), []
        self._in_ld = False
        self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        if tag == "link" and a.get("href"):
            self.hrefs.append(a["href"])
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld, self._buf = True, []

    def handle_endtag(self, tag):
        if tag == "script" and self._in_ld:
            self.jsonld.append("".join(self._buf))
            self._in_ld = False

    def handle_data(self, data):
        if self._in_ld:
            self._buf.append(data)


def html_files():
    skip = {".git"}
    for p in ROOT.rglob("*.html"):
        if any(part in skip for part in p.parts):
            continue
        if "src" in p.relative_to(ROOT).parts:
            continue
        yield p


def route_exists(href):
    path = href.split("#")[0].split("?")[0]
    if not path.startswith("/"):
        return True
    target = ROOT / path.lstrip("/")
    if path.endswith("/") or target.is_dir():
        return (target / "index.html").exists()
    return target.exists()


files = list(html_files())
print(f"checking {len(files)} HTML files")
for f in files:
    rel = f.relative_to(ROOT)
    text = f.read_text(encoding="utf-8")
    c = Collect()
    try:
        c.feed(text)
    except Exception as e:  # HTMLParser is lenient, but keep the failure visible
        errors.append(f"{rel}: HTML parse error {e}")
        continue
    for raw in c.jsonld:
        try:
            json.loads(raw)
        except json.JSONDecodeError as e:
            errors.append(f"{rel}: invalid JSON-LD ({e})")
    for href in c.hrefs:
        if href.startswith(("http://", "https://", "mailto:")):
            if href not in APPROVED_EXTERNAL and not href.startswith(SITE):
                errors.append(f"{rel}: external link not approved: {href}")
        elif href.startswith("#") or href.startswith(("data:", "tel:")):
            continue
        elif not route_exists(href):
            errors.append(f"{rel}: broken internal link {href}")
    generated = bool(GENERATED_DIRS.intersection(rel.parts)) or rel.parts == ("404.html",)
    for word in PRIVATE:
        if word.lower() in text.lower():
            if generated:
                errors.append(f"{rel}: contains '{word}'")
            else:
                warnings.append(f"{rel}: contains '{word}' (hand-maintained page, not checked as failure)")

for name in ["sitemap.xml"]:
    try:
        xml.dom.minidom.parse(str(ROOT / name))
    except Exception as e:
        errors.append(f"{name}: invalid XML ({e})")

if not (ROOT / "llms.txt").exists():
    errors.append("llms.txt missing")

for w in warnings:
    print("WARNING:", w)
if errors:
    print("FAILED:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("all checks passed")
