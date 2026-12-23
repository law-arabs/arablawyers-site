// البحث في الأحكام والأوامر والتعاميم والمبادئ والمدونات ومشاريع الأنظمة (فهرس /ds/ من tools/docsearch.py)
// بالرقم أو بجزء منه، وبكلمات العنوان أو النص. التطبيع والتجذيع مطابقان لـ static/lsearch.js وtools/lawsearch.py.
(function () {
  var PREF = ['وبال', 'وكال', 'فبال', 'فال', 'وال', 'بال', 'كال', 'لل', 'ال'];
  var STOP = {}; 'في من على الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم رقم الرقم برقم وتاريخ تاريخ'.split(' ').forEach(function (w) { STOP[w] = 1; });
  function norm(s) {
    return (s || '').replace(/[ً-ْٰـ]/g, '').toLowerCase()
      .replace(/[أإآٱ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
      .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 1632); });
  }
  function stem(w) { for (var i = 0; i < PREF.length; i++) { var p = PREF[i]; if (w.indexOf(p) === 0 && w.length - p.length >= 2) return w.slice(p.length); } return w; }
  function toks(s) {
    var out = [];
    norm(s).split(/[^0-9a-zء-ي]+/).forEach(function (w) {
      if (!w || (w.length < 2 && !/^\d$/.test(w)) || STOP[w]) return; if (!/^\d+$/.test(w)) w = stem(w); if (w && !STOP[w]) out.push(w);
    });
    return out;
  }
  function key(w) { return [0, 1].map(function (i) { return ('000' + w.charCodeAt(i).toString(16)).slice(-4); }).join('-'); }
  function dec(s) { var o = [], p = 0; if (!s) return o; s.split(',').forEach(function (x) { p += parseInt(x, 36); o.push(p); }); return o; }
  var Mp, Np, Ap, Fp, SH = {}, RC = {};
  function meta() { if (!Mp) Mp = fetch('/ds/meta.json').then(function (r) { return r.json(); }); return Mp; }
  function nums() { if (!Np) Np = fetch('/ds/n.json').then(function (r) { return r.json(); }).then(function (a) { a.forEach(function (e) { e.d = e[0].replace(/\D+/g, ' ').trim(); e.r = e.d.split(' '); }); return a; }); return Np; }
  function ment() { if (!Ap) Ap = fetch('/ds/m.json').then(function (r) { return r.ok ? r.json() : []; }).catch(function () { return []; }); return Ap; }
  var FD = null;
  function facets() { if (!Fp) Fp = fetch('/ds/f.json').then(function (r) { return r.json(); }).then(function (d) { FD = d; return d; }); return Fp; }
  // تصفية النتائج: flt = {s: نوع، o: جهة، c: مدينة، l: نظام، v: 1|2، y1، y2}؛ وعدّ كل قيمة في النتائج (بعد بقية المرشحات)
  function refine(ids, flt, sort) {
    return facets().then(function (F) {
      function ok(i, skip) {
        var d = F.d[i]; if (!d) return false;
        if (skip !== 's' && flt.s != null && flt.s !== '' && d[0] !== +flt.s) return false;
        if (skip !== 'o' && flt.o != null && flt.o !== '' && d[2] !== +flt.o) return false;
        if (skip !== 'c' && flt.c != null && flt.c !== '' && d[3] !== +flt.c) return false;
        if (skip !== 'l' && flt.l != null && flt.l !== '' && d[5].indexOf(+flt.l) < 0) return false;
        if (skip !== 'v' && flt.v && d[4] !== +flt.v) return false;
        if (flt.y1 && d[1] < +flt.y1) return false;
        if (flt.y2 && d[1] > +flt.y2) return false;
        return true;
      }
      var out = ids.filter(function (i) { return ok(i); });
      if (sort === 'new') out.sort(function (a, b) { return a - b; });
      else if (sort === 'old') out.sort(function (a, b) { return b - a; });
      var cnt = { s: {}, o: {}, c: {}, l: {}, v: {} };
      ['s', 'o', 'c', 'l', 'v'].forEach(function (k) {
        ids.forEach(function (i) {
          if (!ok(i, k)) return; var d = F.d[i];
          var vals = k === 's' ? [d[0]] : k === 'o' ? [d[2]] : k === 'c' ? [d[3]] : k === 'v' ? [d[4]] : d[5];
          vals.forEach(function (v) { cnt[k][v] = (cnt[k][v] || 0) + 1; });
        });
      });
      return { ids: out, cnt: cnt, F: F };
    });
  }
  function shard(k) { if (!SH[k]) SH[k] = fetch('/ds/i/' + k + '.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }); return SH[k]; }
  function chunk(k) { if (!RC[k]) RC[k] = fetch('/ds/r/' + k + '.json').then(function (r) { return r.json(); }); return RC[k]; }

  // كلمة: ما يبدأ بها (مرتبًا بالتطابق التام ثم الأكثر ورودًا)؛ الناتج {id: درجة}
  function word(w) {
    return shard(key(w)).then(function (m) {
      var ks = []; for (var k in m) if (k.indexOf(w) === 0) ks.push(k);
      ks.sort(function (a, b) { return (a === w ? -1 : 0) - (b === w ? -1 : 0) || String(m[b]).length - String(m[a]).length; });
      var s = {};
      ks.slice(0, 30).forEach(function (k) {
        var v = m[k], all = typeof v === 'string' ? v : v[0], tt = typeof v === 'string' ? '' : v[1], ex = k === w ? 1 : 0;
        dec(all).forEach(function (i) { s[i] = Math.max(s[i] || 0, 1 + ex); });
        dec(tt).forEach(function (i) { s[i] = Math.max(s[i] || 0, 4 + ex); });
      });
      return s;
    });
  }
  // رقم: يطابق رقم المستند تمامًا، أو بدايته، أو جزءًا منه (4 أرقام فأكثر)؛ والسنة الهجرية من فهرس الكلمات
  function number(d) {
    return Promise.all([nums(), d.length === 4 ? shard(key(d)) : Promise.resolve({}), d.length >= 4 ? ment() : Promise.resolve([])]).then(function (r) {
      var s = {}, sub = d.length >= 4;
      r[0].forEach(function (e) {
        var sc = 0;
        if (e.r.indexOf(d) > -1) sc = e.r.length === 1 ? 100 : 80;
        else if (sub) { var j = e.d.indexOf(d); if (j > -1) sc = (j === 0 || e.d.charAt(j - 1) === ' ') ? 40 : 20; }
        if (sc) dec(e[1]).forEach(function (i) { s[i] = Math.max(s[i] || 0, sc); });
      });
      // رقم ورد في نص المستند (رقم الدعوى في المنطوق، رقم قرار محال إليه)
      r[2].forEach(function (e) { var j = e[0].indexOf(d), sc = e[0] === d ? 60 : (j === 0 ? 30 : (j > 0 && d.length >= 5 ? 12 : 0)); if (sc) dec(e[1]).forEach(function (i) { s[i] = Math.max(s[i] || 0, sc); }); });
      if (r[1][d]) { var v = r[1][d]; dec(typeof v === 'string' ? v : v[0]).forEach(function (i) { s[i] = Math.max(s[i] || 0, 2); }); }
      return s;
    });
  }
  function search(q) {
    var neg = []; q = q.replace(/(^|\s)[-–]\s*(\S+)/g, function (m, a, w) { neg = neg.concat(toks(w)); return ' '; });
    return search0(q).then(function (R) {
      if (!neg.length || !R.ids.length) return R;
      return Promise.all(neg.map(function (w) { return /^\d+$/.test(w) ? number(w) : word(w); })).then(function (ns) {
        R.ids = R.ids.filter(function (i) { return !ns.some(function (s) { return s[i]; }); }); R.neg = neg; return R;
      });
    });
  }
  function search0(q) {
    var ts = toks(q);
    if (!ts.length) return Promise.resolve({ ids: [], sc: {}, ts: ts });
    return Promise.all(ts.map(function (w) { return /^\d+$/.test(w) ? number(w) : word(w); })).then(function (sets) {
      var order = sets.slice().sort(function (a, b) { return Object.keys(a).length - Object.keys(b).length; });
      var ids = Object.keys(order[0]).filter(function (i) { return order.every(function (s) { return s[i]; }); }), partial = false;
      if (!ids.length && sets.length > 1) {
        var c = {}; sets.forEach(function (s) { for (var i in s) c[i] = (c[i] || 0) + 1; });
        ids = Object.keys(c).filter(function (i) { return c[i] >= sets.length - 1; }); partial = ids.length > 0;
      }
      var sc = {};
      ids.forEach(function (i) { var t = 0; sets.forEach(function (s) { t += s[i] || 0; }); sc[i] = t; });
      // رقم بصيغة الرمز كاملًا (IR-2021-139 أو 3922/440201): تطابقه التام أولًا
      var full = (norm(q).toUpperCase().match(/[A-Z0-9]+(?:[-\/][A-Z0-9]+)+/g) || []);
      if (full.length) return nums().then(function (N) {
        N.forEach(function (e) { if (full.indexOf(e[0].toUpperCase()) > -1) dec(e[1]).forEach(function (i) { if (sc[i] !== undefined) sc[i] += 300; }); });
        ids = ids.map(Number).sort(function (a, b) { return sc[b] - sc[a] || a - b; });
        return { ids: ids, sc: sc, ts: ts, partial: partial };
      });
      ids = ids.map(Number).sort(function (a, b) { return sc[b] - sc[a] || a - b; });
      return { ids: ids, sc: sc, ts: ts, partial: partial };
    });
  }
  // ترتيب بالعبارة: يُقرأ نص أول النتائج، ويُقدَّم ما وردت فيه كلمات البحث متصلة بترتيبها (وبين علامتي تنصيص: لا يُعرض غيره)
  function wseq(t) {
    return norm(t).split(/[^0-9a-z\u0621-\u064A]+/).filter(function (w) { return w && !STOP[w]; }).map(function (w) { return /^\d+$/.test(w) ? w : stem(w.indexOf('اال') === 0 ? 'الا' + w.slice(3) : w); });
  }
  function runOf(text, ts) {
    var w = wseq(text), best = 0;
    for (var j = 0; j < w.length; j++) {
      var r = 0;
      while (r < ts.length && w[j + r] && (/^\d+$/.test(ts[r]) ? w[j + r] === ts[r] : w[j + r].indexOf(ts[r]) === 0)) r++;
      if (r > best) { best = r; if (r === ts.length) break; }
    }
    return best;
  }
  function phrase(q) {
    var quoted = /^\s*["«“][^"»”]+["»”]/.test(q);
    return search(q.replace(/["«»“”]/g, ' ')).then(function (R) {
      if (R.ts.length < 2 || !R.ids.length) return R;
      var top = R.ids.slice(0, quoted ? 150 : 60);
      return rows(top).then(function (rs) {
        var b = {};
        rs.forEach(function (x, k) { var r = runOf((x.title || '') + ' ' + (x.text || x.snip || ''), R.ts); b[top[k]] = r === R.ts.length ? 1000 : (r >= 2 ? r * 20 : 0); });
        top.sort(function (a, c) { return b[c] - b[a] || R.sc[c] - R.sc[a] || a - c; });
        var hit = top.filter(function (i) { return b[i] >= 1000; });
        R.exact = hit.length;
        if (quoted) R.ids = hit;
        else { var seen = {}; top.forEach(function (i) { seen[i] = 1; }); R.ids = top.concat(R.ids.filter(function (i) { return !seen[i]; })); }
        return R;
      });
    });
  }
  function rows(ids) {
    return meta().then(function (M) {
      var need = {}; ids.forEach(function (i) { need[Math.floor(i / M.chunk)] = 1; });
      return Promise.all(Object.keys(need).map(function (k) { return chunk(k).then(function (c) { return [k, c]; }); })).then(function (all) {
        var C = {}; all.forEach(function (x) { C[x[0]] = x[1]; });
        var FF = Fp && FD;
        var out = ids.map(function (i) { var r = C[Math.floor(i / M.chunk)][i % M.chunk]; return { type: (FF && FD.s[(FD.d[i] || [])[0]]) || M.types[r[0]], k: r[0], title: r[1], sub: r[2], snip: r[3], url: r[4], ext: r[5], url2: r[6], tp: r[7] }; });
        // نص صفحة PDF للمقتطف
        return Promise.all(out.map(function (x) { return x.tp ? fetch(x.tp).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) { x.text = t; }).catch(function () {}) : null; })).then(function () { return out; });
      });
    });
  }
  function esc(s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function mark(s, ts) {
    var t = esc(s); if (!ts.length) return t;
    return t.replace(/[ء-يً-ْـ]+|[0-9٠-٩]+/g, function (w) {
      var n = norm(w), isd = /^\d+$/.test(n);
      if (!isd) n = stem(n);
      return ts.some(function (x) { return isd ? (/^\d+$/.test(x) && (n === x || (x.length >= 4 && n.indexOf(x) > -1))) : (!/^\d+$/.test(x) && n.indexOf(x) === 0); }) ? '<mark>' + w + '</mark>' : w;
    });
  }
  function around(t, ts, len) {
    t = t.replace(/\s+/g, ' '); var parts = t.split(/(\s+)/), pos = 0, acc = 0;
    if (ts.length > 1) { // موضع العبارة متصلة إن وُجدت
      var ws = [], offs = [], a2 = 0;
      parts.forEach(function (p) { if (p.trim()) { var n = norm(p).replace(/[^0-9a-z\u0621-\u064A]+/g, ''); if (n && !STOP[n]) { ws.push(/^\d+$/.test(n) ? n : stem(n.indexOf('اال') === 0 ? 'الا' + n.slice(3) : n)); offs.push(a2); } } a2 += p.length; });
      for (var j = 0; j < ws.length; j++) { var r = 0; while (r < ts.length && ws[j + r] && ws[j + r].indexOf(ts[r]) === 0) r++; if (r === ts.length) { var st0 = Math.max(0, offs[j] - 60); return (st0 > 0 ? '… ' : '') + t.slice(st0, st0 + len) + (st0 + len < t.length ? ' …' : ''); } }
    }
    for (var i = 0; i < parts.length; i++) {
      var n = norm(parts[i]), d = /^\d+$/.test(n); if (!d) n = stem(n);
      if (n && ts.some(function (x) { return /^\d+$/.test(x) ? n.indexOf(x) > -1 : n.indexOf(x) === 0 || n.replace(/ال/g, 'لا').indexOf(x) === 0 || stem(n.replace(/^اال/, 'الا')).indexOf(x) === 0; })) { pos = acc; break; }
      acc += parts[i].length;
    }
    var st = Math.max(0, pos - 80); if (st > 0) { var sp = t.indexOf(' ', st); if (sp > -1 && sp - st < 20) st = sp + 1; }
    return (st > 0 ? '… ' : '') + t.slice(st, st + len) + (st + len < t.length ? ' …' : '');
  }
  // صف نتيجة بصيغة صفحة البحث
  function row(x, ts) {
    if (x.text) x.snip = around(x.text, ts, 260);
    var tgt = x.ext ? ' target="_blank" rel="noopener nofollow"' : '';
    return '<div class="sr dsr"><a href="' + esc(x.url) + '"' + tgt + '><span class="sr-h"><b>' + esc(x.type) + '</b> · ' + mark(x.sub, ts) + '</span><span class="sr-t"><strong>' + mark(x.title, ts) + '</strong>' + (x.snip ? ' — ' + mark(x.snip, ts) : '') + (x.ext ? ' ↗' : '') + '</span></a>' +
      (x.url2 ? '<a class="dsr2" href="' + esc(x.url2) + '">المادة التي استند إليها وأحكامها في الموقع ←</a>' : '') + '</div>';
  }
  // «هل تقصد»: لكل كلمة لا تبدأ بها كلمة في الفهرس، أقرب كلمة بفرق حرف واحد (حذف أو إضافة أو إبدال أو تبديل متجاورين)، والأكثر ورودًا
  function ed1(a, b) {
    if (Math.abs(a.length - b.length) > 1 || a === b) return false;
    var i = 0; while (i < a.length && a[i] === b[i]) i++;
    if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
    return a.length > b.length ? a.slice(i + 1) === b.slice(i) : a.slice(i) === b.slice(i + 1);
  }
  function suggest(q) {
    var raw = q.replace(/["«»“”]/g, ' ').split(/\s+/).filter(Boolean), changed = false;
    return Promise.all(raw.map(function (w) {
      if (/^[-–]/.test(w)) return Promise.resolve(w);
      var n = norm(w).replace(/[^0-9a-z\u0621-\u064A]/g, ''), st = stem(n);
      if (st.length < 3 || /^\d+$/.test(st) || STOP[n]) return Promise.resolve(w);
      var keys = [key(st)]; if (st.length > 2) keys.push(key(st.charAt(1) + st.charAt(0) + st.slice(2)));
      return Promise.all(keys.map(shard)).then(function (ms) {
        for (var k in ms[0]) if (k.indexOf(st) === 0) return w;
        var best = null, bl = 0;
        ms.forEach(function (m) { for (var k in m) { var c = String(typeof m[k] === 'string' ? m[k] : m[k][0]).length; if (c > bl && ed1(st, k)) { best = k; bl = c; } } });
        if (!best) return w;
        changed = true; var pre = n.slice(0, n.length - st.length);
        return pre + best;
      });
    })).then(function (ws) { return changed ? ws.join(' ') : null; });
  }
  window.DocSearch = { suggest: suggest, search: phrase, rawSearch: search, refine: refine, facets: facets, rows: rows, row: row, mark: mark, esc: esc, toks: toks, meta: meta };
})();
