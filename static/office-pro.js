/* بقية برنامج المكتب (/office): حساب المهل داخل القضية، ونتيجة الجلسة في خطوة، ورول الجلسات، وقوالب الإجراءات والنصوص، والبحث في كل شيء،
   والتنفيذ والوكالات، وتحويل الساعات إلى أتعاب، والمطالبات وأعمار المستحقات، وتقرير قضايا العميل، والاستيراد، وبداية المشترك واشتراكه.
   يستدعيه office.js بأدواته (X). كل حفظ يمر بـX.write أو X.save، فالتعمية والصلاحيات وسجل العمليات كما هي. لا يضيف حقلًا مقروءًا ولا نوع سجل جديدًا. */
window.OFPRO = function (X) {
  'use strict';
  var U = window.DU, esc = U.esc, today = U.today, addD = U.addD, days = U.days, fmt = U.fmt, hij = U.hij, when = U.when, num = U.num, mon = U.mon, tag = U.tag, UL = U.UL, toast = U.toast, nz = U.nz, F = window.OFL, D = window.ALDL;
  var A = X.A, B = X.B, L = X.L, idA = X.idA, all = X.all, of = X.of, get = X.get, lab = X.lab, who = X.who, sum = X.sum, dlg = X.dlg, sec = X.sec, onForm = X.onForm, val = function (e, k) { return e[k] ? e[k].value.trim() : ''; };
  var cache = {};
  // ملفات عامة من الموقع نفسه: قواعد المهل ومكتبة النماذج. لا يُرسل معها شيء من بيانات المكتب
  function data(n) { return cache[n] || (cache[n] = fetch('/data/' + n + '.json?v=' + X.CFG.v).then(function (r) { if (!r.ok) throw new Error(n); return r.json(); }).catch(function (e) { delete cache[n]; throw e; })); }
  function item(c, t, id, d, old, act, st) { return { c: c, id: id || window.DW.id(), t: t, d: d, old: old || null, act: act || (old ? 'update' : 'create'), st: st || (old && old.st) }; }
  function memOpts(v) { return X.opts(X.S.mem, v, 'غير محدد'); }
  function acts(h) { return '<div class="ac w"><p class="er" role="alert"></p>' + h + '</div>'; }
  function caseOpts(v, blank) { var o = {}; all('case').filter(function (c) { return X.isOpen(c) || c.id === v; }).sort(X.by('title')).forEach(function (c) { o[c.id] = c.title + (c.no ? ' (' + c.no + ')' : ''); }); return X.opts(o, v, blank || 'اختر القضية…'); }
  function names(c) { return (c.opp || []).map(function (o) { return o.n; }).filter(Boolean).join('، '); }
  function put(b, k, t, bold) { b.push({ k: k, r: bold ? [{ t: bold + ': ', b: 1 }, { t: t }] : [{ t: t }] }); }

  // ================= المهل النظامية =================
  // ترشيح أولي للإجراء من محكمة القضية ومرحلتها، والاختيار للمحامي
  function suggest(c) {
    var k = c ? String(c.court || '') + ' ' + String(c.type || '') : '', up = c && /الاستئناف|النقض/.test(c.stage || '');
    if (/تجاري/.test(k)) return up ? 'com-c' : 'com'; if (/جزائي/.test(k)) return up ? 'cr-c' : 'cr'; if (/إداري/.test(k)) return 'adm-a'; if (/تنفيذ/.test(k)) return 'enf'; if (/تحكيم/.test(k)) return 'arb'; return up ? 'cas' : 'app';
  }
  async function deadline(c, start) {
    var G; try { G = await data('office-rules'); } catch (e) { return toast('تعذر تحميل قواعد المهل. تحقق من الاتصال.'); }
    var R = {}; G.groups.forEach(function (g) { g.rules.forEach(function (r) { R[r.id] = r; }); }); var pick = suggest(c), last = null; if (!R[pick]) pick = 'app';
    var d = dlg('حساب مهلة نظامية', '<form class="f">' + (c ? '' : '<label class="w">القضية<select name="case">' + caseOpts('', 'دون قضية') + '</select></label>') +
      '<label class="w">الإجراء<select name="r">' + G.groups.map(function (g) { return '<optgroup label="' + esc(g.t) + '">' + g.rules.map(function (r) { return '<option value="' + r.id + '"' + (r.id === pick ? ' selected' : '') + '>' + esc(r.t) + '</option>'; }).join('') + '</optgroup>'; }).join('') + '</select>' + (c ? '<small>رُشّح من محكمة القضية ومرحلتها، فتأكد منه.</small>' : '') + '</label>' +
      '<label class="w"><span data-from></span>' + X.DI('s', start || (c && c.jdate) || '', 1) + '</label><div class="w f" data-ask></div>' +
      '<details class="w gr"><summary>عطلة رسمية تقع في آخر المدة</summary><div class="f"><label>أول يوم فيها' + X.DI('h1', '') + '</label><label>آخر يوم فيها' + X.DI('h2', '') + '</label></div></details>' +
      '<div class="w" data-out></div><label>المكلَّف بمتابعتها<select name="who">' + memOpts((c && c.lead) || X.S.uid) + '</select></label><label>مهمة تحضير قبل الموعد<select name="pre">' + X.opts({ 0: 'دون', 3: 'قبله بثلاثة أيام', 7: 'قبله بسبعة أيام', 10: 'قبله بعشرة أيام' }, '7') + '</select></label>' +
      acts('<button class="b">أضفها إلى المواعيد</button>') + '</form>'), f = d.querySelector('form'), e = f.elements, out = d.querySelector('[data-out]');
    function asks() { var r = R[e.r.value]; d.querySelector('[data-from]').textContent = r.from; d.querySelector('[data-ask]').innerHTML = r.steps.map(function (s, i) { return s.ask ? '<label class="w">' + esc(s.ask) + X.DI('a' + i, '') + '<small>اختياري. إن تُرك حُسبت الخطوة من آخر سابقتها تقديرًا، ولا تُحفظ.</small></label>' : ''; }).join(''); calc(); }
    function calc() {
      var r = R[e.r.value], st = D.parse(e.s.value), q = {}, h = D.parse(e.h1.value), H = h ? [[h, D.parse(e.h2.value) || h]] : []; last = null; if (!st) { out.innerHTML = '<p class="em">اكتب التاريخ فتظهر النتيجة.</p>'; return; }
      r.steps.forEach(function (s, i) { if (s.ask) q[i] = D.parse(e['a' + i].value); }); if (Object.keys(q).some(function (k) { return q[k] && q[k] < st; })) { out.innerHTML = '<p class="nt e">أحد التواريخ أسبق من تاريخ البدء.</p>'; return; }
      last = { r: r, o: D.compute(r, st, q, H) };
      out.innerHTML = '<ul class="ls">' + last.o.map(function (o) { var n = days(D.iso(o.end)); return '<li><b>' + esc(o.s.t) + '</b><span class="m">' + (o.s.kind === 'done' ? '' : tag(when(n), n < 0 ? 'r' : n < 8 ? 'y' : 'k')) + '</span><small style="color:inherit">' + esc(D.fmt(o.end)) + (o.spec ? ' (تقديري)' : '') + '</small><small>' + esc(D.span(o.s) + ' من ' + D.fmt(o.from)) + '، وفق <a href="' + esc(o.s.u) + '" target="_blank" rel="noopener">' + esc(o.s.a) + '</a></small>' +
        (o.ext ? '<small>يوافق عطلة، فيمتد إلى ' + esc(D.fmt(o.ext)) + ' متى انطبقت المادة (22) من نظام المرافعات الشرعية. والأحوط الإيداع قبلها، فيُحفظ الموعد الأول.</small>' : '') + '</li>'; }).join('') + '</ul>' + (r.note ? '<p>' + esc(r.note) + '</p>' : '') +
        '<p class="nt">حساب للاسترشاد من نصوص روجعت في ' + esc(fmt(G.checked)) + '. تحقق من تاريخ البدء في صك الحكم أو محضر التبليغ، ومن سريان المادة قبل الاعتماد عليه.</p>';
    }
    f.addEventListener('change', function (x) { if (x.target.name === 'r') asks(); else calc(); }); f.addEventListener('input', function (x) { if (x.target.closest('.di')) calc(); }); asks();
    onForm(d, async function () {
      var c1 = c || get(e['case'].value), L1 = last ? D.dates(last.o, last.r) : [], it = [], pre = +e.pre.value; if (!L1.length) return 'لا يوجد موعد محسوب لإضافته.'; L1 = L1.filter(function (x) { return x.date >= today(); }); if (!L1.length) return 'انقضت المهلة المحسوبة، فلا تُضاف إلى المواعيد القادمة. راجع التاريخ والإجراء.';
      L1.forEach(function (x) {
        var b = c1 ? { 'case': c1.id } : {}; it.push(item('recs', 'event', '', Object.assign({ kind: 'deadline', title: x.title, date: x.date, who: e.who.value, basis: x.basis }, b)));
        var p = addD(x.date, -pre); if (pre) it.push(item('recs', 'task', '', Object.assign({ title: 'تحضير: ' + last.r.t, due: p < today() ? today() : p, who: e.who.value, pri: 'h', notes: 'آخر موعد ' + fmt(x.date) }, b)));
      });
      await X.write(it); d.close(); toast('أُضيف الموعد' + (pre ? ' ومهمة تحضيره' : ''));
    });
  }
  A.deadline = function (b) { return deadline(b.dataset.id ? get(b.dataset.id) : null); };

  // ================= نتيجة الجلسة =================
  var RES = { next: 'أُجلت إلى جلسة أخرى', rsv: 'حُجزت للحكم', judg: 'صدر الحكم', drop: 'شُطبت أو تُركت', none: 'انتهت دون موعد جديد' };
  A.outcome = function (b) {
    var ev = get(b.dataset.id), c = get(ev['case']);
    var d = dlg('نتيجة الجلسة', '<form class="f"><p class="w"><b>' + esc(c ? c.title : ev.title) + '</b><br><small>' + esc(fmt(ev.date) + ' الموافق ' + hij(ev.date)) + '</small></p><label class="w">ما انتهت إليه<select name="o">' + X.opts(RES, 'next') + '</select></label>' +
      '<label class="w">ما تم فيها (داخلي)<textarea name="res" maxlength="20000">' + esc(ev.res) + '</textarea></label><label class="w">ما يظهر للعميل<textarea name="pub" maxlength="5000">' + esc(ev.pub) + '</textarea><small>لا يصل إليه إلا بعد النشر من ملف القضية.</small></label>' +
      '<div class="w f" data-w="next rsv"><label>موعد الجلسة القادمة' + X.DI('d', '') + '</label><label>الوقت<input type="time" name="t" value="' + esc(ev.time) + '"></label></div>' +
      '<div class="w f" data-w="judg"><label class="w">منطوق الحكم<textarea name="judg" maxlength="20000">' + esc(c && c.judg) + '</textarea></label><label>تاريخ تسلّم الحكم' + X.DI('jd', c && c.jdate) + '<small>إن كتبته فُتح حساب مهلة الاعتراض بعد الحفظ</small></label><label>النتيجة<select name="out">' + X.opts(X.OUT, c && c.out) + '</select></label></div>' +
      '<div class="w rows"><b style="font-size:14px">المطلوب قبل الجلسة القادمة</b><div><div class="rw"><input data-c="t" aria-label="المهمة" placeholder="المهمة"><input data-c="d" type="date" aria-label="موعدها"></div></div><button type="button" class="l" data-more style="font-size:14px">أضف مهمة</button></div><label class="w">المكلَّف بها<select name="who">' + memOpts(ev.who || X.S.uid) + '</select></label>' + acts('<button class="b">احفظ النتيجة</button>') + '</form>');
    var f = d.querySelector('form'), rows = d.querySelector('.rows>div'), one = rows.innerHTML; function vis() { [].forEach.call(d.querySelectorAll('[data-w]'), function (w) { w.hidden = w.dataset.w.split(' ').indexOf(f.elements.o.value) < 0 || (w.dataset.w === 'judg' && !c); }); }
    f.elements.o.onchange = vis; vis(); d.querySelector('[data-more]').onclick = function () { if (rows.children.length < 5) rows.insertAdjacentHTML('beforeend', one); };
    onForm(d, async function (e) {
      var o = e.o.value, it = [], cs = ev['case'] ? { 'case': ev['case'] } : {}, nd = e.d.value, jd = ''; if (o === 'next' && !nd) return 'اكتب موعد الجلسة القادمة، أو اختر نتيجة أخرى.'; if ((o === 'next' || o === 'rsv') && nd && nd <= ev.date) return 'موعد الجلسة القادمة يجب أن يكون بعد هذه الجلسة.';
      it.push(item('recs', 'event', ev.id, Object.assign(X.strip(ev), { done: true, res: val(e, 'res') || RES[o], pub: val(e, 'pub') }), ev));
      if ((o === 'next' || o === 'rsv') && nd) it.push(item('recs', 'event', '', Object.assign({ kind: 'hearing', title: o === 'rsv' ? 'جلسة النطق بالحكم' : ev.title, date: nd, time: e.t.value, place: ev.place || '', who: ev.who }, cs)));
      [].forEach.call(rows.children, function (r) { var t = r.children[0].value.trim(); if (t) it.push(item('recs', 'task', '', Object.assign({ title: t, due: r.children[1].value || (nd ? addD(nd, -2) < today() ? today() : addD(nd, -2) : ''), who: e.who.value, pri: 'n' }, cs))); });
      if (c && o === 'judg') { var n = X.strip(c); jd = e.jd.value; n.judg = val(e, 'judg'); n.jdate = jd; n.out = e.out.value; it.push(item('recs', 'case', c.id, n, c)); }
      await X.write(it); d.close(); toast('حُفظت النتيجة'); if (jd) deadline(get(c.id), jd);
    });
  };

  // ================= رول الجلسات =================
  A.roll = function () {
    var d = dlg('رول الجلسات', '<form class="f"><label>من' + X.DI('a', today(), 1) + '</label><label>إلى' + X.DI('b', addD(today(), 6), 1) + '</label><label class="w">المحامي<select name="w">' + X.opts(X.S.mem, '', 'الجميع') + '</select></label>' + acts('<button class="b">اطبعه</button>') + '</form>', 'sm');
    onForm(d, async function (e) {
      var a = e.a.value, z = e.b.value, w = e.w.value, ev = all('event').filter(function (x) { return x.kind === 'hearing' && x.date >= a && x.date <= z && (!w || x.who === w); }).sort(X.evd); if (!ev.length) return 'لا توجد جلسات في هذه المدة.'; d.close();
      X.print('<h1>رول الجلسات</h1><p>من ' + esc(fmt(a)) + ' إلى ' + esc(fmt(z)) + (w ? '، المحامي: ' + esc(who(w)) : '') + '</p><table class="bd"><thead><tr><th>التاريخ والوقت</th><th>المحكمة والدائرة</th><th>رقم القضية</th><th>العميل وصفته</th><th>الخصم</th><th>المحامي</th><th>آخر ما تم والمطلوب</th></tr></thead><tbody>' + ev.map(function (x) {
        var c = get(x['case']) || {}, p = c.id ? of('event', 'case', c.id).filter(function (y) { return y.kind === 'hearing' && y.date < x.date && y.res; }).sort(X.evd).pop() : null;
        return '<tr><td>' + esc(fmt(x.date, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })) + '<br>' + esc(hij(x.date)) + (x.time ? '<br>' + esc(x.time) : '') + '</td><td>' + esc([c.court, c.circ].filter(Boolean).join('، ')) + '</td><td dir="ltr">' + esc(c.no) + '</td><td>' + esc([lab(c.client), c.side].filter(Boolean).join('، ')) + '</td><td>' + esc(names(c)) + '</td><td>' + esc(who(x.who)) + '</td><td>' + esc([p && p.res, c.next && 'المطلوب: ' + c.next].filter(Boolean).join('. ')) + '</td></tr>';
      }).join('') + '</tbody></table>');
    });
  };

  // ================= الإجراءات والتنفيذ والوكالات =================
  function actList(c) {
    var a = of('event', 'case', c.id).filter(function (e) { return e.kind === 'act'; }).sort(X.evd).reverse();
    return sec('سجل الإجراءات والملاحظات', UL(a.slice(0, 30), function (e) { return '<li><button type="button" class="l" data-a="edit"' + idA(e.id) + '>' + esc(e.title) + '</button><span class="m">' + esc(fmt(e.date, { day: 'numeric', month: 'short', year: 'numeric' })) + '</span>' + (e.res ? '<small style="color:inherit;white-space:pre-line">' + esc(e.res) + '</small>' : '') + '<small>' + esc(who(e.who || e.cr)) + '</small></li>'; }), X.addB('event', { 'case': c.id, kind: 'act', date: today(), who: X.S.uid, done: true }, 'سجّل'));
  }
  // السجل الزمني للقضية: القيد والجلسات والإجراءات والمستندات والمسودات المعتمدة والحكم والمحصَّل، من السجلات القائمة نفسها دون حقل جديد
  function events(c) {
    var o = []; function put(d, k, t, s, id, c0) { if (d) o.push({ d: d, k: k, t: t, s: s || '', id: id || '', c: c0 || '' }); }
    put(c.filed, 'قيد', 'قيد الدعوى' + (c.court ? ' لدى ' + c.court : ''), '', c.id);
    of('event', 'case', c.id).forEach(function (e) { put(e.date, e.kind === 'act' ? 'إجراء' : X.EV[e.kind], e.title, e.res, e.id, !e.done && days(e.date) >= 0 ? 'n' : ''); });
    of('doc', 'case', c.id).forEach(function (d) { put(d.date, 'مستند', d.title, '', d.id); });
    of('draft', 'case', c.id).forEach(function (d) { if (d.st === 'ok') put(d.apAt, 'مسودة', 'اعتُمدت: ' + d.title, d.apBy ? 'اعتمدها ' + d.apBy : '', d.id); });
    put(c.jdate, 'حكم', 'تسلّم الحكم', c.judg, c.id); (c.excol || []).forEach(function (x) { put(x.d, 'تنفيذ', 'حُصّل ' + mon(x.a), x.n, c.id); });
    return o.sort(function (a, b) { return a.d.localeCompare(b.d); });
  }
  function rowsT(a, n) { return '<ol class="tl">' + a.map(function (e) { return '<li' + (e.c ? ' class="n"' : '') + '><time>' + esc(fmt(e.d, { day: 'numeric', month: 'short', year: 'numeric' })) + '<small>' + esc(hij(e.d).replace(/ هـ$/, '')) + '</small></time><div>' + tag(e.k, e.k === 'حكم' ? 'y' : e.k === 'جلسة' ? '' : 'x') + ' <button type="button" class="l" data-a="' + (/^(مسودة)$/.test(e.k) ? 'open' : 'edit') + '"' + idA(e.id) + '>' + esc(e.t) + '</button>' + (e.c ? ' ' + tag(when(days(e.d)), 'k') : '') + (e.s ? '<small>' + esc(n && e.s.length > n ? e.s.slice(0, n) + '…' : e.s) + '</small>' : '') + '</div></li>'; }).join('') + '</ol>'; }
  function line(c) {
    var a = events(c); if (!a.length) return '';
    var past = a.filter(function (e) { return !e.c; }), next = a.filter(function (e) { return e.c; }), s = past.slice(-4).concat(next.slice(0, 2));
    return sec('السجل الزمني للقضية', rowsT(s, 140), B('tl', a.length > s.length ? 'السجل كاملًا (' + a.length + ')' : 'اعرضه للطباعة', 'g s', idA(c.id)));
  }
  A.tl = function (b) {
    var c = get(b.dataset.id), a = events(c), d = dlg('السجل الزمني: ' + c.title, rowsT(a) + '<p class="em">يتضمن ما تم داخليًا في الجلسات، فراجعه قبل أن تسلّمه إلى عميلك.</p><div class="ac"><button type="button" class="b" data-p>اطبعه</button><button type="button" class="b g" data-w>Word</button></div>');
    function blocks() { var o = [{ k: 'title', r: [{ t: 'السجل الزمني للقضية' }] }]; [['القضية', c.title], ['العميل', lab(c.client)], ['رقم القضية', c.no], ['المحكمة', [c.court, c.circ].filter(Boolean).join('، ')], ['حتى تاريخ', fmt(today()) + ' الموافق ' + hij(today())]].forEach(function (x) { if (x[1]) put(o, 'p', x[1], x[0]); }); a.forEach(function (e) { put(o, 'li', e.k + '، ' + e.t + (e.c ? ' (قادم)' : '') + (e.s ? '. ' + e.s : ''), fmt(e.d) + ' الموافق ' + hij(e.d)); }); return o; }
    d.querySelector('[data-p]').onclick = function () { d.close(); X.print(window.ALDOCX.html(blocks())); };
    d.querySelector('[data-w]').onclick = function () { window.ALDOCX.save('السجل الزمني ' + c.title, blocks()); X.log('export', 'case', c.id); };
    d.addEventListener('click', function (e) { if (e.target.closest('.tl [data-a]')) d.close(); });
  };
  function exec(c) {
    if (!c.exno && !c.examt && !(c.excol || []).length && c.stage !== 'التنفيذ') return ''; var got = sum(c.excol || [], X.amt), p = c.examt ? Math.min(100, Math.round(got / c.examt * 100)) : 0;
    return sec('التنفيذ', '<p>' + (c.exno ? 'رقم الطلب <b dir="ltr">' + esc(c.exno) + '</b> · ' : '') + 'المطلوب ' + mon(c.examt) + ' · المحصَّل ' + mon(got) + ' · الباقي <b>' + mon(Math.max(0, X.add(c.examt || 0, -got))) + '</b></p>' + (c.examt ? '<div class="pg" role="img" aria-label="حُصّل ' + p + '%"><i style="width:' + p + '%"></i></div>' : '') +
      UL(c.excol || [], function (x) { return '<li>' + mon(x.a) + '<span class="m">' + esc(fmt(x.d)) + '</span>' + (x.n ? '<small>' + esc(x.n) + '</small>' : '') + '</li>'; }), X.canW() ? B('collect', 'سجّل مبلغًا محصَّلًا', 'g s', idA(c.id)) : '');
  }
  A.collect = function (b) {
    var c = get(b.dataset.id), d = dlg('مبلغ محصَّل من التنفيذ', '<form class="f"><label>التاريخ' + X.DI('d', today(), 1) + '</label><label>المبلغ (ريال)<input name="a" inputmode="decimal" required></label><label class="w">البيان<input name="n" maxlength="300"></label>' + acts('<button class="b">حفظ</button>') + '</form>', 'sm');
    onForm(d, async function (e) { var a = num(e.a.value), o = X.strip(get(c.id)); if (!(a > 0)) return 'اكتب مبلغًا أكبر من صفر.'; o.excol = (o.excol || []).concat({ d: e.d.value, a: a, n: val(e, 'n') }); await X.save('case', c.id, o); d.close(); toast('حُفظ'); });
  };
  function poas() { var o = []; all('client').forEach(function (c) { if (c.poa || c.poaExp) o.push({ c: c, n: c.poa, e: c.poaExp, s: '' }); (c.poas || []).forEach(function (p) { o.push({ c: c, n: p.n, e: p.e, s: p.s }); }); }); return o; }
  A.poas = function () {
    var p = poas().sort(function (a, b) { return (a.e || '9').localeCompare(b.e || '9'); });
    dlg('سجل الوكالات', X.table(['الموكل', 'رقم الوكالة', 'النطاق أو الوكيل', 'تنتهي في', 'الحال'], p.map(function (x) { var n = x.e ? days(x.e) : null; return [esc(x.c.name), '<span dir="ltr">' + esc(x.n) + '</span>', esc(x.s), x.e ? esc(fmt(x.e)) + '<small>' + esc(hij(x.e)) + '</small>' : '', n == null ? tag('دون تاريخ', 'x') : tag(n < 0 ? 'انتهت' : when(n), n < 0 ? 'r' : n <= 30 ? 'y' : 'k')]; })) + '<p class="em">تُضاف الوكالات من بطاقة العميل. وقد تنقضي الوكالة قبل تاريخها بعزل أو وفاة أو غيرهما، فتحقق منها في مصدرها قبل الاستناد إليها.</p>');
  };

  // ================= القوالب =================
  // قوائم إدارية عامة بلا مدد نظامية: n أيام من تاريخ البدء، والمدد النظامية تُحسب من «احسب مهلة»
  var PR = [
    ['دعوى جديدة', [['فحص تعارض المصالح', 0], ['التحقق من الوكالة وشمولها للمطالبة والترافع', 0], ['توقيع عقد الأتعاب', 1], ['حصر المستندات وتسلّم أصولها بسند', 2], ['التحقق من الاختصاص وشروط قبول الدعوى ومدد سماعها', 3], ['إعداد صحيفة الدعوى', 5], ['مراجعة الصحيفة واعتمادها', 7], ['قيد الدعوى', 8], ['تسجيل رقم القضية والدائرة وأول جلسة', 9]]],
    ['الرد على دعوى', [['فحص تعارض المصالح والوكالة', 0], ['نسخ صحيفة الدعوى ومرفقاتها', 0], ['دراسة الدفوع الشكلية: الاختصاص والصفة ومدة السماع وسبق الفصل', 2], ['طلب المستندات والردود من العميل', 2], ['إعداد المذكرة الجوابية', 4], ['مراجعة المذكرة واعتمادها', 6], ['إيداع المذكرة ومرفقاتها', 7]]],
    ['الاعتراض على حكم', [['تسلّم صورة الحكم وتسجيل تاريخها', 0], ['حساب مهلة الاعتراض وتسجيلها', 0], ['إبلاغ العميل بالحكم وأخذ قراره كتابة', 1], ['دراسة أسباب الحكم وتحديد أوجه الاعتراض', 4], ['إعداد لائحة الاعتراض', 8], ['مراجعة اللائحة واعتمادها', 12], ['إيداع اللائحة وحفظ ما يثبت الإيداع', 14]]],
    ['طلب تنفيذ', [['التحقق من السند التنفيذي وصيغته وبيانات أطرافه', 0], ['التحقق من الوكالة وصلاحية التنفيذ والقبض', 0], ['تقديم الطلب', 2], ['تسجيل رقم الطلب والمبلغ في ملف القضية', 3], ['متابعة الإجراءات والإفصاح', 10], ['تسجيل المبالغ المحصَّلة وتسليمها للعميل بسند', 30]]],
    ['مراجعة عقد', [['تحديد الطرف الذي نمثله وغرض العقد', 0], ['طلب المرفقات والمسودات السابقة', 0], ['قراءة العقد وتدوين المخاطر', 2], ['إعداد التعديلات المقترحة', 3], ['المراجعة والاعتماد', 4], ['التسليم للعميل وتسجيل ملاحظاته', 5]]],
    ['إغلاق ملف', [['إبلاغ العميل بالنتيجة كتابة', 0], ['تسوية الأتعاب والأمانات', 3], ['رد أصول المستندات إلى العميل بسند', 5], ['إيقاف وصول العميل إلى الصفحة إن لزم', 7], ['تغيير حالة الملف إلى منتهية وأرشفته', 7]]]
  ];
  function procs() { return PR.map(function (p, i) { return { id: 'b' + i, title: p[0], steps: p[1].map(function (s) { return { t: s[0], n: s[1] }; }) }; }).concat(X.tpls('task').sort(X.by('title')).map(function (r) { return { id: r.id, title: r.title, steps: r.steps || [], own: r }; })); }
  A.procs = function (b) {
    var c = get(b.dataset.id), P = procs(), O = {}; P.forEach(function (p) { O[p.id] = p.title + (p.own ? ' (قالب المكتب)' : ''); });
    var d = dlg('تطبيق قالب إجراءات', '<form class="f"><label class="w">القالب<select name="p">' + X.opts(O, c.status === 'done' ? 'b5' : 'b0') + '</select></label><label>يبدأ من' + X.DI('d', today(), 1) + '</label><label>المكلَّف<select name="who">' + memOpts(c.lead || X.S.uid) + '</select></label><div class="w" data-l></div>' + acts('<button class="b">أنشئ المهام</button>') + '</form>'), f = d.querySelector('form'), box = d.querySelector('[data-l]');
    function cur() { return P.filter(function (p) { return p.id === f.elements.p.value; })[0]; }
    function show() { var s = f.elements.d.value || today(); box.innerHTML = '<ul class="ls">' + cur().steps.map(function (x, i) { return '<li><label class="ck"><input type="checkbox" data-i="' + i + '" checked><span>' + esc(x.t) + '</span></label><span class="m">' + (x.n === '' || x.n == null ? 'دون موعد' : esc(fmt(addD(s, +x.n)))) + '</span></li>'; }).join('') + '</ul>'; }
    f.elements.p.onchange = show; f.addEventListener('input', function (e) { if (e.target.closest('.di')) show(); }); show();
    onForm(d, async function (e) {
      var s = e.d.value, st = cur().steps, it = [].filter.call(box.querySelectorAll('input:checked'), Boolean).map(function (i) { var x = st[+i.dataset.i]; return item('recs', 'task', '', { title: x.t, 'case': c.id, who: e.who.value, due: x.n === '' || x.n == null ? '' : addD(s, +x.n), pri: 'n' }); }); if (!it.length) return 'علّم خطوة واحدة على الأقل.';
      await X.write(it); d.close(); toast('أُنشئت ' + it.length + ' مهمة');
    });
  };
  var STEP = [['t', 'الخطوة'], ['n', 'بعد كم يوم من البدء', 'num']];
  A.ptpl = function (b) {
    var r = b.dataset.id ? get(b.dataset.id) : null, src = r ? r.steps : b.dataset.b ? PR[+b.dataset.b][1].map(function (s) { return { t: s[0], n: s[1] }; }) : [null];
    var d = dlg('قالب إجراءات للمكتب', '<form class="f"><label class="w">اسم القالب <i>*</i><input name="title" required maxlength="150" value="' + esc(r ? r.title : b.dataset.b ? PR[+b.dataset.b][0] : '') + '"></label><div class="w rows"><b style="font-size:14px">الخطوات بترتيبها</b><div>' + src.map(function (s) { return X.rowH(STEP, s); }).join('') + '</div><button type="button" class="l" data-add style="font-size:14px">أضف خطوة</button></div>' + acts('<button class="b">حفظ</button>') + '</form>'), w = d.querySelector('.rows>div');
    d.addEventListener('click', function (e) { var a = e.target.closest('[data-add],[data-rm]'); if (!a) return; if (a.hasAttribute('data-add')) w.insertAdjacentHTML('beforeend', X.rowH(STEP)); else a.parentNode.remove(); });
    onForm(d, async function (e) { var s = [].map.call(w.querySelectorAll('.rw'), function (x) { var n = x.querySelector('[data-c=n]').value.trim(); return { t: x.querySelector('[data-c=t]').value.trim(), n: n ? Math.max(0, Math.round(num(n))) : '' }; }).filter(function (x) { return x.t; }).slice(0, 40); if (!s.length) return 'اكتب خطوة واحدة على الأقل.'; await X.save('task', r && r.id, { tpl: 1, title: val(e, 'title'), steps: s }); d.close(); toast('حُفظ القالب'); });
  };
  function vars(c) {
    var k = c && get(c.client) || {}, t = today(), v = { 'المكتب': X.S.name, 'المحامي': who((c && c.lead) || X.S.uid), 'التاريخ': fmt(t) + 'م', 'التاريخ الهجري': hij(t) }; c = c || {};
    return Object.assign(v, { 'العميل': k.name || '', 'هوية العميل': k.nid || '', 'عنوان العميل': k.addr || '', 'ممثل العميل': k.rep || '', 'رقم الوكالة': k.poa || '', 'صفة العميل': c.side || '', 'الخصم': names(c), 'وكيل الخصم': c.oppLaw || '', 'عنوان القضية': c.title || '', 'رقم القضية': c.no || '', 'المحكمة': c.court || '', 'الدائرة': c.circ || '', 'قيمة المطالبة': c.value ? mon(c.value) : '', 'الوقائع': c.facts || '', 'منطوق الحكم': c.judg || '', 'رقم طلب التنفيذ': c.exno || '' });
  }
  A.dtpl = function (b) {
    var r = b.dataset.id ? get(b.dataset.id) : null, d = dlg('قالب نص للمكتب', '<form class="f"><label>اسم القالب <i>*</i><input name="title" required maxlength="150" value="' + esc(r && r.title) + '"></label><label>النوع<input name="kind" maxlength="80" value="' + esc(r && r.kind) + '" placeholder="مذكرة، خطاب، عقد…"></label><label class="w">النص<textarea name="text" rows="14" required maxlength="60000">' + esc(r && r.text) + '</textarea><small>اضغط متغيرًا ليُكتب في موضع المؤشر، ويُستبدل بقيمته من ملف القضية عند الاستعمال.</small></label><div class="w vr">' + Object.keys(vars()).map(function (k) { return '<button type="button" class="b g s" data-v="' + k + '">' + k + '</button>'; }).join('') + '</div>' + acts('<button class="b">حفظ</button>') + '</form>');
    d.addEventListener('click', function (e) { var v = e.target.closest('[data-v]'), t = d.querySelector('textarea'), s = t.selectionStart; if (!v) return; t.setRangeText('{' + v.dataset.v + '}', s, t.selectionEnd, 'end'); t.focus(); });
    onForm(d, async function (e) { await X.save('draft', r && r.id, { tpl: 1, title: val(e, 'title'), kind: val(e, 'kind'), text: e.text.value }, { st: 'draft' }); d.close(); toast('حُفظ القالب'); });
  };
  // تعبئة أولية لحقول نموذج المكتبة من ملف القضية؛ يراجعها المحامي قبل إنشاء المسودة
  function preset(t, c) {
    var k = c && get(c.client) || {}, v = {}; c = c || {};
    var M = { name: k.name, a: k.name, a_ad: k.addr, a_rep: k.rep, opp: names(c), db: names(c), b: names(c), emp: names(c), court: [c.court, c.circ].filter(Boolean).join('، '), cap: c.side, facts: c.facts, rul: c.judg, rdate: c.jdate, amt: c.value };
    t.f.forEach(function (f) { var d = f[3] === 'today' ? today() : f[2] === 'select' ? f[3].split('/')[0] : f[3]; v[f[0]] = M[f[0]] || d || ''; if (f[0] === 'no') v.no = /التنفيذ/.test(f[1]) ? c.exno || '' : /الدعوى|القضية/.test(f[1]) ? c.no || '' : v.no; if (f[2] === 'date' && !D.parse(v[f[0]])) v[f[0]] = ''; }); return v;
  }
  function newDraft(o, c) { X.edit('draft', null, Object.assign(o, c ? { 'case': c.id } : {})); }
  A.lib = async function (b) {
    var c = b.dataset.id ? get(b.dataset.id) : null, T; try { T = await data('office-tpl'); } catch (e) { T = { c: [], t: [] }; toast('تعذر تحميل مكتبة النماذج، وقوالب المكتب متاحة.'); }
    var own = X.tpls('draft').sort(X.by('title')), d = dlg('مسودة من نموذج', '<div class="f">' + (c ? '' : '<label class="w">القضية<select data-c>' + caseOpts('', 'دون قضية') + '</select></label>') + '<label>ابحث<input type="search" data-s placeholder="مثل: استئناف، تنفيذ، وكالة"></label><label>القسم<select data-g>' + X.opts(T.c.reduce(function (o, x) { o[x[0]] = x[1]; return o; }, { own: 'قوالب المكتب' }), c ? 'litigation' : '', 'كل الأقسام') + '</select></label></div><div data-l style="margin-top:12px"></div>'), g = d.querySelector('[data-g]'), q = d.querySelector('[data-s]');
    function show() {
      var w = nz(q.value), k = w ? '' : g.value, a = (!k || k === 'own' ? own : []).filter(function (r) { return !w || nz(r.title + ' ' + r.kind).indexOf(w) > -1; }), z = (k === 'own' ? [] : T.t).filter(function (t) { return (!k || t.c === k) && (!w || nz(t.h).indexOf(w) > -1); });
      d.querySelector('[data-l]').innerHTML = UL(a.map(function (r) { return '<li><button type="button" class="l" data-o="' + r.id + '">' + esc(r.title) + '</button><span class="m">' + tag('قالب المكتب', 'k') + '</span></li>'; }).concat(z.slice(0, 80).map(function (t) { return '<li><button type="button" class="l" data-t="' + t.k + '">' + esc(t.h.replace(/^نموذج /, '')) + '</button></li>'; })), String);
    }
    g.onchange = q.oninput = show; show();
    d.addEventListener('click', function (e) {
      var o = e.target.closest('[data-o]'), t = e.target.closest('[data-t]'), cs = c || get((d.querySelector('[data-c]') || {}).value); if (!o && !t) return; d.close();
      if (o) { var r = get(o.dataset.o); return newDraft({ title: r.title + (cs ? ' - ' + cs.title : ''), kind: r.kind, text: F.merge(r.text, vars(cs)) }, cs); }
      form(T.t.filter(function (x) { return x.k === t.dataset.t; })[0], cs);
    });
  };
  function form(t, c) {
    var v = preset(t, c), d = dlg(t.title, '<form class="f">' + t.f.map(function (f) {
      var n = ' name="v_' + f[0] + '"', x = v[f[0]];
      if (f[2] === 'check') return '<label class="ck w"><input type="checkbox"' + n + (x ? ' checked' : '') + '><span>' + esc(f[1]) + '</span></label>';
      return '<label class="' + (f[2] === 'area' ? 'w' : '') + '">' + esc(f[1]) + (f[2] === 'area' ? '<textarea' + n + ' rows="4">' + esc(x) + '</textarea>' : f[2] === 'select' ? '<select' + n + '>' + X.opts(f[3].split('/'), x) + '</select>' : f[2] === 'date' ? X.DI('v_' + f[0], x) : '<input' + n + ' value="' + esc(x) + '">') + '</label>';
    }).join('') + '<p class="w em">نموذج إرشادي يُراجع ويُعدّل بحسب الحالة. اقرأ <a href="/templates/' + t.k + '" target="_blank" rel="noopener">تنبيهاته ومواده</a> قبل استعماله، وما لم تكتبه يبقى فراغًا منقوطًا.</p>' + acts('<button class="b">أنشئ المسودة</button>') + '</form>');
    onForm(d, async function (e) { var o = {}; t.f.forEach(function (f) { var i = e['v_' + f[0]]; o[f[0]] = f[2] === 'check' ? i.checked : i.value.trim(); }); d.close(); newDraft({ title: t.title + (c ? ' - ' + c.title : ''), kind: t.title, text: F.fill(t, o), src: 'من مكتبة النماذج' }, c); });
  }
  X.V.tpl = function () {
    var w = X.canW(), own = X.tpls('task').sort(X.by('title')), dr = X.tpls('draft').sort(X.by('title'));
    function op(r, a) { return w ? '<span class="m">' + B(a, 'تعديل', 'g s', idA(r.id)) + (X.isL() ? ' ' + B('trash', 'حذف', 'r s', idA(r.id)) : '') + '</span>' : ''; }
    return X.hd('القوالب', w ? B('lib', 'مسودة من نموذج') : '') + '<div class="g2">' + sec('قوالب إجراءات المكتب', '<p class="em">يحوّل القالب خطواته إلى مهام بمواعيدها من زر «طبّق قالب إجراءات» في ملف القضية.</p>' + UL(own, function (r) { return '<li><b>' + esc(r.title) + '</b>' + op(r, 'ptpl') + '<small>عدد الخطوات: ' + (r.steps || []).length + '</small></li>'; }), w ? B('ptpl', 'قالب جديد', 's') : '') +
      sec('قوالب نصوص المكتب', '<p class="em">نص ثابت فيه متغيرات مثل {العميل} و{رقم القضية}، تُعبأ من ملف القضية.</p>' + UL(dr, function (r) { return '<li><b>' + esc(r.title) + '</b> ' + (r.kind ? tag(r.kind) : '') + op(r, 'dtpl') + '</li>'; }), w ? B('dtpl', 'قالب جديد', 's') : '') +
      sec('قوائم إجراءات جاهزة', UL(PR, function (p) { return '<li><b>' + esc(p[0]) + '</b><span class="m">' + (w ? B('ptpl', 'انسخها وعدّلها', 'g s', ' data-b="' + PR.indexOf(p) + '"') : '') + '</span><small>' + esc(p[1].map(function (s) { return s[0]; }).join('، ')) + '</small></li>'; })) + '</div>';
  };

  // ================= البحث في كل شيء =================
  A.find = function () {
    if (document.querySelector('dialog[open]')) return; var d = dlg('البحث في المكتب', '<input type="search" class="big" data-s placeholder="اسم أو رقم قضية أو جوال أو كلمة من مذكرة" aria-label="ابحث" autocomplete="off"><div data-l style="margin-top:10px"></div>'), q = d.querySelector('[data-s]'), box = d.querySelector('[data-l]'), T = ['client', 'case', 'event', 'task', 'draft', 'doc', 'time'].concat(X.canFin() ? ['fee', 'pay', 'exp', 'trust'] : []);
    function text(r) { return nz(X.vals(X.strip(r)).map(function (v) { return Array.isArray(v) && v[0] && v[0].k && v[0].c ? v.map(function (f) { return f.n; }).join(' ') : typeof v === 'object' ? JSON.stringify(v) : v; }).join(' ')); }
    q.oninput = function () {
      var w = nz(q.value).split(' ').filter(Boolean), out = []; if (nz(q.value).length < 2) { box.innerHTML = ''; return; }
      T.forEach(function (t) { all(t).forEach(function (r) { var l = nz(X.label(r)), x = text(r); if (w.every(function (y) { return x.indexOf(y) > -1; })) out.push({ r: r, s: (w.every(function (y) { return l.indexOf(y) > -1; }) ? 0 : 10) + T.indexOf(t) }); }); }); out.sort(function (a, b) { return a.s - b.s; });
      box.innerHTML = out.length ? UL(out.slice(0, 40), function (x) { var r = x.r; return '<li><button type="button" class="l" data-a="open"' + idA(r.id) + '>' + esc(X.label(r)) + '</button> ' + tag(X.DT[r.t].n, 'x') + '<small>' + esc([lab(r['case']), r.t !== 'case' && lab(r.client), r.no, r.date && fmt(r.date)].filter(Boolean).join(' · ')) + '</small></li>'; }) + (out.length > 40 ? '<p class="em">عُرض أول 40 من ' + out.length + '. زد كلمة لتضييق البحث.</p>' : '') : '<p class="em">لا نتيجة في السجلات التي تطّلع عليها.</p>';
    };
    box.addEventListener('click', function (e) { if (e.target.closest('[data-a]')) setTimeout(function () { d.close(); }, 0); }, true); q.focus();
  };
  document.addEventListener('keydown', function (e) { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.code === 'KeyK' && X.S.ready) { e.preventDefault(); A.find(); } });
  A.help = function () { window.open('/office-help', '_blank', 'noopener'); };

  // ================= الأتعاب =================
  function billed() { var o = {}; all('fee').forEach(function (f) { (f.tids || []).forEach(function (i) { o[i] = 1; }); }); return o; }
  A.bill = function () {
    var done = billed(), by = {}, O = {}; all('time').forEach(function (t) { var c = get(t['case']); if (t.bill && !done[t.id] && c && c.client) (by[c.client] = by[c.client] || []).push(t); }); Object.keys(by).forEach(function (k) { O[k] = lab(k) + ' (' + X.hrs(sum(by[k], function (t) { return t.min; })) + ')'; });
    if (!Object.keys(O).length) return toast('لا توجد ساعات تُحتسب على العملاء ولم تُحوَّل بعد.');
    var d = dlg('تحويل الساعات إلى أتعاب', '<form class="f"><label>العميل<select name="k">' + X.opts(O) + '</select></label><label>أجر الساعة لما لم يُسجَّل أجره<input name="r" inputmode="decimal"></label><div class="w" data-l></div><p class="w em">يُنشأ مستحق على العميل بمجموعها يستحق اليوم. وإن كان المكتب خاضعًا للضريبة فأضفها من تعديل الاتفاق.</p>' + acts('<button class="b">أنشئ المستحق</button>') + '</form>'), f = d.querySelector('form'), box = d.querySelector('[data-l]');
    function amt(t) { return Math.round((t.rate || num(f.elements.r.value)) * t.min / 60 * 100) / 100; }
    function show(e) { var a = by[f.elements.k.value].sort(X.by('date')), on = {}; [].forEach.call(box.querySelectorAll('input'), function (i) { on[i.value] = i.checked; }); box.innerHTML = '<ul class="ls">' + a.map(function (t) { return '<li><label class="ck"><input type="checkbox" value="' + t.id + '"' + (on[t.id] === false ? '' : ' checked') + '><span>' + esc(t.desc) + '</span></label><span class="m">' + (amt(t) ? mon(amt(t)) : tag('دون أجر', 'y')) + '</span><small>' + esc([lab(t['case']), who(t.who), fmt(t.date), X.hrs(t.min)].join(' · ')) + '</small></li>'; }).join('') + '</ul><p><b>المجموع: ' + mon(sum(a.filter(function (t) { return on[t.id] !== false; }), amt)) + '</b></p>'; }
    f.elements.k.onchange = function () { box.innerHTML = ''; show(); }; f.elements.r.oninput = show; box.onchange = show; show();
    onForm(d, async function (e) {
      var ids = [].map.call(box.querySelectorAll('input:checked'), function (i) { return i.value; }), a = by[e.k.value].filter(function (t) { return ids.indexOf(t.id) > -1; }), n = sum(a, amt), cs = {}; if (!a.length) return 'علّم ساعة واحدة على الأقل.'; if (a.some(function (t) { return !amt(t); })) return 'اكتب أجر الساعة لما لم يُسجَّل أجره، أو أزل علامته.'; a.forEach(function (t) { cs[t['case']] = 1; }); cs = Object.keys(cs);
      await X.save('fee', null, { client: e.k.value, 'case': cs.length === 1 ? cs[0] : '', title: 'ساعات عمل حتى ' + fmt(a.map(function (t) { return t.date; }).sort().pop()), kind: 'بالساعة', total: n, date: today(), sched: [{ d: today(), a: n }], notes: a.map(function (t) { return fmt(t.date) + ': ' + t.desc + ' (' + X.hrs(t.min) + '، ' + mon(amt(t)) + ')'; }).join('\n').slice(0, 50000), tids: a.map(function (t) { return t.id; }) }); d.close(); toast('أُنشئ مستحق بمبلغ ' + mon(n));
    });
  };
  A.claim = function (b) {
    var f = get(b.dataset.id), s = X.feeState(f), k = get(f.client) || {}, t = today(), rows = (f.sched || []).filter(function (x) { return x.a; }), due = s.late || s.left;
    var d = dlg('مطالبة بأتعاب', '<p>إلى: <b>' + esc(k.name || lab(f.client)) + '</b><br>عن: ' + esc(f.title) + '</p><div class="kp"><div><b>' + mon(f.total) + '</b><span>المتفق عليه</span></div><div><b>' + mon(s.paid) + '</b><span>المدفوع</span></div><div class="w"><b>' + mon(due) + '</b><span>' + (s.late ? 'المتأخر' : 'الباقي') + '</span></div></div><div class="ac"><button type="button" class="b" data-p>اطبعها</button>' + (k.phone ? '<a class="b g" target="_blank" rel="noopener noreferrer" href="' + esc(X.wa(k.phone, 'السلام عليكم ' + k.name + '،\nنفيدكم بأن المستحق من أتعاب «' + f.title + '» هو ' + mon(due) + '. نأمل سداده أو التواصل معنا بشأنه.\n' + X.S.name)) + '">جهّز رسالة واتساب</a>' : '') + '</div><p class="em">لا تُرسل الرسالة إلا بضغطك في واتساب.</p>', 'sm');
    d.querySelector('[data-p]').onclick = function () {
      d.close(); X.print('<h1>مطالبة بأتعاب</h1><p>التاريخ: ' + esc(fmt(t)) + ' الموافق ' + esc(hij(t)) + '<br>السادة/ <b>' + esc(k.name) + '</b></p><p>السلام عليكم ورحمة الله وبركاته، وبعد:</p><p>إشارةً إلى اتفاق الأتعاب «' + esc(f.title) + '»' + (f.date ? ' المؤرخ ' + esc(fmt(f.date)) : '') + (f['case'] ? ' في ' + esc(lab(f['case'])) : '') + '، نفيدكم بالآتي:</p><table><tr><th>المتفق عليه</th><td>' + mon(f.total) + '</td></tr><tr><th>المدفوع</th><td>' + mon(s.paid) + '</td></tr><tr><th>الباقي</th><td>' + mon(s.left) + '</td></tr>' + (s.late ? '<tr><th>المتأخر منه</th><td>' + mon(s.late) + '</td></tr>' : '') + '</table>' +
        (rows.length ? '<h2>الدفعات</h2><table><tr><th>تاريخ الاستحقاق</th><th>المبلغ</th></tr>' + rows.map(function (x) { return '<tr><td>' + esc(fmt(x.d)) + '</td><td>' + mon(x.a) + '</td></tr>'; }).join('') + '</table>' : '') + (f.tids ? '<h2>تفصيل الساعات</h2><p style="white-space:pre-line">' + esc(f.notes) + '</p>' : '') + '<p>نأمل سداد ' + (s.late ? 'المتأخر' : 'الباقي') + ' أو التواصل معنا بشأنه.</p><p>وتفضلوا بقبول التحية والتقدير.</p><p class="fo">مطالبة بين المكتب وعميله، وليست فاتورة ضريبية.</p>');
    };
  };

  // ================= التقارير =================
  function pct(a, b) { return Math.min(100, Math.floor(a / b * 100)); }
  function reps() {
    var h = '', cs = all('case'), o = {}, m = {}, t = today(); cs.forEach(function (c) { if (c.out) o[X.OUT[c.out]] = (o[X.OUT[c.out]] || 0) + 1; });
    cs.filter(X.isOpen).forEach(function (c) { var w = who(c.lead) || 'غير محدد'; m[w] = m[w] || [0, 0, 0]; m[w][0]++; }); all('event').forEach(function (e) { if (!e.done && e.kind === 'hearing' && e.date >= t && days(e.date) <= 30) { var w = who(e.who) || 'غير محدد'; m[w] = m[w] || [0, 0, 0]; m[w][1]++; } }); all('task').forEach(function (k) { if (!k.done && k.due && k.due < t) { var w = who(k.who) || 'غير محدد'; m[w] = m[w] || [0, 0, 0]; m[w][2]++; } });
    // بحسب الفرع: يظهر متى كُتب فرع في قضية واحدة على الأقل. والاتفاق يتبع فرع قضيته
    var bn = {}; cs.forEach(function (c) { if (c.br) bn[c.br] = 1; });
    if (Object.keys(bn).length) {
      var fb0 = function (r) { return (X.S.recs[r['case']] || {}).br || 'دون فرع'; }, B0 = {}, row = function (k) { return B0[k] = B0[k] || { a: 0, h: 0, l: 0, due: 0, got: 0 }; };
      cs.filter(X.isOpen).forEach(function (c) { row(c.br || 'دون فرع').a++; }); all('event').forEach(function (e) { if (!e.done && e.kind === 'hearing' && e.date >= t && days(e.date) <= 30) row(fb0(e)).h++; }); all('task').forEach(function (k) { if (!k.done && k.due && k.due < t) row(fb0(k)).l++; });
      if (X.canFin()) all('fee').forEach(function (f) { var x = F.dues(f.sched, X.feeState(f).paid, t), q = row(fb0(f)); q.due = X.add(q.due, x.due); q.got = X.add(q.got, x.got); });
      h += sec('الفروع', X.table(['الفرع', 'ملفات قائمة', 'جلسات في 30 يومًا', 'مهام متأخرة'].concat(X.canFin() ? ['نسبة التحصيل'] : []), Object.keys(B0).sort(function (a, b) { return B0[b].a - B0[a].a; }).map(function (k) { var q = B0[k]; return [esc(k), q.a, q.h, q.l ? tag(q.l, 'r') : 0].concat(X.canFin() ? [q.due ? pct(q.got, q.due) + '%' : ''] : []); })));
    }
    h += sec('عبء العمل', X.table(['العضو', 'ملفات قائمة', 'جلسات في 30 يومًا', 'مهام متأخرة'], Object.keys(m).map(function (k) { return [esc(k), m[k][0], m[k][1], m[k][2] ? tag(m[k][2], 'r') : 0]; }))) + sec('نتائج القضايا المسجّلة', X.bars(o));
    if (X.canFin()) {
      var g = { cur: 0, a: 0, b: 0, c: 0, d: 0 }; all('fee').forEach(function (f) { var x = F.ages(f.total || 0, f.sched, X.feeState(f).paid, t); Object.keys(g).forEach(function (k) { g[k] = X.add(g[k], x[k]); }); });
      var dg = { due: 0, got: 0 }; all('fee').forEach(function (f) { var x = F.dues(f.sched, X.feeState(f).paid, t); dg.due = X.add(dg.due, x.due); dg.got = X.add(dg.got, x.got); });
      if (dg.due) h += sec('نسبة التحصيل', '<p>حُصّل <b>' + mon(dg.got) + '</b> من <b>' + mon(dg.due) + '</b> حلّ موعدها، أي <b>' + pct(dg.got, dg.due) + '%</b>.</p><div class="pg" role="img" aria-label="حُصّل ' + pct(dg.got, dg.due) + '%"><i style="width:' + pct(dg.got, dg.due) + '%"></i></div><p class="em">تُحسب من الدفعات التي حلّ موعدها. والاتفاق الذي لم تُحدد دفعاته يُحسب منه ما قُبض وحده.</p>');
      h += sec('أعمار المستحقات على العملاء', X.bars({ 'لم يحل موعده': g.cur, 'متأخر حتى 30 يومًا': g.a, '31 إلى 60 يومًا': g.b, '61 إلى 90 يومًا': g.c, 'أكثر من 90 يومًا': g.d }, mon) + '<p class="em">يُحسب التأخر من مواعيد الدفعات في اتفاق الأتعاب، وتُخصم المقبوضات من أقدمها.</p>');
      var pr = cs.map(function (c) { var fs = of('fee', 'case', c.id), inn = sum(fs, function (f) { return X.feeState(f).paid; }), out = sum(of('exp', 'case', c.id).filter(function (x) { return !x.rb; }), X.amt); return { c: c, i: inn, o: out, h: sum(of('time', 'case', c.id), function (x) { return x.min; }) }; }).filter(function (x) { return x.i || x.o; }).sort(function (a, b) { return (b.i - b.o) - (a.i - a.o); }).slice(0, 15);
      h += sec('المقبوض من كل قضية بعد مصروفاتها', X.table(['القضية', 'المقبوض', 'مصروفات على المكتب', 'الصافي', 'الساعات'], pr.map(function (x) { return [L(x.c.id), mon(x.i), mon(x.o), '<b>' + mon(X.add(x.i, -x.o)) + '</b>', X.hrs(x.h)]; })));
    }
    return h;
  }
  // سجل تدريب المتدرب في مدة يختارها المشرف: مما سُجّل في البرنامج وحده، ويراجعه المشرف ويوقعه
  A.trep = function () {
    var S = X.S, T = {}, t0 = today(); S.off.uids.forEach(function (u) { if (X.isL() || u === S.uid) T[u] = who(u); }); var first = Object.keys(T).filter(function (u) { return S.off.roles[u] === 'trainee'; })[0] || S.uid;
    var d = dlg('سجل أعمال التدريب', '<form class="f"><label class="w">العضو<select name="u">' + X.opts(T, first) + '</select></label><label>من' + X.DI('a', addD(t0, -90), 1) + '</label><label>إلى' + X.DI('b', t0, 1) + '</label><p class="em w">يجمع ما سُجّل باسمه في المدة: الجلسات والإجراءات والمهام المنجزة والمسودات وساعات العمل. راجعه قبل توقيعه، فهو كشف داخلي ولا يغني عن نماذج الجهة المختصة.</p>' + acts('<button class="b">Word</button><button type="button" class="b g" data-p>اطبعه</button>') + '</form>', 'sm'), f = d.querySelector('form').elements;
    function blocks() {
      var u = f.u.value, a = f.a.value, b = f.b.value, o = [{ k: 'title', r: [{ t: 'سجل أعمال التدريب' }] }], sup = (S.off.sup || {})[u], inn = function (x) { return x && x >= a && x <= b; }, dt = function (x) { return U.iso(new Date(U.ms(x))); }, n = 0; if (!a || !b || a > b) return null;
      function part(t, l) { if (!l.length) return; n += l.length; o.push({ k: 'h1', r: [{ t: t + ' (' + l.length + ')' }] }); l.sort(function (x, y) { return x[0].localeCompare(y[0]); }).forEach(function (x) { put(o, 'li', x[1], fmt(x[0])); }); }
      put(o, 'p', who(u), 'الاسم'); if (sup) put(o, 'p', who(sup), 'المحامي المشرف'); put(o, 'p', S.name, 'المكتب'); put(o, 'p', fmt(a) + ' إلى ' + fmt(b), 'المدة'); var tm = all('time').filter(function (x) { return x.who === u && inn(x.date); }); put(o, 'p', X.hrs(sum(tm, function (x) { return x.min; })), 'مجموع ساعات العمل المسجلة');
      var ev = all('event').filter(function (e) { return e.who === u && e.done && inn(e.date); }), cs = function (r) { return r['case'] ? '، ' + lab(r['case']) : ''; };
      part('الجلسات', ev.filter(function (e) { return e.kind === 'hearing'; }).map(function (e) { return [e.date, e.title + cs(e)]; })); part('الاجتماعات والإجراءات', ev.filter(function (e) { return e.kind !== 'hearing' && e.kind !== 'deadline'; }).map(function (e) { return [e.date, e.title + cs(e)]; }));
      part('المسودات', all('draft').filter(function (r) { return r.cr === u && inn(dt(r.at)); }).map(function (r) { return [dt(r.at), r.title + cs(r) + (r.st === 'ok' ? '، اعتمدها ' + (r.apBy || who(r.ok)) : '')]; })); part('المهام المنجزة', all('task').filter(function (r) { return r.who === u && r.done && inn(dt(r.upd)); }).map(function (r) { return [dt(r.upd), r.title + cs(r)]; }));
      part('ساعات العمل', tm.map(function (x) { return [x.date, x.desc + cs(x) + '، ' + X.hrs(x.min)]; })); if (!n) return 0; put(o, 'p', 'توقيع المتدرب: ....................          توقيع المحامي المشرف: ....................'); return o;
    }
    function go(fn) { var o = blocks(); if (!o) { d.querySelector('.er').textContent = o === 0 ? 'لا أعمال مسجلة باسمه في هذه المدة.' : 'راجع تاريخي المدة.'; return; } fn(o); d.close(); }
    onForm(d, async function () { go(function (o) { window.ALDOCX.save('سجل أعمال التدريب ' + who(f.u.value), o); X.log('export', 'training'); }); }); d.querySelector('[data-p]').onclick = function () { go(function (o) { setTimeout(function () { X.print(window.ALDOCX.html(o)); }, 50); }); };
  };
  A.crep = function (b) {
    var k = get(b.dataset.id), d = dlg('تقرير قضايا العميل', '<form class="f"><label class="w">الملفات<select name="s">' + X.opts({ open: 'القائمة وحدها', all: 'كلها' }, 'open') + '</select></label><label class="ck w"><input type="checkbox" name="i"><span>أدرج ما تم داخليًا في الجلسات (للمكتب، لا للعميل)</span></label><div class="ac w"><p class="er" role="alert"></p><button class="b">Word</button><button type="button" class="b g" data-p>اطبعه</button></div></form>', 'sm'), f = d.querySelector('form');
    function blocks() {
      var e = f.elements, cs = of('case', 'client', k.id).filter(function (c) { return e.s.value === 'all' ? c.status !== 'lead' : X.isOpen(c); }).sort(X.by('ref')), o = [{ k: 'title', r: [{ t: 'تقرير بحالة القضايا' }] }]; if (!cs.length) return null; put(o, 'p', k.name, 'العميل'); put(o, 'p', fmt(today()) + ' الموافق ' + hij(today()), 'التاريخ'); put(o, 'p', String(cs.length), 'عدد الملفات');
      cs.forEach(function (c, i) {
        var ev = of('event', 'case', c.id).filter(function (x) { return x.kind === 'hearing'; }).sort(X.evd), nx = ev.filter(function (x) { return !x.done && x.date >= today(); })[0], ls = ev.filter(function (x) { return x.done || x.date < today(); }).pop(), t = ls && (e.i.checked ? ls.res || ls.pub : ls.pub); put(o, 'h1', (i + 1) + '. ' + c.title);
        [['رقم القضية', c.no], ['المحكمة', [c.court, c.circ].filter(Boolean).join('، ')], ['صفتكم', c.side], ['الخصم', names(c)], ['الحالة', c.status === 'done' ? 'منتهية' : c.stage], ['قيمة المطالبة', c.value ? mon(c.value) : ''], ['آخر جلسة', ls ? fmt(ls.date) + (t ? '. ' + t : '') : ''], ['الجلسة القادمة', nx ? fmt(nx.date) + ' الموافق ' + hij(nx.date) + (nx.time ? '، الساعة ' + nx.time : '') : ''], ['منطوق الحكم', c.judg], ['المحصَّل من التنفيذ', (c.excol || []).length ? mon(sum(c.excol, X.amt)) + (c.examt ? ' من ' + mon(c.examt) : '') : ''], ['المطلوب منكم', (c.need || []).map(function (n) { return n.t; }).filter(Boolean).join('، ')]].forEach(function (x) { if (x[1]) put(o, 'p', x[1], x[0]); });
      }); put(o, 'p', X.S.name); return o;
    }
    onForm(d, async function () { var o = blocks(); if (!o) return 'لا توجد ملفات بهذا الاختيار.'; window.ALDOCX.save('تقرير قضايا ' + k.name, o); X.log('export', 'client', k.id); d.close(); });
    d.querySelector('[data-p]').onclick = function () { var o = blocks(); if (!o) { d.querySelector('.er').textContent = 'لا توجد ملفات بهذا الاختيار.'; return; } d.close(); X.print(window.ALDOCX.html(o)); };
  };

  // ================= الاستيراد =================
  var STX = { stage: [[/ابتدائي|اولي/, 'الدرجة الأولى'], [/استئناف/, 'الاستئناف'], [/عليا|نقض/, 'النقض'], [/تنفيذ/, 'التنفيذ'], [/صلح|تسويه/, 'صلح أو تسوية'], [/تحكيم/, 'تحكيم'], [/التماس/, 'التماس إعادة النظر']], status: [[/منته|مغلق|محكوم|مقفل|closed/, 'done'], [/موقوف|معلق/, 'hold'], [/محتمل|جديد/, 'lead'], [/قائم|جاري|مفتوح|منظور|متداول|قيد النظر|open|active/, 'open']], kind: [[/شرك|مؤسس|منشا|اعتبار/, 'c'], [/فرد|شخص/, 'p']], mk: [[/استشار/, 'con'], [/عقد/, 'ctr'], [/قضي|دعو/, 'lit'], [/تحصيل/, 'col']], ek: [[/مهله|اعتراض/, 'deadline'], [/اجتماع/, 'meeting'], [/جلس/, 'hearing']] };
  function fields(t) { return X.DT[t].f.filter(function (f) { return ['laws', 'excol', 'need', 'poas', 'x', 'done', 'basis', 'pub'].indexOf(f.k) < 0; }); }
  A.imp = function (b) {
    var t = b.dataset.t, d = dlg('استيراد ' + X.DT[t].p, '<p>اختر ملف Excel ‏(xlsx) أو CSV، وليكن أول سطر فيه عناوين الأعمدة بأي تسمية. يُقرأ الملف في متصفحك ولا يُرفع.</p><div class="ac"><button type="button" class="b" data-f>اختر الملف</button><button type="button" class="b g" data-a="tplc" data-t="' + t + '">نزّل قالبًا فارغًا</button></div><details class="gr" style="margin-top:12px"><summary>أو الصق الجدول هنا</summary><textarea data-p rows="6" style="width:100%" aria-label="الجدول الملصق"></textarea><div class="ac" style="margin-top:8px"><button type="button" class="b g" data-g>اقرأ الملصق</button></div></details>' + (t === 'event' ? '<p class="em">يُربط الموعد بقضيته برقمها أو عنوانها، فاستورد القضايا أولًا.</p>' : t === 'case' ? '<p class="em">يُنشأ العميل تلقائيًا إن لم يكن مسجلًا، وتُتخطى القضية المكررة برقمها.</p>' : ''), 'sm');
    function next(o) { if (!o) return; if (o.rows.length < 2) return toast('لم أجد في الملف سطر عناوين وبيانات تحته.'); if (o.rows.length > 5001) return toast('الملف أكبر من 5000 سطر. قسّمه ثم استورد كل جزء.'); d.close(); mapping(t, o); }
    d.querySelector('[data-f]').onclick = async function () {
      var f = await X.pick('.xlsx,.csv,.tsv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'), s; if (!f) return; if (f.size > 2e7) return toast('الملف أكبر من 20 ميجابايت.'); var u = await f.arrayBuffer(), h = new Uint8Array(u, 0, Math.min(4, u.byteLength));
      try { if (h[0] === 0x50 && h[1] === 0x4b) return next(await F.readXlsx(u)); if (h[0] === 0xd0 && h[1] === 0xcf) return toast('هذه صيغة Excel القديمة (xls) أو ملف محمي بكلمة مرور. احفظه بصيغة xlsx دون حماية ثم أعد المحاولة.'); } catch (e) { return toast('تعذرت قراءة الملف. احفظه بصيغة CSV ثم أعد المحاولة.'); }
      try { s = new TextDecoder('utf-8', { fatal: true }).decode(u); } catch (e) { s = new TextDecoder('windows-1256').decode(u); } next({ rows: F.parseCsv(s) });
    };
    d.querySelector('[data-g]').onclick = function () { next({ rows: F.parseCsv(d.querySelector('[data-p]').value) }); };
  };
  function mapping(t, o) {
    var FS = fields(t), head = o.rows[0], body = o.rows.slice(1), g = F.guess(t, FS, head), O = {}; FS.forEach(function (f) { O[f.k] = f.l + (f.r ? ' *' : ''); });
    var d = dlg('مطابقة الأعمدة', '<form><p>طابق كل عمود بخانته في البرنامج. ما تتركه «تجاهل» لا يُستورد.</p>' + X.table(['العمود في ملفك', 'مثال منه', 'خانته في البرنامج'], head.map(function (h, i) { return [esc(h || 'عمود ' + (i + 1)), esc(String((body.filter(function (r) { return String(r[i] || '').trim(); })[0] || [])[i] || '').slice(0, 60)), '<select data-m="' + i + '" aria-label="خانة ' + esc(h) + '">' + X.opts(O, g[i], 'تجاهل') + '</select>']; })) + acts('<button class="b">تابع</button>') + '</form>');
    onForm(d, async function () {
      var map = [].map.call(d.querySelectorAll('[data-m]'), function (s) { return s.value; }), used = map.filter(Boolean), miss = FS.filter(function (f) { return f.r && used.indexOf(f.k) < 0 && !(t === 'event' && f.k === 'title'); }); if (miss.length) return 'حدد عمود: ' + miss.map(function (f) { return f.l; }).join('، ') + '.'; if (new Set(used).size !== used.length) return 'اختيرت خانة واحدة لأكثر من عمود.';
      var r = build(t, body, map, FS, o.d1904); if (!r.items.length) return 'لا يوجد في الملف سجل جديد. ' + (r.why.length ? 'أمثلة لما تُخطي: ' + r.why.slice(0, 3).join('؛ ') : ''); d.close();
      if (!await X.ask('استيراد ' + X.DT[t].p, '<p>سيُضاف ' + r.items.length + ' من ' + X.DT[t].p + (r.nc.length ? '، ومعها عملاء جدد عددهم ' + r.nc.length : '') + '.</p>' + (r.why.length ? '<details open><summary>سيُتخطى ' + r.why.length + '</summary><ul>' + r.why.slice(0, 30).map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') + (r.why.length > 30 ? '<li>وغيرها</li>' : '') + '</ul></details>' : '') + (r.nd ? '<p class="nt">لم تُقرأ ' + r.nd + ' قيمة من التواريخ أو القوائم، فستُحفظ كما وردت ضمن نص السجل.</p>' : '') + (r.cf.length ? '<p class="nt e">احتمال تعارض مصالح: ' + esc(r.cf.slice(0, 10).join('، ')) + '. راجعها في «فحص التعارض» بعد الاستيراد.</p>' : ''), 'استورد')) return;
      toast('جارٍ الاستيراد…'); await X.write(r.nc.concat(r.items), 'import'); toast('استُورد ' + (r.nc.length + r.items.length) + ' سجلًا');
    });
  }
  function build(t, body, map, FS, d1904) {
    var K = {}, nc = [], items = [], why = [], nd = 0, cl = {}, nos = {}, ti = {}, evs = {}, cf = []; FS.forEach(function (f) { K[f.k] = f; }); all('client').forEach(function (c) { cl[nz(c.name)] = c.id; }); all('case').forEach(function (c) { if (c.no) nos[nz(c.no)] = c.id; ti[nz(c.title)] = c.id; }); all('event').forEach(function (e) { evs[e['case'] + e.date + (e.time || '')] = 1; });
    body.forEach(function (r, ix) {
      var o = {}, raw = [], id = window.DW.id(), ref = '', line = 'السطر ' + (ix + 2);
      map.forEach(function (k, i) {
        var f = K[k], v = String(r[i] == null ? '' : r[i]).trim().replace(/^'(?=[=+\-@])/, ''), x; if (!f || !v) return; function keep() { nd++; raw.push(f.l + ' كما ورد في الملف: ' + v); }
        if (f.t === 'date') { x = F.anyDate(v, true, d1904); if (x) o[k] = x; else keep(); } else if (f.t === 'time') { x = F.anyTime(v); if (x) o[k] = x; else keep(); } else if (f.t === 'num') o[k] = num(v); else if (f.t === 'ref') ref = v;
        else if (f.t === 'sel') { var a = Array.isArray(f.o) ? f.o.map(function (y) { return [y, y]; }) : Object.keys(f.o).map(function (y) { return [y, f.o[y]]; }), h = a.filter(function (y) { return nz(y[1]) === nz(v); })[0], s = (STX[t === 'event' && k === 'kind' ? 'ek' : k] || []).filter(function (y) { return y[0].test(nz(v)); })[0]; if (h) o[k] = h[0]; else if (s) o[k] = s[1]; else keep(); }
        else if (f.t === 'mem') { x = Object.keys(X.S.mem).filter(function (m) { return nz(X.S.mem[m]) === nz(v); })[0]; if (x) o[k] = x; else keep(); }
        else if (k === 'opp') o.opp = v.split(/[؛;\n]/).map(function (y) { var p = y.trim().split(' - '); return { n: p[0].trim(), i: (p[1] || '').trim() }; }).filter(function (y) { return y.n; }); else if (f.t !== 'rows' && f.t !== 'chk') o[k] = (/^\d+\.0+$/.test(v) ? v.replace(/\.0+$/, '') : v).slice(0, f.t === 'area' ? 20000 : 1000);
      });
      if (t === 'client') { if (!o.name) return why.push(line + ': دون اسم'); if (cl[nz(o.name)]) return why.push(line + ': ' + o.name + ' مسجل'); cl[nz(o.name)] = id; o.kind = o.kind || (/^(ال)?(شرك|مؤسس|مجموع|جمعي)/.test(nz(o.name)) ? 'c' : 'p'); if (raw.length) o.notes = [o.notes].concat(raw).filter(Boolean).join('\n'); }
      else if (t === 'case') {
        if (!o.title || !ref) return why.push(line + ': دون ' + (o.title ? 'عميل' : 'عنوان')); if (o.no && nos[nz(o.no)]) return why.push(line + ': رقم القضية ' + o.no + ' مسجل'); if (o.no) nos[nz(o.no)] = id; if (!cl[nz(ref)]) { cl[nz(ref)] = window.DW.id(); nc.push(item('recs', 'client', cl[nz(ref)], { kind: /^(ال)?(شرك|مؤسس|مجموع|جمعي)/.test(nz(ref)) ? 'c' : 'p', name: ref })); }
        o.client = cl[nz(ref)]; o.status = o.status || 'open'; o.stage = o.stage || X.STAGE[0]; o.mk = o.mk || 'lit'; (o.opp || []).forEach(function (p) { if (cl[nz(p.n)]) cf.push(p.n); }); if (raw.length) o.facts = [o.facts].concat(raw).filter(Boolean).join('\n');
      } else {
        o['case'] = nos[nz(ref)] || ti[nz(ref)] || ''; if (!o['case']) return why.push(line + ': لا قضية برقم أو عنوان «' + ref + '»'); if (!o.date) return why.push(line + ': دون تاريخ مقروء'); var key = o['case'] + o.date + (o.time || ''); if (evs[key]) return why.push(line + ': موعد مسجل في ' + fmt(o.date)); evs[key] = 1;
        o.kind = o.kind || 'hearing'; o.title = o.title || X.EV[o.kind] + ' ' + lab(o['case']); o.who = o.who || (get(o['case']) || {}).lead || X.S.uid; if (o.date < today()) o.done = true; if (raw.length) o.res = [o.res].concat(raw).filter(Boolean).join('\n');
      }
      items.push(item('recs', t, id, o));
    });
    return { items: items, nc: nc, why: why, nd: nd, cf: cf };
  }

  // ================= بداية المشترك واشتراكه =================
  function start() {
    var S = X.S, k = 'of_go_' + S.oid; if (X.DEMO || !X.isA() || localStorage.getItem(k)) return ''; var c = all('case').length;
    var G = [['بيانات الترويسة لمطبوعاتك', !!S.head, X.B('go', 'الإعدادات', 'g s', ' data-v="set"')], ['أول عميل، أو استيراد عملائك', all('client').length > 0, X.addB('client', null, 'أضف').replace('class="b "', 'class="b s"') + ' ' + B('imp', 'استورد', 'g s', ' data-t="client"')], ['أول قضية، أو استيراد قضاياك', c > 0, X.addB('case', null, 'أضف').replace('class="b "', 'class="b s"') + ' ' + B('imp', 'استورد', 'g s', ' data-t="case"')], ['أول جلسة أو موعد', all('event').length > 0, X.addB('event', { kind: 'hearing' }, 'أضف').replace('class="b "', 'class="b s"')], ['التذكير بالبريد', !!S.off.rem, B('go', 'فعّله', 'g s', ' data-v="set"')], ['دعوة أعضاء المكتب', S.off.uids.length > 1 || S.inv.length > 0, B('invite', 'ادعُ عضوًا', 'g s')], ['أول نسخة احتياطية', !!localStorage.getItem('of_bk_' + S.oid), B('backup', 'نزّلها', 'g s')]], n = G.filter(function (g) { return g[1]; }).length;
    if (n === G.length) return ''; return sec('تجهيز المكتب: ' + n + ' من ' + G.length, UL(G, function (g) { return '<li>' + (g[1] ? tag('تم', 'k') : tag('بقي', 'x')) + ' <b>' + g[0] + '</b>' + (g[1] || !X.live() ? '' : '<span class="m">' + g[2] + '</span>') + '</li>'; }), B('hidego', 'أخفها', 'g s'));
  }
  A.hidego = function () { localStorage.setItem('of_go_' + X.S.oid, 1); X.paint(); };
  // آخر طلب اشتراك لمنشئ المكتب من /request، ليعرف أين وصل من داخل البرنامج
  var RQ = { 'new': 'وصل طلب اشتراكك، ولسه ما راجعناه.', review: 'نراجع طلب اشتراكك الحين.', accepted: 'قبلنا طلب اشتراكك، وباقي موافقتك على العقد ثم السداد.', paid: 'وصل السداد، ونفعّل الاشتراك على مكتبك.', declined: 'اعتذرنا عن طلب الاشتراك.' };
  function sub() {
    var S = X.S; if (X.DEMO || S.uid !== S.oid) return '';
    if (S.req === undefined) { S.req = null; X.fb.db.collection('requests').where('uid', '==', S.uid).limit(50).get().then(function (q) { var a = q.docs.map(function (d) { return d.data(); }).filter(function (r) { return /^plan-/.test(r.svc) && !r.withdrawn; }).sort(function (x, y) { return U.ms(y.at) - U.ms(x.at); }); S.req = a[0] || null; if (S.req && X.S === S) X.draw(); }, function () {}); }
    var r = S.req, on = S.off.plan === 'sub' && X.live(); return r && RQ[r.status] && !(on && r.status === 'paid') ? '<p class="nt">' + RQ[r.status] + ' <a href="/request" target="_blank" rel="noopener">تفاصيل الطلب</a></p>' : '';
  }
  return { acts: actList, line: line, exec: exec, poas: poas, reps: reps, start: start, sub: sub };
};
