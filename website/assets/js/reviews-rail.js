/* Prev/next buttons for the parent reviews row (scripts/bake-reviews.py). Never auto-scrolls. */
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

  function init(root) {
    var track = root.querySelector('.ota-rv__track');
    var nav = root.querySelector('.ota-rv__nav');
    if (!track || !nav) return;
    var prev = nav.querySelector('[data-ota-rv-prev]');
    var next = nav.querySelector('[data-ota-rv-next]');
    var queued = false;

    function pageWidth() {
      var card = track.querySelector('.ota-rv__card');
      if (!card) return track.clientWidth;
      var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      var step = card.getBoundingClientRect().width + gap;
      return Math.max(1, Math.floor((track.clientWidth + gap) / step)) * step;
    }

    function update() {
      queued = false;
      var max = track.scrollWidth - track.clientWidth;
      nav.hidden = max <= 1;
      prev.setAttribute('aria-disabled', String(track.scrollLeft <= 1));
      next.setAttribute('aria-disabled', String(track.scrollLeft >= max - 1));
    }

    function queue() {
      if (!queued) { queued = true; window.requestAnimationFrame(update); }
    }

    function go(dir, btn) {
      if (btn.getAttribute('aria-disabled') === 'true') return;
      track.scrollBy({ left: dir * pageWidth(), behavior: reduce.matches ? 'auto' : 'smooth' });
    }

    prev.addEventListener('click', function () { go(-1, prev); });
    next.addEventListener('click', function () { go(1, next); });
    track.addEventListener('scroll', queue, { passive: true });
    window.addEventListener('resize', queue);
    update();
  }

  function start() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-ota-reviews]'), init);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
