/* ============================================================
   On Target ABA — shared client behaviors
   - scroll-reveal via IntersectionObserver
   - sticky nav scroll state
   - mobile nav toggle
   - FAQ accordions
   - active-link highlight
   - smooth-scroll for in-page anchors
   - lazy-loads /assets/js/leadbot.js after first paint
   ============================================================ */

(() => {
  'use strict';

  // ---------- Ad click ids ----------
  // Same scheme as the ad landing pages (ot_ cookie, 90 days, version 2), so a
  // visitor who arrives from an ad and fills in a form on any other page still
  // carries the Google click id and campaign fields into the Jotform hidden
  // fields. Nothing personal is stored.
  const CLICK_KEYS = ['gclid','gbraid','wbraid','fbclid','campaignid','adgroupid','creative','keyword','matchtype','device','network','utm_source','utm_medium','utm_campaign','utm_term','utm_content'];
  const clickParams = (() => {
    const out = {};
    try {
      const url = new URL(location.href);
      const store = (k, v) => { try { sessionStorage.setItem('ot_' + k, v); } catch (e) {} try { document.cookie = 'ot_' + k + '=' + encodeURIComponent(v) + ';max-age=7776000;path=/;SameSite=Lax;Secure'; } catch (e) {} };
      const read = (k) => { try { const s = sessionStorage.getItem('ot_' + k); if (s) return s; } catch (e) {} const m = document.cookie.match(new RegExp('(?:^|; )ot_' + k + '=([^;]*)')); return m ? decodeURIComponent(m[1]) : ''; };
      const purge = () => CLICK_KEYS.forEach((k) => { try { sessionStorage.removeItem('ot_' + k); } catch (e) {} try { document.cookie = 'ot_' + k + '=;max-age=0;path=/;SameSite=Lax;Secure'; } catch (e) {} });
      // "No thanks" in cookie-notice.js: keep no ad source, and drop one an earlier visit left.
      let no = false;
      try { no = localStorage.getItem('ota-cookies') === 'no'; } catch (e) {}
      if (no) { purge(); return out; }
      if (read('v') !== '2') { purge(); store('v', '2'); }
      // Same rule as the portal chat (static/chat_intake/loader.js): the first ad visit's campaign and
      // utm fields stay; a new Google click replaces only the Google click id, and a new Facebook click
      // only fbclid, so a form and a chat from one visitor report the same source.
      const present = CLICK_KEYS.filter((k) => url.searchParams.get(k));
      if (present.length) {
        const google = ['gclid', 'gbraid', 'wbraid'];
        const got = (k) => url.searchParams.get(k);
        if (google.some(got)) google.forEach((k) => { try { sessionStorage.removeItem('ot_' + k); } catch (e) {} try { document.cookie = 'ot_' + k + '=;max-age=0;path=/;SameSite=Lax;Secure'; } catch (e) {} });
        present.forEach((k) => {
          const clickId = google.includes(k) || k === 'fbclid';
          if (clickId || !read(k)) store(k, got(k));
        });
      }
      CLICK_KEYS.forEach((k) => { const v = read(k); if (v) out[k] = v; });
    } catch (e) {}
    return out;
  })();
  const jotformSrc = (id) => {
    const qs = new URLSearchParams(clickParams);
    qs.set('parentURL', location.href);
    return 'https://form.jotform.com/' + id + '?' + qs.toString();
  };

  // ---------- Scroll reveal ----------
  // We don't hide .reveal in CSS — above-the-fold content paints
  // immediately. Here we stamp `.r-hide` only on elements that are
  // below the fold at first paint, and the observer removes it via
  // `.in` as they enter the viewport.
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fold = window.innerHeight + 80;
  // Read every position first, then write: adding a class between two
  // getBoundingClientRect() calls forced a fresh style + layout pass per
  // element before the first paint.
  if (!reducedMotion) {
    const below = [];
    document.querySelectorAll('.reveal').forEach((el) => {
      if (el.getBoundingClientRect().top > fold) below.push(el);
    });
    below.forEach((el) => el.classList.add('r-hide'));
  }

  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) {
        e.target.classList.add('in');
        io.unobserve(e.target);
      }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });

  document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

  // ---------- Sticky nav ----------
  const nav = document.querySelector('.nav-bar');
  if (nav) {
    const onScroll = () => {
      if (window.scrollY > 12) nav.classList.add('scrolled');
      else nav.classList.remove('scrolled');
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // ---------- Mobile nav (event-delegated) ----------
  // header.js injects the toggle + panel after fetching header.json, so a
  // direct querySelector at DOMContentLoaded time misses them. Delegate
  // on document so the handler works no matter when the markup lands.
  document.addEventListener('click', (e) => {
    const toggle = e.target.closest('[data-mnav-toggle]');
    if (toggle) {
      const panel = document.querySelector('[data-mnav-panel]');
      if (panel) {
        const open = panel.classList.toggle('open');
        toggle.setAttribute('aria-expanded', String(open));
        document.body.style.overflow = open ? 'hidden' : '';
      }
      return;
    }
    // Close the mobile panel when a nav link inside it is clicked.
    const linkInPanel = e.target.closest('[data-mnav-panel] a');
    if (linkInPanel) {
      const panel = document.querySelector('[data-mnav-panel]');
      const t = document.querySelector('[data-mnav-toggle]');
      if (panel) panel.classList.remove('open');
      if (t) t.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    }
  });

  // ---------- FAQ accordion ----------
  let faqAutoId = 0;
  document.querySelectorAll('.faq-item').forEach((item) => {
    const q = item.querySelector('.faq-q');
    const a = item.querySelector('.faq-a');
    if (!q) return;
    // Link the button to its answer panel for assistive tech.
    if (a) {
      if (!a.id) {
        do { faqAutoId += 1; } while (document.getElementById('faq-answer-' + faqAutoId));
        a.id = 'faq-answer-' + faqAutoId;
      }
      if (!q.hasAttribute('aria-controls')) q.setAttribute('aria-controls', a.id);
    }
    q.addEventListener('click', () => {
      const opened = item.classList.toggle('open');
      q.setAttribute('aria-expanded', String(opened));
    });
  });

  // ---------- Active link ----------
  const here = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('[data-nav-link]').forEach((a) => {
    const href = a.getAttribute('href');
    if (!href) return;
    if (href === here || (here === 'index.html' && href === './') || (href !== '#' && here === href.replace('./',''))) {
      a.classList.add('text-[color:var(--c-coral)]');
    }
  });

  // ---------- Year stamp ----------
  document.querySelectorAll('[data-year]').forEach((el) => {
    el.textContent = new Date().getFullYear();
  });

  // ---------- Hide-on-error images ----------
  // index.html (and others) mark insurance/partner logos with
  // data-hide-on-error so a broken image vanishes instead of showing
  // a torn-page icon. Delegated on document so it covers lazy-loaded
  // images too. `error` doesn't bubble, hence the capture-phase listener.
  document.addEventListener('error', (e) => {
    const t = e.target;
    if (t && t.tagName === 'IMG' && t.hasAttribute('data-hide-on-error')) {
      t.classList.add('hidden');
    }
  }, true);

  // ---------- Counter (stats) ----------
  const counters = document.querySelectorAll('[data-count]');
  if (counters.length) {
    const cio = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        const el = e.target;
        const end = parseFloat(el.dataset.count);
        const dur = parseInt(el.dataset.dur || '1400', 10);
        const suffix = el.dataset.suffix || '';
        const start = performance.now();
        const step = (t) => {
          const k = Math.min(1, (t - start) / dur);
          const eased = 1 - Math.pow(1 - k, 3);
          const val = (end * eased);
          el.textContent = (Number.isInteger(end) ? Math.round(val) : val.toFixed(1)) + suffix;
          if (k < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
        cio.unobserve(el);
      });
    }, { threshold: 0.4 });
    counters.forEach((c) => cio.observe(c));
  }

  // ---------- Jotform iframes ----------
  // Replaces the old <script src="form.jotform.com/jsform/{id}"> sync
  // tag, which used document.write and blocked render. The iframe mounts
  // as soon as this script runs (these pages exist for their form; the
  // earlier near-viewport lazy mount only delayed below-the-fold forms),
  // the "Loading…" placeholder becomes a spinner overlay that stays until
  // Jotform reports its first height (or the iframe's load event fires),
  // and after 20 s it offers the direct link so nobody is left staring at
  // a blank card. Jotform's auto-resize handler is attached once so the
  // iframe grows with its content.
  const jotPlaceholders = document.querySelectorAll('[data-jotform-id]');
  if (jotPlaceholders.length) {
    // ---------- GA4 form_submission tracking ----------
    // Jotform iframes broadcast a postMessage like "submission-completed:<id>"
    // (and a JSON variant) when a form submits successfully. Listen once
    // and fire a GA4 conversion event with form metadata. Map known form
    // IDs to friendly labels so analytics is readable.
    const formTypeById = {
      '213614603878157': 'pre_intake',
      '210615141890045': 'contact',
      '260534406459156': 'autism_testing_eval',
      '262975553434062': 'autism_testing_eval_cle',
      '261896152377165': 'autism_testing_eval_col'
    };
    const knownFormIds = Array.from(jotPlaceholders).map((el) => el.dataset.jotformId);
    const fireFormSubmission = (formId) => {
      if (!formId) return;
      if (typeof window.gtag !== 'function') return;
      window.gtag('event', 'form_submission', {
        form_id: formId,
        form_type: formTypeById[formId] || 'jotform',
        page_path: location.pathname
      });
    };
    window.addEventListener('message', (ev) => {
      // Only trust Jotform origins.
      if (!ev.origin || ev.origin.indexOf('jotform') === -1) return;
      const data = ev.data;
      if (typeof data === 'string') {
        // Plain string form: "submission-completed:<formID>"
        if (data.indexOf('submission-completed') === 0) {
          const parts = data.split(':');
          const id = parts[1] || (knownFormIds.length === 1 ? knownFormIds[0] : '');
          fireFormSubmission(id);
        }
      } else if (data && typeof data === 'object') {
        // Object form: { action: "submission-completed", formID: "..." }
        if (data.action === 'submission-completed') {
          fireFormSubmission(data.formID || (knownFormIds.length === 1 ? knownFormIds[0] : ''));
        }
      }
    });

    let handlerLoaded = false;
    const loadHandler = () => {
      if (handlerLoaded) return Promise.resolve();
      handlerLoaded = true;
      return new Promise((resolve) => {
        const s = document.createElement('script');
        s.src = 'https://cdn.jotfor.ms/s/umd/latest/for-form-embed-handler.js';
        s.async = true;
        s.onload = () => resolve();
        s.onerror = () => resolve();
        document.head.appendChild(s);
      });
    };

    // ---------- Loading state ----------
    const FALLBACK_MS = 20000;
    const pending = Object.create(null); // formId -> { host, ph, timer }
    const settle = (id) => {
      const p = pending[id];
      if (!p) return;
      delete pending[id];
      clearTimeout(p.timer);
      p.host.removeAttribute('aria-busy');
      p.ph.classList.add('is-done');
      setTimeout(() => p.ph.remove(), 300);
    };
    // Jotform's first "setHeight:<px>:<formID>" means the form has rendered —
    // it arrives well before the iframe's own load event, which waits for
    // every asset inside the form.
    window.addEventListener('message', (ev) => {
      if (!ev.origin || ev.origin.indexOf('jotform') === -1) return;
      const data = ev.data;
      let id = '';
      let isHeight = false;
      if (typeof data === 'string') {
        const parts = data.split(':');
        isHeight = parts[0] === 'setHeight' || parts[0] === 'setMinHeight';
        if (isHeight) id = parts[2] || '';
      } else if (data && typeof data === 'object' && data.formID) {
        id = String(data.formID);
        isHeight = /height/i.test(String(data.action || data.type || ''));
      }
      if (!isHeight) return;
      // Jotform's height leaves out its own "HIPAA Compliance" bar at the bottom, which then covers half the
      // Submit button. app.css turns this into the minimum height; Jotform's script overwrites inline heights.
      const px = typeof data === 'string' ? parseInt(data.split(':')[1], 10) : 0;
      const frame = px && document.getElementById('JotFormIFrame-' + id);
      if (frame) frame.style.setProperty('--jot-height', (px + 56) + 'px');
      if (id && pending[id]) { settle(id); return; }
      const ids = Object.keys(pending);
      if (!id && ids.length === 1) settle(ids[0]);
    });
    const showFallback = (id) => {
      const p = pending[id];
      if (!p) return;
      const label = p.ph.querySelector('.jot-loading-label');
      if (label) label.textContent = 'This is taking longer than usual.';
      const a = document.createElement('a');
      a.className = 'btn btn-coral';
      a.href = 'https://form.jotform.com/' + id;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = 'Open the form in a new tab';
      p.ph.appendChild(a);
    };

    const mountForm = async (host) => {
      if (host.dataset.jotMounted) return;
      host.dataset.jotMounted = '1';
      const id = host.dataset.jotformId;
      const minH = host.dataset.jotformMinHeight || '600';

      let ph = host.querySelector('[data-jotform-placeholder]');
      if (!ph) {
        ph = document.createElement('div');
        ph.setAttribute('data-jotform-placeholder', '');
        host.appendChild(ph);
      }
      const labelText = (ph.textContent || '').trim() || 'Loading the form\u2026';
      ph.className = 'jot-loading';
      ph.setAttribute('role', 'status');
      ph.setAttribute('aria-live', 'polite');
      ph.innerHTML = '<span class="jot-spinner" aria-hidden="true"></span><span class="jot-loading-label"></span>';
      ph.querySelector('.jot-loading-label').textContent = labelText;
      host.setAttribute('aria-busy', 'true');

      const iframe = document.createElement('iframe');
      iframe.id = 'JotFormIFrame-' + id;
      iframe.title = 'Form';
      iframe.allowTransparency = 'true';
      iframe.setAttribute('allow', 'geolocation; microphone; camera; fullscreen; payment');
      iframe.setAttribute('frameborder', '0');
      // data-jotform-scroll: long multi-page forms (the job application) can
      // outgrow a missed auto-resize and hide their Submit button, so let them
      // scroll inside the frame instead of being cut off.
      const canScroll = host.dataset.jotformScroll === 'yes';
      iframe.scrolling = canScroll ? 'yes' : 'no';
      iframe.setAttribute('style',
        // The spinner sits behind the frame, so the form shows the moment it paints.
        'position:relative;z-index:1;min-width:100%;max-width:100%;width:100%;height:' + minH + 'px;border:none;' +
        (canScroll ? 'overflow:auto;' : '')
      );
      iframe.addEventListener('load', () => settle(id));
      pending[id] = { host, ph, timer: setTimeout(() => showFallback(id), FALLBACK_MS) };
      iframe.src = jotformSrc(id);
      host.insertBefore(iframe, ph);

      await loadHandler();
      if (window.jotformEmbedHandler) {
        try {
          window.jotformEmbedHandler("iframe[id='JotFormIFrame-" + id + "']", "https://form.jotform.com/");
        } catch (e) { /* swallow */ }
      }
    };
    jotPlaceholders.forEach((h) => { if (!h.hasAttribute('data-jotform-defer')) mountForm(h); });
    window.otaMountJotform = mountForm;
  }

  // ---------- Lazy-load the configured chat widget ----------
  // Which widget loads is controlled by assets/data/widget.json (inlined
  // into <script id="ota-widget-data"> at build time by optimize-pages.py).
  // Modes: "leadbot" (in-repo), "leadtrap" (SaaS), "custom" (paste-in HTML
  // snippet — e.g. a Jotform AI agent), "none" (no widget at all).
  function getWidgetConfig() {
    const slot = document.getElementById('ota-widget-data');
    if (slot && slot.textContent.trim()) {
      try { return JSON.parse(slot.textContent); } catch (e) { /* fall through */ }
    }
    return { mode: 'leadbot' };
  }

  function sanitizeCustomSnippet(root) {
    // Defense-in-depth for the admin-controlled custom widget snippet.
    // Strip inline event handlers (onerror, onload, onclick, …) and any
    // javascript: URLs on every element except <script>, which is still
    // executed intentionally by the caller. No new dependency — runs as
    // a DOM walk over the parsed template fragment.
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
    const urlAttrs = ['href', 'src', 'xlink:href', 'action', 'formaction'];
    while (walker.nextNode()) {
      const el = walker.currentNode;
      // Collect first because we'll mutate the attribute list.
      const attrs = Array.from(el.attributes);
      attrs.forEach((a) => {
        const name = a.name.toLowerCase();
        if (name.startsWith('on')) {
          el.removeAttribute(a.name);
          return;
        }
        if (urlAttrs.indexOf(name) !== -1) {
          const v = (a.value || '').replace(/[\s -]/g, '').toLowerCase();
          if (v.indexOf('javascript:') === 0) el.removeAttribute(a.name);
        }
      });
    }
  }

  function injectHtmlWithScripts(html, target) {
    // template.innerHTML preserves <script> tags but doesn't execute them.
    // Clone each <script> into a fresh element so the browser runs it.
    const tmpl = document.createElement('template');
    tmpl.innerHTML = html;
    sanitizeCustomSnippet(tmpl.content);
    tmpl.content.querySelectorAll('script').forEach(function (old) {
      const s = document.createElement('script');
      for (let i = 0; i < old.attributes.length; i++) {
        s.setAttribute(old.attributes[i].name, old.attributes[i].value);
      }
      if (old.textContent) s.textContent = old.textContent;
      old.replaceWith(s);
    });
    target.appendChild(tmpl.content);
  }

  const loadWidget = () => {
    if (window.__otaWidgetLoaded) return;
    window.__otaWidgetLoaded = true;

    const cfg = getWidgetConfig();

    // If the in-repo leadbot isn't the active mode, sweep its stale
    // localStorage so a prior leadbot session doesn't linger and so a
    // future mode switch starts clean.
    if (cfg.mode !== 'leadbot') {
      try { localStorage.removeItem('ota_leadbot_v1'); } catch (e) { /* ignore */ }
    }

    // Pages that opt out (the job application) keep every family-intake chat off,
    // Blanca included, since its auto-open bubble covered the form's Submit button on phones.
    if (document.body && document.body.hasAttribute('data-no-chat')) return;

    // On Target website chat (Blanca). The portal's loader decides per visitor
    // (portal config portal_share) whether to show; it loads even when widget.json
    // mode is "none". widget.json "blanca": false turns the tag off site-wide.
    if (cfg.blanca !== false && !document.querySelector('script[src*="/api/chat-intake/v1/public/loader.js"]')) {
      const bs = document.createElement('script');
      bs.async = true;
      bs.src = 'https://portal.ontargetnotes.com/api/chat-intake/v1/public/loader.js';
      bs.dataset.widget = 'blanca';
      document.head.appendChild(bs);
    }

    if (cfg.mode === 'none') return;

    if (cfg.mode === 'leadtrap') {
      const partnerId = cfg.leadtrap && cfg.leadtrap.partnerId;
      if (!partnerId) return;
      const s = document.createElement('script');
      s.async = true;
      s.src = 'https://app.leadtrap.ai/platform/script?partner_id=' +
              encodeURIComponent(partnerId);
      s.dataset.widget = 'leadtrap';
      document.head.appendChild(s);
      return;
    }

    if (cfg.mode === 'custom') {
      const snippet = cfg.custom && cfg.custom.snippet;
      if (!snippet || !snippet.trim()) return;
      const wrap = document.createElement('div');
      wrap.dataset.widget = 'custom';
      document.body.appendChild(wrap);
      injectHtmlWithScripts(snippet, wrap);
      return;
    }

    // Default: in-repo leadbot. Path resolution handles three URL shapes:
    //   /foo.html             -> "assets/js/leadbot.js"
    //   /blog/post.html       -> "../assets/js/leadbot.js"
    //   /blog/posts/{slug}    -> "../assets/js/leadbot.js"
    //                            (rewritten to /blog/post.html with
    //                             <base href="/blog/">, so "../" resolves
    //                             to root)
    const inBlog = location.pathname.indexOf('/blog/') !== -1;
    const s = document.createElement('script');
    s.src = (inBlog ? '../' : '') + 'assets/js/leadbot.js';
    s.async = true;
    s.dataset.widget = 'leadbot';
    document.head.appendChild(s);
  };

  // Load on the first user interaction, with a long fallback for visitors
  // who never move. The widget (LeadTrap launcher + the carelu.com chat
  // bundle, ~380 KB / ~1.1 s of main-thread work on a phone) used to start
  // ~2 s after load; queued behind the analytics tags it then executed at
  // ~10 s and repainted the hero headline, which is what Lighthouse scored
  // as a 10.4 s LCP (the headline is actually on screen at 2.2 s). Anyone
  // who scrolls, taps or moves the pointer still gets the launcher at once.
  const WIDGET_FALLBACK_MS = 20000;
  setTimeout(loadWidget, WIDGET_FALLBACK_MS);
  const interactionEvents = ['mousemove', 'touchstart', 'pointerdown', 'keydown', 'scroll'];
  const earlyLoad = () => {
    loadWidget();
    interactionEvents.forEach((e) => removeEventListener(e, earlyLoad));
  };
  interactionEvents.forEach((e) => addEventListener(e, earlyLoad, { once: true, passive: true }));
})();

/* ============================================================
   Site enhancements (runs after the main behavior IIFE).
   - Inject a "Built by Shalom Karr" credit fallback in case a page
     ships without the shared footer for some reason.
   ============================================================ */
(() => {
  'use strict';

  // ---- "Built by Shalom Karr" credit (JS fallback only) ----
  // The canonical chip lives in /assets/partials/footer.html. This
  // fallback fires if a page somehow renders without the partial.
  const footer = document.querySelector('footer');
  if (footer && !/shalomkarr\.(com|pages\.dev)/i.test(footer.innerHTML)) {
    const credit = document.createElement('div');
    credit.setAttribute('data-built-by', '');
    credit.className = 'text-center pb-4';
    credit.innerHTML =
      '<a href="https://shalomkarr.com/" target="_blank" rel="noopener" ' +
      'class="group inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/5 hover:bg-white/10 border border-white/10 hover:border-white/20 text-white/65 hover:text-white text-xs transition-colors">' +
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" class="h-3.5 w-3.5 text-[color:var(--c-coral)] group-hover:text-[color:var(--c-sun)] transition-colors"><path d="M12 2l2.39 7.36H22l-6.18 4.49 2.36 7.36L12 16.71l-6.18 4.5 2.36-7.36L2 9.36h7.61L12 2z"/></svg>' +
        '<span class="tracking-wide">Built by</span>' +
        '<span class="font-display italic font-semibold text-white">Shalom Karr</span>' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" class="h-3 w-3"><path d="M7 17L17 7M7 7h10v10"/></svg>' +
      '</a>';
    const bottomBar = footer.querySelector('.border-t.border-white\\/10') ||
                      footer.querySelector('.border-t') ||
                      footer;
    bottomBar.appendChild(credit);
  }
})();
