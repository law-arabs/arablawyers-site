/* مشغّل فيديو الشرح: كل رابط يحمل data-tour (offices أو clients) يفتح الفيديو في نافذة، بنسخة طولية للجوال وعرضية للحاسب، ومعه نصه مكتوبًا.
   بلا هذا الملف يفتح الرابط ملف الفيديو نفسه. ويُفتح أيضًا بالدالة window.alTour(name). */
(function () {
  'use strict';
  var d = document, T = null, css = 'dialog.tour{border:0;padding:0;margin:auto;background:#061737;color:#fff;border-radius:14px;overflow:hidden;width:min(1080px,calc(100vw - 24px));max-width:none;max-height:calc(100dvh - 20px);box-shadow:0 30px 80px rgba(0,0,0,.5)}dialog.tour.v{width:min(94vw,calc((100dvh - 150px)*.5625))}dialog.tour::backdrop{background:rgba(6,23,55,.72)}dialog.tour[open]{display:flex;flex-direction:column}' +
    '.tour-h{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 14px 8px 8px}.tour-h h2{margin:0;font-size:16.5px;line-height:1.6;color:#fff}.tour-h button{flex:none;min-width:44px;min-height:44px;border:0;background:rgba(255,255,255,.12);color:#fff;border-radius:10px;font:inherit;font-size:15px;cursor:pointer;padding:0 14px}.tour video{display:block;width:100%;min-height:0;flex:0 1 auto;background:#061737}.tour details{overflow:auto;flex:0 0 auto;max-height:32vh;padding:0 14px}.tour summary{cursor:pointer;padding:11px 0;font-size:15px;color:#F1D27C}.tour ol{margin:0 0 14px;padding-inline-start:22px;font-size:15px;line-height:1.9}.tour :focus-visible{outline:3px solid #FFD66B;outline-offset:2px}';
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function open(n) {
    if (!/^(offices|clients)$/.test(n)) return;
    if (!d.getElementById('tour-css')) { var s = d.createElement('style'); s.id = 'tour-css'; s.textContent = css; d.head.appendChild(s); }
    var v = innerWidth < innerHeight && innerWidth < 760, f = '/static/video/' + n + (v ? '-m' : '-w'), g = d.createElement('dialog'), last = d.activeElement;
    g.className = 'tour' + (v ? ' v' : ''); g.setAttribute('aria-labelledby', 'tour-t');
    g.innerHTML = '<div class="tour-h"><h2 id="tour-t">' + (n === 'offices' ? 'شرح البرنامج' : 'كيف تطلب خدمة') + '</h2><button type="button">إغلاق</button></div><video controls muted playsinline preload="metadata" poster="' + f + '.jpg" src="' + f + '.mp4" width="' + (v ? 720 : 1600) + '" height="' + (v ? 1280 : 900) + '" aria-describedby="tour-x"></video><details id="tour-x"><summary>نص الشرح (الفيديو صامت)</summary><ol></ol></details>';
    d.body.appendChild(g); g.showModal();
    var m = g.querySelector('video'), ol = g.querySelector('ol');
    g.querySelector('button').onclick = function () { g.close(); };
    g.onclick = function (e) { if (e.target === g) g.close(); };
    g.onclose = function () { m.pause(); g.remove(); if (last && last.focus) last.focus(); };
    if (!matchMedia('(prefers-reduced-motion:reduce)').matches) { var q = m.play(); if (q && q.catch) q.catch(function () {}); }
    function fill() { var t = T[n]; ol.innerHTML = Object.keys(t.c).map(function (k) { return '<li>' + esc(t.c[k]) + '</li>'; }).join('') + '<li>' + esc(t.end) + '. ' + esc(t.endsub) + '</li>'; }
    if (T) fill(); else fetch('/data/tours.json').then(function (r) { return r.json(); }).then(function (j) { T = j; fill(); }).catch(function () { g.querySelector('details').hidden = true; });
  }
  d.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-tour]'); if (!a || e.ctrlKey || e.metaKey) return; if (!window.HTMLDialogElement) return; e.preventDefault(); open(a.getAttribute('data-tour')); });
  window.alTour = open;
})();
