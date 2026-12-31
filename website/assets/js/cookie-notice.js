// Cookie notice: Google Analytics and Google Ads load only after "Accept" (the head snippet waits for this answer).
// The answer lives in localStorage "ota-cookies" (yes | no). Any [data-cookie-settings] button opens the notice again.
(function (w, d) {
  var KEY = 'ota-cookies';
  var T = {
    en: ['Cookies', 'We use Google cookies to count visits and see which ads bring families to us. Is that OK?', 'Accept', 'No thanks', 'About our cookies'],
    es: ['Cookies', 'Usamos cookies de Google para contar las visitas y ver qué anuncios traen a las familias. ¿Está de acuerdo?', 'Aceptar', 'No, gracias', 'Sobre nuestras cookies'],
    ar: ['ملفات تعريف الارتباط', 'نستخدم ملفات تعريف الارتباط من Google لإحصاء الزيارات ومعرفة الإعلانات التي تصل بها العائلات إلينا. هل توافق؟', 'موافق', 'لا، شكرًا', 'حول ملفات تعريف الارتباط'],
    so: ['Kukiyada', 'Waxaan isticmaalnaa kukiyada Google si aan u tirinno booqashooyinka oo aan u ogaanno xayeysiisyada qoysaska noo keena. Ma ogoshahay?', 'Aqbal', 'Maya, mahadsanid', 'Ku saabsan kukiyada'],
    ru: ['Файлы cookie', 'Мы используем файлы cookie Google, чтобы считать посещения и видеть, какая реклама приводит к нам семьи. Вы согласны?', 'Принять', 'Нет, спасибо', 'О файлах cookie'],
    'zh-Hans': ['Cookie', '我们使用 Google 的 Cookie 来统计访问量，并了解哪些广告让家庭找到我们。您同意吗？', '接受', '不用了，谢谢', '关于 Cookie'],
    uk: ['Файли cookie', 'Ми використовуємо файли cookie Google, щоб рахувати відвідування і бачити, яка реклама приводить до нас родини. Ви згодні?', 'Прийняти', 'Ні, дякую', 'Про файли cookie'],
    ne: ['कुकीहरू', 'भ्रमणहरू गन्न र कुन विज्ञापनले परिवारहरूलाई हामीकहाँ ल्याउँछ भनी हेर्न हामी Google का कुकीहरू प्रयोग गर्छौं। के यो ठीक छ?', 'स्वीकार गर्नुहोस्', 'होइन, धन्यवाद', 'कुकीहरूको बारेमा'],
    hi: ['कुकीज़', 'विज़िट गिनने और यह देखने के लिए कि कौन से विज्ञापन परिवारों को हम तक लाते हैं, हम Google की कुकीज़ का उपयोग करते हैं। क्या यह ठीक है?', 'स्वीकार करें', 'नहीं, धन्यवाद', 'कुकीज़ के बारे में'],
    'pt-BR': ['Cookies', 'Usamos cookies do Google para contar as visitas e ver quais anúncios trazem as famílias até nós. Tudo bem?', 'Aceitar', 'Não, obrigado', 'Sobre os cookies'],
    am: ['ኩኪዎች', 'ጉብኝቶችን ለመቁጠር እና የትኞቹ ማስታወቂያዎች ቤተሰቦችን ወደ እኛ እንደሚያመጡ ለማየት የGoogle ኩኪዎችን እንጠቀማለን። ይስማማሉ?', 'እቀበላለሁ', 'አይ፣ አመሰግናለሁ', 'ስለ ኩኪዎች']
  };
  var box = null, back = null, memory = null;

  function answer() { try { return w.localStorage.getItem(KEY) || memory; } catch (e) { return memory; } }

  // Google's cookies and our own ad source (ot_..., set by app.js).
  function dropCookies() {
    // Google sets them on a parent domain, so try the host and each of its parents.
    var parts = w.location.hostname.split('.'), doms = [''];
    for (var i = 0; i < parts.length - 1; i++) doms.push('; domain=.' + parts.slice(i).join('.'));
    d.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (!/^(_ga|_gid|_gat|_gcl|ot_)/.test(n)) return;
      doms.forEach(function (dom) { d.cookie = n + '=; Max-Age=0; path=/' + dom; });
    });
    try { Object.keys(w.sessionStorage).forEach(function (k) { if (/^ot_/.test(k)) w.sessionStorage.removeItem(k); }); } catch (e) { /* no storage, nothing to drop */ }
  }

  function save(value) {
    var was = answer();
    memory = value;
    try { w.localStorage.setItem(KEY, value); } catch (e) { /* private mode: ask again on the next page */ }
    close();
    if (value === 'yes') { w.dispatchEvent(new Event('ota-cookies-yes')); return; }
    dropCookies();
    if (was === 'yes') w.location.reload(); // the tags already run on this page
  }

  function close() {
    if (!box) return;
    w.removeEventListener('resize', place);
    box.remove(); box = null;
    if (back) back.focus();
    back = null;
  }

  // Sit above the phone bar (Call / Get Started) so neither covers the other.
  function place() {
    var bar = d.querySelector('[data-mobile-cta]');
    box.style.bottom = (bar ? bar.offsetHeight : 0) + 12 + 'px';
  }

  function open(from) {
    if (box || !d.body) return;
    var t = T[d.documentElement.lang] || T.en;
    back = from || null;
    box = d.createElement('section');
    box.className = 'ota-cookie';
    box.setAttribute('aria-label', t[0]);
    box.innerHTML = '<p></p><div><button type="button" class="btn btn-ghost"></button><button type="button" class="btn btn-ghost"></button></div>';
    var p = box.firstChild, b = box.querySelectorAll('button'), a = d.createElement('a');
    p.textContent = t[1] + ' ';
    a.href = '/cookie-consent'; a.textContent = t[4]; p.appendChild(a);
    b[0].textContent = t[2]; b[1].textContent = t[3];
    b[0].onclick = function () { save('yes'); };
    b[1].onclick = function () { save('no'); };
    d.body.appendChild(box);
    place(); w.addEventListener('resize', place);
    if (from) b[0].focus();
  }

  d.addEventListener('click', function (e) {
    var s = e.target.closest && e.target.closest('[data-cookie-settings]');
    if (s) open(s);
  });
  function start() {
    if (!answer()) open();
    else if (answer() === 'no') dropCookies(); // Google rewrites some while the page before is closing
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})(window, document);
