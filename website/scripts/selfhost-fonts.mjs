#!/usr/bin/env node
// ============================================================
// selfhost-fonts.mjs
// Sweep every *.html page (incl. blog/post.html). Strip the
// two <link rel="preconnect"> hits to Google + the
// fonts.googleapis.com stylesheet link, and inject a single
// preload tag for our most-used weight (Plus Jakarta Sans 600).
//
// Idempotent: a page with the preload already present is left
// alone. Safe to run on every build.
// ============================================================

import { readFileSync, writeFileSync } from 'node:fs';
import { globSync } from 'node:fs';
import { readdirSync, statSync } from 'node:fs';
import { join, relative, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const SITE_ROOT = join(__dirname, '..');

// Walk the site root for *.html (excluding scraped/, figma-refs/, scripts/).
function walk(dir, out = []) {
  for (const entry of readdirSync(dir)) {
    const p = join(dir, entry);
    const st = statSync(p);
    if (st.isDirectory()) {
      if (['node_modules', '.git', 'scraped', 'figma-refs', 'scripts', 'assets', 'lp-assets'].includes(entry)) continue;
      // Google Ads landing pages are served verbatim from the agency's static bundle (2026-10-21); never rewrite them.
      if (/^(aba-therapy-(cleveland|col)-lp-g(-brand)?|aba-therapy-salt-lake-city-lp-g-(new|brand)|autism-testing-autism-evaluations-(columbus|cleveland)-g-lp|on-target-aba-autism-testing-autism-evaluations|cleveland-aba-therapy|utah-aba-therapy|cleveland-autism-testing|salt-lake-city-aba-therapy|thank-you-confirmation)$/.test(entry)) continue;
      walk(p, out);
    } else if (entry.endsWith('.html')) {
      out.push(p);
    }
  }
  return out;
}

const PRECONNECT_GFONTS = /^\s*<link rel="preconnect" href="https:\/\/fonts\.googleapis\.com">\s*\r?\n/gm;
const PRECONNECT_GSTATIC = /^\s*<link rel="preconnect" href="https:\/\/fonts\.gstatic\.com" crossorigin>\s*\r?\n/gm;
const GFONTS_STYLESHEET = /^\s*<link href="https:\/\/fonts\.googleapis\.com\/css2\?[^"]*" rel="stylesheet">\s*\r?\n/gm;

const PRELOAD_MARK = 'assets/fonts/plus-jakarta-sans-600.woff2';
const FONT_PRELOAD_RE = /[ \t]*<link rel="preload" as="font" type="font\/woff2" crossorigin href="((?:\.\.\/|\/)?assets\/fonts\/[a-z0-9-]+\.woff2)">[ \t]*\r?\n?/g;

const files = walk(SITE_ROOT);
let touched = 0;
let skipped = 0;

for (const path of files) {
  let html = readFileSync(path, 'utf8');
  const before = html;

  // For blog/post.html the relative root is "../" because the
  // page lives in /blog/. For everything else the assets path
  // is "assets/fonts/..." relative to the page.
  // Only direct children of blog/; deeper legacy pages (blog/wp_mapit_map/...)
  // link fonts by absolute path, which already contains the bare mark.
  const isInBlogDir = /[\\/]blog[\\/][^\\/]+\.html$/.test(path);
  const preloadHref = (isInBlogDir ? '/' : '') + PRELOAD_MARK;

  // Strip Google Fonts requests.
  html = html.replace(PRECONNECT_GFONTS, '');
  html = html.replace(PRECONNECT_GSTATIC, '');
  html = html.replace(GFONTS_STYLESHEET, '');

  // Preload the Fraunces weight the hero h1 (the mobile LCP element) actually
  // uses. Each weight is a different URL, so a preload only helps if it names
  // that exact file. Measured 2026-12-06 at 390 px on 10 pages: the h1
  // renders at Fraunces 600 on 8 of 10 (/, /about, /insurance,
  // /autism-testing, /our-services, /careers, /columbus, /faqs; 400 only on
  // /contact and /blog), and the old 400 preload went unused on 5 of 10.
  // Since 2026-12-07 app.css has ONE @font-face per family (both are variable
  // fonts) pointing at the -600 file, so every other weight's file is never
  // requested. Repoint any other-weight preload to the -600 file, then drop
  // duplicate preloads, so a page preloads each family at most once.
  // Idempotent.
  html = html.replace(
    /(<link rel="preload" as="font" type="font\/woff2" crossorigin href="(?:\.\.\/|\/)?assets\/fonts\/)(fraunces|plus-jakarta-sans)-(?:400|500|700|800)(\.woff2">)/g,
    '$1$2-600$3',
  );
  // Headlines use the soft cut (see app.css), so that is the file to preload.
  html = html.replace(/(<link rel="preload" as="font" type="font\/woff2" crossorigin href="(?:\.\.\/|\/)?assets\/fonts\/)fraunces-600(\.woff2">)/g, '$1ontarget-soft-600$2');
  const seenPreload = new Set();
  html = html.replace(FONT_PRELOAD_RE, (tag, href) => {
    const key = href.replace(/^(?:\.\.\/|\/)/, '');
    if (seenPreload.has(key)) return '';
    seenPreload.add(key);
    return tag;
  });

  // Idempotent preload injection. Insert immediately before the
  // <link rel="stylesheet" href="...app.css"> so the font fetch
  // can start in parallel with the stylesheet that references it.
  if (!html.includes(preloadHref)) {
    const preloadTag = `<link rel="preload" as="font" type="font/woff2" crossorigin href="${preloadHref}">`;
    // Use the page's existing app.css link as the anchor; both
    // top-level pages (`assets/css/app.css`) and the blog renderer
    // (`../assets/css/app.css`) match this regex.
    const cssLinkRe = /(<link rel="stylesheet" href="(?:\.\.\/)?assets\/css\/app\.css"\s*\/?>)/;
    if (cssLinkRe.test(html)) {
      html = html.replace(cssLinkRe, `${preloadTag}\n$1`);
    } else {
      // Fall back: inject just before </head>.
      html = html.replace(/<\/head>/i, `${preloadTag}\n</head>`);
    }
  }

  if (html === before) {
    skipped++;
    continue;
  }
  writeFileSync(path, html, 'utf8');
  console.log(`  ~ ${relative(SITE_ROOT, path)}`);
  touched++;
}

console.log(`==> selfhost-fonts: ${touched} updated, ${skipped} already clean.`);
