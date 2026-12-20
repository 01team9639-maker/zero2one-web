#!/usr/bin/env python3
"""
ZERO 2 ONE — Arabic SEO page, December 2026 update
==================================================

Applies the SEO lead's document ("SEO Service Page", Google Doc, last modified 2026-12-16)
to /ar/services/seo-riyadh/. Arabic only: the document has no English version, so
/services/seo-riyadh/ is not touched.

    python3 tools/prepare_seo_dec_2026_update.py            transform the page (once)
    python3 tools/prepare_seo_dec_2026_update.py --css-only  re-inline tools/seo-page-2026-12.css
    python3 tools/prepare_seo_dec_2026_update.py --check     exit 1 if the inlined CSS is stale

What it does, in the order of the document
    head ........ title, description, og:/twitter: copies, Service JSON-LD description
    hero ........ H1 («شركة سيو في الرياض: زيارات أكثر، عملاء أكثر») and the lead paragraph
    chapters .... why you need SEO · what makes us different · the ten services ·
                  when results start · packages (cards kept byte for byte + price factors) ·
                  work steps · getting started · client results · related articles · FAQ
    kept ........ hero eyebrow + buttons + image, the three package cards, the related-services
                  block, the footer, and the (disabled) team block
    removed ..... the three phone mock-ups, the seven pain-point cards, the six "why us"
                  accordions, the six audience cards and the seven expected-result accordions
                  (the document does not contain them; their images stay in the repo)

Where the words come from: tools/page-copy/seo-riyadh-ar-2026-12.json (one file, exactly the
SEO lead's text — typos included and listed there). tools/test_seo_dec_2026.js checks the built
page against that file.

Why this is a one-shot script and not a build step: tools/build_ar.py can no longer regenerate
this page (its html_replacements for the SEO page match nothing any more), and the page was
already being committed as a static output. The page now carries
<!-- SEO-PAGE-2026-12:HAND-MAINTAINED -->: do not regenerate it from the English page.

Why the CSS is inline: tools/seo-page-2026-12.css is placed in a <style data-seo-page-2026-12>
block inside <main>. assets/css/seo-studio-review.css is shared with the English page and its
hash is baked into index-new.js, so any edit there re-stamps every page of the site. The block
travels with the Barba container, so client-side navigation to the page gets the styles too.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

PAGE = ROOT / "ar/services/seo-riyadh/index.html"
COPY_PATH = ROOT / "tools/page-copy/seo-riyadh-ar-2026-12.json"
CSS_PATH = ROOT / "tools/seo-page-2026-12.css"
MARK = "<!-- SEO-PAGE-2026-12:HAND-MAINTAINED -->"
STYLE_RX = re.compile(r"<style data-seo-page-2026-12>.*?</style>", re.S)

WA = "https://wa.me/966530307054"
TEL = "tel:+966530307054"
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# page order of the reused artwork for the ten services
SERVICE_IMAGES = {
    "strategy": "/assets/images/seo/owner-review-2026-10/strategy",
    "ecommerce": "/assets/images/seo/owner-review-2026-10/ecommerce",
    "local": "/assets/images/seo/owner-review-2026-10/local",
    "technical": "/assets/images/seo/owner-review-2026-10/technical",
    "keywords": "/assets/images/seo/owner-review-2026-10/keywords",
    "content": "/assets/images/seo/owner-review-2026-10/content",
    "ai": "/assets/images/seo/owner-review-2026-10/ai",
    "backlinks": "/assets/images/seo/owner-review-2026-10/backlinks",
    "reporting": "/assets/images/seo/owner-review-2026-10/reporting",
}
# icon (taken from the old page, by position in the old service cards) for each new service
OLD_SERVICE_ORDER = ["strategy", "local", "technical", "keywords", "content", "ai", "backlinks", "ecommerce", "reporting"]
OLD_STEP_ORDER = ["explore", "analysis", "strategy", "execute", "measure", "reports", "adjust"]

ARROW = '<svg class="service-card-arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8" /></svg>'


def esc(text):
    return html.escape(text, quote=False)


def attr(text):
    return html.escape(text, quote=True)


def rich(text):
    """`**bold**` -> <strong>, everything else escaped."""
    parts = re.split(r"\*\*(.+?)\*\*", text)
    return "".join(f"<strong>{esc(p)}</strong>" if i % 2 else esc(p) for i, p in enumerate(parts))


def ltr_plus(text):
    """Keep a leading '+10' reading as '+10' inside right-to-left text (same trick the page's team card uses)."""
    m = re.match(r"^(\+\d+)(.*)$", text)
    if not m:
        return esc(text)
    return f'<span class="seo-ltr">{esc(m.group(1))}</span>{esc(m.group(2))}'


def arabic_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS[m - 1]} {y}"


def need(cond, message):
    if not cond:
        raise SystemExit(f"seo-page-2026-12: {message}")


def minify_css(css):
    esbuild = ROOT / "node_modules/.bin/esbuild"
    if esbuild.exists():
        out = subprocess.run([str(esbuild), "--loader=css", "--minify", "--charset=utf8"], input=css, text=True, capture_output=True)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    return re.sub(r"\s*([{};:,>])\s*", r"\1", css).strip()


def style_block():
    return f"<style data-seo-page-2026-12>{minify_css(CSS_PATH.read_text(encoding='utf-8'))}</style>"


# ------------------------------------------------------------------ fragments taken from the old page
class Old:
    def __init__(self, page):
        self.page = page
        m = re.search(r'<main\s[^>]*data-barba="container"[^>]*>', page)
        need(m, "<main data-barba=container> not found")
        self.main_open_end = m.end()
        self.main_end = page.index("</main>")
        self.main = page[self.main_open_end:self.main_end]

    def section(self, sid):
        a = self.main.find(f'id="{sid}"')
        need(a >= 0, f"old section #{sid} not found")
        a = self.main.rfind("<section", 0, a)
        b = self.main.find("</section>", a) + len("</section>")
        return self.main[a:b]

    def flow_template(self):
        m = re.search(r'<div class="seo-flow-trace" data-seo-flow="0" data-seo-flow-tone="orange" aria-hidden="true">.*?</div>', self.main, re.S)
        need(m, "hero flow-trace not found")
        tpl = m.group(0)
        need(tpl.count("seo-ribbon-ar-0") == 2, "unexpected ribbon markup")
        return tpl

    def divider_template(self):
        m = re.search(r'<div class="seo-studio-divider" aria-hidden="true" data-seo-studio-reveal="divider">.*?</div>', self.main, re.S)
        need(m, "divider not found")
        return m.group(0)

    def wave(self, which):
        m = re.search(rf'<div class="seo-owner-wave seo-owner-wave--{which}" aria-hidden="true">.*?</div>', self.main, re.S)
        need(m, f"wave {which} not found")
        return m.group(0)

    def cta(self):
        m = re.search(r'<div class="seo-section-cta">.*?</a></div></div>', self.main, re.S)
        need(m, "section CTA not found")
        return m.group(0)

    def service_icons(self):
        cards = re.findall(r'<article class="seo-card".*?</article>', self.section("whats-included"), re.S)
        need(len(cards) == 9, f"expected 9 old service cards, found {len(cards)}")
        return {k: re.search(r"<svg.*?</svg>", c, re.S).group(0) for k, c in zip(OLD_SERVICE_ORDER, cards)}

    def step_icons(self):
        items = re.findall(r'<li class="seo-timeline-item".*?</li>', self.section("seo-process"), re.S)
        need(len(items) == 7, f"expected 7 old timeline items, found {len(items)}")
        return {k: re.search(r"<svg.*?</svg>", c, re.S).group(0) for k, c in zip(OLD_STEP_ORDER, items)}


# ------------------------------------------------------------------ builders
class Builder:
    def __init__(self, old, copy):
        self.old, self.copy = old, copy
        self.flow_tpl = old.flow_template()
        self.divider_tpl = old.divider_template()
        self.wave_top = old.wave("top")
        self.wave_bottom = old.wave("bottom")
        self.cta = old.cta()
        self.service_icons = old.service_icons()
        self.step_icons = old.step_icons()
        from iconly_icons import iconly_svg
        self.service_icons["platforms"] = iconly_svg("bag", "seo-studio-icon")
        self.flow_no = 1          # hero is 0
        self.divider_no = 0

    def flow(self, tone):
        n = self.flow_no
        self.flow_no += 1
        return (self.flow_tpl.replace('data-seo-flow="0"', f'data-seo-flow="{n}"')
                .replace('data-seo-flow-tone="orange"', f'data-seo-flow-tone="{tone}"')
                .replace("seo-ribbon-ar-0", f"seo-ribbon-ar-{n}"))

    def divider(self):
        self.divider_no += 1
        return re.sub(r'(seo-studio-divider-index" aria-hidden="true">)\d+(<)', rf"\g<1>{self.divider_no:02d}\2", self.divider_tpl, count=1)

    def section(self, classes, sid, tone, inner, heading_id, waves=()):
        """The common chapter frame of this page: ribbon window, optional waves, numbered divider, inner."""
        return (f'<section class="section seo-sec {classes}" id="{sid}" aria-labelledby="{heading_id}" data-scroll-section>'
                f'{self.flow(tone)}{"".join(waves)}\n'
                f'               {self.divider()}<div class="seo-sec-inner">\n{inner}\n               </div>\n            </section>')

    @staticmethod
    def h2(text, hid):
        return f'<h2 class="seo-sec-title" id="{hid}" data-seo-studio-reveal="heading">{esc(text)}</h2>'

    # 1 ---------------------------------------------------------------- why
    def why(self):
        c = self.copy["why"]
        items = "\n".join(f"                        <li>{esc(b)}</li>" for b in c["bullets"])
        inner = (f'                  <div class="seo-split">\n'
                 f'                     <div class="seo-split-head">\n                        {self.h2(c["title"], "seo-why-heading")}\n                        {self.cta}\n                     </div>\n'
                 f'                     <ul class="seo-bullets" role="list" data-seo-studio-reveal="card">\n{items}\n                     </ul>\n'
                 f'                  </div>')
        return self.section("seo-know seo-why-needs", "seo-why", "light", inner, "seo-why-heading", waves=(self.wave_top,))

    # 2 ---------------------------------------------------------------- what makes us different
    def different(self):
        c = self.copy["different"]
        cards = []
        for i, f in enumerate(c["features"], 1):
            cards.append(
                f'                     <li class="seo-feature" data-seo-studio-reveal="card">'
                f'<div class="seo-studio-card-head"><span class="seo-studio-index" aria-hidden="true">{i:02d}</span></div>'
                f'<h3 class="seo-feature-title">{ltr_plus(f["title"])}</h3>'
                f'<p class="seo-feature-text">{esc(f["text"])}</p></li>')
        inner = (f'                  {self.h2(c["title"], "seo-diff-heading")}\n'
                 f'                  <p class="seo-diff-lead" data-seo-studio-reveal="card">{esc(c["lead"])}</p>\n'
                 f'                  <ul class="seo-features" role="list">\n' + "\n".join(cards) + "\n                  </ul>")
        return self.section("seo-why seo-diff", "seo-why-zero2one", "light", inner, "seo-diff-heading", waves=(self.wave_bottom,))

    # 3 ---------------------------------------------------------------- services
    def services(self):
        c = self.copy["services"]
        cards = []
        for i, s in enumerate(c["items"], 1):
            if s["key"] == "platforms":
                base, big, bw, bh = "/assets/images/seo/page-2026-12/service-ecommerce-platforms", 960, 960, 540
            else:
                base, big, bw, bh = SERVICE_IMAGES[s["key"]], 1200, 1200, 675
            last = i == len(c["items"])
            sizes = "(max-width:700px) 92vw, (max-width:1100px) 45vw, " + ("560px" if last else "30vw")
            cards.append(
                f'                     <article class="seo-card" data-seo-studio-reveal="card">\n'
                f'                        <div class="seo-card-media"><img class="seo-card-img" src="{base}-{big}.webp" srcset="{base}-480.webp 480w, {base}-{big}.webp {big}w" sizes="{sizes}" width="{bw}" height="{bh}" alt="" loading="lazy" decoding="async"></div>\n'
                f'                        <div class="seo-card-body"><div class="seo-studio-service-head"><span class="seo-studio-index" aria-hidden="true">{i:02d}</span>{self.service_icons[s["key"]]}</div>\n'
                f'                           <h3 class="seo-card-title">{esc(s["title"])}</h3>\n'
                f'                           <p class="seo-card-desc">{esc(s["text"])}</p>\n'
                f'                        </div>\n'
                f'                     </article>')
        controls = self.old.section("whats-included")
        m = re.search(r'<div class="rf-home-scroll-controls" hidden>.*?</div></div>', controls, re.S)
        need(m, "old slider controls not found")
        ctl = m.group(0)[:-len("</div>")]            # the controls div; the closing </div> below ends .seo-owner-scroll
        inner = (f'                  {self.h2(c["title"], "seo-services-heading")}\n'
                 f'                  <div class="seo-owner-scroll" data-home-scroll><div class="seo-cards" data-home-scroll-track tabindex="0" role="region" aria-label="{attr(c["title"])}">\n'
                 + "\n".join(cards) + f'\n                  </div>{ctl}</div>')
        return self.section("seo-services", "whats-included", "orange", inner, "seo-services-heading")

    # 4 ---------------------------------------------------------------- when do results start
    def when(self):
        c = self.copy["when"]
        cards = "\n".join(
            f'                     <li class="seo-stat" data-seo-studio-reveal="card"><p class="seo-stat-figure">{esc(s["figure"])}</p><p class="seo-stat-label">{esc(s["label"])}</p></li>'
            for s in c["items"])
        inner = (f'                  {self.h2(c["title"], "seo-when-heading")}\n'
                 f'                  <ul class="seo-stats" role="list">\n{cards}\n                  </ul>')
        return self.section("seo-know seo-when", "seo-when", "light", inner, "seo-when-heading", waves=(self.wave_top,))

    # 5 ---------------------------------------------------------------- packages (old section, patched)
    def packages(self):
        c = self.copy["packages"]
        s = self.old.section("seo-packages")
        # the heading is unchanged in the document
        need(f'>{c["title"]}</h2>' in s, "packages heading differs from the document")
        paras = re.search(r'(<h2 class="case-overview-sub"[^>]*>.*?</h2>)\s*<p>.*?</p>\s*<p>.*?</p>', s, re.S)
        need(paras, "old packages paragraphs not found")
        new_intro = f'{paras.group(1)}\n                        <p><strong>{esc(c["intro_strong"])}</strong>. {esc(c["intro_rest"])}</p>'
        s = s.replace(paras.group(0), new_intro, 1)
        # ribbon window + chapter number follow the new order
        n = self.flow_no
        self.flow_no += 1
        s = re.sub(r'data-seo-flow="\d+"', f'data-seo-flow="{n}"', s, count=1)
        s = re.sub(r'seo-ribbon-ar-\d+', f'seo-ribbon-ar-{n}', s)
        self.divider_no += 1
        s = re.sub(r'(seo-studio-divider-index" aria-hidden="true">)\d+(<)', rf"\g<1>{self.divider_no:02d}\2", s, count=1)
        # the price factors go after the plan cards
        bullets = "\n".join(f"                           <li>{esc(b)}</li>" for b in c["factors"])
        factors = (f'                  <div class="row seo-price-row">\n                     <div class="flex-col">\n'
                   f'                        <h3 class="seo-price-title" id="seo-price-title" data-seo-studio-reveal="heading">{esc(c["factors_title"])}</h3>\n'
                   f'                        <ul class="seo-bullets" role="list" aria-labelledby="seo-price-title" data-seo-studio-reveal="card">\n{bullets}\n                        </ul>\n'
                   f'                     </div>\n                  </div>\n               ')
        tail = "</div>\n            </section>"
        need(s.rstrip().endswith(tail), "unexpected end of the packages section")
        s = s.rstrip()[:-len(tail)] + factors + tail
        return s

    # 6 ---------------------------------------------------------------- work steps
    def steps(self):
        c = self.copy["steps"]
        items = []
        for i, st in enumerate(c["items"]):
            line = '<span class="seo-studio-process-line" aria-hidden="true"><span class="seo-studio-process-progress"></span></span>' if i == 0 else ""
            items.append(
                f'                     <li class="seo-timeline-item" data-about-step data-reveal-scope="seo">{line}{self.step_icons[st["icon"]]}\n'
                f'                        <h3 class="seo-timeline-title">{esc(st["label"])}:</h3>\n'
                f'                        <p class="seo-timeline-text">{esc(st["text"])}</p>\n'
                f'                     </li>')
        inner = (f'                  {self.h2(c["title"], "seo-process-heading")}\n'
                 f'                  <ol class="seo-timeline" role="list" data-seo-studio-process="">\n' + "\n".join(items) + "\n                  </ol>")
        return self.section("seo-process", "seo-process", "light", inner, "seo-process-heading", waves=(self.wave_top,))

    # 7 ---------------------------------------------------------------- getting started
    def start(self):
        c = self.copy["start"]
        items = "\n".join(f"                        <li>{esc(b)}</li>" for b in c["bullets"])
        inner = (f'                  <div class="seo-split">\n'
                 f'                     <div class="seo-split-head">\n                        {self.h2(c["title"], "seo-start-heading")}\n'
                 f'                        <p class="seo-split-note" data-seo-studio-reveal="card"><strong>{esc(c["note"])}</strong></p>\n                     </div>\n'
                 f'                     <ul class="seo-bullets" role="list" data-seo-studio-reveal="card">\n{items}\n                     </ul>\n'
                 f'                  </div>')
        return self.section("seo-start", "seo-start", "orange", inner, "seo-start-heading")

    # 8 ---------------------------------------------------------------- client results
    def results(self):
        c = self.copy["results"]
        cards = []
        for r in c["items"]:
            cards.append(
                f'                     <li class="seo-result" data-seo-studio-reveal="card">'
                f'<figure class="seo-result-shot"><img src="{r["image"]}" width="{r["width"]}" height="{r["height"]}" alt="{attr(r["alt"])}" loading="lazy" decoding="async"></figure>'
                f'<div class="seo-result-body"><span class="seo-result-tag">{esc(c["tag"])}</span>'
                f'<h3 class="seo-result-title"><a href="{r["href"]}">{esc(r["name"])}</a></h3>'
                f'<p class="seo-result-text">{esc(r["text"])}</p>'
                f'<span class="seo-result-more" aria-hidden="true">{esc(c["more"])}{ARROW}</span></div></li>')
        button = (f'<div class="btn btn-normal seo-hero-cta seo-hero-cta-primary"><a href="/ar/work/" class="btn-click magnetic" data-strength="20" data-strength-text="10">'
                  f'<div class="btn-fill"></div><span class="btn-text"><span class="btn-text-inner">{esc(c["button"])}</span>{ARROW}</span></a></div>')
        inner = (f'                  <div class="seo-showcase-head">{self.h2(c["title"], "seo-results-heading")}{button}</div>\n'
                 f'                  <ul class="seo-results-grid" role="list">\n' + "\n".join(cards) + "\n                  </ul>")
        return self.section("seo-why seo-showcase", "seo-results", "light", inner, "seo-results-heading", waves=(self.wave_top, self.wave_bottom))

    # 9 ---------------------------------------------------------------- related articles
    def articles(self):
        c = self.copy["articles"]
        cards = []
        for a in c["items"]:
            url = f'/ar/{a["slug"]}/'
            base = f'/assets/images/seo/page-2026-12/article-{a["slug"]}'
            cards.append(
                f'                     <li class="seo-article" data-seo-studio-reveal="card">'
                f'<div class="seo-article-cover"><img src="{base}-960.webp" srcset="{base}-480.webp 480w, {base}-960.webp 960w" sizes="(max-width:700px) 92vw, (max-width:1100px) 46vw, 31vw" width="960" height="540" alt="" loading="lazy" decoding="async"></div>'
                f'<div class="seo-article-body"><p class="seo-article-meta"><span class="seo-article-tag">{esc(a["category"])}</span>'
                f'<time class="seo-article-date" datetime="{a["date"]}">{arabic_date(a["date"])}</time></p>'
                f'<h3 class="seo-article-title"><a href="{url}" data-barba-prevent>{esc(a["title"])}</a></h3>'
                f'<p class="seo-article-excerpt">{esc(a["excerpt"])}</p>'
                f'<span class="seo-article-more" aria-hidden="true">{esc(c["more"])}{ARROW}</span></div></li>')
        inner = (f'                  {self.h2(c["title"], "seo-articles-heading")}\n'
                 f'                  <ul class="seo-articles-grid" role="list">\n' + "\n".join(cards) + "\n                  </ul>")
        return self.section("seo-articles", "seo-articles", "orange", inner, "seo-articles-heading")

    # 10 --------------------------------------------------------------- FAQ
    def faq(self):
        c = self.copy["faq"]
        items = []
        for n, it in enumerate(c["items"], 1):
            paras = []
            for p in it["a"]:
                body = rich(p)
                if n == 1:
                    body = body.replace("واتساب", f'<a href="{WA}" target="_blank" rel="noopener">واتساب</a>', 1)
                    body = body.replace("+966 53 030 7054", f'<a href="{TEL}" class="seo-ltr" dir="ltr">+966 53 030 7054</a>', 1)
                paras.append(f"                           <p>{body}</p>")
            items.append(
                f'                     <details class="svc-faq-item" id="faq-seo-riyadh-{n}" data-seo-studio-reveal="card">\n'
                f'                        <summary class="svc-faq-summary">\n'
                f'                           <h3 class="svc-faq-q">{esc(it["q"])}</h3>\n'
                f'                           <span class="svc-faq-icon" aria-hidden="true"></span>\n'
                f'                        </summary>\n'
                f'                        <div class="svc-faq-a">\n' + "\n".join(paras) + "\n"
                f'                        </div>\n'
                f'                     </details>')
        flow = self.flow("orange")
        return (f'<!-- FAQ:ARABIC-ONLY seo-riyadh — written from the SEO lead\'s document (tools/page-copy/seo-riyadh-ar-2026-12.json) by tools/prepare_seo_dec_2026_update.py. tools/faq/seo-riyadh.json and tools/build_faq.py no longer feed this page. -->\n'
                f'            <section class="section seo-sec svc-faq" id="faq" aria-labelledby="faq-heading-seo-riyadh" data-scroll-section>{flow}\n'
                f'               {self.divider()}<div class="seo-sec-inner">\n'
                f'                  <h2 class="seo-sec-title" id="faq-heading-seo-riyadh" data-seo-studio-reveal="heading">{esc(c["title"])}</h2>\n'
                f'                  <div class="svc-faq-list">\n' + "\n".join(items) + "\n"
                f'                  </div>\n               </div>\n            </section>\n'
                f'            <!-- FAQ:ARABIC-ONLY END seo-riyadh -->')


# ------------------------------------------------------------------ the transformation
def transform(page, copy):
    need(MARK not in page, "already applied (HAND-MAINTAINED marker present). Use --css-only to refresh the inlined CSS.")
    old = Old(page)
    b = Builder(old, copy)

    # --- head
    meta = copy["meta"]
    old_title = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
    old_desc = re.search(r'<meta name="description" content="([^"]*)"', page).group(1)
    need(page.count(old_title) == 3, f"expected the old title 3 times, found {page.count(old_title)}")
    need(page.count(old_desc) == 4, f"expected the old description 4 times, found {page.count(old_desc)}")
    page = page.replace(old_title, attr(meta["title"])).replace(old_desc, attr(meta["description"]))
    # the JSON-LD copy of the description lives inside a JSON string: it must stay JSON-valid
    need(attr(meta["description"]) == meta["description"] and '"' not in meta["description"], "description needs JSON escaping")

    # --- hero
    h = copy["hero"]
    need(h["h1"] == f'{h["primary"]}: {h["secondary"]}', "hero parts do not add up to the document's H1")
    primary, accent = esc(h["primary"]), esc(h["accent"])
    need(accent in primary, "hero accent word is not part of the primary line")
    primary = primary.replace(accent, f'<span class="seo-hero-title-accent">{accent}</span>', 1)
    hero_h1 = (f'<h1 class="seo-hero-title" id="main-content" tabindex="-1"><span class="seo-hero-title-primary">{primary}</span>'
               f'<span class="seo-hero-title-separator">:</span> <span class="seo-hero-title-secondary">{esc(h["secondary"])}</span></h1>')
    page, n = re.subn(r'<h1 class="seo-hero-title" id="main-content" tabindex="-1">.*?</h1>', lambda m: hero_h1, page, count=1, flags=re.S)
    need(n == 1, "hero h1 not found")
    page, n = re.subn(r'<p class="seo-hero-lead">.*?</p>', lambda m: f'<p class="seo-hero-lead">{esc(h["lead"])}</p>', page, count=1, flags=re.S)
    need(n == 1, "hero lead not found")

    # --- chapters: everything between the hero and the end of the old FAQ block
    old = Old(page)
    hero_a = old.main.find('<section class="section seo-hero-shell"')
    hero_b = old.main.find("</section>", hero_a) + len("</section>")
    faq_end = "<!-- FAQ:END seo-riyadh -->"
    cut_b = old.main.index(faq_end) + len(faq_end)
    need(hero_a >= 0 and hero_b < cut_b, "page landmarks not found")
    b.old = old
    chapters = [b.why(), b.different(), b.services(), b.when(), b.packages(), b.steps(), b.start(), b.results(), b.articles(), b.faq()]
    need(b.divider_no == 10 and b.flow_no == 11, f"unexpected chapter count: dividers {b.divider_no}, flows {b.flow_no}")
    middle = ("\n            " + MARK + "\n            "
              "<!-- Chapters 01–10 follow the SEO lead's document of 2026-12-16 (tools/page-copy/seo-riyadh-ar-2026-12.json). -->\n            "
              + "\n            ".join(chapters))
    tail = old.main[cut_b:]
    # The team block has been switched off (inside a comment) since 2026-10-16. Move its ribbon/chapter
    # numbers past the new last chapter so switching it back on cannot clash with the FAQ's (flow 10).
    team = re.search(r"<!-- SEO-STUDIO:TEAM:BEGIN -->.*?<!-- SEO-STUDIO:TEAM:END -->", tail, re.S)
    if team and "SEO TEAM DISABLED" in team.group(0):
        t = team.group(0)
        need('data-seo-flow="10"' in t and "seo-ribbon-ar-10" in t, "disabled team block has unexpected numbering")
        t = (t.replace('data-seo-flow="10"', 'data-seo-flow="11"').replace("seo-ribbon-ar-10", "seo-ribbon-ar-11")
             .replace('seo-studio-divider-index">10<', 'seo-studio-divider-index">11<'))
        tail = tail.replace(team.group(0), t, 1)
    new_main = old.main[:hero_b] + middle + tail
    page = page[:old.main_open_end] + "\n      " + style_block() + new_main + page[old.main_end:]
    return page


def css_only(page):
    need(STYLE_RX.search(page), "no <style data-seo-page-2026-12> block in the page")
    return STYLE_RX.sub(lambda m: style_block(), page, count=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--css-only", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    page = PAGE.read_text(encoding="utf-8")
    if args.check:
        m = STYLE_RX.search(page)
        ok = bool(m) and m.group(0) == style_block()
        print("inlined CSS is up to date" if ok else "inlined CSS is stale: run --css-only")
        sys.exit(0 if ok else 1)
    if args.css_only:
        new = css_only(page)
    else:
        new = transform(page, json.loads(COPY_PATH.read_text(encoding="utf-8")))
    if new != page:
        PAGE.write_text(new, encoding="utf-8")
    print(f"{'updated' if new != page else 'unchanged'}: {PAGE.relative_to(ROOT)} ({len(new) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
