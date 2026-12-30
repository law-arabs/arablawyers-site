// البحث في الأنظمة: أسماء الأنظمة ونصوص المواد، مع اقتراحات فورية.
// التطبيع والتجذيع مطابقان لـ tools/lawsearch.py؛ أي تعديل يُجرى في الموضعين.
(function () {
  var PREF = ['وبال', 'وكال', 'فبال', 'فال', 'وال', 'بال', 'كال', 'لل', 'ال'];
  var STOP = {}; 'في من علي الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم'.split(' ').forEach(function (w) { STOP[w] = 1; });
  var KIND = { 'أساسي': 'نظام أساسي', 'نظام': 'نظام', 'لائحة': 'لائحة', 'تنظيم': 'تنظيم' };

  function norm(s) {
    return (s || '').replace(/[ً-ْٰـ]/g, '').toLowerCase()
      .replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
      .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 1632); });
  }
  function stem(w) { for (var i = 0; i < PREF.length; i++) { var p = PREF[i]; if (w.indexOf(p) === 0 && w.length - p.length >= 2) return w.slice(p.length); } return w; }
  function toks(s) {
    var out = [];
    norm(s).split(/[^0-9a-zء-ي]+/).forEach(function (w) {
      if (w.length < 2 || STOP[w]) return; w = stem(w); if (w.length >= 2 && !STOP[w]) out.push(w);
    });
    return out;
  }
  function key(w) { return [0, 1].map(function (i) { return ('000' + w.charCodeAt(i).toString(16)).slice(-4); }).join('-'); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function url(L, a) { return '/saudi-laws/' + encodeURIComponent(L[0]) + (a ? '#' + a : ''); }

  // حالة السريان (الحقل السادس): الملغى والنسخة المكررة يتأخران في الترتيب، ويظهر وسمهما
  function old(L) { return L[5] && /^(ملغى|نسخة|تحقق)$/.test(L[5].st); }
  function badge(L) {
    var s = L[5] || {}, t = s.st === 'ملغى' ? 'غير سارٍ' : s.st === 'لم ينفذ بعد' ? 'مؤجل النفاذ' : s.st === 'تحقق' ? (s.by ? 'صدر أحدث منه' : 'تحقق من سريانه') : s.part ? 'سارٍ جزئيًا' : s.st === 'ساري' && s.by ? 'صدر بديله' : '';
    return t ? ' <i class="vt">' + t + '</i>' : '';
  }

  var M = null, Mp = null, SH = {}, TX = {};
  function meta() {
    if (!Mp) Mp = fetch('/ls/meta.json').then(function (r) { return r.json(); }).then(function (d) {
      M = d; d.laws.forEach(function (L) { L.nt = norm(L[1]); L.tk = toks(L[1]); }); return d;
    });
    return Mp;
  }
  function shard(k) {
    if (!SH[k]) SH[k] = fetch('/ls/i/' + k + '.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; });
    return SH[k];
  }
  function text(li) {
    if (!TX[li]) TX[li] = fetch('/ls/t/' + li + '.json').then(function (r) { return r.json(); });
    return TX[li];
  }
  function dec(s) { var o = [], p = 0; s.split(',').forEach(function (x) { p += parseInt(x, 36); o.push(p); }); return o; }
  function lawOf(id) { var a = M.laws, lo = 0, hi = a.length - 1; while (lo < hi) { var m = (lo + hi + 1) >> 1; if (a[m][3] <= id) lo = m; else hi = m - 1; } return lo; }

  // كلمات تبدأ بالمقطع (للكلمة الأخيرة أثناء الكتابة) مرتبة بعدد المواد
  function expand(w, exact) {
    if (w.length < 2) return Promise.resolve([]);
    return shard(key(w)).then(function (m) {
      if (exact) return m[w] ? [[w, m[w]]] : [];
      var r = [];
      for (var k in m) if (k.indexOf(w) === 0) r.push([k, m[k]]);
      r.sort(function (a, b) { return (a[0] === w ? -1 : 0) - (b[0] === w ? -1 : 0) || b[1].length - a[1].length; });
      return r.slice(0, 30);
    });
  }

  // مصطلحات الممارسين (/ls/k.json): «فصل تعسفي» ← المادة 77 من نظام العمل وإن لم يرد فيها اللفظ. الأطول أولًا، وما بدأ بـ= كلمة كاملة وحدها.
  var Kp = null;
  function concepts(q) {
    if (!Kp) Kp = fetch('/ls/k.json').then(function (r) { return r.ok ? r.json() : []; }).catch(function () { return []; }).then(function (d) {
      var l = []; d.forEach(function (e) { e[0].forEach(function (k) { l.push([k.charAt(0) === '=' ? ' ' + k.slice(1) + ' ' : k, e[1]]); }); });
      return l.sort(function (a, b) { return b[0].length - a[0].length; });
    });
    return Kp.then(function (l) {
      var f = ' ' + norm(q).split(/[^0-9a-zء-ي]+/).filter(Boolean).join(' ') + ' ', out = [];
      l.forEach(function (e) { if (f.indexOf(e[0]) > -1) { if (out.indexOf(e[1]) < 0) out.push(e[1]); f = f.split(e[0]).join(' '); } });
      return out;
    });
  }

  // إعادة ترتيب أول النتائج بحسب ورود العبارة متصلة في نص المادة
  function rerank(ids, ts) {
    if (ts.length < 2 || !ids.length) return Promise.resolve(ids);
    var top = ids.slice(0, 120), laws = [];
    top.forEach(function (i) { var l = lawOf(i); if (laws.indexOf(l) < 0) laws.push(l); });
    top = top.filter(function (i) { return laws.indexOf(lawOf(i)) < 10; });
    return Promise.all(laws.slice(0, 10).map(function (l) { return text(l).then(function (t) { return [l, t]; }); })).then(function (all) {
      var T = {}; all.forEach(function (x) { T[x[0]] = x[1]; });
      var b = {};
      top.forEach(function (i, k) {
        var l = lawOf(i), t = T[l][i - M.laws[l][3]], w = toksAll(t[1] + ' ' + t[2]), best = 0;
        for (var j = 0; j < w.length; j++) {
          var run = 0;
          while (run < ts.length && w[j + run] && w[j + run].indexOf(ts[run]) === 0) run++;
          if (run > best) best = run;
        }
        b[i] = (best >= 2 ? best * 3 : 0) - k / 1000;
      });
      top.sort(function (x, y) { return b[y] - b[x]; });
      var seen = {}; top.forEach(function (i) { seen[i] = 1; });
      return top.concat(ids.filter(function (i) { return !seen[i]; }));
    });
  }
  function toksAll(s) { return norm(s).split(/[^0-9a-z\u0621-\u064A]+/).filter(function (w) { return w.length > 1 && !STOP[w]; }).map(stem); }

  // بحث كامل: كل كلمة تطابق أولها (عقد ← عقده، عقدها)، والنتيجة ما احتوى الكلمات كلها
  function search(q) {
    var neg = []; q = q.replace(/(^|\s)[-–]\s*(\S+)/g, function (m, a, w) { neg = neg.concat(toks(w)); return ' '; }).replace(/["«»“”]/g, ' ');
    return Promise.all([search0(q), concepts(q)]).then(function (z) {
      var R = z[0], c = z[1];
      if (c.length) { R.con = c.length; R.ids = c.concat(R.ids.filter(function (i) { return c.indexOf(i) < 0; })); }
      if (!neg.length || !R.ids.length) return R;
      return Promise.all(neg.map(function (w) { return expand(w, false); })).then(function (ls) {
        var bad = {}; ls.forEach(function (l) { l.forEach(function (e) { dec(e[1]).forEach(function (i) { bad[i] = 1; }); }); });
        R.ids = R.ids.filter(function (i) { return !bad[i]; }); if (R.con) R.con = c.filter(function (i) { return !bad[i]; }).length; return R;
      });
    });
  }
  function search0(q) {
    var ts = toks(q), nd = ts.filter(function (w) { return !/^\d+$/.test(w); });
    if (nd.length && nd.length < ts.length && /(نظام|لائحه|لائحة|تنظيم|قواعد)/.test(q)) ts = nd;
    return meta().then(function () {
      if (!ts.length) return { ids: [], ts: ts, words: [] };
      return Promise.all(ts.map(function (w) { return expand(w, false); })).then(function (lists) {
        var sets = lists.map(function (l) { var s = {}; l.forEach(function (e) { dec(e[1]).forEach(function (i) { s[i] = 1; }); }); return s; });
        var exact = lists.map(function (l, k) { var s = {}; l.forEach(function (e) { if (e[0] === ts[k]) dec(e[1]).forEach(function (i) { s[i] = 1; }); }); return s; });
        var words = [].concat.apply([], lists.map(function (l) { return l.map(function (e) { return e[0]; }); }));
        var order = sets.slice().sort(function (a, b) { return Object.keys(a).length - Object.keys(b).length; });
        var ids = Object.keys(order[0] || {}).map(Number).filter(function (i) { return order.every(function (s) { return s[i]; }); });
        var partial = false;
        if (!ids.length && sets.length > 1) {
          // لا مادة تجمع الكلمات كلها: ما جمع أكثرها (كلها إلا واحدة)
          var cnt = {}; sets.forEach(function (s) { for (var i in s) cnt[i] = (cnt[i] || 0) + 1; });
          ids = Object.keys(cnt).filter(function (i) { return cnt[i] >= sets.length - 1; }).map(Number); partial = ids.length > 0;
        }
        // الترتيب: تطابق الكلمة بلفظها، ثم كثرة مواد النظام المطابقة (النظام الأقرب للموضوع)، ثم تطابق اسم النظام، ثم الأنظمة قبل اللوائح
        var per = {}; ids.forEach(function (i) { var l = lawOf(i); per[l] = (per[l] || 0) + 1; });
        var tm = {}, sc = {};
        ids.forEach(function (i) {
          var li = lawOf(i), L = M.laws[li];
          if (tm[li] === undefined) tm[li] = ts.filter(function (w) { return L.tk.some(function (x) { return x.indexOf(w) === 0; }); }).length;
          sc[i] = 2 * exact.filter(function (s) { return s[i]; }).length + Math.log(1 + per[li]) / Math.LN2 + 3 * tm[li] + (L[2] === 'لائحة' ? 0 : 0.7) + Math.min(L[4], 400) / 400 - (old(L) ? 3 : 0);
        });
        ids.sort(function (a, b) { return sc[b] - sc[a] || a - b; });
        return rerank(ids, ts).then(function (ids) { return { ids: ids, ts: ts, words: words, partial: partial }; });
      });
    });
  }

  // أسماء الأنظمة المطابقة
  function laws(q) {
    q = q.replace(/[0-9٠-٩]+/g, ' ');
    var ts = toks(q), qn = norm(q).replace(/\s+/g, ' ').trim();
    return meta().then(function () {
      if (qn.length < 2) return [];
      var r = [];
      M.laws.forEach(function (L, i) {
        var hit = L.nt.indexOf(qn) > -1 ? 3 : (ts.length && ts.every(function (w) { return L.tk.some(function (x) { return x.indexOf(w) === 0; }); }) ? 1 : 0);
        if (!hit) return;
        // الأولوية: تطابق العبارة، ثم ما يبدأ اسمه بها، ثم الأنظمة الكبرى (عدد المواد)، ثم الاسم الأقصر
        r.push([hit * 10 + (L.nt.indexOf(qn) === 0 ? 2 : 0) + (L[2] === 'لائحة' ? 0 : 1) + Math.min(L[4], 300) / 100 - L[1].length / 200 - (old(L) ? 8 : 0), i]);
      });
      r.sort(function (a, b) { return b[0] - a[0]; });
      return r.slice(0, 8).map(function (x) { return x[1]; });
    });
  }

  // «نظام العمل 77» أو «المادة 77 من نظام العمل» ← انتقال مباشر للمادة
  function direct(q) {
    var m = norm(q).match(/(\d{1,3})/);
    if (!m) return Promise.resolve(null);
    var rest = q.replace(/[0-9٠-٩]+/g, ' ').replace(/(^|\s)(الماده|المادة|ماده|مادة|م|رقم|من)(?=\s|$)/g, ' ');
    return laws(rest).then(function (ls) {
      if (!ls.length || !toks(rest).length) return null;
      var a = 'a' + m[1];
      for (var k = 0; k < Math.min(ls.length, 4); k++) {
        var L = M.laws[ls[k]];
        for (var i = L[3]; i < L[3] + L[4]; i++) if (M.a[i] === a) return { L: L, a: a, n: m[1] };
      }
      return null;
    });
  }

  function mark(s, words) {
    var t = esc(s);
    if (!words.length) return t;
    // يُظلّل كل كلمة في النص يطابق تطبيعُها إحدى كلمات البحث
    return t.replace(/[ء-يً-ْـ]+|[0-9a-zA-Z]+/g, function (w) {
      var n = stem(norm(w));
      return words.some(function (x) { return n.indexOf(x) === 0; }) ? '<mark>' + w + '</mark>' : w;
    });
  }
  function snip(s, words, len) {
    len = len || 170;
    var parts = s.split(/(\s+)/), pos = -1, acc = 0;
    for (var i = 0; i < parts.length; i++) { var n = stem(norm(parts[i])); if (n && words.some(function (x) { return n.indexOf(x) === 0; })) { pos = acc; break; } acc += parts[i].length; }
    var st = Math.max(0, (pos < 0 ? 0 : pos) - 60);
    if (st > 0) { var sp = s.indexOf(' ', st); if (sp > -1 && sp - st < 20) st = sp + 1; }
    var out = s.slice(st, st + len);
    return (st > 0 ? '… ' : '') + mark(out, words) + (st + len < s.length ? ' …' : '');
  }
  function rows(ids, words) {
    var need = {}; ids.forEach(function (i) { need[lawOf(i)] = 1; });
    return Promise.all(Object.keys(need).map(function (li) { return text(li).then(function (t) { return [li, t]; }); })).then(function (all) {
      var T = {}; all.forEach(function (x) { T[x[0]] = x[1]; });
      return ids.map(function (i) { var li = lawOf(i), L = M.laws[li], t = T[li][i - L[3]]; return { L: L, a: M.a[i], lab: t[0], title: t[1], body: t[2] }; });
    });
  }

  // سؤال أو طلب، لا كلمات بحث: يُعرض معه المساعد النظامي. ويُنقل النص بعد علامة # فلا يبلغ خادمًا قبل أن يراجعه صاحبه
  function asks(q) {
    var w = q.trim().split(/\s+/);
    return document.body.hasAttribute('data-ask') && !/["«“]/.test(q) && (w.length > 5 || (w.length > 2 && /[؟?]|^(?:هل|ما|ماذا|متى|كيف|كم|من|لماذا|ليش|وش|ايش|إيش|شنو|اريد|أريد|ابغى|أبغى|ابي|أبي|اكتب|أعد|أعدّ|اعد|جهز|جهّز|صغ|صُغ)\s/.test(q.trim())));
  }
  function askUrl(q) { return '/assistant#q=' + encodeURIComponent(q.trim()); }
  window.LawSearch = { asks: asks, askUrl: askUrl, meta: meta, search: search, lawOf: function (i) { return lawOf(i); }, expand: expand, laws: laws, direct: direct, rows: rows, snip: snip, mark: mark, esc: esc, url: url, toks: toks, KIND: KIND, badge: badge };

  // ---------- الاقتراحات الفورية: لكل حقل يحمل data-ls ----------
  function attach(inp) {
    var box = document.createElement('div'); box.className = 'lsug'; box.hidden = true; box.setAttribute('role', 'listbox');
    var wrap = inp.closest('form') || inp.parentNode; wrap.classList.add('lsw'); wrap.appendChild(box);
    inp.setAttribute('autocomplete', 'off'); inp.setAttribute('aria-autocomplete', 'list');
    var seq = 0, timer, sel = -1;
    function items() { return [].slice.call(box.querySelectorAll('a')); }
    function hl(i) { var it = items(); sel = (i + it.length) % it.length; it.forEach(function (a, k) { a.classList.toggle('on', k === sel); }); }
    function close() { box.hidden = true; sel = -1; }
    function render() {
      var q = inp.value.trim(), my = ++seq;
      if (norm(q).length < 2 && !/[0-9٠-٩]/.test(q)) { close(); return; }
      var ts = toks(q), last = ts[ts.length - 1] || '';
      Promise.all([direct(q), laws(q), search(q), expand(last, false)]).then(function (r) {
        if (my !== seq) return;
        var d = r[0], ls = r[1], res = r[2], comp = r[3], h = '';
        if (d) h += '<div class="lsg"><b>انتقال مباشر</b><a href="' + url(d.L, d.a) + '"><span class="lk">§</span><span>المادة (' + esc(d.n) + ') من ' + esc(d.L[1]) + '</span></a></div>';
        if (ls.length) h += '<div class="lsg"><b>الأنظمة واللوائح</b>' + ls.slice(0, 5).map(function (i) { var L = M.laws[i]; return '<a href="' + url(L) + '"><span class="lk">' + esc(KIND[L[2]] || L[2]) + '</span><span>' + mark(L[1], ts) + badge(L) + '</span><small>' + L[4] + ' مادة</small></a>'; }).join('') + '</div>';
        var hasExact = comp.some(function (e) { return e[0] === last; }), cw = hasExact || /\s$/.test(inp.value) ? [] : comp.map(function (e) { return e[0]; }).filter(function (w) { return w !== last; }).slice(0, 5);
        if (cw.length && ts.length) { var base = q.replace(/\S+$/, ''), lw = norm((q.match(/\S+$/) || [''])[0]), pf = ''; PREF.some(function (p) { if (lw.indexOf(p) === 0 && lw.length - p.length >= 1) { pf = p; return true; } }); base += pf; h += '<div class="lsg lcw"><b>أكمل الكلمة</b><div>' + cw.map(function (w) { return '<a href="#" data-w="' + esc(base + w) + '">' + esc(base + w) + '</a>'; }).join('') + '</div></div>'; }
        var top = res.ids.slice(0, 5);
        var DS = window.DocSearch, dq = DS ? DS.search(q).then(function (dr) { return DS.rows(dr.ids.slice(0, 4)).then(function (x) { return [dr, x]; }); }).catch(function () { return null; }) : Promise.resolve(null);
        Promise.all([rows(top, res.ts), dq]).then(function (rr) {
          var rs = rr[0], dd = rr[1];
          if (my !== seq) return;
          var hd = dd && dd[1].length ? '<div class="lsg"><b>الأحكام والأوامر والتعاميم</b>' + dd[1].map(function (x) { return '<a href="' + esc(x.url) + '"' + (x.ext ? ' target="_blank" rel="noopener nofollow"' : '') + '><span class="lk">' + esc(x.type) + '</span><span><em>' + DS.mark(x.title, dd[0].ts) + '</em>' + DS.mark(x.sub, dd[0].ts) + '</span></a>'; }).join('') + '</div>' : '';
          var dall = dd && dd[0].ids.length > 4 ? '<a class="lall" href="/search?q=' + encodeURIComponent(q) + '">كل الأحكام والأوامر المطابقة (' + dd[0].ids.length.toLocaleString('ar') + ') ←</a>' : '';
          var ha = rs.length ? '<div class="lsg"><b>في نصوص المواد</b>' + rs.map(function (x) { return '<a href="' + url(x.L, x.a) + '"><span class="lk">' + (/^\d/.test(x.lab) ? 'م ' + esc(x.lab) : '§') + '</span><span><em>' + esc(x.L[1]) + badge(x.L) + '</em>' + snip(x.body, res.ts, 110) + '</span></a>'; }).join('') + '</div>' : '';
          var all = '<a class="lall" href="/search?q=' + encodeURIComponent(q) + '">عرض كل النتائج' + (res.ids.length ? ' (' + res.ids.length.toLocaleString('ar') + ' مادة)' : '') + ' ←</a>';
          var numq = /[0-9٠-٩]{4,}/.test(q);
          var ai = asks(q) ? '<div class="lsg"><b>المساعد النظامي</b><a href="' + askUrl(q) + '"><span class="lk">ذكاء اصطناعي</span><span><em>اسأل المساعد هذا السؤال</em>جواب من نصوص الأنظمة والأحكام بروابطها</span></a></div>' : '';
          box.innerHTML = ai + (numq ? hd + dall + h + ha : h + ha + hd) + (h || ha ? all : (hd ? (numq ? '' : dall) : ai ? '' : '<p class="lnone">لا نتائج. جرّب كلمة أقصر أو مرادفًا، أو رقم الحكم أو القرار.</p>'));
          box.hidden = false; sel = -1;
        });
      });
    }
    inp.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(render, 160); });
    inp.addEventListener('focus', function () { meta(); if (inp.value.trim()) render(); });
    inp.addEventListener('keydown', function (e) {
      if (box.hidden) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); hl(sel + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); hl(sel - 1); }
      else if (e.key === 'Escape') close();
      else if (e.key === 'Enter' && sel > -1) { e.preventDefault(); items()[sel].click(); }
    });
    box.addEventListener('mousedown', function (e) { e.preventDefault(); });
    box.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-w]'); if (!a) return;
      e.preventDefault(); inp.value = a.dataset.w + ' '; inp.focus(); render();
    });
    inp.addEventListener('blur', function () { setTimeout(close, 120); });
  }
  [].forEach.call(document.querySelectorAll('input[data-ls]'), attach);
})();
