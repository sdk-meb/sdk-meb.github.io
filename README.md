# Career pages — Mohammed ES-SADKI

| File | What it is |
|---|---|
| `index.html` | Welcome page with about and language links |
| `en/`, `fr/`, `es/`, `ar/` | Full web resume in each language (`index.html`), printable page (`print.html`), and one-page PDF (`print.pdf`) |
| `linkedin.md` | Copy for headline, About, experience, projects, messages and recommendation requests |
| `sitemap.xml`, `robots.txt`, `404.html`, `og.png` | Search and sharing files |

Links used (from your resume PDFs):
- LinkedIn: linkedin.com/in/sdk-meb
- GitHub: github.com/sdk-meb
- Portfolio: sdk-meb.github.io (this site)
- Email: sadki.cs@gmail.com

## Printing

Each `print.pdf` is one A4 page. To regenerate it, open `print.html` in Chromium and print to PDF (A4, margins none, background graphics on).

## Publishing (GitHub Pages)

Repository `sdk-meb.github.io` (account `sdk-meb`). Upload the contents of `career/` to its root, then Settings → Pages → deploy from branch `main`, root folder. The site is at https://sdk-meb.github.io.

Anything published is public: the email and links in these pages can be read by anyone.

## SEO

Built into every page: unique title and description per language (keywords include "mes-sadk"), canonical link, language alternates (ar, en, fr, es, x-default), Open Graph and Twitter cards with `og.png`, a Person schema (JSON-LD, with "mes-sadk" as an alternate name), favicon, `robots.txt`, `sitemap.xml`, and `404.html`. Print pages are `noindex` and point to their language page.

The site address is set once, in `gen.py` (`BASE`). It is currently `https://sdk-meb.github.io`.

After publishing:
1. Google Search Console (search.google.com/search-console): add a "URL prefix" property for `https://sdk-meb.github.io`, verify it, then submit `sitemap.xml`.
2. Bing Webmaster Tools: add the same site and submit the sitemap.
3. In the GitHub repository: add a description, the site as its website, and topics such as `devops`, `kubernetes`, `portfolio`.
4. Put the site address in your LinkedIn Featured section and the "Website" field of your profile.
