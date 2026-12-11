#!/usr/bin/env node
/**
 * Render blog post markdown to article HTML at build time.
 *
 * Called by build-blog-pages.py: reads [{slug, meta, body}, ...] as JSON on
 * stdin and writes {slug: {html, toc, excerpt, summary}} as JSON on stdout.
 * Uses the same vendored marked (12.0.2, gfm, no breaks) and the same
 * assets/js/post-shape.js as blog/post.html's browser path, so the
 * pre-rendered article matches what the browser would render.
 *
 * Sanitising: the browser path runs DOMPurify, which needs a DOM. Here raw
 * HTML in the markdown is escaped (rendered as text) and post-shape.js drops
 * non-http(s)/mailto/tel/relative URLs, so no script or handler can reach
 * the page. No npm dependencies.
 */
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';

const require = createRequire(import.meta.url);
const { marked } = require('../assets/vendor/marked-12.0.2.min.js');
const shape = require('../assets/js/post-shape.js');

let rawHtml = 0;
marked.setOptions({ gfm: true, breaks: false });
marked.use({
  renderer: {
    html(html) {
      rawHtml++;
      return shape.escapeHtml(html);
    },
  },
});

// Key takeaways switch (admin: /admin/blog-settings). Missing or unreadable = on.
let keyTakeaways = true;
try {
  const settings = JSON.parse(readFileSync(new URL('../assets/data/blog-settings.json', import.meta.url), 'utf8'));
  keyTakeaways = !(settings && settings.keyTakeaways && settings.keyTakeaways.enabled === false);
} catch (_) { /* default on */ }

const posts = JSON.parse(readFileSync(0, 'utf8'));
const out = {};
for (const p of posts) {
  const r = shape.shape(marked.parse(p.body || ''), p.meta || {}, 'ontargetaba.com', { keyTakeaways });
  out[p.slug] = { html: r.html, toc: r.toc, toc_html: shape.tocHtml(r.toc), excerpt: r.excerpt, summary: r.summary, summary_html: r.summaryHtml };
}
process.stdout.write(JSON.stringify({ posts: out, raw_html_escaped: rawHtml }));
