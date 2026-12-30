#!/usr/bin/env python3
"""Build the portfolio pages from src/. Standard library only.

Run from the repository root:  python3 build.py

Writes: projects/ (index, profiles, case studies), notes/ only when src/notes has posts,
the shared navigation block in en/index.html, sitemap.xml and llms.txt.
Running it twice produces no diff.
"""
import datetime
import html
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"
SITE = "https://sdk-meb.github.io"
PERSON_ID = SITE + "/#person"
TODAY = datetime.date.today().isoformat()
AREAS = ["Cloud & DevOps", "Systems & Networking", "Security", "Full-stack & Software"]

ICON = ("<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
        "viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%231f3a5f'/%3E%3Ctext "
        "x='32' y='43' font-size='30' font-family='Arial' font-weight='700' text-anchor='middle' "
        "fill='white'%3EMS%3C/text%3E%3C/svg%3E\">")

THEME_HEAD = ("(function(){var r=document.documentElement,p='auto';try{localStorage.removeItem('theme');}"
              "catch(e){}var mm=document.cookie.match(/(?:^|; )theme=(light|dark)/);var v=mm?mm[1]:null;"
              "if(v==='light'||v==='dark')p=v;var d=p==='auto'?(matchMedia('(prefers-color-scheme: dark)')"
              ".matches?'dark':'light'):p;r.setAttribute('data-theme',d);r.setAttribute('data-pref',p);})();")

THEME_JS = ("(function(){var r=document.documentElement,m=matchMedia('(prefers-color-scheme: dark)'),"
            "btn=document.querySelector('[data-theme-cycle]');\n"
            "function apply(p){var d=p==='auto'?(m.matches?'dark':'light'):p;r.setAttribute('data-theme',d);"
            "r.setAttribute('data-pref',p);var t=document.querySelector('meta[name=\"theme-color\"]');"
            "if(t)t.setAttribute('content',d==='dark'?'#0a0820':'#6d28d9');}\n"
            "if(btn)btn.addEventListener('click',function(){var next=r.getAttribute('data-theme')==='dark'?'light':'dark';"
            "document.cookie='theme='+next+'; path=/; max-age=31536000; SameSite=Lax';apply(next);});\n"
            "var onChange=function(){if(r.getAttribute('data-pref')==='auto')apply('auto');};\n"
            "if(m.addEventListener)m.addEventListener('change',onChange);else if(m.addListener)m.addListener(onChange);\n"
            "apply(r.getAttribute('data-pref')||'auto');})();")

THEME_BUTTON = ('<div class="theme-wrap"><button type="button" class="theme-btn" data-theme-cycle '
                'aria-label="Theme" title="Theme"><span data-m="auto"><span aria-hidden="true">◐</span> Auto</span>'
                '<span data-m="light"><span aria-hidden="true">☀</span> Light</span><span data-m="dark">'
                '<span aria-hidden="true">☾</span> Dark</span></button></div>')

# Added to the shared stylesheet copy for navigation and the new page parts.
EXTRA_CSS = """
  .site-nav { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 14px; }
  .site-nav a { font-size:.85rem; text-decoration:none; padding:4px 12px; border:1px solid var(--line); border-radius:999px; background:var(--surface); color:var(--brand); font-weight:600; }
  .site-nav a[aria-current="page"] { background:var(--hero); color:#fff; border-color:transparent; }
  .back { display:inline-block; margin-top:16px; font-weight:700; }
  .timeline { list-style:none; margin:0; padding:0; }
  .timeline li { display:flex; flex-wrap:wrap; justify-content:space-between; gap:4px 16px; padding:8px 0; border-top:1px solid var(--line); }
  .timeline li:first-child { border-top:none; padding-top:0; }
  .timeline .mark { font-weight:800; color:var(--accent); }
  .timeline .when { color:var(--muted); font-size:.9rem; }
  .year { display:block; font-weight:800; color:var(--c); margin:18px 0 4px; }
  .year:first-child { margin-top:0; }
  .empty { color:var(--muted); margin:0; }
"""

NOTES_ENABLED = False


def nav_links():
    links = [("/en/", "Home"), ("/projects/", "Projects")]
    if NOTES_ENABLED:
        links.append(("/notes/", "Notes"))
    return links


def esc(value):
    return html.escape(str(value), quote=True)


def load(name):
    return json.loads((SRC / "data" / name).read_text(encoding="utf-8"))


def nav_html(current):
    parts = []
    for href, label in nav_links():
        attr = ' aria-current="page"' if href == current else ""
        parts.append(f'<a href="{href}"{attr}>{esc(label)}</a>')
    return '<nav class="site-nav" aria-label="Site">' + "".join(parts) + "</nav>"


def ld_script(data):
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def page(path, title, description, body, current, ld=None):
    """Full HTML document for a generated page. path is the URL path, e.g. /projects/."""
    canonical = SITE + path
    graph = [{"@type": "WebPage", "@id": canonical, "url": canonical, "name": title,
              "description": description, "inLanguage": "en", "isPartOf": {"@id": SITE + "/#website"},
              "author": {"@id": PERSON_ID}}]
    if ld:
        graph.append(ld)
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="index, follow">
<meta name="author" content="Mohammed ES-SADKI">
<meta name="theme-color" content="#6d28d9">
{ICON}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Mohammed ES-SADKI">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{SITE}/og.png">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{SITE}/og.png">
{ld_script({"@context": "https://schema.org", "@graph": graph})}
<title>{esc(title)}</title>
<script>{THEME_HEAD}</script>
<style>
{(SRC / "assets/site.css").read_text(encoding="utf-8")}{EXTRA_CSS}</style>
</head>
<body>
<main>
{THEME_BUTTON}
{nav_html(current)}
{body}
</main>
<script>{THEME_JS}</script>
</body>
</html>
"""


def hero(title, subtitle, detail=""):
    loc = f'<div class="loc">{esc(detail)}</div>' if detail else ""
    return (f'<header class="hero"><h1>{esc(title)}</h1><div class="title">{esc(subtitle)}</div>{loc}</header>')


def project_card(project, projects_by_slug):
    if project["case"]:
        title = f'<a href="/projects/{esc(project["slug"])}/">{esc(project["title"])}</a>'
    elif project["url"]:
        title = f'<a href="{esc(project["url"])}">{esc(project["title"])}</a>'
    else:
        title = esc(project["title"])
    return (f'<article class="card"><h4>{title}</h4><div class="tech">{esc(project["stack"])}</div>'
            f'<p>{esc(project["summary"])}</p></article>')


def build_projects(projects, roles):
    by_slug = {p["slug"]: p for p in projects}
    pages = {}

    body = [hero("Projects", "Selected work, grouped by area",
                 f"{len(projects)} projects · sources linked where public")]
    profile_cards = "".join(
        f'<article class="card"><h4><a href="/projects/{esc(k)}/">{esc(r["title"])}</a></h4>'
        f'<div class="tech">{esc(r["subtitle"])}</div><p>{esc(r["description"])}</p></article>'
        for k, r in roles.items())
    body.append(f'<section><h2>Profiles</h2><div class="grid">{profile_cards}</div></section>')
    body.append('<section>')
    for area in AREAS:
        group = [p for p in projects if p["area"] == area]
        if not group:
            continue
        body.append(f'<h3 class="cat">{esc(area)}</h3><div class="grid">')
        body.extend(project_card(p, by_slug) for p in group)
        body.append("</div>")
    body.append("</section>")
    pages["/projects/"] = page(
        "/projects/", "Projects — Mohammed ES-SADKI",
        "Projects by Mohammed ES-SADKI: Kubernetes and GitOps, cloud automation, C/C++ systems, networking, "
        "security labs and full-stack TypeScript.",
        "\n".join(body), "/projects/")

    for p in projects:
        if not p["case"]:
            continue
        sections = [f'<section><h2>Overview</h2><p>{esc(p["summary"])}</p></section>']
        if p["highlights"]:
            items = "".join(f"<li>{esc(h)}</li>" for h in p["highlights"])
            sections.append(f'<section><h2>Highlights</h2><ul>{items}</ul></section>')
        sections.append(f'<section><h2>Stack</h2><p>{esc(p["stack"])}</p></section>')
        if p["url"]:
            sections.append(f'<section><h2>Source</h2><p><a href="{esc(p["url"])}">{esc(p["url"])}</a></p></section>')
        sections.append('<a class="back" href="/projects/">← All projects</a>')
        body = [hero(p["title"], p["stack"], p["area"])] + sections
        path = f'/projects/{p["slug"]}/'
        ld = {"@type": "CreativeWork", "@id": SITE + path + "#work", "name": p["title"],
              "description": p["summary"], "author": {"@id": PERSON_ID}, "inLanguage": "en"}
        if p["url"]:
            ld["url"] = p["url"]
        pages[path] = page(path, f'{p["title"]} — Mohammed ES-SADKI', p["summary"],
                           "\n".join(body), "/projects/", ld=ld)
    return pages


def build_roles(roles, projects):
    by_slug = {p["slug"]: p for p in projects}
    pages = {}
    for key, role in roles.items():
        path = f"/projects/{key}/"
        skills = "".join(f"<dt>{esc(label)}</dt><dd>{esc(text)}</dd>" for label, text in role["skills"])
        featured = "".join(project_card(by_slug[s], by_slug) for s in role["featured"])
        body = [
            hero(role["title"], role["subtitle"], role["description"]),
            f'<section><h2>About</h2><p>{esc(role["intro"])}</p></section>',
            f'<section><h2>Skills</h2><dl class="skills">{skills}</dl></section>',
            f'<section><h2>Selected work</h2><div class="grid">{featured}</div></section>',
            '<a class="back" href="/projects/">← All projects</a>',
        ]
        ld = {"@type": "ProfilePage", "@id": SITE + path + "#profile", "url": SITE + path,
              "name": f'{role["title"]} — Mohammed ES-SADKI', "mainEntity": {"@id": PERSON_ID},
              "inLanguage": "en"}
        pages[path] = page(path, f'{role["title"]} — Mohammed ES-SADKI', role["description"],
                           "\n".join(body), "/projects/", ld=ld)
    return pages


def build_notes():
    """Notes are published only when src/notes/ holds at least one .html fragment.
    With none, no page is written, the nav link is hidden and the sitemap skips it."""
    fragments = sorted((SRC / "notes").glob("*.html"))
    if not fragments:
        return {}
    items = []
    for f in fragments:
        m = re.search(r"<h1>(.*?)</h1>", f.read_text(encoding="utf-8"), re.S)
        items.append("<li>" + esc(m.group(1).strip() if m else f.stem) + "</li>")
    body = [hero("Notes", "Technical notes", ""),
            "<section><h2>Notes</h2><ul>" + "".join(items) + "</ul></section>"]
    return {"/notes/": page("/notes/", "Notes — Mohammed ES-SADKI",
                            "Technical notes by Mohammed ES-SADKI.", "\n".join(body), "/notes/")}


def write_pages(pages):
    for path, content in pages.items():
        target = ROOT / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return sorted(pages)


def update_en_home():
    """Put the shared nav and the stylesheet additions into en/index.html (idempotent)."""
    path = ROOT / "en/index.html"
    text = path.read_text(encoding="utf-8")
    block = f"<!-- gen:nav -->\n{nav_html('/en/')}\n<!-- /gen:nav -->"
    if "<!-- gen:nav -->" in text:
        text = re.sub(r"<!-- gen:nav -->.*?<!-- /gen:nav -->", lambda _: block, text, flags=re.S)
    else:
        text = text.replace('<header class="hero">', block + '\n\n<header class="hero">', 1)
    if ".site-nav" not in text:
        text = text.replace("</style>", EXTRA_CSS + "</style>", 1)
    path.write_text(text, encoding="utf-8")


def build_sitemap(new_paths):
    langs = [("ar", "/ar/"), ("en", "/en/"), ("fr", "/fr/"), ("es", "/es/")]
    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{h}"/>' for l, h in langs)
    alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/en/"/>'
    urls = [f'<url><loc>{SITE}/</loc><lastmod>{TODAY}</lastmod><changefreq>monthly</changefreq>'
            f'<priority>1.0</priority>{alts}</url>']
    for h in ["/ar/", "/en/", "/fr/", "/es/"]:
        urls.append(f'<url><loc>{SITE}{h}</loc><lastmod>{TODAY}</lastmod><changefreq>monthly</changefreq>'
                    f'<priority>0.9</priority>{alts}</url>')
    for h in new_paths:
        prio = "0.8" if h == "/projects/" else "0.7"
        urls.append(f'<url><loc>{SITE}{h}</loc><lastmod>{TODAY}</lastmod><changefreq>monthly</changefreq>'
                    f'<priority>{prio}</priority></url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


def build_llms(projects, roles):
    case = [p for p in projects if p["case"]]
    lines = [
        "# Mohammed ES-SADKI",
        "",
        "> DevOps engineer and software engineer from Casablanca, Morocco, trained at 1337 Coding School "
        "(42 Network). Builds Kubernetes (k3s) clusters with GitOps delivery (Argo CD, Helm), containerized "
        "infrastructure (Docker, Compose, Nginx TLS), AWS provisioning with Ansible, and full-stack TypeScript "
        "apps (React, NestJS, Prisma, PostgreSQL). Also works on C/C++ systems and embedded-oriented Linux. "
        "Open to hybrid (Casablanca) and remote roles.",
        "",
        "Also known as: محمد الصادقي, Mohammed Es-Sadki, mes-sadk.",
        "",
        "## Profile",
        f"- [English resume]({SITE}/en/): full web resume (experience, projects, skills, education)",
        f"- [Français]({SITE}/fr/), [Español]({SITE}/es/), [العربية]({SITE}/ar/): same resume in other languages",
        f"- [Printable one-page PDF]({SITE}/en/print.pdf)",
        "",
        "## Profiles",
    ]
    for key, role in roles.items():
        lines.append(f"- [{role['title']}]({SITE}/projects/{key}/): {role['subtitle']}")
    lines += [
        "",
        "## Projects",
        f"- [All projects]({SITE}/projects/): {len(projects)} projects grouped by area",
        "",
        "## Case studies",
    ]
    for p in case:
        src = f" Source: {p['url']}" if p["url"] else ""
        lines.append(f"- [{p['title']}]({SITE}/projects/{p['slug']}/): {p['stack']}.{src}")
    if NOTES_ENABLED:
        lines += ["", "## Notes", f"- [Notes]({SITE}/notes/)"]
    lines += [
        "",
        "## Contact",
        "- [LinkedIn](https://www.linkedin.com/in/sdk-meb)",
        "- [GitHub](https://github.com/sdk-meb)",
        "- Email: sadki.cs@gmail.com",
        "",
    ]
    (ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8")


def build_404():
    """Root 404.html: site styles, a home link, and a redirect to home after 5 seconds."""
    css = (SRC / "assets/site.css").read_text(encoding="utf-8") + EXTRA_CSS + """
  .btn { display:inline-block; margin-top:6px; padding:10px 22px; border-radius:999px; background:var(--hero);
         color:#fff; font-weight:800; text-decoration:none; box-shadow:var(--shadow); }
  .btn:hover { color:#fff; transform:translateY(-2px); }
  .fine { color:var(--muted); font-size:.92rem; margin:14px 0 0; }
  .center { text-align:center; }
"""
    body = (
        '<header class="hero center"><h1>404</h1><div class="title">Page not found</div>'
        '<div class="loc">The page you opened does not exist or has moved.</div></header>\n'
        '<section class="center"><h2>Where to go</h2>'
        '<p><a class="btn" href="/">Go to home</a></p>'
        '<p class="fine">Redirecting to home in <span id="count">5</span> seconds.</p></section>'
    )
    countdown = ("(function(){var n=5,el=document.getElementById('count');"
                 "var t=setInterval(function(){n--;if(el)el.textContent=n;"
                 "if(n<=0){clearInterval(t);location.replace('/');}},1000);})();")
    return (
        '<!DOCTYPE html>\n<html lang="en" dir="ltr">\n<head>\n'
        '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="description" content="Page not found.">\n'
        '<meta name="robots" content="noindex">\n'
        '<meta http-equiv="refresh" content="5;url=/">\n'
        '<meta name="theme-color" content="#6d28d9">\n'
        + ICON + "\n"
        '<title>Page not found — Mohammed ES-SADKI</title>\n'
        '<script>' + THEME_HEAD + '</script>\n'
        '<style>\n' + css + '</style>\n</head>\n<body>\n<main>\n'
        + THEME_BUTTON + "\n" + body + "\n</main>\n"
        '<script>' + THEME_JS + '</script>\n'
        '<script>' + countdown + '</script>\n'
        '</body>\n</html>\n'
    )


def main():
    global NOTES_ENABLED
    projects = load("projects.json")
    roles = load("roles.json")
    NOTES_ENABLED = bool(list((SRC / "notes").glob("*.html")))

    # Generated folders are rebuilt from scratch so no stale pages survive.
    for generated in ("projects", "notes"):
        target = ROOT / generated
        if target.exists():
            shutil.rmtree(target)

    pages = {}
    pages.update(build_projects(projects, roles))
    pages.update(build_roles(roles, projects))
    pages.update(build_notes())
    written = write_pages(pages)

    (ROOT / "404.html").write_text(build_404(), encoding="utf-8")
    update_en_home()
    build_sitemap([p for p in written if p != "/"])
    build_llms(projects, roles)
    print(f"built {len(written)} pages: " + ", ".join(written))


if __name__ == "__main__":
    main()
