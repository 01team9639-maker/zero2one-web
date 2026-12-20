#!/usr/bin/env node
/*
 * Images for the December 2026 Arabic SEO page update (see tools/SEO-PAGE-2026-12-RELEASE.md).
 *
 *   node tools/prepare_seo_page_2026_12_images.js <covers-dir>
 *
 * <covers-dir> holds the three published article covers, named <slug>-src.webp
 * (the files the live articles serve under /blog/ar/<slug>/…). They are resized to
 * 480 and 960 pixels wide (16:9) so the page does not pull the 1920 px originals.
 * The service-card variant is cut from the existing e-commerce card image in the
 * repo (no mirroring — the artwork contains text), as a closer crop, so the new
 * "Salla / Zid / Shopify" card does not repeat the e-commerce card's composition.
 *
 * Provenance (sources + hashes) is written next to the outputs.
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const sharp = require('sharp');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'assets/images/seo/page-2026-12');
const COVERS = process.argv[2];
if (!COVERS) { console.error('usage: node tools/prepare_seo_page_2026_12_images.js <covers-dir>'); process.exit(2); }

const ARTICLES = [
  { slug: 'what-is-seo', live: '/blog/ar/what-is-seo/seo-pptx.ar.webp' },
  { slug: 'what-is-backlink', live: '/blog/ar/what-is-backlink/backlink.ar.webp' },
  { slug: 'benefits-of-digital-marketing', live: '/blog/ar/benefits-of-digital-marketing/pdf.ar.webp' },
];
const sha = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const provenance = { release: '2026-12-seo-page', note: 'Derived images for ar/services/seo-riyadh/. Nothing here is a new design asset.', files: [] };

  for (const a of ARTICLES) {
    const src = path.join(COVERS, `${a.slug}-src.webp`);
    const srcMeta = await sharp(src).metadata();
    for (const w of [480, 960]) {
      const out = path.join(OUT, `article-${a.slug}-${w}.webp`);
      await sharp(src).resize(w, Math.round(w * 9 / 16), { fit: 'cover', position: 'centre' }).webp({ quality: 80 }).toFile(out);
      provenance.files.push({ file: path.relative(ROOT, out), from: `https://zero2one.sa${a.live}`, source_sha256: sha(src), source_size: `${srcMeta.width}x${srcMeta.height}`, output_size: `${w}x${Math.round(w * 9 / 16)}`, bytes: fs.statSync(out).size });
    }
  }

  const eco = path.join(ROOT, 'assets/images/seo/owner-review-2026-10/ecommerce-1200.webp');
  for (const w of [480, 960]) {
    const out = path.join(OUT, `service-ecommerce-platforms-${w}.webp`);
    await sharp(eco).extract({ left: 360, top: 120, width: 720, height: 405 }).resize(w, Math.round(w * 9 / 16)).webp({ quality: 82 }).toFile(out);
    provenance.files.push({ file: path.relative(ROOT, out), from: 'assets/images/seo/owner-review-2026-10/ecommerce-1200.webp (crop 720x405 at 360,120; not mirrored)', source_sha256: sha(eco), output_size: `${w}x${Math.round(w * 9 / 16)}`, bytes: fs.statSync(out).size });
  }

  fs.writeFileSync(path.join(OUT, 'release-provenance.json'), JSON.stringify(provenance, null, 2) + '\n');
  console.log(`wrote ${provenance.files.length} images to ${path.relative(ROOT, OUT)}`);
})().catch((e) => { console.error(e); process.exit(1); });
