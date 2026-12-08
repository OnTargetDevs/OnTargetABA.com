/* aba-therapy-guide.html: sticky "In this guide" bar (current section, reading progress,
   phone dropdown) and print support. Without JS the bar is a plain scrollable link row. */
(function () {
  var bar = document.querySelector('[data-gd-bar]');
  if (!bar) return;
  var root = document.documentElement;
  var header = document.querySelector('header.nav-bar');
  var toggle = bar.querySelector('[data-gd-toggle]');
  var list = bar.querySelector('.rd-gd-bar__list');
  var current = bar.querySelector('[data-gd-current]');
  var progress = bar.querySelector('[data-gd-progress]');
  var main = bar.closest('main') || document.body;
  var links = Array.prototype.slice.call(list.querySelectorAll('a[href^="#"]'));
  var targets = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
  var wide = window.matchMedia('(min-width: 1280px)');
  bar.classList.add('gd-js');

  function headerHeight() {
    if (!header) return 0;
    var pos = getComputedStyle(header).position;
    return (pos === 'sticky' || pos === 'fixed') ? header.offsetHeight : 0;
  }
  function measure() {
    var h = headerHeight();
    root.style.setProperty('--gd-hdr', h + 'px');
    root.style.setProperty('--gd-offset', (h + bar.offsetHeight + 16) + 'px');
    bar.classList.remove('is-compact');
    if (!wide.matches || list.scrollWidth > list.clientWidth + 1) bar.classList.add('is-compact');
    else setOpen(false);
  }

  function setOpen(open) {
    bar.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  toggle.addEventListener('click', function () { setOpen(!bar.classList.contains('is-open')); });
  document.addEventListener('click', function (e) { if (!bar.contains(e.target)) setOpen(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && bar.classList.contains('is-open')) { setOpen(false); toggle.focus(); }
  });
  links.forEach(function (a) { a.addEventListener('click', function () { setOpen(false); }); });

  var active = -1, ticking = false;
  function update() {
    ticking = false;
    var line = bar.getBoundingClientRect().bottom + 24;
    var idx = -1;
    for (var i = 0; i < targets.length; i++) {
      if (targets[i] && targets[i].getBoundingClientRect().top <= line) idx = i;
    }
    if (idx !== active) {
      if (active >= 0) links[active].removeAttribute('aria-current');
      active = idx;
      if (idx >= 0) {
        links[idx].setAttribute('aria-current', 'true');
        current.textContent = links[idx].textContent;
        if (!bar.classList.contains('is-compact') && wide.matches) {
          var a = links[idx], l = list;
          var left = a.offsetLeft - (l.clientWidth - a.offsetWidth) / 2;
          if (l.scrollWidth > l.clientWidth) l.scrollTo({ left: left, behavior: 'smooth' });
        }
      } else {
        current.textContent = '';
      }
    }
    var top = bar.getBoundingClientRect().top;
    bar.classList.toggle('is-stuck', top <= headerHeight() + 1 && window.scrollY > 0);
    var r = main.getBoundingClientRect();
    var span = r.height - window.innerHeight;
    var p = span > 0 ? Math.min(1, Math.max(0, -r.top / span)) : 0;
    progress.style.transform = 'scaleX(' + p.toFixed(4) + ')';
  }
  function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }

  measure();
  update();
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', function () { measure(); onScroll(); });
  if ('ResizeObserver' in window && header) new ResizeObserver(function () { measure(); }).observe(header);

  /* Printing: open every FAQ answer so the paper copy is complete, then restore. */
  var opened = [];
  window.addEventListener('beforeprint', function () {
    opened = Array.prototype.filter.call(document.querySelectorAll('main details:not([open])'), function (d) { d.open = true; return true; });
  });
  window.addEventListener('afterprint', function () { opened.forEach(function (d) { d.open = false; }); opened = []; });
})();
