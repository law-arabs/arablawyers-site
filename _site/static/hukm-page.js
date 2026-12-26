// صفحة الحكم /hukm/<الرقم>: نسخ المرجع، ونسخ النص المحدد بمرجعه، والطباعة
(function () {
  var bar = document.querySelector('.hk-act'), body = document.querySelector('article.order'); if (!bar || !body) return;
  var cite = bar.dataset.cite, url = location.origin + location.pathname, sel = null;
  function copy(t, b, ok) {
    var old = b.textContent, done = function () { b.textContent = ok; setTimeout(function () { b.textContent = old; if (b === sel) hide(); }, 1300); };
    if (navigator.clipboard && isSecureContext) navigator.clipboard.writeText(t).then(done, function () { prompt('انسخ:', t); }); else prompt('انسخ:', t);
  }
  bar.addEventListener('click', function (e) {
    var a = e.target.dataset.a; if (a === 'cite') copy(cite + '، ' + url, e.target, 'نُسخ المرجع ✓'); else if (a === 'print') window.print();
  });
  function hide() { if (sel) { sel.remove(); sel = null; } }
  var tm; document.addEventListener('selectionchange', function () {
    clearTimeout(tm); tm = setTimeout(function () {
      var s = getSelection(), q = s && !s.isCollapsed && s.rangeCount ? s.toString().trim() : ''; if (q.length < 8) return hide();
      var r = s.getRangeAt(0), n = r.commonAncestorContainer; n = (n.nodeType === 1 ? n : n.parentNode).closest('.obody'); if (!n) return hide();
      var ap = n.dataset.ap === '1', c = r.getBoundingClientRect(); hide();
      sel = document.createElement('button'); sel.type = 'button'; sel.className = 'btn hk-sel'; sel.textContent = 'نسخ بالمرجع';
      sel.style.cssText = 'position:absolute;z-index:60;top:' + (c.bottom + scrollY + 8) + 'px;left:' + Math.max(8, Math.min(c.left + c.width / 2 - 60, document.documentElement.clientWidth - 140)) + 'px';
      sel.onmousedown = function (e) { e.preventDefault(); };
      sel.onclick = function () { copy('«' + q + '» (' + (ap ? bar.dataset.apcite : cite) + '، ' + url + ')', sel, 'نُسخ ✓'); };
      document.body.appendChild(sel);
    }, 250);
  });
})();
