/* الحاسبة العمالية – كبسولات قانونية. حساب تقديري وفق نظام العمل السعودي (المواد 53، 74–88، 107، 109، 111). */
(function () {
  var $ = function (i) { return document.getElementById(i); };
  var num = function (i) { var v = parseFloat(($(i) || {}).value); return isNaN(v) || v < 0 ? 0 : v; };
  var fmt = function (n) { return n.toLocaleString('ar-SA', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var dstr = function (d) { return d.toLocaleDateString('ar-SA-u-ca-gregory', { year: 'numeric', month: 'long', day: 'numeric' }); };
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

  function wage() {
    var b = num('wb'), al = num('wh') + num('wt') + num('wo'), y = num('wy');
    var tot = b + al;
    $('wtot').textContent = tot ? fmt(tot) + ' ريال' : '—';
    return { basic: b, total: y > 0 ? y / 12 : tot, actual: tot, avg: y > 0 };
  }
  ['wb', 'wh', 'wt', 'wo', 'wy'].forEach(function (i) { $(i).addEventListener('input', wage); });
  function syncType() { $('rem').hidden = $('ct').value !== 'fixed'; }
  $('ct').addEventListener('change', syncType); syncType();

  function service(a, b, unpaid) {
    var n = 0, t;
    for (;;) { t = new Date(a); t.setFullYear(a.getFullYear() + n + 1); if (t > b) break; n++; }
    t = new Date(a); t.setFullYear(a.getFullYear() + n);
    var rd = Math.round((b - t) / 864e5);
    var y = n + rd / 365 - unpaid / 365;
    return { years: Math.max(y, 0), full: n, days: rd };
  }

  $('go').onclick = function () {
    var W = wage(), a = new Date($('d1').value), b = new Date($('d2').value), k = sel.value, r = R[k], o = $('out');
    o.hidden = false;
    if (!(W.total > 0) || isNaN(a) || isNaN(b) || b <= a || !r) {
      o.innerHTML = '<p>أدخل الأجر الأساسي أو الإجمالي، وتاريخي البداية والنهاية (النهاية بعد البداية)، وسبب انتهاء العلاقة.</p>'; return;
    }
    var S = service(a, b, num('unpaid')), y = S.years, w = W.total, day = w / 30, rows = [], notes = [];
    // 1) مكافأة نهاية الخدمة (م84–87)
    var base = w / 2 * Math.min(y, 5) + w * Math.max(y - 5, 0), f = 1, why = 'المكافأة كاملة (م84)';
    if (r.a === 'none') { f = 0; why = r.why; }
    else if (r.a === 'resign') {
      if (y < 2) { f = 0; why = 'لا مكافأة لأن الخدمة أقل من سنتين متتاليتين (م85)'; }
      else if (y <= 5) { f = 1 / 3; why = 'ثلث المكافأة لأن الخدمة من سنتين إلى خمس سنوات (م85)'; }
      else if (y < 10) { f = 2 / 3; why = 'ثلثا المكافأة لأن الخدمة أكثر من خمس سنوات وأقل من عشر (م85)'; }
      else why = 'المكافأة كاملة لأن الخدمة عشر سنوات فأكثر (م85)';
    } else if (r.why) why = r.why;
    rows.push(['مكافأة نهاية الخدمة', base * f, why + (f > 0 && f < 1 ? '. المكافأة الكاملة: ' + fmt(base) + ' ريال' : '')]);
    // 2) أجر الإجازات غير المستعملة (م111)
    var lv = num('leave');
    if (lv) rows.push(['أجر الإجازة السنوية المستحقة غير المستعملة', lv * W.actual / 30, lv + ' يومًا × الأجر اليومي (م111)']);
    // 3) الأجور المتأخرة
    var bm = num('backm'), bd = num('backd');
    if (bm || bd) rows.push(['الأجور المتأخرة', (bm * 30 + bd) * W.actual / 30, bm + ' شهر و' + bd + ' يوم بالأجر الإجمالي']);
    // 4) الأجر الإضافي (م107/1 بعد تعديل 1446هـ)
    var oh = num('oth'), dh = num('dh') || 8;
    if (oh && W.basic) {
      var hr = W.actual / 30 / dh, prem = 0.5 * W.basic / 30 / dh;
      rows.push(['أجر العمل الإضافي', oh * (hr + prem), oh + ' ساعة × (أجر الساعة ' + fmt(hr) + ' + 50% من أجر الساعة الأساسي ' + fmt(prem) + ') (م107)']);
    } else if (oh) notes.push('لحساب الأجر الإضافي أدخل الأجر الأساسي منفصلًا عن البدلات، لأن الزيادة 50% تُحسب من الأجر الأساسي (م107).');
    // 5) تعويض مهلة الإشعار (م75–76)
    var nd = num('notice');
    if (nd && $('ct').value === 'open') {
      if (r.by === 'w') rows.push(['تعويض مهلة الإشعار لصاحب العمل (يُحسم)', -nd * W.actual / 30, 'أنهى العامل العقد دون أن يراعي ' + nd + ' يومًا من مهلة الإشعار (30 يومًا)، فيلتزم بأجرها لصاحب العمل (م75، م76)، ولصاحب العمل حسمه (م88)']);
      else rows.push(['تعويض مهلة الإشعار', nd * W.actual / 30, nd + ' يومًا من مهلة الإشعار لم تُراعَ (م76). المهلة 60 يومًا إذا أنهى صاحب العمل العقد (م75)']);
    }
    // 6) التعويض عن الإنهاء لسبب غير مشروع (م77)
    if (r.comp) {
      var c, cw;
      if ($('ct').value === 'fixed') {
        var e = new Date($('d3').value);
        if (isNaN(e) || e <= b) { c = 0; notes.push('للعقد محدد المدة أدخل تاريخ انتهاء العقد الأصلي لحساب أجر المدة الباقية (م77).'); }
        else { var md = Math.round((e - b) / 864e5); c = md * W.actual / 30; cw = 'أجر المدة الباقية من العقد: ' + md + ' يومًا (م77 فقرة 2)'; }
      } else { c = 15 * W.actual / 30 * y; cw = 'أجر 15 يومًا عن كل سنة خدمة (م77 فقرة 1)'; }
      if (c !== undefined && cw) {
        var min = 2 * W.actual;
        if (c < min) { c = min; cw += '، ورُفع إلى الحد الأدنى: أجر شهرين (م77 فقرة 3)'; }
        rows.push(['التعويض عن الإنهاء لسبب غير مشروع', c, cw + '. ما لم يتضمن العقد تعويضًا محددًا']);
      }
    }
    var total = rows.reduce(function (s, x) { return s + x[1]; }, 0);
    var due = new Date(b); due.setDate(due.getDate() + (r.by === 'w' ? 14 : 7));
    var lvEnt = y >= 5 ? 30 : 21;
    if (W.avg) notes.push('حُسبت المستحقات على متوسط الأجر الشهري في آخر سنة (' + fmt(w) + ' ريال) لأنك أدخلت ما تقاضيته فيها. ويجوز الاتفاق على استبعاد العمولات والنسب من أجر حساب المكافأة (م86).');
    if (num('unpaid')) notes.push('خُصم من مدة الخدمة ' + num('unpaid') + ' يومًا من الإجازات بدون أجر، لأن العقد يُعد موقوفًا فيما زاد على عشرين يومًا من كل إجازة ما لم يتفق الطرفان على خلاف ذلك (م116).');
    var h = '<div class="pmeta"><b>كبسولات قانونية | arablawyers.xyz</b><span>الحاسبة العمالية، نتيجة تقديرية بتاريخ ' + new Date().toLocaleDateString('ar-SA-u-ca-gregory-nu-latn') + '</span></div>';
    h += '<dl class="pin"><div><dt>سبب انتهاء العلاقة</dt><dd>' + r.t + '</dd></div><div><dt>مدة الخدمة</dt><dd>' + dstr(a) + ' – ' + dstr(b) + '</dd></div><div><dt>الأجر الأساسي</dt><dd>' + fmt(W.basic) + '</dd></div><div><dt>الأجر الفعلي للحساب</dt><dd>' + fmt(w) + '</dd></div></dl>';
    h += '<p class="big">' + fmt(Math.abs(total)) + ' ريال</p><p>' + (total < 0 ? 'صافي التقدير لمصلحة صاحب العمل، لأن ما يُحسم من العامل زاد على مستحقاته' : 'صافي المستحقات التقديرية للعامل') + '. مدة الخدمة المحتسبة: ' + fmt(y) + ' سنة (' + S.full + ' سنوات كاملة و' + S.days + ' يومًا قبل خصم الإجازات بدون أجر).</p>';
    h += '<table class="eos-t"><thead><tr><th>البند</th><th>المبلغ (ريال)</th><th>الأساس</th></tr></thead><tbody>';
    rows.forEach(function (x) { h += '<tr><td>' + x[0] + '</td><td>' + fmt(x[1]) + '</td><td>' + x[2] + '</td></tr>'; });
    h += '</tbody></table>';
    h += '<p>موعد التسوية: خلال ' + (r.by === 'w' ? 'أسبوعين' : 'أسبوع') + ' على الأكثر من انتهاء العلاقة، أي في موعد أقصاه ' + dstr(due) + ' (م88). ولصاحب العمل أن يحسم أي دين مستحق له بسبب العمل.</p>';
    h += '<p>الإجازة السنوية النظامية لمدة خدمتك: ' + lvEnt + ' يومًا في السنة على الأقل (م109).</p>';
    notes.forEach(function (n) { h += '<p class="warn">' + n + '</p>'; });
    h += '<button type="button" class="eos-print" onclick="window.print()">طباعة النتيجة أو حفظها PDF</button>';
    o.innerHTML = h;
    o.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
})();
