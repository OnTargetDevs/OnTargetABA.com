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
