/* واجهة حاسبة المواريث — كبسولات قانونية */
(function () {
  'use strict';
  var M = window.Mawarith, $ = function (i) { return document.getElementById(i); };
  var LAW = $('mw').getAttribute('data-law');
  var art = function (n) { return '<a class="lawref" href="' + LAW + '#a' + n + '" target="_blank" rel="noopener">م' + n + '</a>'; };
  var num = function (i) { var v = parseFloat(($(i) || {}).value); return isNaN(v) || v < 0 ? 0 : v; };
  var money = function (x) { return x.toLocaleString('ar-SA', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var pct = function (f) { return (M.val(f) * 100).toLocaleString('ar-SA', { maximumFractionDigits: 3 }) + '%'; };
  var fr = function (f) { return M.isZ(f) ? '0' : (f.n === f.d ? 'الكل' : '<span class="fr"><sup>' + f.n + '</sup>⁄<sub>' + f.d + '</sub></span>'); };
  var DALIL = { husband: 'النساء: 12', wife: 'النساء: 12', father: 'النساء: 11', mother: 'النساء: 11', grandfather: 'قياسًا على الأب', daughter: 'النساء: 11', sdau: 'النساء: 11',
    son: 'النساء: 11', sson: 'النساء: 11', fs: 'النساء: 176', ps: 'النساء: 176', fb: 'النساء: 176', pb: 'النساء: 176', mb: 'النساء: 12', ms: 'النساء: 12' };

  // إظهار الزوج أو الزوجة بحسب جنس المتوفى
  function sexSync() { var m = $('sex').value === 'm'; $('row-wife').hidden = !m; $('row-husband').hidden = m; if (m) $('husband').value = 0; else $('wife').value = 0; }
  $('sex').addEventListener('change', sexSync); sexSync();
  $('haml').addEventListener('change', function () { $('haml-n').hidden = !$('haml').checked; });

  function heirs() { var h = {}; Array.prototype.forEach.call(document.querySelectorAll('[data-heir]'), function (el) { var v = parseInt(el.value, 10) || 0; if (v > 0) h[el.id] = v; }); return h; }

  $('mw-go').onclick = function () {
    var o = $('mw-out'), h = heirs(); o.hidden = false;
    if (!Object.keys(h).length) { o.innerHTML = '<p>اختر الورثة الأحياء وقت وفاة المورث وأعدادهم.</p>'; return; }
    // الحقوق المتعلقة بالتركة بالترتيب (م198) والوصية في حدود الثلث (م190)
    var est = num('est'), fun = num('fun'), debt = num('debt'), will = num('will'), net = Math.max(est - fun - debt, 0), wl = will, steps = [], warn = [];
    if (will) {
      if ($('willheir').checked && !$('willok').checked) { wl = 0; warn.push('الوصية لوارث لا تنفذ إلا إذا أجازها باقي الورثة بعد الوفاة (' + art(179) + ')، فلم تُخصم.'); }
      else if (will > net / 3 && !$('willok').checked) { wl = net / 3; warn.push('الوصية زادت على ثلث التركة، فنُفذ الثلث فقط (' + money(wl) + ')، ويوقف الزائد على إجازة الورثة (' + art(190) + ').'); }
    }
    var dist = Math.max(net - wl, 0);
    var R = M.solve(h), B = M.base(R), HM = null;
    if ($('haml').checked) HM = M.withHaml(h, parseInt($('haml-c').value, 10) || 1);

    var html = '';
    if (est) html += '<div class="mw-sum"><div><span>التركة</span><b>' + money(est) + '</b></div><div><span>تجهيز وديون</span><b>' + money(fun + debt) + '</b></div><div><span>الوصية المنفذة</span><b>' + money(wl) + '</b></div><div class="hl"><span>صافي ما يقسم على الورثة</span><b>' + money(dist) + '</b></div></div>';
    var tags = [];
    if (R.flags.awl) tags.push('عائلة (' + art(230) + ')'); if (R.flags.radd || R.flags.raddSpouse) tags.push('فيها رد (' + art(231) + ')');
    if (R.flags.umariyya && !HM) tags.push('العُمَرية (' + art(213) + ')'); if (R.flags.exhausted) tags.push('استغرقت الفروض التركة (' + art(227) + ')');
    if (R.flags.arham) tags.push('توريث ذوي الأرحام بالتنزيل (' + art(235) + ')'); if (HM) tags.push('فيها حمل (' + art(240) + ')');
    if (tags.length) html += '<p class="mw-tags">' + tags.map(function (t) { return '<span>' + t + '</span>'; }).join('') + '</p>';
    if (R.flags.noHeirs) html += '<p class="warn">لا وارث بفرض ولا تعصيب ولا رحم، فتأخذ التركة حكم الأموال التي جهل مالكها (' + art(237) + ').</p>';

    // الجدول المختصر
    var rows = [];
    R.groups.forEach(function (g) {
      g.each.forEach(function (e) {
        var per = e.per;
        if (HM && HM.mins[e.key] !== undefined) per = HM.mins[e.key];
        rows.push({ key: e.key, count: e.count, per: per, total: M.mul(per, M.F(e.count)), g: g });
      });
    });
    html += '<h3>النتيجة المختصرة</h3><div class="tw"><table class="mw-t"><thead><tr><th>الوارث</th><th>العدد</th><th>نصيب الفرد</th><th>النسبة للفرد</th>' + (dist ? '<th>المبلغ للفرد</th><th>مجموع الصنف</th>' : '') + '</tr></thead><tbody>';
    rows.forEach(function (r) {
      html += '<tr><td>' + M.nm(r.key, r.count) + '</td><td>' + r.count + '</td><td>' + fr(r.per) + '</td><td>' + pct(r.per) + '</td>' + (dist ? '<td>' + money(M.val(r.per) * dist) + '</td><td>' + money(M.val(r.total) * dist) + '</td>' : '') + '</tr>';
    });
    if (HM && M.cmp(HM.reserve, M.F(0)) > 0) html += '<tr class="res"><td>الموقوف للحمل</td><td>—</td><td>' + fr(HM.reserve) + '</td><td>' + pct(HM.reserve) + '</td>' + (dist ? '<td colspan="2">' + money(M.val(HM.reserve) * dist) + '</td>' : '') + '</tr>';
    html += '</tbody></table></div>';
    if (R.blocked.length) html += '<p class="mw-blk"><b>لا يرثون:</b> ' + R.blocked.map(function (b) { return M.nm(b.key, b.count) + ' (' + b.why.replace(/\(م(\d+)\)/g, function (_, n) { return '(' + art(n) + ')'; }) + ')'; }).join('، ') + '</p>';
    warn.forEach(function (w) { html += '<p class="warn">' + w + '</p>'; });

    // التفصيل
    var d = '<details class="mw-det" open><summary>الحل المفصل خطوة بخطوة</summary><ol>';
    d += '<li><b>الحقوق المتعلقة بالتركة:</b> يُبدأ بتجهيز الميت، ثم الديون، ثم الوصية، ثم يقسم الباقي على الورثة (' + art(198) + ').' + (est ? ' الصافي: ' + money(dist) + '.' : '') + '</li>';
    d += '<li><b>بيان الورثة وأنصبتهم:</b><ul>';
    R.groups.forEach(function (g) {
      var names = g.each.map(function (e) { return M.nm(e.key, e.count) + (e.count > 1 ? ' (' + e.count + ')' : ''); }).join(' و');
      var share = g.kind === 'asaba' ? 'الباقي تعصيبًا' : (g.kind === 'arham' ? 'بالتنزيل' : (g.thirdOfRest ? 'ثلث الباقي' : M.frs(g.fard) + (g.kind === 'fard+asaba' ? ' والباقي تعصيبًا' : '')));
      var dl = DALIL[g.each[0].key] ? ' — الدليل: ' + DALIL[g.each[0].key] : '';
      d += '<li>' + names + ': <b>' + share + '</b>. ' + g.why + ' (' + art(g.art) + ')' + dl + (g.note ? '. <em>' + g.note.replace(/\(م(\d+)[^)]*\)/g, '') + '</em>' : '') + '.</li>';
    });
    d += '</ul></li>';
    d += '<li><b>أصل المسألة:</b> ' + B.asl + (R.flags.awl ? '، وعالت إلى ' + B.awlTo + ' لأن الفروض زادت على التركة فنقصت الأنصبة بنسبة فروضها (' + art(230) + ')' : '') +
      (R.flags.radd ? '، وفضل من الفروض شيء ولا عاصب، فرُد الباقي على أصحاب الفروض غير الزوجين بنسبة فروضهم (' + art(231) + ')' : '') +
      (R.flags.raddSpouse ? '، ولا وارث غير ' + (h.husband ? 'الزوج' : 'الزوجة') + ' ولا ذوو أرحام، فرُد الباقي عليه (' + art(231) + ' فقرة 2)' : '') +
      (R.flags.arham ? '، وما بقي يأخذه ذوو الأرحام بتنزيل كل منهم منزلة من أدلى به، دون تفضيل للذكر (' + art(234) + '، ' + art(235) + ')' : '') + '.</li>';
    d += '<li><b>تصحيح المسألة:</b> تصح من ' + B.tas + ' سهمًا:<ul>';
    rows.forEach(function (r) { var s = r.per.n * (B.tas / r.per.d); d += '<li>' + M.nm(r.key, 1) + ': ' + (Number.isInteger(s) ? s : s.toFixed(2)) + ' سهم' + (r.count > 1 ? ' لكل واحد (' + (s * r.count) + ' للجميع)' : '') + '</li>'; });
    d += '</ul></li>';
    if (HM) {
      d += '<li><b>الحمل:</b> حُسبت المسألة على كل الاحتمالات، فيعطى كل وارث أقل نصيبيه ويوقف الباقي حتى الوضع (' + art(240) + '):<ul>';
      HM.runs.forEach(function (rr) { var parts = []; rr.r.groups.forEach(function (g) { g.each.forEach(function (e) { parts.push(M.nm(e.key, e.count) + ' ' + e.per.n + '/' + e.per.d); }); }); d += '<li>إن ولد ' + rr.s.label + ': ' + parts.join('، ') + '</li>'; });
      d += '</ul></li>';
    }
    if (dist) d += '<li><b>القسمة:</b> نصيب الفرد × صافي التركة (' + money(dist) + ').</li>';
    d += '</ol></details>';
    html += d + '<button type="button" class="eos-print" onclick="window.print()">طباعة النتيجة أو حفظها PDF</button>';
    o.innerHTML = html; o.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  $('mw-reset').onclick = function () { Array.prototype.forEach.call(document.querySelectorAll('[data-heir]'), function (el) { el.value = 0; }); $('mw-out').hidden = true; };
})();
