/* gallery.html lightbox: <dialog> viewer for every .gal__open button. Esc closes, arrow keys move, focus returns to the photo that opened it. */
(function () {
  var dlg = document.querySelector('.gal-lb');
  var openers = Array.prototype.slice.call(document.querySelectorAll('.gal__open'));
  if (!dlg || !openers.length || typeof dlg.showModal !== 'function') return;
  var img = dlg.querySelector('.gal-lb__img');
  var text = dlg.querySelector('.gal-lb__text');
  var count = dlg.querySelector('.gal-lb__count');
  var index = 0;
  var opener = null;

  function show(i) {
    index = (i + openers.length) % openers.length;
    var btn = openers[index];
    var thumb = btn.querySelector('img');
    var cap = btn.parentNode.querySelector('figcaption');
    img.src = btn.getAttribute('data-full');
    img.alt = thumb.alt;
    img.width = thumb.width;
    img.height = thumb.height;
    text.textContent = cap ? cap.textContent : '';
    count.textContent = '(' + (index + 1) + ' of ' + openers.length + ')';
  }

  openers.forEach(function (btn, i) {
    btn.addEventListener('click', function () {
      opener = btn;
      show(i);
      document.body.classList.add('gal-lb-open');
      dlg.showModal();
      dlg.querySelector('.gal-lb__close').focus();
    });
  });

  dlg.querySelector('.gal-lb__close').addEventListener('click', function () { dlg.close(); });
  dlg.querySelector('.gal-lb__prev').addEventListener('click', function () { show(index - 1); });
  dlg.querySelector('.gal-lb__next').addEventListener('click', function () { show(index + 1); });
  dlg.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') { e.preventDefault(); show(index - 1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); show(index + 1); }
  });
  dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  dlg.addEventListener('close', function () {
    document.body.classList.remove('gal-lb-open');
    img.removeAttribute('src');
    if (opener) opener.focus();
  });
})();
