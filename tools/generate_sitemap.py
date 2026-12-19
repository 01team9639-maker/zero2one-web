#!/usr/bin/env python3
"""
ZERO 2 ONE — sitemap generator + validator
==========================================

Scans the whole site and (re)writes exactly TWO sitemaps (SEO lead's decision,
2026-12-19): /sitemap-en.xml (English pages, including the English blog) and
/sitemap-ar.xml (Arabic pages, including the three direct articles at
/ar/<slug>/). The old /sitemap.xml and the Hugo-made /blog/sitemap*.xml are
gone. Pages that say `noindex` (work/team, the old Arabic blog, empty blog
lists) are never listed — a sitemap says "index this", the page says no.
It then validates that each file is well-formed XML and contains exactly the
expected URLs.

Pages that exist in both languages — English at `/…` and Arabic at `/ar/…` —
carry the full set of <xhtml:link rel="alternate"> hreflang annotations (en,
ar, x-default) on BOTH sides of the pair, as Google requires. A page with no
twin (a blog article, a direct Arabic article) lists only itself.

URLs are clean directory URLs (`/services/seo-riyadh/`), never `…/index.html`,
matching the rel=canonical on each page and the 301s in .htaccess.

Base URL resolution (first match wins):
    1. --base https://example.com
    2. env ZERO2ONE_BASE
    3. default https://zero2one.sa

`lastmod` is the date of the file's last git commit (a fresh checkout gives
every file the same mtime, which would be a lie); mtime is the fallback.

Usage:
    python3 tools/generate_sitemap.py
    python3 tools/generate_sitemap.py --base https://zero2one.sa
    python3 tools/generate_sitemap.py --check     # validate existing, don't rewrite
"""
import datetime
import glob
import os
import subprocess
import sys
from xml.dom import minidom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noindex_sections  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_BASE = "https://zero2one.sa"
OUT_EN = os.path.join(ROOT, "sitemap-en.xml")
OUT_AR = os.path.join(ROOT, "sitemap-ar.xml")
OLD = os.path.join(ROOT, "sitemap.xml")  # removed on every write

# priority / changefreq per English page
PRIORITY = {
    "/": ("1.0", "weekly"),
    "/services/": ("0.9", "monthly"),
    "/about/": ("0.7", "monthly"),
    "/contact/": ("0.7", "monthly"),
}
SERVICE_PAGE = ("0.8", "monthly")


def base_url():
    if "--base" in sys.argv:
        return sys.argv[sys.argv.index("--base") + 1].rstrip("/")
    return os.environ.get("ZERO2ONE_BASE", DEFAULT_BASE).rstrip("/")


def _indexable_pages(skip):
    """Site paths of every indexable index.html. `skip(rel)` excludes subtrees."""
    paths = []
    for f in glob.glob(os.path.join(ROOT, "**", "index.html"), recursive=True):
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        if rel.split("/")[0] in ("_archive", "node_modules", "pages") or skip(rel):
            continue
        # الخريطة تقول «افهرس» والصفحة تقول noindex: تناقض يبلّغ عنه
        # Search Console. الصفحة نفسها هي المرجع — tools/noindex_sections.py
        if noindex_sections.says_noindex(open(f, encoding="utf-8").read()):
            continue
        paths.append("/" if rel == "index.html" else "/" + rel[: -len("index.html")])
    return sorted(set(paths), key=lambda p: (p.count("/"), p))


def discover():
    """Every indexable English page ('/', '/about/', '/blog/<article>/')."""
    return _indexable_pages(
        lambda rel: rel.split("/")[0] == "ar" or rel.startswith("blog/ar/"))


def discover_ar():
    """Every indexable Arabic page, as '/ar/…': site pages + direct articles.
    The old Arabic blog (/blog/ar/) is noindex and never appears here."""
    return _indexable_pages(lambda rel: rel.split("/")[0] != "ar")


def meta_for(path):
    if path.startswith("/services/") and path != "/services/":
        return SERVICE_PAGE
    return PRIORITY.get(path, ("0.6", "monthly"))


def lastmod(rel_file):
    f = os.path.join(ROOT, rel_file)
    if not os.path.isfile(f):
        return None
    try:
        out = subprocess.run(
            ["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", rel_file],
            capture_output=True, text=True, check=True).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.CalledProcessError):
        pass
    return datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat()


def entry(loc, mod, prio, freq, alternates):
    """alternates: [(hreflang, url)] — empty for a page with no twin."""
    if not mod:
        raise SystemExit(f"no lastmod for {loc} — file missing?")
    links = "".join(
        f'\n    <xhtml:link rel="alternate" hreflang="{lang}" href="{url}" />'
        for lang, url in alternates)
    return f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{mod}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>{links}
  </url>"""


def _file_for(path):
    return "index.html" if path == "/" else path.lstrip("/") + "index.html"


def _twins(base, en_path, en_set, ar_set):
    """hreflang set for a page and its twin, only when BOTH are indexable."""
    en_url, ar_url = base + en_path, base + "/ar" + en_path
    if en_path in en_set and ("/ar" + en_path) in ar_set:
        return [("en", en_url), ("ar", ar_url), ("x-default", en_url)]
    return None


def build(base):
    """Return (english_xml, arabic_xml)."""
    en_paths, ar_paths = discover(), discover_ar()
    en_set, ar_set = set(en_paths), set(ar_paths)
    en_rows, ar_rows = [], []
    for path in en_paths:
        prio, freq = meta_for(path)
        alt = _twins(base, path, en_set, ar_set) or [("en", base + path)]
        en_rows.append(entry(base + path, lastmod(_file_for(path)), prio, freq, alt))
    for ar_path in ar_paths:
        en_path = ar_path[len("/ar"):] or "/"
        prio, freq = meta_for(en_path)
        alt = _twins(base, en_path, en_set, ar_set) or [("ar", base + ar_path)]
        ar_rows.append(entry(base + ar_path, lastmod(_file_for(ar_path)), prio, freq, alt))

    def wrap(rows):
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
                '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                + "\n".join(rows) + "\n</urlset>\n")

    return wrap(en_rows), wrap(ar_rows)


def expected_locations(base):
    """(english set, arabic set) of URLs the two sitemaps must contain."""
    return ({base + p for p in discover()}, {base + p for p in discover_ar()})


def validate(path, expected=None):
    try:
        dom = minidom.parse(path)
        urls = dom.getElementsByTagName("url")
        locs = [u.getElementsByTagName("loc")[0].firstChild.data
                for u in urls if u.getElementsByTagName("loc")]
        if len(locs) != len(set(locs)):
            print("INVALID XML: duplicate <loc> entries")
            return False
        if expected is not None and set(locs) != expected:
            missing = sorted(expected - set(locs))
            extra = sorted(set(locs) - expected)
            print("INVALID SITEMAP: URL inventory is stale")
            for loc in missing:
                print(f"  missing: {loc}")
            for loc in extra:
                print(f"  extra: {loc}")
            return False
        print(f"VALID XML — {len(urls)} <url> entries:")
        for l in locs:
            print(f"  {l}")
        return True
    except Exception as e:
        print(f"INVALID XML: {e}")
        return False


def main():
    base = base_url()
    if "--check" in sys.argv:
        ok = True
        for out, exp in zip((OUT_EN, OUT_AR), expected_locations(base)):
            if not os.path.isfile(out):
                print(f"{os.path.basename(out)} not found")
                ok = False
            elif not validate(out, exp):
                ok = False
        if os.path.exists(OLD):
            print("sitemap.xml must not exist — only sitemap-en.xml and sitemap-ar.xml")
            ok = False
        return 0 if ok else 1

    en_xml, ar_xml = build(base)
    for out, xml in ((OUT_EN, en_xml), (OUT_AR, ar_xml)):
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(xml)
        print(f"Wrote {os.path.relpath(out, ROOT)} (base: {base})")
    if os.path.exists(OLD):
        os.remove(OLD)
        print("Removed old sitemap.xml")
    print("-" * 60)
    return 0 if all(validate(o) for o in (OUT_EN, OUT_AR)) else 1


if __name__ == "__main__":
    sys.exit(main())
