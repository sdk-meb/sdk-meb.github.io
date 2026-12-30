#!/usr/bin/env python3
"""Build the portfolio from src/. Standard library only.

Run from the repository root:  python3 build.py

For each language (en, fr, es, ar) it writes:
  {lang}/projects/            projects index, profile pages and case studies
  {lang}/notes/               only when src/notes has at least one .html post
  {lang}/index.html           shared navigation and language footer blocks (between markers)
It also writes 404.html, sitemap.xml and llms.txt (English).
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

LANGS = ["en", "fr", "es", "ar"]
LANG_NAMES = {"en": "English", "fr": "Français", "es": "Español", "ar": "العربية"}
LOCALE = {"en": "en_US", "fr": "fr_FR", "es": "es_ES", "ar": "ar_MA"}
AREA_KEYS = ["Cloud & DevOps", "Systems & Networking", "Security", "Full-stack & Software"]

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

# Added to the shared stylesheet copy for navigation, the language footer and the new page parts.
EXTRA_CSS = """
  .site-nav { display:flex; flex-wrap:wrap; gap:8px; margin:0 0 14px; }
  .site-nav a { font-size:.85rem; text-decoration:none; padding:4px 12px; border:1px solid var(--line); border-radius:999px; background:var(--surface); color:var(--brand); font-weight:600; }
  .site-nav a[aria-current="page"] { background:var(--hero); color:#fff; border-color:transparent; }
  .back { display:inline-block; margin-top:16px; font-weight:700; }
  .empty { color:var(--muted); margin:0; }
  .lang-footer { text-align:center; margin:28px 0 0; color:var(--muted); font-size:.9rem; }
  .lang-footer p { margin:0 0 10px; }
  .lang-links { display:flex; flex-wrap:wrap; justify-content:center; gap:10px; }
  .lang-links a { font-weight:700; text-decoration:none; padding:6px 16px; border:1px solid var(--line); border-radius:999px; background:var(--surface); color:var(--brand); }
  .lang-links a:hover { background:var(--hero); color:#fff; border-color:transparent; }
"""

LATIN = re.compile(r"[A-Za-z][A-Za-z0-9 .:/+&()\-]*[A-Za-z0-9)]")


def load(name):
    return json.loads((SRC / "data" / name).read_text(encoding="utf-8"))


I18N = load("i18n.json")
PROJECTS = load("projects.json")
HOME = load("home.json")
ROLES = load("roles.json")
NOTES_ENABLED = False


def esc(value):
    return html.escape(str(value), quote=True)


def ui(lang, key, **kw):
    text = I18N["ui"].get(lang, {}).get(key) or I18N["ui"]["en"][key]
    return text.format(**kw) if kw else text


def txt(lang, text):
    """Escape running text. In Arabic, wrap English runs in <bdi> so their order stays correct."""
    if lang != "ar":
        return html.escape(text, quote=False)
    out, pos = [], 0
    for m in LATIN.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        out.append("<bdi>" + html.escape(m.group(0), quote=False) + "</bdi>")
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def area_label(lang, area):
    """Area labels are stored as HTML (entities or <bdi>) in i18n.json."""
    return I18N["ui"].get(lang, {}).get("areas", I18N["ui"]["en"]["areas"])[AREA_KEYS.index(area)]


def project_text(lang, project):
    over = I18N["projects"].get(lang, {}).get(project["slug"], {})
    return {"summary": over.get("summary", project["summary"]),
            "highlights": over.get("highlights", project["highlights"])}


def role_text(lang, key, role):
    over = I18N["roles"].get(lang, {}).get(key)
    if not over:
        return role
    merged = dict(role)
    merged.update({k: v for k, v in over.items() if k != "skills"})
    merged["skills"] = over.get("skills", role["skills"])
    return merged


def nav_html(lang, current):
    links = [(f"/{lang}/", ui(lang, "home")), (f"/{lang}/projects/", ui(lang, "projects"))]
    if NOTES_ENABLED:
        links.append((f"/{lang}/notes/", ui(lang, "notes")))
    parts = []
    for href, label in links:
        attr = ' aria-current="page"' if href == current else ""
        parts.append(f'<a href="{href}"{attr}>{esc(label)}</a>')
    return '<nav class="site-nav" aria-label="Site">' + "".join(parts) + "</nav>"


def footer_html(lang):
    others = "".join(f'<a href="/{l}/" hreflang="{l}" lang="{l}">{LANG_NAMES[l]}</a>'
                     for l in LANGS if l != lang)
    label = ui(lang, "also")
    return ('<footer class="lang-footer"><p>' + txt(lang, label) + '</p>'
            '<nav class="lang-links" aria-label="' + esc(label) + '">' + others + "</nav></footer>")


def hero(title, subtitle, detail_html=""):
    loc = f'<div class="loc">{detail_html}</div>' if detail_html else ""
    return f'<header class="hero"><h1>{esc(title)}</h1><div class="title">{esc(subtitle)}</div>{loc}</header>'


def ld_script(data):
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def alternates(suffix):
    links = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}/{l}{suffix}">' for l in LANGS)
    return links + f'<link rel="alternate" hreflang="x-default" href="{SITE}/en{suffix}">'


def page(lang, suffix, title, description, body, ld=None):
    """Full HTML document for a generated page. suffix is the path after the language, e.g. /projects/."""
    canonical = f"{SITE}/{lang}{suffix}"
    direction = "rtl" if lang == "ar" else "ltr"
    graph = [{"@type": "WebPage", "@id": canonical, "url": canonical, "name": title,
              "description": description, "inLanguage": lang, "isPartOf": {"@id": SITE + "/#website"},
              "author": {"@id": PERSON_ID}}]
    if ld:
        graph.append(ld)
    css = (SRC / "assets/site.css").read_text(encoding="utf-8") + EXTRA_CSS
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
{alternates(suffix)}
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
<meta property="og:locale" content="{LOCALE[lang]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{SITE}/og.png">
{ld_script({"@context": "https://schema.org", "@graph": graph})}
<title>{esc(title)}</title>
<script>{THEME_HEAD}</script>
<style>
{css}</style>
</head>
<body>
<main>
{THEME_BUTTON}
{nav_html(lang, f"/{lang}/projects/" if suffix.startswith("/projects/") else f"/{lang}{suffix}")}
{body}
{footer_html(lang)}
</main>
<script>{THEME_JS}</script>
</body>
</html>
"""


def project_card(lang, project, by_slug):
    text = project_text(lang, project)
    if project["case"]:
        title = f'<a href="/{lang}/projects/{esc(project["slug"])}/">{esc(project["title"])}</a>'
    elif project["url"]:
        title = f'<a href="{esc(project["url"])}">{esc(project["title"])}</a>'
    else:
        title = esc(project["title"])
    return (f'<article class="card"><h4 dir="ltr">{title}</h4>'
            f'<div class="tech" dir="ltr">{esc(project["stack"])}</div>'
            f'<p>{txt(lang, text["summary"])}</p></article>')


def build_projects(lang):
    by_slug = {p["slug"]: p for p in PROJECTS}
    pages = {}

    profile_cards = []
    for key, role in ROLES.items():
        r = role_text(lang, key, role)
        profile_cards.append(
            f'<article class="card"><h4><a href="/{lang}/projects/{esc(key)}/">{esc(r["title"])}</a></h4>'
            f'<div class="tech" dir="ltr">{esc(r["subtitle"])}</div><p>{txt(lang, r["description"])}</p></article>')

    body = [hero(ui(lang, "projects"), ui(lang, "projects_sub"),
                 esc(ui(lang, "projects_count", n=len(PROJECTS))))]
    body.append(f'<section><h2>{esc(ui(lang, "profiles"))}</h2>'
                f'<p class="lead">{txt(lang, ui(lang, "profiles_sub"))}</p>'
                f'<div class="grid">{"".join(profile_cards)}</div></section>')
    body.append(f'<section><h2>{esc(ui(lang, "selected"))}</h2>')
    for index, area in enumerate(AREA_KEYS):
        group = [p for p in PROJECTS if p["area"] == area]
        if not group:
            continue
        cards = "".join(project_card(lang, p, by_slug) for p in group)
        body.append(f'<h3 class="cat">{area_label(lang, area)}</h3><div class="grid">{cards}</div>')
    body.append("</section>")
    pages[f"/{lang}/projects/"] = page(
        lang, "/projects/", f'{ui(lang, "projects")} — Mohammed ES-SADKI',
        "Projects by Mohammed ES-SADKI: Kubernetes and GitOps, cloud automation, C/C++ systems, networking, "
        "security labs and full-stack TypeScript.",
        "\n".join(body))

    for p in PROJECTS:
        if not p["case"]:
            continue
        text = project_text(lang, p)
        sections = [f'<section><h2>{esc(ui(lang, "overview"))}</h2><p>{txt(lang, text["summary"])}</p></section>']
        if text["highlights"]:
            items = "".join(f"<li>{txt(lang, h)}</li>" for h in text["highlights"])
            sections.append(f'<section><h2>{esc(ui(lang, "highlights"))}</h2><ul>{items}</ul></section>')
        sections.append(f'<section><h2>{esc(ui(lang, "stack"))}</h2><p dir="ltr">{esc(p["stack"])}</p></section>')
        if p["url"]:
            sections.append(f'<section><h2>{esc(ui(lang, "source"))}</h2>'
                            f'<p dir="ltr"><a href="{esc(p["url"])}">{esc(p["url"])}</a></p></section>')
        sections.append(f'<a class="back" href="/{lang}/projects/">{esc(ui(lang, "back"))}</a>')
        body = [hero(p["title"], p["stack"], area_label(lang, p["area"]))] + sections
        suffix = f'/projects/{p["slug"]}/'
        ld = {"@type": "CreativeWork", "@id": f"{SITE}/{lang}{suffix}#work", "name": p["title"],
              "description": text["summary"], "author": {"@id": PERSON_ID}, "inLanguage": lang}
        if p["url"]:
            ld["url"] = p["url"]
        pages[f"/{lang}{suffix}"] = page(lang, suffix, f'{p["title"]} — Mohammed ES-SADKI',
                                         text["summary"], "\n".join(body), ld=ld)
    return pages


def build_roles(lang):
    by_slug = {p["slug"]: p for p in PROJECTS}
    pages = {}
    for key, role in ROLES.items():
        r = role_text(lang, key, role)
        suffix = f"/projects/{key}/"
        skills = "".join(f"<dt>{txt(lang, label)}</dt><dd>{txt(lang, text)}</dd>" for label, text in r["skills"])
        if role.get("groups"):
            over_titles = I18N["roles"].get(lang, {}).get(key, {}).get("group_titles")
            titles = over_titles or [g["title"] for g in role["groups"]]
            featured = "".join(
                f'<section><h2>{txt(lang, t)}</h2><div class="grid">'
                + "".join(project_card(lang, by_slug[s], by_slug) for s in g["featured"]) + "</div></section>"
                for t, g in zip(titles, role["groups"]))
        else:
            featured = (f'<section><h2>{esc(ui(lang, "selected"))}</h2><div class="grid">'
                        + "".join(project_card(lang, by_slug[s], by_slug) for s in role["featured"]) + "</div></section>")
        body = [
            hero(r["title"], r["subtitle"], esc(r["description"])),
            f'<section><h2>{esc(ui(lang, "about"))}</h2><p>{txt(lang, r["intro"])}</p></section>',
            f'<section><h2>{esc(ui(lang, "skills"))}</h2><dl class="skills">{skills}</dl></section>',
            featured,
            f'<a class="back" href="/{lang}/projects/">{esc(ui(lang, "back"))}</a>',
        ]
        ld = {"@type": "ProfilePage", "@id": f"{SITE}/{lang}{suffix}#profile", "url": f"{SITE}/{lang}{suffix}",
              "name": f'{r["title"]} — Mohammed ES-SADKI', "mainEntity": {"@id": PERSON_ID},
              "inLanguage": lang}
        pages[f"/{lang}{suffix}"] = page(lang, suffix, f'{r["title"]} — Mohammed ES-SADKI', r["description"],
                                         "\n".join(body), ld=ld)
    return pages


def build_notes(lang):
    """Notes are published only when src/notes/ holds at least one .html fragment."""
    fragments = sorted((SRC / "notes").glob("*.html"))
    if not fragments:
        return {}
    items = []
    for f in fragments:
        m = re.search(r"<h1>(.*?)</h1>", f.read_text(encoding="utf-8"), re.S)
        items.append("<li>" + esc(m.group(1).strip() if m else f.stem) + "</li>")
    body = [hero(ui(lang, "notes_title"), ui(lang, "notes_sub")),
            "<section><h2>" + esc(ui(lang, "notes_title")) + "</h2><ul>" + "".join(items) + "</ul></section>"]
    return {f"/{lang}/notes/": page(lang, "/notes/", f'{ui(lang, "notes_title")} — Mohammed ES-SADKI',
                                    ui(lang, "notes_sub"), "\n".join(body))}


def build_404():
    """Root 404.html (English): site styles, a home link, and a redirect to home after 5 seconds."""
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


def write_pages(pages):
    for path, content in pages.items():
        target = ROOT / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return sorted(pages)


def render_home(lang):
    """The resume body (about, skills, experience, featured work, education, languages, contact)."""
    h = HOME.get(lang, HOME["en"])
    by_slug = {p["slug"]: p for p in PROJECTS}
    out = []
    out.append(f'<section class="open"><h2>{esc(h["about_title"])}</h2>'
               + "".join(f"<p>{txt(lang, t)}</p>" for t in h["about"]) + "</section>")
    skills = "".join(f"<dt>{txt(lang, k)}</dt><dd>{txt(lang, v)}</dd>" for k, v in h["skills"])
    out.append(f'<section><h2>{esc(h["skills_title"])}</h2><dl class="skills">{skills}</dl></section>')
    bullets = "".join(f"<li>{txt(lang, b)}</li>" for b in h["exp"]["bullets"])
    out.append(f'<section><h2>{esc(h["exp_title"])}</h2><div class="item"><div class="row">'
               f'<h3>{txt(lang, h["exp"]["title"])}</h3><span class="meta">{txt(lang, h["exp"]["meta"])}</span>'
               f'</div><ul>{bullets}</ul></div></section>')
    cards = []
    for slug, text in h["featured"].items():
        p = by_slug[slug]
        if p["case"]:
            title = f'<a href="/{lang}/projects/{esc(slug)}/">{esc(p["title"])}</a>'
        elif p["url"]:
            title = f'<a href="{esc(p["url"])}">{esc(p["title"])}</a>'
        else:
            title = esc(p["title"])
        cards.append(f'<article class="card"><h4 dir="ltr">{title}</h4><div class="tech" dir="ltr">{esc(p["stack"])}</div>'
                     f'<p>{txt(lang, text)}</p></article>')
    out.append(f'<section><h2>{esc(h["featured_title"])}</h2>'
               f'<p class="lead">{txt(lang, h["featured_lead"])} <a href="/{lang}/projects/">{txt(lang, h["all_link"])}</a></p>'
               f'<div class="grid">{"".join(cards)}</div></section>')
    edu = "".join(f'<div class="item"><div class="row"><h3>{txt(lang, e["title"])}</h3>'
                  f'<span class="meta">{txt(lang, e["meta"])}</span></div><p>{txt(lang, e["text"])}</p></div>'
                  for e in h["edu"])
    out.append(f'<section><h2>{esc(h["edu_title"])}</h2>{edu}</section>')
    out.append(f'<section><h2>{esc(h["langs_title"])}</h2><p>{txt(lang, h["langs"])}</p></section>')
    out.append(f'<footer><p>{txt(lang, h["contact"])} '
               f'<a href="mailto:sadki.cs@gmail.com">{txt(lang, h["email"])}</a> · '
               f'<a href="https://www.linkedin.com/in/sdk-meb">{txt(lang, h["linkedin"])}</a></p></footer>')
    return "\n".join(out)


RESUME_NAME = "Mohammed_ES-SADKI_Resume"


def _host_label(url):
    if "gitlab" in url:
        return "GitLab"
    if "github" in url:
        return "GitHub"
    return "Link"


def render_print(lang):
    """One-page resume (print.html) in the layout of profiles/Resume_en___*.pdf:
    centred serif name, blue-grey uppercase section rules, bold title with place on the right,
    italic subtitle with dates on the right, dash bullets, blue links.
    Real text only, so résumé parsers and AI readers extract it cleanly.
    The <title> is the default file name the browser proposes when saving the PDF."""
    h = HOME.get(lang, HOME["en"])
    hd = h["pro"]
    by_slug = {p["slug"]: p for p in PROJECTS}
    skills = "".join(f'<p class="sk"><strong>{txt(lang, k)}:</strong> <span dir="ltr">{txt(lang, v)}</span></p>'
                     for k, v in h["skills"])
    langs_line = f'<p class="sk"><strong>{esc(hd["langs"])}:</strong> {txt(lang, h["langs"])}</p>'
    bullets = "".join(f'<div class="bl">– {txt(lang, b)}</div>' for b in h["exp"]["bullets"])
    projects = ""
    for slug, text in h["featured"].items():
        p = by_slug[slug]
        link = f'<a class="lnk" href="{esc(p["url"])}">{_host_label(p["url"])}</a>' if p["url"] else ""
        projects += (f'<div class="entry"><div class="line"><span><strong dir="ltr">{esc(p["title"])}</strong>'
                     f' <span class="it" dir="ltr">| {esc(p["stack"])}</span></span>{link}</div>'
                     f'<div class="bl">– {txt(lang, text)}</div></div>')
    edu = "".join(
        f'<div class="entry"><div class="line"><strong dir="ltr">{txt(lang, e["title"])}</strong>'
        f'<span dir="ltr">{txt(lang, e["meta"]).replace("—", "–")}</span></div>'
        f'<div class="line"><span class="it">{txt(lang, e["text"])}</span></div></div>' for e in h["edu"])
    direction = "rtl" if lang == "ar" else "ltr"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, follow">
<meta name="author" content="Mohammed ES-SADKI">
<title>{RESUME_NAME}</title>
<style>
  @page {{ size: A4; margin: 12mm 14mm; }}
  body {{ font-family: "Latin Modern Roman", "CMU Serif", "Liberation Serif", "Nimbus Roman", "Times New Roman", serif;
          color:#111; font-size:11pt; line-height:1.3; margin:0; }}
  :lang(ar) {{ font-family: "Noto Naskh Arabic", "Liberation Serif", serif; }}
  .name {{ text-align:center; font-size:21pt; letter-spacing:.02em; margin:0; font-weight:400; }}
  .role {{ text-align:center; font-size:10pt; margin-top:2px; }}
  .contact {{ text-align:center; font-size:10pt; margin-top:2px; }}
  a, .lnk {{ color:#2b6cb0; text-decoration:none; }}
  h2 {{ font-size:10.5pt; font-weight:700; text-transform:uppercase; letter-spacing:.04em; color:#3f6c8e;
        margin:12px 0 5px; border-bottom:1px solid #222; padding-bottom:1px; }}
  p {{ margin:0 0 2px; }}
  .sk {{ margin-bottom:2px; }}
  .line {{ display:flex; justify-content:space-between; align-items:baseline; gap:12px; }}
  .it {{ font-style:italic; }}
  .entry {{ margin-bottom:6px; }}
  .bl {{ padding-inline-start:12px; text-indent:-12px; margin-top:1px; }}
  .sum {{ text-align:justify; }}
</style>
</head>
<body>
<div class="name">MOHAMMED ES-SADKI</div>
<div class="role">{txt(lang, h["title"])} — {txt(lang, h["location"])}</div>
<div class="contact" dir="ltr"><a href="https://sdk-meb.github.io">sdk-meb.github.io</a> - <a href="mailto:sadki.cs@gmail.com">sadki.cs@gmail.com</a> - <a href="https://www.linkedin.com/in/sdk-meb">linkedin.com/in/sdk-meb</a> - <a href="https://github.com/sdk-meb">github.com/sdk-meb</a></div>
<h2>{esc(hd["summary"])}</h2>
<p class="sum">{txt(lang, h["about"][0])} {txt(lang, h["about"][1])}</p>
<h2>{esc(hd["skills"])}</h2>
{skills}
{langs_line}
<h2>{esc(hd["exp"])}</h2>
<div class="line"><span><strong>{txt(lang, h["exp"]["title"])}</strong></span><span dir="ltr">{txt(lang, h["exp"]["meta"]).split(" · ")[-1]}</span></div>
<div class="line"><span class="it">{txt(lang, h["exp"]["meta"]).split(" · ")[0]}</span></div>
{bullets}
<h2>{esc(hd["projects"])}</h2>
{projects}
<h2>{esc(hd["edu"])}</h2>
{edu}
</body>
</html>
"""


def update_resume_pages():
    """Shared nav and language footer for the hand-written resume pages. The language dropdown is removed."""
    for lang in LANGS:
        path = ROOT / lang / "index.html"
        text = path.read_text(encoding="utf-8")
        # Remove the old language dropdown.
        text = re.sub(r'<nav class="lang-picker".*?</nav>\s*', "", text, flags=re.S)
        # Resume body between markers; replaces the old sections and footer on first run.
        block = f"<!-- gen:home -->\n{render_home(lang)}\n<!-- /gen:home -->"
        if "<!-- gen:home -->" in text:
            text = re.sub(r"<!-- gen:home -->.*?<!-- /gen:home -->", lambda _: block, text, flags=re.S)
        else:
            start = text.index('<section class="open">')
            end = text.index("</footer>", start) + len("</footer>")
            text = text[:start] + block + text[end:]
        # Navigation block, before the hero.
        nav_block = f"<!-- gen:nav -->\n{nav_html(lang, f'/{lang}/')}\n<!-- /gen:nav -->"
        if "<!-- gen:nav -->" in text:
            text = re.sub(r"<!-- gen:nav -->.*?<!-- /gen:nav -->", lambda _: nav_block, text, flags=re.S)
        else:
            text = text.replace('<header class="hero">', nav_block + '\n\n<header class="hero">', 1)
        # Language footer, before </main>.
        footer_block = f"<!-- gen:footer -->\n{footer_html(lang)}\n<!-- /gen:footer -->"
        if "<!-- gen:footer -->" in text:
            text = re.sub(r"<!-- gen:footer -->.*?<!-- /gen:footer -->", lambda _: footer_block, text, flags=re.S)
        else:
            assert text.count("</main>") == 1, lang
            text = text.replace("</main>", footer_block + "\n</main>", 1)
        # Stylesheet: replace the older nav block with the current EXTRA_CSS.
        if ".site-nav {" in text:
            text = re.sub(r"  \.site-nav \{.*?(?=</style>)", "", text, flags=re.S)
        text = text.replace("</style>", EXTRA_CSS + "</style>", 1)
        path.write_text(text, encoding="utf-8")


def sitemap_alternates(suffix):
    links = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}/{l}{suffix}"/>' for l in LANGS)
    return links + f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}/en{suffix}"/>'


def build_sitemap(generated_suffixes):
    urls = [f'<url><loc>{SITE}/</loc><lastmod>{TODAY}</lastmod><changefreq>monthly</changefreq>'
            f'<priority>1.0</priority>{sitemap_alternates("/")}</url>']
    for lang in LANGS:
        urls.append(f'<url><loc>{SITE}/{lang}/</loc><lastmod>{TODAY}</lastmod><changefreq>monthly</changefreq>'
                    f'<priority>0.9</priority>{sitemap_alternates("/")}</url>')
    for suffix in generated_suffixes:
        priority = "0.8" if suffix == "/projects/" else "0.7"
        for lang in LANGS:
            urls.append(f'<url><loc>{SITE}/{lang}{suffix}</loc><lastmod>{TODAY}</lastmod>'
                        f'<changefreq>monthly</changefreq><priority>{priority}</priority>'
                        f'{sitemap_alternates(suffix)}</url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


def build_llms():
    case = [p for p in PROJECTS if p["case"]]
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
        f"- [Printable one-page PDF]({SITE}/en/{RESUME_NAME}.pdf)",
        "",
        "## Profiles",
    ]
    for key, role in ROLES.items():
        lines.append(f"- [{role['title']}]({SITE}/en/projects/{key}/): {role['subtitle']}")
    lines += [
        "",
        "## Projects",
        f"- [All projects]({SITE}/en/projects/): {len(PROJECTS)} projects grouped by area",
        "",
        "## Case studies",
    ]
    for p in case:
        src = f" Source: {p['url']}" if p["url"] else ""
        lines.append(f"- [{p['title']}]({SITE}/en/projects/{p['slug']}/): {p['stack']}.{src}")
    if NOTES_ENABLED:
        lines += ["", "## Notes", f"- [Notes]({SITE}/en/notes/)"]
    lines += [
        "",
        "## Contact",
        "- [LinkedIn](https://www.linkedin.com/in/sdk-meb)",
        "- [GitHub](https://github.com/sdk-meb)",
        "- Email: sadki.cs@gmail.com",
        "",
    ]
    (ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8")


def main():
    global NOTES_ENABLED
    NOTES_ENABLED = bool(list((SRC / "notes").glob("*.html")))

    # Generated folders are rebuilt from scratch so no stale pages survive.
    for lang in LANGS:
        for generated in ("projects", "notes"):
            target = ROOT / lang / generated
            if target.exists():
                shutil.rmtree(target)
    legacy = ROOT / "projects"
    if legacy.exists():
        shutil.rmtree(legacy)

    pages = {}
    for lang in LANGS:
        pages.update(build_projects(lang))
        pages.update(build_roles(lang))
        pages.update(build_notes(lang))
    written = write_pages(pages)

    update_resume_pages()
    for lang in LANGS:
        (ROOT / lang / "print.html").write_text(render_print(lang), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(), encoding="utf-8")

    suffixes = sorted({"/" + "/".join(p.split("/")[2:]) for p in written})
    build_sitemap(suffixes)
    build_llms()
    print(f"built {len(written)} pages in {len(LANGS)} languages")


if __name__ == "__main__":
    main()
