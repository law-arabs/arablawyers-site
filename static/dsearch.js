// البحث في الأحكام والأوامر والتعاميم والمبادئ والمدونات ومشاريع الأنظمة (فهرس /ds/ من tools/docsearch.py)
// بالرقم أو بجزء منه، وبكلمات العنوان أو النص. التطبيع والتجذيع مطابقان لـ static/lsearch.js وtools/lawsearch.py.
(function () {
  var PREF = ['وبال', 'وكال', 'فبال', 'فال', 'وال', 'بال', 'كال', 'لل', 'ال'];
  var STOP = {}; 'في من علي الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم رقم الرقم برقم وتاريخ تاريخ'.split(' ').forEach(function (w) { STOP[w] = 1; });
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
  // ---------- البحث المتقارب (/ds/w/ من wbuild): يُقدَّم المستند الذي اجتمعت الكلمات في فقرة منه أو فقرتين متجاورتين ----------
  var Wp, WS = {}, VL = {};
  'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'.split('').forEach(function (c, i) { VL[c] = i; });
  function unv(s) { var o = [], p = 0, d = 0, sh = 0; for (var i = 0; i < s.length; i++) { var v = VL[s[i]]; d += (v & 31) << sh; if (v & 32) sh += 5; else { p += d; o.push(p); d = 0; sh = 0; } } return o; }
  function wmeta() {
    if (!Wp) Wp = fetch('/ds/w/meta.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (M) {
      var st = [], u = 0, d = 0, sh = 0;
      for (var i = 0; i < M.c.length; i++) { var v = VL[M.c[i]]; d += (v & 31) << sh; if (v & 32) sh += 5; else { st.push(u); u += d; d = 0; sh = 0; } }
      M.st = st; M.sp = {}; M.split.forEach(function (k) { M.sp[k] = 1; }); M.sk = {}; M.skip.forEach(function (w) { M.sk[w] = 1; });
      FX = M.fix || {}; M.lo = {}; unv(M.low || '').forEach(function (i) { M.lo[i] = 1; });
      M.nk = {}; (M.not || []).forEach(function (x) { M.nk[x] = 1; }); M.fm = {}; M.fam.forEach(function (f) { f.forEach(function (w) { M.fm[w] = f; }); });
      return M;
    }).catch(function () { Wp = null; return null; });
    return Wp;
  }
  function wshard(M, w) {
    var k = w.slice(0, M.sp[w.slice(0, 2)] ? 3 : 2).split('').map(function (c) { return ('000' + c.charCodeAt(0).toString(16)).slice(-4); }).join('-');
    if (!WS[k]) WS[k] = fetch('/ds/w/' + k + '.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; });
    return WS[k];
  }
  // لواحق تتصل بالكلمة ولا تغيّر أصلها: عقد ← عقده، عقدها، عقدين. فلا تُطابق «شرط» «شرطي»، ولا «عقد» «عقديه»
  var SUF = {}; ' ه ها هم هما نا ا ين ان ون ات اته اتها اتهم تين تان'.split(' ').forEach(function (x) { SUF[x] = 1; });
  var SH = {}; ' ها هم هما نا ين ان ون ات اته اتها اتهم'.split(' ').forEach(function (x) { SH[x] = 1; }); // ما آخره هاء أو تاء: لا ألف بعدها، فلا تُطابق «بينة» «بينها»
  var TA = {}; 'ه ته تها تهم تهما تي تين تان ات اته اتها اتهم'.split(' ').forEach(function (x) { TA[x] = 1; });
  // صيغ كلمة: [أصل، لواحق مقبولة]
  function bases(w) {
    var o = [[w, /ه$/.test(w) ? SH : SUF]];
    if (w.length > 3 && /ه$/.test(w)) o.push([w.slice(0, -1), TA]);
    else if (w.length > 4 && /ات$/.test(w)) o.push([w.slice(0, -2), TA]);
    else if (w.length > 5 && /(ين|ون)$/.test(w)) o.push([w.slice(0, -2), SUF]);
    return o;
  }
  function has(m, bs) { for (var k in m) for (var j = 0; j < bs.length; j++) if (k.indexOf(bs[j][0]) === 0 && bs[j][1][k.slice(bs[j][0].length)]) return true; return false; }
  // كلمة ← {u: {فقرة: وزن}، t: {مستند: 1}، n: عدد الفقرات، keys: {الصيغة: وزنها}}
  function forms(M, w) {
    // ما اتصل به حرف جر أو عطف ولم يرد بصورته يُبحث بما بعده (برسائل ← رسائل)
    function pick(x) {
      return wshard(M, x).then(function (m) {
        // كاف التشبيه (كإقرار ← إقرار) لا تُحذف في الفهرس، فتُحذف هنا متى كان ما بعدها أكثر ورودًا
        if (x[0] === 'ك' && x.length > 4) return wshard(M, x.slice(1)).then(function (m3) { var l = function (v) { return v ? (typeof v === 'string' ? v : v[0]).length : 0; }; return l(m3[x.slice(1)]) > 3 * l(m[x]) ? x.slice(1) : x; });
        if (m[x] || !/^[وفبل]/.test(x) || x.length < 4) return x; return pick(x.slice(1)).then(function (y) { return wshard(M, y).then(function (m2) { return m2[y] ? y : x; }); }); });
    }
    return pick(w).then(function (x) {
      var fam = M.fm[x]; // والأسرة تُؤخذ من الأصل ما لم يُمنع الجمع بينهما (المحكمة ليست من أسرة المحكم)
      if (!fam) bases(x).some(function (b) { return (fam = (!M.nk[b[0] + ' ' + x] && M.fm[b[0]]) || (!M.nk[b[0] + ' ' + b[0] + 'ه'] && M.fm[b[0] + 'ه']) || null); });
      var all = [[x, 1]].concat((fam || []).filter(function (y) { return y !== x; }).map(function (y) { return [y, 0.8]; }));
      return Promise.all(all.map(function (a) { return wshard(M, a[0]).then(function (m) { return [a, m]; }); })).then(function (rs) {
        var R = { u: new Map(), t: new Map(), keys: {}, w: x };
        rs.forEach(function (z) {
          var bs = bases(z[0][0]), wt = z[0][1], m = z[1];
          for (var k in m) {
            if (R.keys[k] || M.nk[z[0][0] + ' ' + k] || !bs.some(function (b) { return k.indexOf(b[0]) === 0 && b[1][k.slice(b[0].length)] && (k === z[0][0] || !M.nk[b[0] + ' ' + k]); })) continue;
            R.keys[k] = wt; var v = m[k], s2 = typeof v === 'string' ? v : v[0];
            unv(s2).forEach(function (i) { if (!(R.u.get(i) >= wt)) R.u.set(i, wt); });
            if (typeof v !== 'string') unv(v[1]).forEach(function (i) { R.t.set(i, 1); });
          }
        });
        return R;
      });
    });
  }
  function docOf(st, u) { var a = 0, b = st.length - 1; while (a < b) { var c = (a + b + 1) >> 1; if (st[c] <= u) a = c; else b = c - 1; } return a; }
  // تركيب ثابت لا يُراد به معنى لفظه الأول («بناء على»، «الأمر الذي»): أسطر ~ في content/search-families.txt
  var FX = {};
  function fixed(a, b) {
    a = norm(a); var f = FX[a] || (/^[وف]/.test(a) && FX[a.slice(1)]); if (!f) return false;
    b = norm(b); return f[0].indexOf(b) > -1 || f[1].some(function (p) { return b.indexOf(p) === 0; });
  }
  // يطلب النموذج أو الدليل باسمه: فلا يتأخر عن الأحكام
  function wantsForm(q) { return /(^| )(?:(?:ال)?نموذج|(?:ال)?نماذج|دليل|الدليل (?:ال)?(?:ارشادي|اجرايي)|(?:ال)?ارشادات|(?:ال)?اشتراطات|نشره)( |$)/.test(norm(q)); }
  /** يعيد {ids، sc، miss: {مستند: [كلمات لم ترد قرب الموضع]}، near: عدد ما جمعها كلها، keys} أو null إذا لم يصلح للبحث المتقارب */
  function near(q) {
    var RW = {}; q.split(/\s+/).forEach(function (w) { var k = toks(w)[0]; if (k && !RW[k]) RW[k] = w.replace(/[^ء-يa-zA-Z]+/g, ''); });
    var ts = toks(q); if (!ts.length || ts.some(function (w) { return /\d/.test(w); })) return Promise.resolve(null);
    return wmeta().then(function (M) {
      if (!M) return null;
      var qw = q.trim().split(/\s+/), lo = wantsForm(q) ? {} : M.lo; ts = toks(qw.filter(function (w, i) { return !(qw[i + 1] && fixed(w, qw[i + 1])); }).join(' '));
      ts = ts.filter(function (w, i) { return !M.sk[w] && !(w.length > 3 && /^[وفبل]/.test(w) && M.sk[w.slice(1)]) && ts.indexOf(w) === i && !(w === 'اب' && /^و?ا?تس$/.test(ts[i - 1] || '')); }).slice(0, 12);
      if (!ts.length) return null;
      return Promise.all(ts.map(function (w) { return forms(M, w); })).then(function (F) {
        var n = F.length, idf = F.map(function (f) { return Math.log(1 + M.n / (1 + f.u.size)); }), tot = idf.reduce(function (a, b) { return a + b; }, 0);
        var best = new Map(), full = (1 << n) - 1;
        // كل فقرة وردت فيها كلمة، مع الفقرة التي تليها في المستند نفسه، وعنوان المستند وأنظمته
        var U = new Set(); F.forEach(function (f) { f.u.forEach(function (_, u) { U.add(u); }); });
        var us = Array.from(U).sort(function (a, b) { return a - b; }), di = 0;
        us.forEach(function (u) {
          while (di + 1 < M.st.length && M.st[di + 1] <= u) di++;
          var end = di + 1 < M.st.length ? M.st[di + 1] : M.n, mask = 0, sc = 0, body = 0;
          for (var j = 0; j < n; j++) {
            var a = F[j].u.get(u) || 0, b = u + 1 < end ? (F[j].u.get(u + 1) || 0) * 0.85 : 0, t = F[j].t.get(di) ? 0.6 : 0, x = Math.max(a, b, t);
            if (x) { mask |= 1 << j; sc += idf[j] * x; } if (a || b) body++;
          }
          if (!body) return;
          var e = best.get(di); if (!e) best.set(di, e = [0, 0, 0]);
          if (mask === full) e[2]++;
          if (sc > e[1]) { e[0] = mask; e[1] = sc; }
        });
        F.forEach(function (f) { f.t.forEach(function (_, d) { if (!best.has(d)) { var m = 0, s = 0; F.forEach(function (g, j) { if (g.t.get(d)) { m |= 1 << j; s += idf[j]; } }); best.set(d, [m, s, 1]); } }); });
        var ids = [], some = [], sc = {}, miss = {};
        best.forEach(function (e, d) {
          var in_t = 0; F.forEach(function (f, j) { if (f.t.get(d)) in_t += idf[j]; });
          if (e[0] === full) ids.push(d);
          else if (n > 2 && e[1] > tot * 0.55) { var ms = ts.filter(function (_, j) { return !(e[0] & (1 << j)); }).map(function (w) { return RW[w] || w; }); if (ms.length > 1) return; some.push(d); miss[d] = ms; }
          else return;
          // القرب أولًا، ثم ورودها في العنوان، ثم تكرار اجتماعها في المستند
          sc[d] = 10 * e[1] / tot + 2 * in_t / tot + Math.min(e[2], 6) * 0.25;
        });
        var by = function (a, b) { return (lo[a] || 0) - (lo[b] || 0) || sc[b] - sc[a] || a - b; };
        ids.sort(by); some.sort(by); var nn = ids.length;
        var keys = F.map(function (f) { return f.keys; });
        return { ids: ids.concat(some.slice(0, 200)), sc: sc, miss: miss, near: nn, more: Math.min(some.length, 200), partial: !nn && some.length > 0, ts: ts, keys: keys, idf: idf, lo: lo };
      });
    });
  }
  /** أكثف موضع في النص: أقصر نافذة تجمع أكبر عدد من كلمات البحث. يعيد {at، end، n: عدد الكلمات، len، seq: متصلة بترتيبها} */
  var WD = /[ء-يً-ْـa-zA-Z]+/g;
  function which(w, ks) {
    var x = stem(norm(w).replace(/^اال/, 'الا')); if (x.length < 2 || STOP[x]) return -1;
    for (var g = 0; g < 4; g++) { for (var j = 0; j < ks.length; j++) if (Object.prototype.hasOwnProperty.call(ks[j], x)) return j; if (!/^[وفبل]/.test(x) || x.length < 4) return -1; x = stem(x.slice(1)); }
    return -1;
  }
  function dense(t, ks, idf) {
    var P = [], m, i = 0, memo = {}, pw = ''; WD.lastIndex = 0;
    while ((m = WD.exec(t))) { var w = m[0]; if (P.length && P[P.length - 1][0] === i - 1 && fixed(pw, w)) P.pop(); pw = w; var j = w in memo ? memo[w] : (memo[w] = which(w, ks)); if (j > -1) P.push([i, j, m.index, m.index + w.length]); i++; }
    var B = null;
    for (var a = 0; a < P.length; a++) {
      var seen = {}, c = 0, s = 0, pair = {};
      for (var b = a; b < P.length && P[b][0] - P[a][0] < 90; b++) {
        // كلمتان متتاليتان في السؤال متلاصقتان في النص (الشرط الجزائي): أرجح من تفرقهما
        var q0 = P[b - 1]; if (b > a && P[b][0] - q0[0] === 1 && P[b][1] === q0[1] + 1 && !pair[q0[1]]) { pair[q0[1]] = 1; s += 0.35 * (idf[q0[1]] + idf[P[b][1]]); }
        else if (seen[P[b][1]]) continue;
        if (!seen[P[b][1]]) { seen[P[b][1]] = 1; c++; s += idf[P[b][1]]; }
        var L = P[b][0] - P[a][0], v = s * (1 - Math.min(L, 90) / 180);
        if (!B || v > B.v) B = { v: v, at: P[a][2], end: P[b][3], n: c, len: L };
      }
    }
    return B;
  }
  // كلام الخصم المنقول في النص (موكلتي، ندفع، فضيلتكم) كما في tools/moj_full.py (PARTY وCOURT): يُوسم ويتأخر، ولا يُعرض كأنه قول المحكمة
  var PARTY = /موكل(?:ي|نا|تي|تنا)(?![ء-ي])|(?:^|[^ء-ي])[وف]?(?:ندفع|نطلب|نلتمس|نفيد|نوضح|نتمسك|ألتمس|أدفع|أطلب|نرد على|نطعن)(?![ء-ي])|فضيلتكم|أصحاب الفضيلة|دائرتكم الموقرة|سعادتكم|(?:يدفع|دفوع) وكيل/;
  var COURT = /الأسباب|الاسباب|اهـ|ا\.هـ|(?:ال)?(?:دائرة|محكمة)|أحيلت|رفعت الجلسة|رُفعت|وبسؤال|جرى سؤال|إعادة السؤال|سؤاله|وحيث أجاب|وأجاب|فأجاب|المدعي(?:ة)? (?:يطالب|تطالب)|(?:مبنيًا|مبنياً) على ما يلي/;
  function party(t, d) {
    var in_ = t.slice(d.at, d.end), b = t.slice(Math.max(0, d.at - 300), d.at).split(COURT), a = t.slice(d.end, d.end + 220).split(COURT);
    return PARTY.test(b[b.length - 1]) || PARTY.test(in_) || PARTY.test(a[0]);
  }
  var READ = 40; // ما يُقرأ نصه من أول النتائج لترتيبه بأقرب موضع
  function phrase(q) {
    var quoted = /^\s*["«“][^"»”]+["»”]/.test(q), neg = /(^|\s)[-–]\s*\S/.test(q), bare = q.replace(/["«»“”]/g, ' ');
    return (quoted || neg ? Promise.resolve(null) : near(bare)).catch(function () { return null; }).then(function (N) {
      if (!N || !N.ids.length) return phrase0(q, quoted, bare);
      var top = N.ids.slice(0, READ), top0 = top.slice();
      if (N.ts.length < 2) return N;
      return rows(top).then(function (rs) {
        var not = []; bare.replace(/(?:^|\s)(?:ال)?غير\s+(\S+)/g, function (m, w) { w = toks(w)[0]; if (w) not.push(w); }); // المنافسة غير المشروعة: ضد المشروعة
        var b = {}, ex = 0, tot = N.idf.reduce(function (a, c) { return a + c; }, 0), all = toks(bare);
        rs.forEach(function (x, k) {
          var d = x.text ? dense(x.text, N.keys, N.idf) : null; if (d && party(x.text, d)) d.v *= 0.7; // قول الخصم لا قضاء المحكمة
          if (d && not.length) { var nt = norm(x.text.slice(Math.max(0, d.at - 60), d.end + 60)); if (!not.every(function (w) { return new RegExp('غير\\s+(?:ال)?' + w).test(nt); })) d.v *= 0.4; }
          var ft = fate(x.sub); if (d && ft && ft.c === 'x') d.v *= 0.7; // أُلغي في الاستئناف: يتأخر ولا يُحذف
          var run = all.length > 1 && runOf((x.title || '') + ' ' + (x.text || x.snip || ''), all) === all.length;
          if (run) ex++;
          b[top[k]] = (N.miss[top[k]] ? 0 : 100) - (N.lo[top[k]] ? 200 : 0) + (run ? 20 : 0) + (d ? 10 * d.v / tot : 0) + N.sc[top[k]];
        });
        top.sort(function (a, c) { return b[c] - b[a] || a - c; });
        N.lows = top.some(function (i) { return N.lo[i]; }) && top.some(function (i) { return !N.lo[i]; }); // نماذج وأدلة بعد الأحكام
        // الحكم الواحد تنشره البوابة أحيانًا مرتين: يُعرض مرة، ويُقدَّم ما ذُكر استئنافه
        var by = {}, seen = {}, cut = {}; rs.forEach(function (x, k) { by[top0[k]] = x; }); N.twin = {};
        top.forEach(function (i) {
          var x = by[i], d = x.text && /^\/hukm\//.test(x.url) ? dense(x.text, N.keys, N.idf) : null; if (!d) return;
          // الحجب قد يختلف بين النسختين، فيكفي أن تتفق أكثر كلمات الموضع
          var ws = x.text.slice(Math.max(0, d.at - 80), d.end + 80).split(/[^ء-ي]+/).filter(function (w) { return w.length > 2; }), l = seen[x.title] || (seen[x.title] = []);
          var o = l.filter(function (y) { var c = ws.filter(function (w) { return y.ws.indexOf(w) > -1; }).length; return c > 0.85 * Math.max(ws.length, y.ws.length); })[0], h = o && o.i;
          if (!o) { l.push({ i: i, ws: ws }); return; }
          if (!fate(by[h].sub) && fate(x.sub)) { var p = top.indexOf(h), p2 = top.lastIndexOf(i); cut[h] = 1; top[p] = i; top[p2] = h; o.i = h = i; } else cut[i] = 1;
          N.twin[h] = (N.twin[h] || 1) + 1;
        });
        N.near -= top.filter(function (i) { return cut[i] && !N.miss[i]; }).length; N.more -= top.filter(function (i) { return cut[i] && N.miss[i]; }).length;
        top = top.filter(function (i) { return !cut[i]; });
        N.exact = ex; N.ids = top.concat(N.ids.slice(READ)); return N;
      });
    });
  }
  function phrase0(q, quoted, bare) {
    return search(bare).then(function (R) {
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
        var out = ids.map(function (i) { var r = C[Math.floor(i / M.chunk)][i % M.chunk]; return { i: i, type: (FF && FD.s[(FD.d[i] || [])[0]]) || M.types[r[0]], k: r[0], title: r[1], sub: r[2], snip: r[3], url: r[4], ext: r[5], url2: r[6], tp: r[7] }; });
        // نص صفحة PDF للمقتطف
        return Promise.all(out.map(function (x) { return x.tp ? fetch(x.tp).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) { x.text = t; }).catch(function () {}) : null; })).then(function () { return out; });
      });
    });
  }
  function esc(s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function mark(s, ts) {
    var t = esc(s); if (!ts.length) return t;
    if (typeof ts[0] === 'object') return t.replace(/[ء-يً-ْـa-zA-Z]+/g, function (w, at) { var nx = /^[^ء-ي]+([ء-يً-ْـ]+)/.exec(t.slice(at + w.length, at + w.length + 40)); return which(w, ts) > -1 && !(nx && fixed(w, nx[1])) ? '<mark>' + w + '</mark>' : w; });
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
  // حالة الحكم في الاستئناف كما كتبتها tools/moj_full.py (FATE) في وصف النتيجة: تُعرض شارةً
  var FT = { 'أُلغي في الاستئناف': 'x', 'أُلغي بعضه في الاستئناف': 'p', 'عُدّل في الاستئناف': 'p', 'أُيّد في الاستئناف': 'k', 'لم يُقبل الاستئناف': 'n', 'رُفض الاستئناف': 'n', 'أُلغي وأُثبت صلح الطرفين': 'c', 'أُلغي وأُعيدت القضية إلى الدائرة': 'x' };
  function fate(sub) { var p = String(sub || '').split(' · '), l = p[p.length - 1]; var c = FT[l] || (/^أُلغي وحُكم مجددًا/.test(l || '') ? (/بالإلزام$/.test(l) && p[p.length - 2] === 'إلزام' ? 'c' : 'x') : ''); return c ? { c: c, t: l, sub: p.slice(0, -1).join(' · ') } : null; }
  // صف نتيجة بصيغة صفحة البحث
  function row(x, ts, R) {
    var ms = R && R.miss && R.miss[x.i], ks = R && R.keys, tw = R && R.twin && R.twin[x.i], pt = false;
    if (x.text && ks) {
      var t = x.text, d = dense(t, ks, R.idf), a = d ? Math.max(0, d.at - 70) : 0, z = d ? Math.min(t.length, Math.max(a + 280, Math.min(d.end + 60, a + 460))) : 260;
      pt = !!d && party(t, d);
      if (a) { var sp = t.indexOf(' ', a); if (sp > -1 && sp <= d.at) a = sp + 1; }
      if (z < t.length) { var sz = t.lastIndexOf(' ', z); if (sz > a) z = sz; }
      x.snip = (a ? '… ' : '') + t.slice(a, z).replace(/\s+/g, ' ') + (z < t.length ? ' …' : '');
    } else if (x.text) x.snip = around(x.text, ts, 260);
    if (ks) ts = ks;
    var f = fate(x.sub), tgt = x.ext ? ' target="_blank" rel="noopener nofollow"' : '';
    return '<div class="sr dsr"><a href="' + esc(x.url) + '"' + tgt + '><span class="sr-h"><b>' + esc(x.type) + '</b> · ' + mark(x.sub, ts) + '</span><span class="sr-t"><strong>' + mark(x.title, ts) + '</strong>' + (x.snip ? ' — ' + mark(x.snip, ts) : '') + (x.ext ? ' ↗' : '') + '</span>' + (ms ? '<span class="sr-m">لم ترد قرب هذا الموضع: ' + esc(ms.join('، ')) + '</span>' : '') + (pt ? '<span class="sr-m">في سياق كلام أحد الخصوم، لا قضاء المحكمة (قراءة آلية)</span>' : '') + (tw ? '<span class="sr-m">منشور في البوابة أكثر من مرة، ويُعرض هنا مرة واحدة</span>' : '') + '</a>' +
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
  window.DocSearch = { suggest: suggest, search: phrase, rawSearch: search, far: function (q) { return phrase0(q, false, q); }, near: near, dense: dense, refine: refine, facets: facets, rows: rows, row: row, mark: mark, esc: esc, toks: toks, meta: meta };
})();
