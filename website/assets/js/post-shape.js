/*
 * Blog post shaping, shared by the build and the browser.
 *
 * scripts/render-blog-posts.mjs runs this in Node on marked's output to
 * write each post's article HTML into blog/posts/<slug>.html; blog/post.html
 * runs the same code in the browser (after marked + DOMPurify) for pages
 * that were not pre-rendered. One implementation, so both paths produce the
 * same article. Works on the HTML string (no DOM), structure only: the
 * post's words are never changed.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.OTAPostShape = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const ENTITIES = {
    amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', '#39': "'",
    mdash: '—', ndash: '–', rsquo: '’', lsquo: '‘',
    rdquo: '”', ldquo: '“', hellip: '…', bull: '•',
    rarr: '→', larr: '←', copy: '©', reg: '®', trade: '™',
    laquo: '«', raquo: '»',
  };

  function decode(s) {
    return String(s || '').replace(/&(#x[0-9a-f]+|#[0-9]+|[a-z]+[0-9]*);/gi, (m, e) => {
      if (e[0] === '#') {
        const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        return isFinite(n) ? String.fromCodePoint(n) : m;
      }
      return Object.prototype.hasOwnProperty.call(ENTITIES, e.toLowerCase()) ? ENTITIES[e.toLowerCase()] : m;
    });
  }

  const textOf = html => decode(String(html || '').replace(/<[^>]*>/g, ''));

  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  }

  function slugify(s) {
    return (s || '').toLowerCase().trim()
      .replace(/[^a-z0-9\s-]/g, '').replace(/\s+/g, '-').replace(/-+/g, '-').slice(0, 80);
  }

  const norm = s => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');

  const HEADING_RE = /<h([1-6])(\s[^>]*)?>([\s\S]*?)<\/h\1>/g;

  // "## 🧠 AI Summary:", "### AI Summary", "## AI Summary", "### AI Summary:", "## 🧠 Summary:"
  const isSummaryHeading = text => /^(ai )?summary$/.test(
    text.toLowerCase().replace(/[^a-z ]/g, ' ').replace(/\s+/g, ' ').trim());

  // The post's first heading below h1, when it is an "AI Summary" one, becomes
  // a "Key takeaways" callout holding the blocks up to the next heading or <hr>.
  function summaryCallout(html) {
    HEADING_RE.lastIndex = 0;
    let h;
    while ((h = HEADING_RE.exec(html)) && h[1] === '1') { /* skip a title h1 */ }
    if (!h || !isSummaryHeading(textOf(h[3]))) return { html, text: '' };
    const start = h.index;
    const after = start + h[0].length;
    const next = /<h[1-6][\s>]|<hr[\s>/]/i.exec(html.slice(after));
    let end;
    if (next) end = after + next.index;
    else {
      const p = /<p[\s>][\s\S]*?<\/p>/i.exec(html.slice(after));
      if (!p) return { html, text: '' };
      end = after + p.index + p[0].length;
    }
    const inner = html.slice(after, end).trim();
    if (!textOf(inner).trim()) return { html, text: '' };
    const box = '<aside class="post-summary" aria-label="Key takeaways">' +
      '<p class="post-summary-label">Key takeaways</p>\n' + inner + '\n</aside>\n';
    return { html: html.slice(0, start) + box + html.slice(end), text: textOf(inner).trim() };
  }

  const ABBREV = /(?:^|\s)(?:e\.g|i\.e|etc|vs|dr|mr|mrs|ms|st|u\.s|[a-z])\.$/i;

  // First sentence of an answer; a short lead ("Yes.", "It depends.") keeps the next one too.
  function firstSentence(text) {
    const t = String(text || '').replace(/\s+/g, ' ').trim();
    const re = /[.!?]["'”’)]?(?=\s+["'“‘(]?[A-Z0-9])/g;
    let m;
    while ((m = re.exec(t))) {
      if (m[0][0] === '.' && ABBREV.test(t.slice(0, m.index + 1))) continue;
      const s = t.slice(0, m.index + m[0].length);
      if (s.split(' ').length >= 6) return s;
    }
    return t;
  }

  // Key takeaways from a post's opening Q&A: each "## ...?" heading in the run
  // of question headings at the top, in bold, then its answer's first sentence.
  function qaTakeaways(html, title) {
    HEADING_RE.lastIndex = 0;
    const heads = [];
    let h;
    while ((h = HEADING_RE.exec(html))) {
      heads.push({ lvl: h[1], text: textOf(h[3]).trim(), start: h.index, end: h.index + h[0].length });
    }
    const items = [];
    for (let i = 0; i < heads.length && items.length < 4; i++) {
      const hd = heads[i];
      const stop = i + 1 < heads.length ? heads[i + 1].start : html.length;
      // Before the first question: skip the title and any empty heading
      // (a "## Post title" or "## Key takeaways" line with nothing under it).
      if (!items.length && (hd.lvl === '1' || norm(hd.text) === norm(title) ||
          !textOf(html.slice(hd.end, stop)).trim())) continue;
      if (hd.lvl !== '2' || !/\?$/.test(hd.text)) break;
      const p = /<p[\s>][\s\S]*?<\/p>/i.exec(html.slice(hd.end, stop));
      const answer = p ? firstSentence(textOf(p[0])) : '';
      if (!answer) break;
      items.push('<li><strong>' + escapeHtml(hd.text) + '</strong> ' + escapeHtml(answer) + '</li>');
    }
    return items.length >= 2 ? '<ul class="post-takeaways">' + items.join('') + '</ul>' : '';
  }

  function retag(open, level) {
    return '<h' + level + (open || '');
  }

  function fixHeadings(html) {
    // Headings before the first h1/h2 (e.g. h3s under a dropped h1) would
    // skip a level after the page h1, so they become h2; every h1 becomes h2.
    let seenTop = false;
    return html.replace(HEADING_RE, (m, lvl, attrs, inner) => {
      if (lvl === '1' || lvl === '2') seenTop = true;
      const to = lvl === '1' || !seenTop ? '2' : lvl;
      return retag(attrs, to) + '>' + inner + '</h' + to + '>';
    });
  }

  function wrapTables(html) {
    return html.replace(/<table(\s[^>]*)?>([\s\S]*?)<\/table>/g, (m, attrs, inner) => {
      const cap = /<caption[^>]*>([\s\S]*?)<\/caption>/i.exec(inner);
      const label = cap ? textOf(cap[1]) : 'Table';
      return '<div class="table-wrap" role="region" tabindex="0" aria-label="' + escapeHtml(label) + '">' + m + '</div>';
    });
  }

  function attr(tag, name) {
    const m = new RegExp('\\s' + name + '="([^"]*)"', 'i').exec(tag);
    return m ? decode(m[1]) : null;
  }

  function shapeImages(html) {
    html = html.replace(/<img\b([^>]*?)\s*\/?>/g, (m, attrs) => {
      let a = attrs;
      if (!/\salt="/i.test(a)) a += ' alt=""';
      if (!/\sloading="/i.test(a)) a += ' loading="lazy"';
      if (!/\sdecoding="/i.test(a)) a += ' decoding="async"';
      return '<img' + a + '>';
    });
    // ![alt](src "caption"): an image alone in its paragraph gets a caption.
    return html.replace(/<p>\s*(<img\b[^>]*>)\s*<\/p>/g, (m, img) => {
      const cap = attr(img, 'title');
      return cap ? '<figure>' + img + '<figcaption>' + escapeHtml(cap) + '</figcaption></figure>' : m;
    });
  }

  const SAFE_URL = /^(?:https?:|mailto:|tel:|\/|#|\.|[^:]*$)/i;

  function safeUrls(html) {
    return html.replace(/(\s(?:href|src)=")([^"]*)"/gi, (m, pre, url) =>
      SAFE_URL.test(decode(url).trim()) ? m : pre + '#"');
  }

  function externalLinks(html, host) {
    return html.replace(/<a\b([^>]*)>/g, (m, attrs) => {
      const href = attr(m, 'href');
      if (!href || !/^http/i.test(href)) return m;
      let h = '';
      try { h = new URL(href).host; } catch (_) { return m; }
      if (h === host || h.includes('ontargetaba.com')) return m;
      const clean = attrs.replace(/\s(?:target|rel)="[^"]*"/gi, '');
      return '<a' + clean + ' target="_blank" rel="noopener noreferrer">';
    });
  }

  function headingIds(html) {
    const used = new Set();
    const items = [];
    let i = 0;
    const out = html.replace(/<h([23])(\s[^>]*)?>([\s\S]*?)<\/h\1>/g, (m, lvl, attrs, inner) => {
      const text = textOf(inner);
      const s = slugify(text) || ('section-' + i);
      i++;
      let uniq = s, n = 1;
      while (used.has(uniq)) uniq = s + '-' + (++n);
      used.add(uniq);
      items.push({ id: uniq, text, tag: 'h' + lvl });
      const rest = (attrs || '').replace(/\sid="[^"]*"/i, '');
      return '<h' + lvl + ' id="' + uniq + '"' + rest + '>' + inner + '</h' + lvl + '>';
    });
    const h2Count = items.filter(it => it.tag === 'h2').length;
    let toc = h2Count < 3 ? [] : items;
    if (toc.length > 14) toc = toc.filter(it => it.tag === 'h2');
    return { html: out, toc };
  }

  const INTERNAL_LINK_MAP = [
    ['ABA therapy',         '/our-services'],
    ['autism testing',      '/autism-testing'],
    ['autism evaluation',   '/autism-testing'],
    ['BCBA',                '/our-process'],
    ['early intervention',  '/early-intervention-autism-program'],
    ['in-home ABA',         '/in-home-aba-therapy'],
    ['center-based ABA',    '/center-based-aba-therapy'],
    ['Salt Lake City',      '/murray-utah'],
    ['Murray',              '/murray-utah'],
    ['Cleveland',           '/locations'],
    ['Columbus',            '/locations'],
    ['insurance',           '/insurance'],
  ];

  // Link the FIRST occurrence of each key phrase (case-insensitive, word
  // boundary) to its page. Skips existing links, code and headings.
  function internalLinks(html) {
    const SKIP = new Set(['a', 'code', 'pre', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'figcaption']);
    const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const pending = INTERNAL_LINK_MAP.map(([phrase, url]) => ({ url, re: new RegExp('\\b' + escapeRe(phrase) + '\\b', 'i') }));
    const parts = html.split(/(<[^>]*>)/);
    let depth = 0;
    for (let k = 0; k < parts.length && pending.length; k++) {
      const part = parts[k];
      if (!part) continue;
      if (part[0] === '<') {
        const t = /^<(\/?)([a-z0-9]+)/i.exec(part);
        if (t && SKIP.has(t[2].toLowerCase())) depth += t[1] ? -1 : 1;
        continue;
      }
      if (depth > 0 || !part.trim()) continue;
      let remaining = part;
      let out = '';
      let mutated = false;
      while (remaining.length && pending.length) {
        let best = -1, bestIdx = -1, bestLen = 0;
        pending.forEach((p, i) => {
          const m = p.re.exec(remaining);
          if (m && (bestIdx === -1 || m.index < bestIdx)) { best = i; bestIdx = m.index; bestLen = m[0].length; }
        });
        if (best === -1) break;
        mutated = true;
        out += remaining.slice(0, bestIdx) + '<a href="' + pending[best].url + '">' + remaining.substr(bestIdx, bestLen) + '</a>';
        pending.splice(best, 1);
        remaining = remaining.slice(bestIdx + bestLen);
      }
      if (mutated) parts[k] = out + remaining;
    }
    return parts.join('');
  }

  // Header excerpt: never a cut-off sentence, never a copy of the summary.
  function displayExcerpt(excerpt, summaryText) {
    const e = String(excerpt || '').trim().replace(/(?:…|\.\.\.)$/, '').trim();
    if (!e) return '';
    if (summaryText && norm(summaryText).startsWith(norm(e))) return '';
    if (/[.!?]["'”’)]?$/.test(e)) return e;
    const re = /[.!?]["'”’)]?(?=\s)/g;
    let last = -1, m;
    while ((m = re.exec(e))) last = m.index + m[0].length;
    return last > 0 ? e.slice(0, last) : '';
  }

  function tocHtml(toc) {
    return toc.map(it => '<a class="toc-link' + (it.tag === 'h3' ? ' toc-h3' : '') + '" href="#' + it.id + '">' +
      '<span>' + escapeHtml(it.text) + '</span></a>').join('');
  }

  // html: marked's output (sanitised). meta: frontmatter. host: the page's
  // own host for the external-link test.
  // opts.keyTakeaways === false turns every Key takeaways box off
  // (assets/data/blog-settings.json keyTakeaways.enabled, set in the admin).
  // Q&A takeaways become a callout at the top of the article plus the rail
  // card; the questions themselves stay in the article.
  function shape(html, meta, host, opts) {
    meta = meta || {};
    const takeaways = !(opts && opts.keyTakeaways === false);
    html = String(html || '');
    const lead = /^\s*<h1(\s[^>]*)?>([\s\S]*?)<\/h1>\s*/.exec(html);
    if (lead && norm(textOf(lead[2])) === norm(meta.title)) html = html.slice(lead[0].length);
    const sum = takeaways ? summaryCallout(html) : { html, text: '' };
    const qa = takeaways && !sum.text ? qaTakeaways(html, meta.title) : '';
    html = fixHeadings(sum.html);
    html = wrapTables(html);
    html = shapeImages(html);
    html = safeUrls(html);
    html = externalLinks(html, host || 'ontargetaba.com');
    const ids = headingIds(html);
    html = internalLinks(ids.html);
    // Q&A takeaways also open the article (post.html shows this copy below
    // 1440px, the rail copy at 1440px+). Added after internalLinks so the
    // body's first-mention links stay in the body.
    // An opening emergency note (a quote that names 911) stays above that callout.
    const first = /^\s*<blockquote[^>]*>[\s\S]*?<\/blockquote>\s*/.exec(html);
    const alert = qa && first && /\b911\b/.test(first[0]) ? first[0] : '';
    if (qa) html = alert + '<aside class="post-summary" aria-label="Key takeaways">' +
      '<p class="post-summary-label">Key takeaways</p>\n' + qa + '\n</aside>\n' + html.slice(alert.length);
    // The callout's body again, for the wide-screen right rail.
    const box = /<aside class="post-summary"[^>]*><p class="post-summary-label">Key takeaways<\/p>\n([\s\S]*?)\n<\/aside>/.exec(html);
    return { html, toc: ids.toc, summary: sum.text, summaryHtml: box ? box[1] : qa,
             excerpt: displayExcerpt(meta.excerpt, sum.text) };
  }

  return { shape, tocHtml, displayExcerpt, escapeHtml, textOf };
});
