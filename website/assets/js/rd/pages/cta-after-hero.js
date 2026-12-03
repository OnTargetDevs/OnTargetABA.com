/* Hide the site-wide sticky Call / Get Started bar ([data-mobile-cta], from header.js)
   while the page's first section (the hero, with its own buttons) is on screen.
   Fails open: without the hero or IntersectionObserver the bar behaves as before. */
(function () {
  var hero = document.querySelector('main > section, main section');
  if (!hero || !('IntersectionObserver' in window)) return;
  var root = document.documentElement;
  new IntersectionObserver(function (entries) {
    root.classList.toggle('rd-bar-off', entries[0].isIntersecting);
  }, { rootMargin: '0px 0px -40% 0px' }).observe(hero);
})();
/* Pages can relabel the sticky bar's main button: <main data-cta-label="Apply now" data-cta-href="job-application.html"> */
(function () {
  var m = document.querySelector('[data-cta-label]');
  if (!m) return;
  var label = m.getAttribute('data-cta-label'), href = m.getAttribute('data-cta-href');
  function relabel() {
    var a = document.querySelector('[data-mobile-cta] a.btn-coral');
    if (!a) return false;
    a.textContent = label;
    if (href) a.setAttribute('href', href);
    return true;
  }
  if (!relabel()) {
    var o = new MutationObserver(function () { if (relabel()) o.disconnect(); });
    o.observe(document.body, { childList: true, subtree: true });
  }
})();
