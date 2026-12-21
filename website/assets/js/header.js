/* ============================================================
   On Target ABA — shared site header (data-driven)
   Fetches /assets/data/header.json and renders into
   <div id="site-header">:
     - announcement bar
     - sticky nav (with active-page highlight); navGroups render as
       dropdown menus from 1024 px (wireDropdowns)
     - mobile slide-down panel (menus fold open as <details>)
     - per-page breadcrumb
   Falls back silently (no markup, console.warn) if the fetch fails.
   Note: per-page SEO metadata is not managed by this admin; static
   pages own their <title>/<meta> tags directly in HTML.

   Build-time bake: scripts/bake-header.py renders this same markup into
   every page (header[data-ota-baked]), so the logo paints with the HTML.
   On a baked page this script only wires behaviour; keep the markup
   here and in bake-header.py identical.
   ============================================================ */
(() => {
  'use strict';

  const slot = document.getElementById('site-header');
  const baked = document.querySelector('header[data-ota-baked]');
  if (!slot && !baked) return;

  // Normalize current URL into a comparison slug.
  //   /                            -> "/"
  //   /index.html                  -> "/"
  //   /about.html or /about        -> "/about"
  //   /blog/posts/some-slug        -> "/blog/posts/some-slug"
  function pageSlug() {
    let p = location.pathname;
    if (p === '' || p === '/' || p === '/index.html') return '/';
    if (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1);
    if (p.endsWith('/index.html')) p = p.slice(0, -11);
    if (p.endsWith('.html')) p = p.slice(0, -5);
    return p;
  }

  // Strip ".html" + leading slash from an href so it matches page paths.
  //   /about.html  -> /about
  //   /            -> /
  function hrefToPath(href) {
    if (!href) return '';
    let p = href;
    if (p.endsWith('/index.html')) p = p.slice(0, -11);
    else if (p.endsWith('.html')) p = p.slice(0, -5);
    if (p === '') p = '/';
    return p;
  }

  const SEP = '<svg class="w-3 h-3 text-mute shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M9 5l7 7-7 7"/></svg>';

  const phoneSvg =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">' +
      '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92Z"/>' +
    '</svg>';

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function getCrumbs(headerData) {
    const slug = pageSlug();
    const map = (headerData && headerData.breadcrumbs) || {};
    if (slug.indexOf('/blog/posts/') === 0) return map['/blog/post'] || null;
    if (slug in map) return map[slug];
    return null;
  }

  function getActiveSection(headerData) {
    const slug = pageSlug();
    const map = (headerData && headerData.activeSectionMap) || {};
    if (map[slug]) return map[slug];
    if (slug.indexOf('/blog/') === 0) return 'Blog';
    return '';
  }

  function renderCrumbs(headerData) {
    // Skip rendering if a static server-rendered breadcrumb is already
    // in the DOM (inject-seo.py emits one with data-static-breadcrumb on
    // every non-homepage). Avoids duplicates and lets bots without JS
    // still see the crumb in the static HTML.
    if (document.querySelector('nav[data-static-breadcrumb]')) return '';
    const crumbs = getCrumbs(headerData);
    if (!crumbs || crumbs.length < 2) return '';
    const parts = crumbs.map((entry, i) => {
      // Blog posts render their title client-side; blog/post.html publishes it
      // on window.__otaPostTitle so a crumb drawn after the article loads
      // shows the real title instead of the generic "Article" label.
      const label = (i === crumbs.length - 1 && window.__otaPostTitle && pageSlug().indexOf('/blog/posts/') === 0)
        ? window.__otaPostTitle : entry[0];
      const href = entry[1];
      const isLast = i === crumbs.length - 1;
      if (isLast || !href) {
        return '<span class="text-ink font-semibold" aria-current="page">' + esc(label) + '</span>';
      }
      return '<a href="' + esc(href) + '" class="inline-block py-3 -my-3 hover:text-coral transition">' + esc(label) + '</a>';
    });
    return (
      '<nav aria-label="Breadcrumb" class="bg-cream/60 border-b border-line">' +
        '<div class="max-w-7xl mx-auto px-5 py-3 text-sm text-mute flex items-center gap-2 flex-wrap">' +
          parts.join(SEP) +
        '</div>' +
      '</nav>'
    );
  }

  // Thin outline icons beside each top-level menu word (stroke 1.9).
  const ICONS = {
    services: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    insurance: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    locations: '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    about: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    blog: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2Z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7Z"/>'
  };
  const CHEV = '<svg class="ota-chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';

  function iconSvg(name) {
    if (!ICONS[name]) return '';
    return '<svg class="ota-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ICONS[name] + '</svg>';
  }

  function idFor(label) {
    return String(label || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  }

  // navGroups (menus + plain links) when present; otherwise the flat navLinks list.
  // A navLinks entry no menu covers is appended as a plain link, so a link
  // added in /admin always shows.
  function buildNav(headerData) {
    const groups = Array.isArray(headerData.navGroups) ? headerData.navGroups : [];
    const flat = headerData.navLinks || [];
    if (!groups.length) return flat.map((l) => ({ label: l.label, href: l.href, section: l.section }));
    const covered = {};
    groups.forEach((g) => {
      if (g.href) covered[hrefToPath(g.href)] = 1;
      (g.items || []).forEach((it) => { if (it.href) covered[hrefToPath(it.href)] = 1; });
    });
    const extra = flat.filter((l) => l.href && !covered[hrefToPath(l.href)])
      .map((l) => ({ label: l.label, href: l.href, section: l.section }));
    return groups.concat(extra);
  }

  function groupState(entry, activeSection, slug) {
    const items = entry.items || [];
    const sections = entry.sections || [];
    return (activeSection && sections.indexOf(activeSection) !== -1) ||
      items.some((it) => it.href && hrefToPath(it.href) === slug);
  }

  function plainActive(entry, activeSection) {
    return !!activeSection && (entry.section === activeSection || entry.label === activeSection);
  }

  function itemsHtml(items, slug, linkCls) {
    return items.map((it) => {
      if (it.heading) return '<li class="ota-dd-head">' + esc(it.heading) + '</li>';
      const cur = hrefToPath(it.href) === slug ? ' aria-current="page"' : '';
      return '<li><a data-nav-link href="' + esc(it.href) + '" class="' + linkCls + '"' + cur + '>' + esc(it.label) + '</a></li>';
    }).join('');
  }

  function desktopNavHtml(nav, activeSection, slug) {
    return '<ul class="ota-nav-list">' + nav.map((e) => {
      if (Array.isArray(e.items)) {
        const id = 'ota-dd-' + idFor(e.label);
        const act = groupState(e, activeSection, slug) ? ' is-active' : '';
        return (
          '<li class="ota-dd" data-dd>' +
            '<button type="button" class="ota-nav-item' + act + '" data-dd-toggle aria-expanded="false" aria-controls="' + id + '">' +
              iconSvg(e.icon) + '<span>' + esc(e.label) + '</span>' + CHEV +
            '</button>' +
            '<div class="ota-dd-menu" id="' + id + '" data-dd-menu><ul>' + itemsHtml(e.items, slug, 'ota-dd-link') + '</ul></div>' +
          '</li>'
        );
      }
      const act = plainActive(e, activeSection);
      return (
        '<li><a data-nav-link href="' + esc(e.href) + '" class="ota-nav-item' + (act ? ' is-active' : '') + '"' +
          (act ? ' aria-current="page"' : '') + '>' + iconSvg(e.icon) + '<span>' + esc(e.label) + '</span></a></li>'
      );
    }).join('') + '</ul>';
  }

  function mobileNavHtml(nav, activeSection, slug) {
    return nav.map((e) => {
      if (Array.isArray(e.items)) {
        const on = groupState(e, activeSection, slug);
        return (
          '<details class="ota-mgrp"' + (on ? ' open' : '') + '>' +
            '<summary class="ota-mrow' + (on ? ' is-active' : '') + '">' + iconSvg(e.icon) + '<span>' + esc(e.label) + '</span>' + CHEV + '</summary>' +
            '<ul class="ota-msub">' + itemsHtml(e.items, slug, 'ota-mlink') + '</ul>' +
          '</details>'
        );
      }
      const act = plainActive(e, activeSection);
      return (
        '<a data-nav-link href="' + esc(e.href) + '" class="ota-mrow' + (act ? ' is-active' : '') + '"' +
          (act ? ' aria-current="page"' : '') + '>' + iconSvg(e.icon) + '<span>' + esc(e.label) + '</span></a>'
      );
    }).join('');
  }

  function renderAnnouncement(announcement) {
    if (!announcement || !announcement.text) return '';
    let link = '';
    if (announcement.linkHref && announcement.linkLabel) {
      link = ' <a href="' + esc(announcement.linkHref) + '" class="underline underline-offset-2 hover:text-sun">' + esc(announcement.linkLabel) + '</a>';
    }
    return (
      '<div class="bg-ink text-white text-sm">' +
        '<div class="max-w-7xl mx-auto px-5 py-2.5 flex flex-wrap items-center justify-center gap-x-6 gap-y-1">' +
          '<span class="inline-flex items-center gap-2">' +
            '<span class="relative flex h-2 w-2">' +
              '<span class="absolute inline-flex h-full w-full rounded-full bg-coral opacity-75 animate-ping"></span>' +
              '<span class="relative inline-flex rounded-full h-2 w-2 bg-coral"></span>' +
            '</span>' +
            '<span class="font-semibold tracking-wide">' + esc(announcement.text) + '</span>' +
            link +
          '</span>' +
        '</div>' +
      '</div>'
    );
  }

  function renderHeader(headerData) {
    const activeSection = getActiveSection(headerData);
    const slug = pageSlug();
    const nav = buildNav(headerData);
    const logo = headerData.logo || {};
    const cta = headerData.cta || {};
    const phone = cta.phone || {};
    const primary = cta.primary || {};
    return (
      '<header class="nav-bar sticky top-0 z-40 border-b border-transparent transition">' +
        '<div class="ota-hdr-row mx-auto py-3.5 flex items-center justify-between">' +
          '<a href="' + esc(logo.href || '/') + '" class="ota-logo-link flex items-center group" aria-label="' + esc(logo.alt || 'On Target ABA') + ' &mdash; home">' +
              '<img src="' + esc(logo.src) + '" alt="' + esc(logo.alt) + '" width="734" height="120" fetchpriority="high" class="ota-logo transition-transform group-hover:scale-[1.02]" />' +
          '</a>' +
          '<nav class="ota-hdr-nav hidden lg:flex items-center" aria-label="Primary">' +
            desktopNavHtml(nav, activeSection, slug) +
          '</nav>' +
          '<div class="ota-hdr-cta hidden lg:flex items-center gap-2">' +
            '<a href="' + esc(phone.href) + '" class="btn btn-ghost text-sm">' + phoneSvg + ' ' + esc(phone.label) + '</a>' +
            '<a href="' + esc(primary.href) + '" class="btn btn-coral text-sm">' + esc(primary.label) + '</a>' +
          '</div>' +
          '<button class="lg:hidden inline-grid place-items-center w-11 h-11 rounded-full bg-white shadow ring-1 ring-line" data-mnav-toggle aria-expanded="false" aria-label="Menu" style="margin-right: env(safe-area-inset-right, 0px);">' +
            '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#08424C" stroke-width="2.2"><path d="M3 6h18M3 12h18M3 18h18"/></svg>' +
          '</button>' +
        '</div>' +
        '<div class="mnav lg:hidden absolute top-full left-0 right-0 bg-white border-y border-line shadow-lg" data-mnav-panel>' +
          '<nav class="px-5 py-3 grid" aria-label="Menu">' +
            mobileNavHtml(nav, activeSection, slug) +
            '<div class="grid grid-cols-2 gap-2 mt-3">' +
              '<a href="' + esc(phone.href) + '" class="btn btn-ghost justify-center text-sm">Call</a>' +
              '<a href="' + esc(primary.href) + '" class="btn btn-coral justify-center text-sm">' + esc(primary.label) + '</a>' +
            '</div>' +
          '</nav>' +
        '</div>' +
      '</header>'
    );
  }

  // Sticky mobile CTA — call + Get Started anchored to the bottom on
  // phones. Hidden on lg+ where the desktop header CTAs are visible.
  function renderMobileCta(data) {
    const phone   = (data.cta && data.cta.phone)   || { href: 'tel:8889895011', label: 'Call' };
    const primary = Object.assign({}, (data.cta && data.cta.primary) || { href: '/contact.html',  label: 'Get Started' });
    // Form pages (contact, pre-intake) set data-mobile-cta-href so the bar
    // jumps to their own form instead of leading away from it, and
    // data-mobile-cta-label so the button says so.
    const own = document.body && document.body.getAttribute('data-mobile-cta-href');
    if (own && own.charAt(0) === '#') {
      primary.href = own;
      primary.label = document.body.getAttribute('data-mobile-cta-label') || primary.label;
    }
    return (
      '<div class="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur border-t border-line shadow-[0_-4px_18px_rgba(22,50,67,.08)]" data-mobile-cta' +
        ' style="padding-bottom: max(env(safe-area-inset-bottom), .625rem); padding-right: env(safe-area-inset-right); padding-left: env(safe-area-inset-left);">' +
        '<div class="grid grid-cols-2 gap-2 px-3 py-2.5 max-w-[640px] mx-auto">' +
          '<a href="' + esc(phone.href) + '" class="btn btn-ghost justify-center text-sm py-3" aria-label="Call ' + esc(phone.label) + '">' +
            '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92Z"/></svg>' +
            ' ' + esc(data.callLabel || 'Call') +
          '</a>' +
          '<a href="' + esc(primary.href) + '" class="btn btn-coral justify-center text-sm py-3">' + esc(primary.label) + '</a>' +
        '</div>' +
      '</div>'
    );
  }

  // Language picker, in the header on every page that uses it. On a page that exists in the chosen
  // language it opens that version (the page's own hreflang links say which exist); otherwise it opens
  // that language's home page. Keep the list in step with scripts/i18n/languages.json
  // (build-i18n.py --check compares them).
  const LANGS = [
    ['', 'en', 'English'],
    ['es', 'es', 'Español'],
    ['ar', 'ar', 'العربية', 1],
    ['so', 'so', 'Soomaali'],
    ['ru', 'ru', 'Русский'],
    ['zh', 'zh-Hans', '中文'],
    ['uk', 'uk', 'Українська'],
    ['ne', 'ne', 'नेपाली'],
    ['hi', 'hi', 'हिन्दी'],
    ['pt', 'pt-BR', 'Português'],
    ['am', 'am', 'አማርኛ']
  ];
  // English name beside each native one, so a visitor who landed on the wrong language can find their way back.
  const LANG_EN = { es: 'Spanish', ar: 'Arabic', so: 'Somali', ru: 'Russian', 'zh-Hans': 'Chinese', uk: 'Ukrainian', ne: 'Nepali', hi: 'Hindi', 'pt-BR': 'Portuguese', am: 'Amharic' };
  const CHECK = '<svg class="ota-lang-ok" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';
  const GLOBE = '<svg class="ota-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 0 20M12 2a15.3 15.3 0 0 0 0 20"/></svg>';

  function langUrl(tag, code) {
    const alt = document.querySelector('link[rel="alternate"][hreflang="' + tag + '"]');
    if (!alt) return code ? '/' + code + '/' : '/';
    try { return new URL(alt.href).pathname; } catch (_) { return code ? '/' + code + '/' : '/'; }
  }

  function wireLanguagePicker() {
    const cta = document.querySelector('.ota-hdr-cta');
    const burger = document.querySelector('[data-mnav-toggle]');
    if (!cta || !burger || document.querySelector('[data-lang-picker]')) return;
    const now = document.documentElement.lang || 'en';
    const cur = LANGS.find((l) => l[1] === now) || LANGS[0];
    const items = LANGS.map((l) =>
      '<li><a href="' + esc(langUrl(l[1], l[0])) + '" lang="' + l[1] + '" hreflang="' + l[1] + '"' +
        (l === cur ? ' aria-current="true"' : '') + '><span class="ota-lang-n"' + (l[3] ? ' dir="rtl"' : '') + '>' + esc(l[2]) + '</span>' +
        (LANG_EN[l[1]] ? '<span class="ota-lang-en" lang="en" dir="ltr">' + LANG_EN[l[1]] + '</span>' : '') + (l === cur ? CHECK : '') + '</a></li>').join('');
    const make = (cls) => {
      const d = document.createElement('details');
      d.className = 'ota-lang ' + cls;
      d.setAttribute('data-lang-picker', '');
      d.innerHTML = '<summary aria-label="Language: ' + esc(cur[2]) + '" title="Language">' + GLOBE + '<span class="ota-lang-code" aria-hidden="true">' + (cur[0] || 'en').toUpperCase() + '</span>' +
        '<svg class="ota-lang-car" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary><ul>' + items + '</ul>';
      return d;
    };
    cta.insertBefore(make(''), cta.firstChild);
    burger.parentNode.insertBefore(make('ota-lang-m lg:hidden'), burger);
    const all = Array.prototype.slice.call(document.querySelectorAll('[data-lang-picker]'));
    document.addEventListener('click', (e) => { all.forEach((d) => { if (d.open && !d.contains(e.target)) d.open = false; }); });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      all.forEach((d) => { if (d.open) { d.open = false; d.querySelector('summary').focus(); } });
    });
  }

  // Prefer header data inlined at build time by scripts/optimize-pages.py
  // (no network round-trip). Fall back to fetch if the inline block was
  // stripped (older deploys, dev preview, etc).
  function loadHeaderData() {
    const inline = document.getElementById('ota-header-data');
    if (inline && inline.textContent.trim()) {
      try { return Promise.resolve(JSON.parse(inline.textContent)); }
      catch (e) { /* fall through to fetch */ }
    }
    return fetch('/assets/data/header.json', { credentials: 'same-origin' })
      .then((r) => {
        if (!r.ok) throw new Error('header.json ' + r.status);
        return r.json();
      });
  }

  // Keyboard focus management for the mobile nav panel.
  // The open/close click handler lives in app.js (it toggles .open on the
  // panel). We observe that class change here and:
  //   - on open: move focus to the first focusable item in the panel
  //   - on close: return focus to the toggle button
  //   - while open: trap Tab/Shift+Tab inside the panel and close on Escape
  function wireMobileNavFocus() {
    const toggle = document.querySelector('[data-mnav-toggle]');
    const panel  = document.querySelector('[data-mnav-panel]');
    if (!toggle || !panel) return;

    const focusableSel =
      'a[href], summary, button:not([disabled]), [tabindex]:not([tabindex="-1"]), input:not([disabled]), select:not([disabled])';
    const getFocusable = () => Array.prototype.slice
      .call(panel.querySelectorAll(focusableSel))
      .filter((el) => el.offsetParent !== null || el === document.activeElement);

    function closePanel() {
      if (!panel.classList.contains('open')) return;
      panel.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    }

    document.addEventListener('keydown', (e) => {
      if (!panel.classList.contains('open')) return;
      if (e.key === 'Escape' || e.key === 'Esc') {
        e.preventDefault();
        closePanel();
        try { toggle.focus(); } catch (_) {}
        return;
      }
      if (e.key !== 'Tab') return;
      const items = getFocusable();
      if (items.length === 0) return;
      const first = items[0];
      const last  = items[items.length - 1];
      const active = document.activeElement;
      // If focus has escaped the panel entirely, pull it back in.
      if (!panel.contains(active)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
        return;
      }
      if (e.shiftKey && active === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    });

    let wasOpen = panel.classList.contains('open');
    const obs = new MutationObserver(() => {
      const isOpen = panel.classList.contains('open');
      if (isOpen === wasOpen) return;
      wasOpen = isOpen;
      if (isOpen) {
        // Defer one frame so the panel is laid out / visible before focusing.
        requestAnimationFrame(() => {
          // Fit the panel between the header and the sticky call bar so every row scrolls into reach.
          const bar = document.querySelector('[data-mobile-cta]');
          const barH = bar && bar.offsetParent !== null ? bar.offsetHeight : 0;
          panel.style.maxHeight = Math.max(200, window.innerHeight - panel.getBoundingClientRect().top - barH) + 'px';
          const items = getFocusable();
          if (items.length > 0) {
            try { items[0].focus(); } catch (_) {}
          }
        });
      } else {
        // Only restore focus to the toggle if focus is currently inside the
        // panel (avoid stealing focus from wherever the user clicked next).
        if (panel.contains(document.activeElement) || document.activeElement === document.body) {
          try { toggle.focus(); } catch (_) {}
        }
      }
    });
    obs.observe(panel, { attributes: true, attributeFilter: ['class'] });
  }

  // Desktop menus: click or hover (with a short delay) opens; one open at a
  // time; Esc, a click outside or focus leaving closes. A keyboard open moves
  // focus to the first link; arrow keys move between links.
  function wireDropdowns() {
    const header = document.querySelector('header.nav-bar');
    if (!header) return;
    header.classList.add('ota-js');
    const dds = Array.prototype.slice.call(header.querySelectorAll('[data-dd]'));
    if (!dds.length) return;
    const canHover = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    let openDd = null;
    const links = (dd) => Array.prototype.slice.call(dd.querySelectorAll('[data-dd-menu] a[href]'));
    const btn = (dd) => dd.querySelector('[data-dd-toggle]');

    function close(dd, refocus) {
      if (!dd) return;
      clearTimeout(dd._t);
      dd.classList.remove('is-open');
      dd._hover = false;
      btn(dd).setAttribute('aria-expanded', 'false');
      if (openDd === dd) openDd = null;
      if (refocus) btn(dd).focus();
    }
    function open(dd, focusFirst, byHover) {
      if (openDd && openDd !== dd) close(openDd);
      clearTimeout(dd._t);
      dd.classList.add('is-open');
      dd._hover = !!byHover;
      btn(dd).setAttribute('aria-expanded', 'true');
      openDd = dd;
      if (focusFirst) { const l = links(dd); if (l.length) l[0].focus(); }
    }

    dds.forEach((dd) => {
      const b = btn(dd);
      b.addEventListener('click', (e) => {
        const isOpen = dd.classList.contains('is-open');
        // A click right after a hover-open keeps the menu open instead of shutting it.
        if (isOpen && dd._hover) { dd._hover = false; return; }
        if (isOpen) close(dd); else open(dd, e.detail === 0);
      });
      b.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') { e.preventDefault(); open(dd, true); }
      });
      dd.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' || e.key === 'Esc') {
          if (dd.classList.contains('is-open')) { e.preventDefault(); close(dd, true); }
          return;
        }
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
        const l = links(dd);
        const i = l.indexOf(document.activeElement);
        if (i === -1) return;
        e.preventDefault();
        l[(i + (e.key === 'ArrowDown' ? 1 : l.length - 1)) % l.length].focus();
      });
      dd.addEventListener('focusout', (e) => {
        if (e.relatedTarget && !dd.contains(e.relatedTarget)) close(dd);
      });
      if (canHover) {
        dd.addEventListener('mouseenter', () => {
          clearTimeout(dd._t);
          if (dd.classList.contains('is-open')) return;
          dd._t = setTimeout(() => open(dd, false, true), 120);
        });
        dd.addEventListener('mouseleave', () => {
          clearTimeout(dd._t);
          if (!dd.classList.contains('is-open')) return;
          dd._t = setTimeout(() => close(dd), 300);
        });
      }
    });
    document.addEventListener('click', (e) => {
      if (openDd && !openDd.contains(e.target)) close(openDd);
    });
    document.addEventListener('keydown', (e) => {
      if (openDd && (e.key === 'Escape' || e.key === 'Esc') && !openDd.contains(document.activeElement)) close(openDd);
    });
  }

  function mountMobileCta(headerData) {
    // Sticky mobile CTA: append once, after the rest of the body's
    // already-rendered footer/leadbot, so it floats above them.
    if (document.querySelector('[data-mobile-cta]')) return;
    const stick = document.createElement('div');
    stick.innerHTML = renderMobileCta(headerData);
    document.body.appendChild(stick.firstElementChild);
    // Add bottom padding to clear the sticky bar on mobile only.
    const style = document.createElement('style');
    style.textContent = '@media (max-width: 1023.98px) { body { padding-bottom: calc(68px + env(safe-area-inset-bottom, 0px)); } }';
    document.head.appendChild(style);
  }

  if (baked && !slot) {
    // Header markup is already in the HTML: no fetch, no re-render.
    let data = {};
    const inline = document.getElementById('ota-header-data');
    if (inline) {
      try { data = JSON.parse(inline.textContent) || {}; } catch (e) { /* defaults */ }
    }
    wireDropdowns();
    wireLanguagePicker();
    wireMobileNavFocus();
    mountMobileCta(data);
    return;
  }

  loadHeaderData()
    .then((headerData) => {
      const html =
        renderAnnouncement(headerData.announcementBar) +
        renderHeader(headerData) +
        renderCrumbs(headerData);
      if (!document.getElementById('ota-hdr-css')) {
        const css = document.createElement('link');
        css.rel = 'stylesheet';
        css.href = '/assets/css/header.css';
        css.id = 'ota-hdr-css';
        document.head.appendChild(css);
      }
      slot.outerHTML = html;
      wireDropdowns();
      wireLanguagePicker();
      wireMobileNavFocus();
      mountMobileCta(headerData);
    })
    .catch((err) => {
      console.warn('[header] failed to load header data:', err);
    });
})();
