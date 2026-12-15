/* الحاسبة العمالية – كبسولات قانونية. حساب تقديري وفق نظام العمل السعودي (المواد 2، 53، 74–88، 107، 109، 111، 116). */
(function () {
  var $ = function (i) { return document.getElementById(i); };
  var num = function (i) { var v = parseFloat(($(i) || {}).value); return isNaN(v) || v < 0 ? 0 : v; };
  var fmt = function (n) { return n.toLocaleString('ar-SA', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var n2 = function (n) { return n.toLocaleString('ar-SA', { maximumFractionDigits: 4 }); };
  var LAW = ($('eosf') && $('eosf').getAttribute('data-law')) || '', LN = 'نظام العمل';
  var aL = function (n) { return LAW ? '<a class="lawref" href="' + LAW + '#a' + n + '" target="_blank" rel="noopener">المادة (' + n + ')</a>' : 'المادة (' + n + ')'; };
  var lk = function (t) { return String(t).replace(/\(([^()]*?م\d+[^()]*)\)/g, function (_, inner) { return '(' + inner.replace(/م(\d+)/g, function (_, n) { return aL(n); }) + ' من ' + LN + ')'; }); };
  // ===== التقويم: ميلادي وهجري (أم القرى) =====
  var HF = new Intl.DateTimeFormat('en-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'numeric', day: 'numeric', timeZone: 'UTC' });
  var HM = ['محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر', 'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان', 'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة'];
  function g2h(dt) { var p = {}; HF.formatToParts(dt).forEach(function (x) { p[x.type] = x.value; }); return { y: +p.year, m: +p.month, d: +p.day }; }
  function h2g(y, m, d) {
    if (!(y > 1300 && y < 1600 && m >= 1 && m <= 12 && d >= 1 && d <= 30)) return null;
    var jd = d + Math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + Math.floor((3 + 11 * y) / 30) + 1948439.5 - 1;
    var t = Math.round((jd - 2440587.5)) * 864e5;
    for (var i = 0; i < 6; i++) {
      var h = g2h(new Date(t)), diff = (y - h.y) * 354 + (m - h.m) * 29.5 + (d - h.d);
      if (!diff) return new Date(t);
      t += Math.round(diff) * 864e5;
    }
    for (var k = -3; k <= 3; k++) { var q = g2h(new Date(t + k * 864e5)); if (q.y === y && q.m === m && q.d === d) return new Date(t + k * 864e5); }
    return null;
  }
  var gstr = function (d) { return d.toLocaleDateString('ar-SA-u-ca-gregory', { timeZone: 'UTC', year: 'numeric', month: 'long', day: 'numeric' }) + 'م'; };
  var hstr = function (d) { var h = g2h(d); return h.d.toLocaleString('ar-SA') + ' ' + HM[h.m - 1] + ' ' + String(h.y).replace(/\d/g, function (c) { return '٠١٢٣٤٥٦٧٨٩'[c]; }) + 'هـ'; };
  var dstr = function (d) { return gstr(d) + ' الموافق ' + hstr(d); };
  var iso = function (d) { return d.toISOString().slice(0, 10); };
  // حقول هجرية بجوار كل تاريخ
  ['d1', 'd2', 'd3'].forEach(function (id) {
    var inp = $(id), box = document.createElement('span'); box.className = 'hj'; box.hidden = true;
    var days = ''; for (var i = 1; i <= 30; i++) days += '<option>' + i + '</option>';
    box.innerHTML = '<select class="hd" aria-label="اليوم">' + days + '</select><select class="hm" aria-label="الشهر">' + HM.map(function (m, i) { return '<option value="' + (i + 1) + '">' + m + '</option>'; }).join('') + '</select><input class="hy" type="number" min="1350" max="1500" placeholder="1446" aria-label="السنة الهجرية" inputmode="numeric">';
    var conv = document.createElement('small'); conv.className = 'conv';
    inp.after(box); box.after(conv);
    var fromH = function () {
      var g = h2g(+box.querySelector('.hy').value, +box.querySelector('.hm').value, +box.querySelector('.hd').value);
      inp.value = g ? iso(g) : ''; conv.textContent = g ? 'يوافق ' + gstr(g) : (box.querySelector('.hy').value ? 'تاريخ هجري غير صحيح (قد لا يكون الشهر ثلاثين يومًا)' : '');
    };
    box.addEventListener('change', fromH); box.querySelector('.hy').addEventListener('input', fromH);
    inp.addEventListener('change', function () { var d = new Date(inp.value); conv.textContent = isNaN(d) ? '' : 'يوافق ' + hstr(d); });
    inp._sync = function (toH) {
      var d = new Date(inp.value);
      if (toH && !isNaN(d)) { var h = g2h(d); box.querySelector('.hy').value = h.y; box.querySelector('.hm').value = h.m; box.querySelector('.hd').value = h.d; }
      box.hidden = !toH; inp.hidden = toH;
      conv.textContent = isNaN(d) ? '' : 'يوافق ' + (toH ? gstr(d) : hstr(d));
    };
  });
  function syncCal() { var h = $('cal').value === 'h'; ['d1', 'd2', 'd3'].forEach(function (id) { $(id)._sync(h); }); }
  $('cal').addEventListener('change', function () { syncCal(); $('yb').value = $('cal').value; });
  // حكم المكافأة لكل سبب: full = كاملة (م84)، resign = بحسب م85، none = لا مكافأة. by = من أنهى العلاقة (لمواعيد م88).
  // حكم المكافأة لكل سبب: full = كاملة (م84)، resign = بحسب م85، none = لا مكافأة. by = من أنهى العلاقة (لمواعيد م88).
  var R = {
    resign:  { t: 'استقالة العامل (م74 فقرة 3 مكرر، م79 مكرر)', a: 'resign', by: 'w' },
    prob:    { t: 'إنهاء العقد خلال فترة التجربة (م53)', a: 'none', by: 'e', why: 'لا مكافأة عند الإنهاء خلال التجربة (م53، وم80 فقرة 6)' },
    agree:   { t: 'اتفاق الطرفين (م74 فقرة 1)', a: 'full', by: 'e' },
    m80:     { t: 'فسخ صاحب العمل العقد في إحدى حالات م80', a: 'none', by: 'e', why: 'لا مكافأة إذا ثبتت إحدى حالات المادة (80) وأُتيحت للعامل فرصة إبداء أسباب معارضته' },
    expiry:  { t: 'انتهاء مدة العقد (م74 فقرة 2)', a: 'full', by: 'e' },
    retire:  { t: 'بلوغ العامل سن التقاعد (م74)', a: 'full', by: 'e' },
    close:   { t: 'إغلاق المنشأة نهائيًا (م74)', a: 'full', by: 'e' },
    activity:{ t: 'إنهاء النشاط الذي يعمل فيه العامل (م74)', a: 'full', by: 'e' },
    m77:     { t: 'إنهاء العقد دون سبب مشروع (م77)', a: 'full', by: 'e', comp: true },
    disab:   { t: 'عجز العامل عن العمل (م79)', a: 'full', by: 'e' },
    death:   { t: 'وفاة العامل (م79)، وتُصرف لورثته', a: 'full', by: 'e' },
    injury:  { t: 'عجز كلي ناتج عن إصابة عمل (م137)', a: 'full', by: 'e' },
    owner:   { t: 'انتقال ملكية المنشأة وعدم موافقة العامل على انتقال حقوقه (م18)', a: 'full', by: 'w' },
    birth:   { t: 'إنهاء العاملة العقد خلال 3 أشهر من الوضع (م87)', a: 'full', by: 'w', why: 'المكافأة كاملة استثناءً من المادة (85) بحكم المادة (87)' },
    marry:   { t: 'إنهاء العاملة العقد خلال 6 أشهر من الزواج (م87)', a: 'full', by: 'w', why: 'المكافأة كاملة استثناءً من المادة (85) بحكم المادة (87)' },
    force:   { t: 'ترك العامل العمل لقوة قاهرة خارجة عن إرادته (م87)', a: 'full', by: 'w', why: 'المكافأة كاملة استثناءً من المادة (85) بحكم المادة (87)' },
    edeath:  { t: 'وفاة صاحب العمل إذا كانت شخصيته محل اعتبار في العقد (م79)', a: 'full', by: 'e' },
    m81:     { t: 'ترك العامل العمل في إحدى حالات م81', a: 'full', by: 'w', why: 'المكافأة كاملة مع احتفاظ العامل بحقوقه النظامية كلها (م81)' }
  };
  var sel = $('r');
  Object.keys(R).forEach(function (k) { var o = document.createElement('option'); o.value = k; o.textContent = R[k].t; sel.appendChild(o); });

  var sel = $('r');
  Object.keys(R).forEach(function (k) { var o = document.createElement('option'); o.value = k; o.textContent = R[k].t; sel.appendChild(o); });

  function wage() {
    var b = num('wb'), al = num('wh') + num('wt') + num('wo'), y = num('wy');
    var tot = b + al;
    $('wtot').textContent = tot ? fmt(tot) + ' ريال' : '—';
    return { basic: b, total: y > 0 ? y / 12 : tot, actual: tot, avg: y > 0 };
  }
  ['wb', 'wh', 'wt', 'wo', 'wy'].forEach(function (i) { $(i).addEventListener('input', wage); });
  function syncType() { $('rem').hidden = $('ct').value !== 'fixed'; }
  $('ct').addEventListener('change', syncType); syncType();

  // مدة الخدمة: سنوات كاملة ثم الأيام الباقية بنسبتها من طول السنة (ميلادية 365 يومًا، أو هجرية بطول سنتها الفعلي)
  function service(a, b, unpaid, hij) {
    var n = 0, t, nx, add;
    if (hij) {
      var h = g2h(a);
      add = function (k) { var y = h.y + k, d = h.d, g = h2g(y, h.m, d); while (!g && d > 29) { d--; g = h2g(y, h.m, d); } return g; };
    } else add = function (k) { var x = new Date(a); x.setUTCFullYear(a.getUTCFullYear() + k); return x; };
    for (;;) { nx = add(n + 1); if (!nx || nx > b) break; n++; }
    t = add(n); nx = add(n + 1);
    var rd = Math.round((b - t) / 864e5), yl = hij ? Math.round((nx - t) / 864e5) : 365;
    var y = n + rd / yl - unpaid / yl;
    return { years: Math.max(y, 0), full: n, days: rd, yl: yl, total: Math.round((b - a) / 864e5) };
  }
  function state() { var s = {}; IDS.forEach(function (i) { if ($(i)) s[i] = $(i).value; }); return s; }
  var IDS = ['wb', 'wh', 'wt', 'wo', 'wy', 'ct', 'r', 'cal', 'yb', 'd1', 'd2', 'd3', 'unpaid', 'leave', 'backm', 'backd', 'oth', 'dh', 'notice', 'dues'];
  var last = null;

  $('go').onclick = function () {
    var W = wage(), a = new Date($('d1').value), b = new Date($('d2').value), k = sel.value, r = R[k], o = $('out');
    o.hidden = false;
    if (!(W.total > 0) || isNaN(a) || isNaN(b) || b <= a || !r) {
      o.innerHTML = '<p>أدخل الأجر الأساسي أو الإجمالي، وتاريخي البداية والنهاية (النهاية بعد البداية)، وسبب انتهاء العلاقة.</p>'; return;
    }
    var hij = $('yb').value === 'h', un = num('unpaid');
    var S = service(a, b, un, hij), y = S.years, w = W.total, rows = [], notes = [], det = [];
    var yN = hij ? 'هجرية' : 'ميلادية';
    // التفصيل: الأجر
    det.push('<b>الأجر:</b> الأساسي ' + fmt(W.basic) + (num('wh') ? ' + السكن ' + fmt(num('wh')) : '') + (num('wt') ? ' + النقل ' + fmt(num('wt')) : '') + (num('wo') ? ' + بدلات أخرى ' + fmt(num('wo')) : '') + ' = <b>' + fmt(W.actual) + '</b> ريال، وهو الأجر الفعلي (م2).' +
      (W.avg ? ' ولأن الأجر متغير: متوسط آخر سنة = ' + fmt(num('wy')) + ' ÷ 12 = <b>' + fmt(w) + '</b> ريال أساسًا للمكافأة (م86).' : '') +
      ' الأجر اليومي = ' + fmt(W.actual) + ' ÷ 30 = <b>' + fmt(W.actual / 30) + '</b> ريال، لأن الشهر ثلاثون يومًا (م2).');
    det.push('<b>مدة الخدمة:</b> من ' + dstr(a) + ' إلى ' + dstr(b) + ' = ' + S.total.toLocaleString('ar-SA') + ' يومًا، منها ' + S.full + ' سنوات ' + yN + ' كاملة و' + S.days + ' يومًا. ' +
      'المدة المحتسبة = ' + S.full + ' + ' + S.days + ' ÷ ' + S.yl + (un ? ' − ' + un + ' ÷ ' + S.yl + ' (إجازات بدون أجر زادت على 20 يومًا، م116)' : '') + ' = <b>' + n2(y) + '</b> سنة.');
    // 1) مكافأة نهاية الخدمة (م84–87)
    var y5 = Math.min(y, 5), yx = Math.max(y - 5, 0), p1 = w / 2 * y5, p2 = w * yx, base = p1 + p2, f = 1, why = 'المكافأة كاملة (م84)', fN = 'كاملة';
    if (r.a === 'none') { f = 0; why = r.why; fN = 'لا تستحق'; }
    else if (r.a === 'resign') {
      if (y < 2) { f = 0; why = 'لا مكافأة لأن الخدمة أقل من سنتين متتاليتين (م85)'; fN = 'لا تستحق'; }
      else if (y <= 5) { f = 1 / 3; why = 'ثلث المكافأة لأن الخدمة من سنتين إلى خمس سنوات (م85)'; fN = 'الثلث'; }
      else if (y < 10) { f = 2 / 3; why = 'ثلثا المكافأة لأن الخدمة أكثر من خمس سنوات وأقل من عشر (م85)'; fN = 'الثلثان'; }
      else why = 'المكافأة كاملة لأن الخدمة عشر سنوات فأكثر (م85)';
    } else if (r.why) why = r.why;
    rows.push(['مكافأة نهاية الخدمة', base * f, why + (f > 0 && f < 1 ? '. المكافأة الكاملة: ' + fmt(base) + ' ريال' : '')]);
    det.push('<b>مكافأة نهاية الخدمة (م84):</b> السنوات الخمس الأولى: نصف الأجر ' + fmt(w / 2) + ' × ' + n2(y5) + ' = ' + fmt(p1) + (yx ? '؛ وما زاد عليها: الأجر كاملًا ' + fmt(w) + ' × ' + n2(yx) + ' = ' + fmt(p2) : '') +
      '؛ المكافأة الكاملة = <b>' + fmt(base) + '</b>. والمستحق بحسب سبب الانتهاء: ' + fN + (f > 0 && f < 1 ? ' = ' + fmt(base) + ' × ' + (f < .5 ? '1/3' : '2/3') + ' = <b>' + fmt(base * f) + '</b>' : f ? ' = <b>' + fmt(base) + '</b>' : '') + '. ' + why + '.');
    // 2) أجر الإجازات غير المستعملة (م111)
    var lv = num('leave');
    if (lv) { rows.push(['أجر الإجازة السنوية المستحقة غير المستعملة', lv * W.actual / 30, lv + ' يومًا × الأجر اليومي (م111)']); det.push('<b>أجر الإجازة (م111):</b> ' + lv + ' يومًا × ' + fmt(W.actual / 30) + ' = <b>' + fmt(lv * W.actual / 30) + '</b>.'); }
    // 3) الأجور المتأخرة
    var bm = num('backm'), bd = num('backd');
    if (bm || bd) { rows.push(['الأجور المتأخرة', (bm * 30 + bd) * W.actual / 30, bm + ' شهر و' + bd + ' يوم بالأجر الإجمالي']); det.push('<b>الأجور المتأخرة:</b> (' + bm + ' × 30 + ' + bd + ') يومًا × ' + fmt(W.actual / 30) + ' = <b>' + fmt((bm * 30 + bd) * W.actual / 30) + '</b>.'); }
    // 4) الأجر الإضافي (م107/1 بعد تعديل 1446هـ)
    var oh = num('oth'), dh = num('dh') || 8;
    if (oh && W.basic) {
      var hr = W.actual / 30 / dh, prem = 0.5 * W.basic / 30 / dh;
      rows.push(['أجر العمل الإضافي', oh * (hr + prem), oh + ' ساعة × (أجر الساعة ' + fmt(hr) + ' + 50% من أجر الساعة الأساسي ' + fmt(prem) + ') (م107)']);
      det.push('<b>الأجر الإضافي (م107):</b> أجر الساعة = ' + fmt(W.actual / 30) + ' ÷ ' + dh + ' = ' + fmt(hr) + '، والزيادة = 50% × (' + fmt(W.basic) + ' ÷ 30 ÷ ' + dh + ') = ' + fmt(prem) + '؛ ' + oh + ' ساعة × ' + fmt(hr + prem) + ' = <b>' + fmt(oh * (hr + prem)) + '</b>.');
    } else if (oh) notes.push('لحساب الأجر الإضافي أدخل الأجر الأساسي منفصلًا عن البدلات، لأن الزيادة 50% تُحسب من الأجر الأساسي (م107).');
    // 5) تعويض مهلة الإشعار (م75–76)
    var nd = num('notice');
    if (nd && $('ct').value === 'open') {
      if (r.by === 'w') { rows.push(['تعويض مهلة الإشعار لصاحب العمل (يُحسم)', -nd * W.actual / 30, 'أنهى العامل العقد دون أن يراعي ' + nd + ' يومًا من مهلة الإشعار (30 يومًا)، فيلتزم بأجرها لصاحب العمل (م75، م76)، ولصاحب العمل حسمه (م88)']); det.push('<b>مهلة الإشعار على العامل (م75، م76):</b> ' + nd + ' يومًا × ' + fmt(W.actual / 30) + ' = <b>' + fmt(nd * W.actual / 30) + '</b> تُحسم من مستحقاته (م88).'); }
      else { rows.push(['تعويض مهلة الإشعار', nd * W.actual / 30, nd + ' يومًا من مهلة الإشعار لم تُراعَ (م76). المهلة 60 يومًا إذا أنهى صاحب العمل العقد (م75)']); det.push('<b>تعويض مهلة الإشعار (م76):</b> ' + nd + ' يومًا × ' + fmt(W.actual / 30) + ' = <b>' + fmt(nd * W.actual / 30) + '</b>.'); }
    }
    // 6) التعويض عن الإنهاء لسبب غير مشروع (م77)
    if (r.comp) {
      var c, cw, cd;
      if ($('ct').value === 'fixed') {
        var e = new Date($('d3').value);
        if (isNaN(e) || e <= b) { c = 0; notes.push('للعقد محدد المدة أدخل تاريخ انتهاء العقد الأصلي لحساب أجر المدة الباقية (م77).'); }
        else { var md = Math.round((e - b) / 864e5); c = md * W.actual / 30; cw = 'أجر المدة الباقية من العقد: ' + md + ' يومًا (م77 فقرة 2)'; cd = 'المدة الباقية من ' + dstr(b) + ' إلى ' + dstr(e) + ' = ' + md + ' يومًا × ' + fmt(W.actual / 30) + ' = ' + fmt(c); }
      } else { c = 15 * W.actual / 30 * y; cw = 'أجر 15 يومًا عن كل سنة خدمة (م77 فقرة 1)'; cd = '15 يومًا × ' + fmt(W.actual / 30) + ' × ' + n2(y) + ' سنة = ' + fmt(c); }
      if (c !== undefined && cw) {
        var min = 2 * W.actual;
        if (c < min) { c = min; cw += '، ورُفع إلى الحد الأدنى: أجر شهرين (م77 فقرة 3)'; cd += '، وهو أقل من أجر شهرين (' + fmt(min) + ') فيُرفع إليه'; }
        rows.push(['التعويض عن الإنهاء لسبب غير مشروع', c, cw + '. ما لم يتضمن العقد تعويضًا محددًا']);
        det.push('<b>التعويض عن الإنهاء لسبب غير مشروع (م77):</b> ' + cd + ' = <b>' + fmt(c) + '</b>.');
      }
    }
    // 7) ديون صاحب العمل بسبب العمل (م88)
    var dues = num('dues');
    if (dues) { rows.push(['ديون لصاحب العمل بسبب العمل (تُحسم)', -dues, 'سلف أو قروض أو مبالغ مستحقة لصاحب العمل بسبب العمل، وله حسمها من مستحقات نهاية الخدمة (م88)']); det.push('<b>ديون صاحب العمل (م88):</b> يُحسم ' + fmt(dues) + '.'); }
    var plus = rows.filter(function (x) { return x[1] > 0; }).reduce(function (s, x) { return s + x[1]; }, 0), minus = rows.filter(function (x) { return x[1] < 0; }).reduce(function (s, x) { return s + x[1]; }, 0);
    var total = plus + minus;
    det.push('<b>الصافي:</b> مجموع المستحقات ' + fmt(plus) + (minus ? ' − الحسومات ' + fmt(-minus) : '') + ' = <b>' + fmt(total) + '</b> ريال.');
    var due = new Date(b); due.setUTCDate(due.getUTCDate() + (r.by === 'w' ? 14 : 7));
    var lvEnt = y >= 5 ? 30 : 21;
    if (W.avg) notes.push('حُسبت المستحقات على متوسط الأجر الشهري في آخر سنة (' + fmt(w) + ' ريال) لأنك أدخلت ما تقاضيته فيها. ويجوز الاتفاق على استبعاد العمولات والنسب من أجر حساب المكافأة (م86).');
    if (un) notes.push('خُصم من مدة الخدمة ' + un + ' يومًا من الإجازات بدون أجر، لأن العقد يُعد موقوفًا فيما زاد على عشرين يومًا من كل إجازة ما لم يتفق الطرفان على خلاف ذلك (م116).');
    if (hij) notes.push('حُسبت سنوات الخدمة بالسنة الهجرية (تقويم أم القرى) بناءً على اختيارك، وتُختار إذا نص العقد أو لائحة تنظيم العمل على التقويم الهجري.');
    var h = '<p class="big">' + fmt(Math.abs(total)) + ' ريال</p><p>' + (total < 0 ? 'صافي التقدير لمصلحة صاحب العمل، لأن ما يُحسم من العامل زاد على مستحقاته' : 'صافي المستحقات التقديرية للعامل') + '. مدة الخدمة المحتسبة: ' + n2(y) + ' سنة ' + yN + ' (' + S.full + ' سنوات كاملة و' + S.days + ' يومًا).</p>';
    h += '<table class="eos-t"><thead><tr><th>البند</th><th>المبلغ (ريال)</th><th>الأساس النظامي</th></tr></thead><tbody>';
    rows.forEach(function (x) { h += '<tr' + (x[1] < 0 ? ' class="ded"' : '') + '><td>' + x[0] + '</td><td>' + fmt(x[1]) + '</td><td>' + lk(x[2]) + '</td></tr>'; });
    h += '<tr class="res"><td>الصافي</td><td>' + fmt(total) + '</td><td></td></tr></tbody></table>';
    h += '<details class="eos-det" open><summary>التفصيل الحسابي</summary><ol>' + det.map(function (x) { return '<li>' + lk(x) + '</li>'; }).join('') + '</ol></details>';
    h += '<p>' + lk('موعد التسوية: خلال ' + (r.by === 'w' ? 'أسبوعين' : 'أسبوع') + ' على الأكثر من انتهاء العلاقة، أي في موعد أقصاه ' + dstr(due) + ' (م88). ولصاحب العمل أن يحسم أي دين مستحق له بسبب العمل (م88).') + '</p>';
    h += '<p>' + lk('الإجازة السنوية النظامية لمدة خدمتك: ' + lvEnt + ' يومًا في السنة على الأقل (م109).') + '</p>';
    notes.forEach(function (n) { h += '<p class="warn">' + lk(n) + '</p>'; });
    h += window.CalcTools ? CalcTools.BAR : '';
    o.innerHTML = h;
    last = { r: r, a: a, b: b, W: W, w: w };
    try { if (window.CalcTools) history.replaceState(null, '', CalcTools.enc(state())); } catch (x) {}
    if (!restoring) o.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  var restoring = false;
  if (window.CalcTools) {
    CalcTools.bind($('out'), function () {
      var c = $('out').cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.ct-bar'), function (e) { e.remove(); });
      var L = last, pin = L ? '<h2>بيانات الحساب</h2><dl class="pin"><div><dt>سبب انتهاء العلاقة</dt><dd>' + lk(L.r.t) + '</dd></div><div><dt>نوع العقد</dt><dd>' + ($('ct').value === 'fixed' ? 'محدد المدة' : 'غير محدد المدة') + '</dd></div><div><dt>بداية الخدمة</dt><dd>' + dstr(L.a) + '</dd></div><div><dt>نهاية الخدمة</dt><dd>' + dstr(L.b) + '</dd></div><div><dt>الأجر الأساسي</dt><dd>' + fmt(L.W.basic) + '</dd></div><div><dt>الأجر الفعلي</dt><dd>' + fmt(L.W.actual) + '</dd></div></dl>' : '';
      return { title: 'الحاسبة العمالية وفق نظام العمل', url: CalcTools.enc(state()), file: 'mustahaqat-arablawyers.pdf', body: pin + '<h2>النتيجة</h2>' + c.innerHTML,
        disclaimer: 'نتيجة تقديرية وفق نظام العمل الصادر بالمرسوم الملكي رقم (م/51) وتاريخ 23/8/1426هـ وتعديلاته، والعبرة بالعقد والوقائع وما تقرره الجهة المختصة.' };
    });
    var st = CalcTools.dec();
    if (st) {
      restoring = true;
      IDS.forEach(function (i) { if ($(i) && st[i] !== undefined) $(i).value = st[i]; });
      syncType(); syncCal(); wage(); $('go').click(); restoring = false;
    }
  }
})();
