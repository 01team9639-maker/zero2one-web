# Arabic SEO service page — December 2026 update

Page: `ar/services/seo-riyadh/index.html` (`https://zero2one.sa/ar/services/seo-riyadh/`)
Source: the SEO lead's Google Doc **"SEO Service Page"** (last modified 2026-12-16) with its 8 comments.
The document is Arabic only. The English page (`services/seo-riyadh/index.html`) is **not touched**.

## What the document asked for, and where it is

| # | Request in the document | On the page | Id |
|---|---|---|---|
| – | Title, description | `<title>`, description, og/twitter, Service JSON-LD | head |
| 1 | H1 «شركة سيو في الرياض: زيارات أكثر، عملاء أكثر» instead of the ChatGPT line | Hero H1 (accent on «سيو», so the H1 has no Latin "SEO") + new lead | hero |
| 2 | «لماذا تحتاج…» as bullets under each other, no icons | `ul.seo-bullets`, 6 items | `#seo-why` |
| 3 | «ما الذي يميزنا» replaces «لماذا شركة Zero2One…» | lead + 5 cream cards on the dark chapter | `#seo-why-zero2one` |
| – | «كل ما يحتاجه موقعك ليتصدر نتائج Google» | 10 service cards (new 4th card: salla/zid/shopify/wordpress) | `#whats-included` |
| 4 | «متى تبدأ نتائج…» replaces «هل تناسبك…» (3 rounded stat cards, nofalseo reference) | `ul.seo-stats`, 3 cards | `#seo-when` |
| 5 | «الباقات»: keep the plan cards between the intro and the price heading | intro paragraph, the three October plan cards **unchanged**, then the price list | `#seo-packages` |
| 6 | Bullets under «ما الذي يحدد سعر باقة السيو…» | `h3#seo-price-title` + `ul.seo-bullets`, 4 items | `#seo-packages` |
| – | «خطوات العمل على مشروعك» (6 steps) | alternating timeline | `#seo-process` |
| – | «البداية معنا سهلة…» | split layout: heading + bold note, 3 bullets | `#seo-start` |
| 7 | Results: clear, wizfreelance reference (3 cards, Search Console shot, client title, tag, «كل أعمالنا») | dark chapter, 3 cards linking to the case pages, button to `/ar/work/` | `#seo-results` |
| 8 | Related-articles section, wizfreelance blog-card reference | 3 cards (cover, tag, date, title, excerpt, «عرض المزيد») linking to the live articles | `#seo-articles` |
| – | FAQ, 8 questions | `details.svc-faq-item` ×8 | `#faq` |

The hero button «تصفح نتائجنا» (`href="#seo-results"`) now scrolls to the new results chapter.

## How the page is built now — read before editing

* **The page is hand-maintained.** It carries `<!-- SEO-PAGE-2026-12:HAND-MAINTAINED -->`.
  `tools/build_ar.py` cannot regenerate it (it stops on this page's `html_replacements`), `tools/build_faq.py`
  no longer feeds it (the FAQ block is now marked `FAQ:ARABIC-ONLY`), and `build_site_refresh.py` does not manage it.
  Do not "fix" that by running `build_ar.py`: it rewrites other pages before it fails.
* **The words live in `tools/page-copy/seo-riyadh-ar-2026-12.json`.** The page and that file are checked against each
  other by `tools/test_seo_dec_2026.js`. To change a sentence: change it in the page **and** in the JSON.
  Wording is never edited without the SEO lead; typos are kept on purpose (see below).
* `tools/prepare_seo_dec_2026_update.py` is the one-shot that produced the page from the October version.
  After this release is committed it refuses to run again ("already applied"). Two modes stay useful:
  `--css-only` (re-inline the stylesheet) and `--check` (exit 1 if the inlined stylesheet is stale).
* **Styles are inlined**, not in `assets/css`: `<style data-seo-page-2026-12>` is the first child of
  `main[data-barba="container"]`, generated from `tools/seo-page-2026-12.css` (scoped to `.rf-seo-studio`).
  Why: `assets/css/seo-studio-review.css` is shared with the English page and its content hash is baked into
  `assets/js/index-new.js` — touching it re-stamps every page and collides with the parallel site-refresh work.
  Barba swaps the container, so the style travels with the page (tested: services → SEO page → back → forward).
  The block reads the colour variables `--studio-ink|orange|cream|muted|line|ivory|soft` and `--seo-soft-accent`
  (defined in `seo-studio-review.css` and the bundle): keep them if those files are refactored.
  Workflow: edit `tools/seo-page-2026-12.css` → `python3 tools/prepare_seo_dec_2026_update.py --css-only`.
  `sh tools/build.sh` is **not** needed for this page. When the English page gets the same chapters, move this CSS into
  `seo-studio-review.css`, delete the inline block and re-stamp once for the whole site.
* New pictures (`assets/images/seo/page-2026-12/`, derivation in `release-provenance.json`):
  article covers 480/960 px (resized copies of the live article covers, hashes recorded) and the 4th service card
  (a non-mirrored crop of `owner-review-2026-10/ecommerce-1200.webp`; a dedicated picture can replace it —
  rerun `node tools/prepare_seo_page_2026_12_images.js <folder-with-covers>`).

## Removed on purpose (the document does not have them)

Three phone mock-ups and the visibility intro, the seven pain-point cards («نحن نعلم لماذا أنت هنا؟»), the six «لماذا Zero2One» accordions,
the six «هل تناسبك» audience cards, the seven «النتائج المتوقعة» accordions, the seven-step «آلية عملنا», and the old
«ما هو تحسين محركات البحث بالذكاء الاصطناعي (AI SEO)؟» question. Their pictures stay in `assets/images/seo/`: the English page still uses the illustrations and phone mock-ups; only
`phone-mockups-ar-2026-10-14/` is no longer referenced by any page (safe to delete in a later clean-up).
The disabled team block (inside an HTML comment) was renumbered to ribbon/divider 11 so it cannot clash if it is ever re-enabled.

## Kept exactly as the SEO lead wrote it (to confirm with them)

* «نفحص أداء موقعك منافسيك» (step 1) — a «و» looks missing.
* «آهم خدماتك أو منتجاتك» (getting started) — «آهم» for «أهم».
* «كم يمكنك طلب استشارة مجانية مع احد متخصصين السيو لدينا» (first answer).
* Hamza-less «افضل / احجامها / اذا / او», and «عادة» without tanween.
* Claims taken as given: «+10 سنوات خبرة», «متابعة 24/7», «نعمل بمرونة شهرية بدون عقود مقيدة».
* The document's first FAQ item is typed as a heading; it is rendered as a normal question.
* In the results chapter the client is «منصة الأستاذ» (document wording; the October page said «منصة أستاذ»). The link label is «عرض المشروع».

## Known limits / follow-ups

* **Article cards are static.** Title, excerpt, category and date were copied from the live articles on 2026-12-20. If an article's
  metadata changes, update `articles.items` in the JSON and the card. The third card (`benefits-of-digital-marketing`) is a general
  marketing article; swap it for a second SEO article when one is published.
* `/faqs/` (the aggregated FAQ page) and `tools/faq/seo-riyadh.json` still hold the old SEO answers (the English SEO page is still generated from them).
* `llms.txt` and the services index text were not part of the document and are unchanged.
* The English page needs English copy from the SEO lead before it can follow.

## Verification

* `node tools/test_seo_dec_2026.js` — every string of the JSON on the page (typos included), chapter order and heading levels, numbered
  dividers/ribbons, head/JSON-LD, inlined CSS up to date and first in the Barba container, hero anchor, FAQ, focus rings, article links
  (`data-barba-prevent`, listed in `sitemap-ar.xml`), every asset served, no sideways scroll at 320/390/440/834/1024/1280/1440,
  Barba transition and back/forward. Runs against a local server only; Google endpoints are aborted.
* `node tools/test_seo_packages_release_navigation.js` (older October test, Arabic + English, warm Barba journey) passes. Its flow-frame
  count was hard-coded as 10; the Arabic page now has 11 (hero + the 10 chapters of this document), so the test expects 11 for Arabic and
  still 10 for English. Nothing else in that test was touched.
* The other eleven October-era SEO tests (`test_seo_bilingual`, `test_seo_footer_release`, `test_seo_owner`, `test_seo_owner_release`,
  `test_seo_packages`, `test_seo_packages_release`, `test_seo_premium`, `test_seo_release_manifest`, `test_seo_release_navigation`,
  `test_seo_studio`, `test_seo_studio_release`) were run on `origin/main` (`60cc4cc`) and on this branch (with `rg` on the PATH).
  **All eleven already fail on `main`**, and ten of them stop at the same first assertion on both trees: a missing report file
  (`tools/reports/site-refresh/seo-packages-before-2026-10-16.json`), a pinned October commit without `404.html`, a hash of
  `about/index.html`, the number of "unrelated" HTML files (96 vs 79), the `data-seo-owner-review` stylesheet `main` no longer has, or
  an approved-copy snapshot. The eleventh, `test_seo_owner_release`, stops at the same assertion (sha256 of the October-approved Arabic
  copy) with a different actual hash here, because this release deliberately replaces that copy with the SEO lead's document.
  Since each test aborts at its first failing assertion they cannot vouch for anything after it; `tools/test_seo_dec_2026.js` is the guard
  for this page. None of these files was edited.
* Against `origin/main` (`60cc4cc`): `tools/audit.py` 17 errors / 27 warnings (same as before, none on this page),
  `tools/check_links.py --internal-only` 5 broken (same as before), `tools/check_css_collisions.py` clean.
  Outside `<main>` the page differs only in title, description, og/twitter and the Service JSON-LD description.
  The three plan cards are byte-identical to the October release.
