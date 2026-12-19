#!/usr/bin/env python3
"""
ZERO 2 ONE — post-deploy verification
=====================================

Run this against the live site straight after every upload. It answers, in one
command, the questions that otherwise only surface weeks later in Search
Console:

  * did .htaccess actually make it up?  (it is a dotfile — FTP clients hide it)
  * do the retired URLs still redirect, and to the right place?
  * is every page in the two sitemaps reachable?
  * does each page's rel=canonical point at itself?
  * do the English/Arabic hreflang pairs both resolve?

Redirect results are reported in three states, because "not a 301" is not the
same as "broken":

  301 -> right target ....... PASS   .htaccess is live, strongest signal
  200 with right canonical .. WARN   .htaccess did NOT upload; the fallback stub
                                     from tools/build_redirects.py is covering,
                                     so nothing 404s — but fix the upload
  anything else ............. FAIL   the old URL is dead and losing its ranking

Standard library only.

Usage:
    python3 tools/verify_deploy.py
    python3 tools/verify_deploy.py --base https://staging.example.com
    python3 tools/verify_deploy.py --quiet     # only WARN/FAIL lines

Exit code = number of FAILs (0 = deploy is good).
"""
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from xml.dom import minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 15
UA = "Mozilla/5.0 (compatible; ZERO2ONE-deploycheck/1.0)"
CTX = ssl.create_default_context()

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"
COUNTS = {PASS: 0, WARN: 0, FAIL: 0}
QUIET = "--quiet" in sys.argv


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None


# Shared hosting throttles bursts. Without a pace, this script fires ~60
# requests in a couple of seconds and Hostinger starts answering with a
# generic page that carries no Location header — which reads exactly like a
# missing redirect. That false alarm has now fooled two separate audits: a
# third-party report called our sitemap broken, and this script reported all
# eight /pages/ redirects dead while every one of them worked when fetched by
# hand. A checker that cries wolf gets ignored, and then a real failure slips
# through — so pace the requests and retry once before believing a miss.
PACE = 0.35     # seconds between requests
RETRIES = 2     # extra attempts when a response looks throttled
_last_call = [0.0]


class Headers(dict):
    """Case-insensitive header lookup.

    HTTP/2 sends header names lower-cased. Hostinger serves over HTTP/2, so a
    redirect arrives as `location: …` while this script asked for `Location`.
    `dict(r.headers)` throws away the case-insensitivity that
    `http.client.HTTPMessage` provides, so every redirect check read as a
    301 with no target — eight of them, all of which worked perfectly when
    fetched by hand. Keep the original keys for display, match on the fold.
    """

    def __init__(self, pairs):
        super().__init__(pairs)
        self._fold = {k.lower(): v for k, v in self.items()}

    def get(self, key, default=None):
        return self._fold.get(key.lower(), default)

    def __contains__(self, key):
        return key.lower() in self._fold

    def __getitem__(self, key):
        return self._fold[key.lower()]


def _throttled(status, headers, follow):
    """Does this response look like rate limiting rather than a real answer?"""
    if status in (429, 503):
        return True
    # Server claims a redirect but names no target — either throttling or a
    # truncated response. Worth one more try before believing it.
    if status and 300 <= status < 400 and "Location" not in headers:
        return True
    return False


def fetch(url, follow=True):
    """-> (status, headers, body_text). Never raises for HTTP status codes."""
    handlers = [] if follow else [NoRedirect()]
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX), *handlers)
    req = urllib.request.Request(url, headers={"User-Agent": UA})

    result = (None, {}, "")
    for attempt in range(RETRIES + 1):
        gap = time.monotonic() - _last_call[0]
        if gap < PACE:
            time.sleep(PACE - gap)
        # back off progressively once we suspect throttling
        if attempt:
            time.sleep(PACE * 4 * attempt)
        _last_call[0] = time.monotonic()

        try:
            with opener.open(req, timeout=TIMEOUT) as r:
                result = (r.status, Headers(r.headers.items()), r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            result = (e.code, Headers((e.headers or {}).items()), body)
        except Exception as e:
            result = (None, {}, str(e))

        if not _throttled(result[0], result[1], follow):
            break
    return result


def report(level, what, detail=""):
    COUNTS[level] += 1
    if QUIET and level == PASS:
        return
    mark = {PASS: "  ok  ", WARN: " warn ", FAIL: " FAIL "}[level]
    print(f"[{mark}] {what}" + (f"\n            {detail}" if detail else ""))


def base_url():
    if "--base" in sys.argv:
        return sys.argv[sys.argv.index("--base") + 1].rstrip("/")
    return json.load(open(os.path.join(ROOT, "tools", "redirects.json"),
                          encoding="utf-8"))["base"].rstrip("/")


def canonical_of(body):
    m = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', body, re.I)
    return m.group(1) if m else None


def path_of(url):
    """Just the path part. Canonicals are always absolute production URLs, so
    comparing paths is what makes --base work against staging or localhost."""
    if not url:
        return None
    if url.startswith("http"):
        i = url.index("/", 8)
        url = url[i:]
    return "/" + url.strip("/") + ("/" if url.endswith("/") or url == "/" else "")


def check_redirects(base):
    print("\n── retired URLs ──────────────────────────────────────────────")
    data = json.load(open(os.path.join(ROOT, "tools", "redirects.json"), encoding="utf-8"))
    htaccess_live = 0
    for r in data["redirects"]:
        src, dst = base + r["from"], base + r["to"]
        status, headers, body = fetch(src, follow=False)

        want = path_of(r["to"])
        if status in (301, 308):
            got = path_of(headers.get("Location", ""))
            if got == want:
                htaccess_live += 1
                report(PASS, f"{r['from']} -> 301 -> {r['to']}")
            else:
                report(FAIL, f"{r['from']} -> 301 to the WRONG place",
                       f"expected {want}, got {got}")
        elif status == 200:
            got = path_of(canonical_of(body))
            if got == want:
                report(WARN, f"{r['from']} -> 200, fallback stub is serving",
                       ".htaccess did not upload. Nothing 404s and the canonical "
                       "still points at the new URL, but re-upload .htaccess so "
                       "this becomes a real 301.")
            else:
                report(FAIL, f"{r['from']} -> 200 but not a redirect page",
                       f"canonical path is {got!r}, expected {want}")
        elif status is None:
            report(FAIL, f"{r['from']} unreachable", body)
        else:
            report(FAIL, f"{r['from']} -> HTTP {status}",
                   "the old URL is dead — neither .htaccess nor the fallback stub is present")

    total = len(data["redirects"])
    if htaccess_live == 0:
        print(f"\n  .htaccess rewrite rules: NOT ACTIVE (0/{total} returned a 301)")
    elif htaccess_live < total:
        print(f"\n  .htaccess rewrite rules: PARTIAL ({htaccess_live}/{total})")
    else:
        print(f"\n  .htaccess rewrite rules: active ({htaccess_live}/{total})")


def sitemap_urls(base):
    """The site has exactly two sitemaps (2026-12-19): English and Arabic."""
    urls = []
    for name in ("sitemap-en.xml", "sitemap-ar.xml"):
        status, _, body = fetch(base + "/" + name)
        if status != 200:
            report(FAIL, name, f"HTTP {status}")
            continue
        try:
            dom = minidom.parseString(body)
        except Exception as e:
            report(FAIL, f"{name} is not valid XML", str(e))
            continue
        found = [u.getElementsByTagName("loc")[0].firstChild.data
                 for u in dom.getElementsByTagName("url") if u.getElementsByTagName("loc")]
        report(PASS, f"{name} — {len(found)} URLs")
        urls += found
    status, _, _ = fetch(base + "/sitemap.xml")
    if status == 200:
        report(FAIL, "sitemap.xml", "old sitemap is still live — only the two language sitemaps should exist")
    return urls


def check_pages(base, urls):
    print("\n── pages ─────────────────────────────────────────────────────")
    for url in urls:
        local = base + url[url.index("/", 8):] if url.startswith("http") else base + url
        status, _, body = fetch(local)
        if status != 200:
            report(FAIL, f"{local} -> HTTP {status}")
            continue
        can = canonical_of(body)
        if not can:
            report(FAIL, f"{local}", "no rel=canonical")
        elif path_of(can) != path_of(url):
            report(FAIL, f"{local}", f"canonical points elsewhere: {can}")
        else:
            is_ar = '<html lang="ar"' in body
            expected_ar = "/ar/" in local or local.rstrip("/").endswith("/ar")
            if is_ar != expected_ar:
                report(FAIL, f"{local}", f'lang mismatch (html lang ar={is_ar})')
            else:
                report(PASS, f"{local}")


def check_essentials(base):
    print("\n── essentials ────────────────────────────────────────────────")
    for path in ("/robots.txt", "/llms.txt", "/assets/css/bundle.min.css",
                 "/assets/js/vendor.min.js", "/assets/js/i18n.min.js",
                 "/assets/js/index-new.min.js"):
        status, _, _ = fetch(base + path)
        report(PASS if status == 200 else FAIL, path,
               "" if status == 200 else f"HTTP {status}")


def check_not_public(base):
    """Nothing outside the published site should be reachable. A Git-based
    deploy checks the whole repository out into the web root, so this is the
    difference between shipping a website and shipping the repository."""
    print("\n── private paths ─────────────────────────────────────────────")
    for path in ("/.git/config", "/.git/HEAD", "/tools/", "/tools/audit.py",
                 "/tools/ar-dictionary.json", "/README.md", "/.gitignore"):
        status, _, _ = fetch(base + path)
        if status in (403, 404):
            report(PASS, f"{path} not served", f"HTTP {status}")
        else:
            report(FAIL, f"{path} IS PUBLIC", f"HTTP {status} — check the deny rules in .htaccess")


def check_error_pages(base):
    """A mistyped URL must answer a real 404 with our own page, in its language.
    Until 2026-10 it got Hostinger's generic English page with no way back;
    ErrorDocument in .htaccess and ar/.htaccess now serves /404.html and
    /ar/404.html (tools/build_404.py)."""
    print("\n── error pages ───────────────────────────────────────────────")
    for path, lang in (("/no-such-page-verify-deploy/", "en"), ("/ar/no-such-page-verify-deploy/", "ar")):
        status, _, body = fetch(base + path)
        ours = "z2o-404" in body and f'<html lang="{lang}"' in body
        if status == 404 and ours:
            report(PASS, f"{path} → our {lang.upper()} 404 page", "HTTP 404")
        elif status == 404:
            report(FAIL, f"{path} → host's generic 404, not ours",
                   "check ErrorDocument in " + (".htaccess" if lang == "en" else "ar/.htaccess"))
        else:
            report(FAIL, f"{path} answered HTTP {status}", "a missing page must stay a real 404")


def check_form(base):
    """Prove send.php is alive without sending mail: a deliberately invalid
    payload must come back 422 from our own validation. A 5xx here means PHP is
    down or the rate limiter is failing closed, which would silently reject
    every real enquiry."""
    print("\n── contact form ──────────────────────────────────────────────")
    body = json.dumps({"lang": "en", "name": "x", "email": "",
                       "service": "not-a-real-option", "message": "short"}).encode()
    req = urllib.request.Request(base + "/send.php", data=body, method="POST", headers={
        "User-Agent": UA, "Content-Type": "application/json",
        "Accept": "application/json", "Origin": base,
    })
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX))
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            status, payload = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, payload = e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        report(FAIL, "send.php unreachable", str(e))
        return

    if status == 422:
        report(PASS, "send.php validates and rejects bad input", "HTTP 422")
    elif status == 503:
        report(FAIL, "send.php rate limiter is failing closed",
               "HTTP 503 — it cannot write its state directory, so EVERY enquiry "
               "is being rejected. Check the PHP user can write beside public_html.")
    elif status in (200, 405) and "<?php" in payload:
        report(FAIL, "send.php is served as text, not executed", "PHP is not running")
    else:
        report(FAIL, f"send.php answered HTTP {status}", payload[:160])


def main():
    base = base_url()
    print("=" * 62)
    print(f"ZERO 2 ONE — deploy verification\n{base}")
    print("=" * 62)

    check_redirects(base)
    urls = sitemap_urls(base)
    if urls:
        check_pages(base, urls)
    check_essentials(base)
    check_not_public(base)
    check_error_pages(base)
    check_form(base)

    print("\n" + "=" * 62)
    print(f"{COUNTS[PASS]} ok · {COUNTS[WARN]} warning · {COUNTS[FAIL]} failure")
    if COUNTS[FAIL]:
        print("DEPLOY HAS PROBLEMS — see the FAIL lines above.")
    elif COUNTS[WARN]:
        print("DEPLOY IS SERVING, WITH WARNINGS — most likely .htaccess did not upload.")
    else:
        print("DEPLOY IS GOOD.")
    return COUNTS[FAIL]


if __name__ == "__main__":
    sys.exit(main())
