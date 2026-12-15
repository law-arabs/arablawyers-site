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

    var html = '<div class="pmeta"><b>كبسولات قانونية | arablawyers.xyz</b><span>حاسبة المواريث وفق نظام الأحوال الشخصية، نتيجة تقديرية بتاريخ ' + new Date().toLocaleDateString('ar-SA-u-ca-gregory-nu-latn') + '</span></div>';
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

    // ===== التفصيل الشرعي =====
    var gN = function (g) { return g.each.map(function (e) { return M.nm(e.key, e.count) + (e.count > 1 ? ' (' + e.count + ')' : ''); }).join(' و'); };
    var typ = function (g) {
      if (g.kind === 'arham') return 'إرث بالرحم (التنزيل)';
      if (g.kind === 'fard+asaba') return 'فرض وتعصيب';
      if (g.kind === 'fard') return 'فرض';
      if (g.mf && g.mf.males && g.mf.females) return 'تعصيب بالغير';
      if (g.mf && !g.mf.males) return 'تعصيب مع الغير';
      return 'تعصيب بالنفس';
    };
    var dl = function (g) {
      var k = g.each[0].key;
      if (g.kind === 'arham') return 'قوله تعالى: «وأولو الأرحام بعضهم أولى ببعض» (الأنفال: 75)';
      if (k === 'gm_m' || k === 'gm_f' || k === 'gm_ff') return 'قضاء النبي ﷺ للجدة بالسدس، رواه أبو داود والترمذي';
      if ((k === 'sdau' || k === 'ssdau') && M.cmp(g.fard, M.F(1, 6)) === 0) return 'حديث ابن مسعود رضي الله عنه: للبنت النصف ولابنة الابن السدس تكملة الثلثين، رواه البخاري';
      if (k === 'ps' && M.cmp(g.fard, M.F(1, 6)) === 0) return 'قياسًا على بنت الابن مع البنت';
      if (typ(g) === 'تعصيب مع الغير') return 'حديث ابن مسعود رضي الله عنه: وما بقي فللأخت، رواه البخاري';
      if (k === 'grandfather') return 'الجد أب، وهو قول أبي بكر الصديق رضي الله عنه الذي أخذ به النظام في حجب الإخوة';
      if (g.thirdOfRest) return 'قضاء عمر بن الخطاب رضي الله عنه في العُمَريتين';
      if (typ(g) === 'تعصيب بالنفس' || g.kind === 'fard+asaba') return (DALIL[k] ? DALIL[k] + '، و' : '') + 'قوله ﷺ: «ألحقوا الفرائض بأهلها فما بقي فلأولى رجل ذكر»، متفق عليه';
      return DALIL[k] ? 'سورة ' + DALIL[k] : '';
    };
    var lk = function (t) { return t.replace(/\(م(\d+)\)/g, function (_, n) { return '(' + art(n) + ')'; }); };
    var hmNote = HM ? '<p class="mw-note">في المسألة حمل: التفصيل أدناه محلول على تقدير انفصال الحمل ميتًا، وما يُصرف الآن هو أقل النصيبين المبين في الجدول المختصر وفي فقرة «الحمل» آخر التفصيل الحسابي (' + art(240) + ').</p>' : '';
    var sh = '<details class="mw-det" open><summary>التفصيل الشرعي</summary>' + hmNote + '<ol>';
    sh += '<li><b>الحقوق المتعلقة بالتركة:</b> تجهيز الميت بالمعروف، ثم قضاء ديونه، ثم تنفيذ وصيته في حدود الثلث، ثم قسمة الباقي على الورثة (' + art(198) + '، ' + art(190) + '). ويشترط للإرث موت المورث وحياة الوارث بعده وانتفاء الموانع كالقتل واختلاف الدين (' + art(199) + '، ' + art(200) + '، ' + art(202) + ').</li>';
    sh += '<li><b>حصر الورثة:</b> الورثة المدخلون ' + (R.groups.length + R.blocked.length) + ' صنفًا؛ يرث منهم ' + R.groups.length + (R.blocked.length ? ' ويُحجب ' + R.blocked.length : ' ولا محجوب بينهم') + '.</li>';
    sh += '<li><b>بيان كل وارث:</b><div class="tw"><table class="mw-t mw-sh"><thead><tr><th>الوارث</th><th>نوع الإرث</th><th>النصيب</th><th>سبب الاستحقاق ودليله</th></tr></thead><tbody>';
    R.groups.forEach(function (g) {
      var share = g.kind === 'asaba' ? 'الباقي' : (g.kind === 'arham' ? fr(g.share) : (g.thirdOfRest ? 'ثلث الباقي' : M.frs(g.fard) + (g.kind === 'fard+asaba' ? ' + الباقي' : '')));
      sh += '<tr><td>' + gN(g) + '</td><td>' + typ(g) + '</td><td>' + share + '</td><td>' + lk(g.why) + (/\(م\d+/.test(g.why) ? '' : ' (' + art(g.art) + ')') + (g.note ? '. <em>' + g.note.replace(/\s*\(م[^)]*\)/g, '') + '</em>' : '') + (dl(g) ? '<small class="dl">الدليل: ' + dl(g) + '</small>' : '') + '</td></tr>';
    });
    sh += '</tbody></table></div></li>';
    if (R.blocked.length) sh += '<li><b>المحجوبون:</b><ul>' + R.blocked.map(function (b) { return '<li>' + M.nm(b.key, b.count) + ': ' + b.why.replace(/\(م(\d+)\)/g, function (_, n) { return '(' + art(n) + ')'; }) + '</li>'; }).join('') + '</ul><small>ومن حُجب لا يحجب غيره إلا في عدد الإخوة الذي يحجب الأم إلى السدس (' + art(213) + '، ' + art(222) + ').</small></li>';
    var sp = [];
    if (R.flags.umariyya) sp.push('<b>العُمَرية:</b> انحصر الإرث في الأبوين وأحد الزوجين، فأخذت الأم ثلث الباقي بعد فرض الزوج أو الزوجة حتى لا تزيد على الأب (' + art(213) + ').');
    if (R.flags.awl) sp.push('<b>العول:</b> زادت سهام الفروض على أصل المسألة، فزيد الأصل إلى مجموع السهام ونقص نصيب كل صاحب فرض بنسبة فرضه (' + art(230) + ').');
    if (R.flags.radd) sp.push('<b>الرد:</b> بقي شيء بعد الفروض ولا عاصب، فرُد الباقي على أصحاب الفروض غير الزوجين بنسبة فروضهم (' + art(231) + ').');
    if (R.flags.raddSpouse) sp.push('<b>الرد على أحد الزوجين:</b> لم يوجد وارث بفرض أو تعصيب أو رحم غيره، فرُد عليه الباقي (' + art(231) + ' فقرة 2).');
    if (R.flags.exhausted) sp.push('<b>استغراق الفروض:</b> لم يبق شيء للعاصب فسقط، ولا يشارك الأشقاء الإخوة لأم في المشرّكة (' + art(227) + ').');
    if (R.flags.arham) sp.push('<b>ذوو الأرحام:</b> لا صاحب فرض ولا عاصب غير الزوجين، فنُزّل كل منهم منزلة من أدلى به، وقُسم نصيبه بينهم بالتساوي (' + art(234) + '، ' + art(235) + '، ' + art(236) + ').');
    if (h.grandfather && !h.father && (h.fb || h.fs || h.pb || h.ps)) sp.push('<b>الجد مع الإخوة:</b> أخذ النظام بأن الجد كالأب يحجب الإخوة (' + art(212) + ')، وهو قول أبي بكر الصديق رضي الله عنه، خلافًا لمن يرى مقاسمتهم.');
    if (sp.length) sh += '<li><b>المسائل الخاصة:</b><ul>' + sp.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul></li>';
    sh += '</ol></details>';

    // ===== التفصيل الحسابي =====
    var asl = B.asl, ac = '<details class="mw-det" open><summary>التفصيل الحسابي</summary>' + hmNote + '<ol>';
    if (est) ac += '<li><b>صافي التركة:</b> ' + money(est) + ' − تجهيز ' + money(fun) + ' − ديون ' + money(debt) + ' = ' + money(net) + '. ثلث الصافي (حد الوصية) = ' + money(net / 3) + '، والوصية المنفذة ' + money(wl) + '، فيبقى للورثة <b>' + money(dist) + '</b>.</li>';
    var dens = R.groups.filter(function (g) { return !M.isZ(g.fard); }).map(function (g) { return g.fard.d; });
    var uniq = dens.filter(function (x, i) { return dens.indexOf(x) === i; });
    ac += '<li><b>تأصيل المسألة:</b> ' + (uniq.length ? 'مخارج الفروض: ' + uniq.join('، ') + '، وأصل المسألة أصغر عدد يقبل القسمة عليها جميعًا = <b>' + asl + '</b>.' : 'كل الورثة عصبة، فأصل المسألة عدد رؤوسهم (الذكر برأسين إن كان معه إناث) = <b>' + asl + '</b>.') + '</li>';
    // سهام كل صنف من الأصل
    var fs0 = 0, rows2 = R.groups.map(function (g) { var s = M.isZ(g.fard) ? null : g.fard.n * (asl / g.fard.d); if (s) fs0 += s; return { g: g, s: s }; });
    var restS = asl - fs0;
    if (R.flags.awl) ac += '<li><b>العول:</b> مجموع سهام الفروض ' + fs0 + ' أكبر من الأصل ' + asl + '، فتعول المسألة إلى <b>' + B.awlTo + '</b>.</li>';
    else if (restS > 0 && R.groups.some(function (g) { return g.asaba && g.kind !== 'arham'; })) ac += '<li><b>الباقي للعاصب:</b> ' + asl + ' − ' + fs0 + ' = ' + restS + ' سهمًا.</li>';
    if (R.flags.radd) {
      var spg = R.groups.filter(function (g) { return g.key === 'husband' || g.key === 'wife'; })[0];
      var others = R.groups.filter(function (g) { return g !== spg; });
      var L = others.reduce(function (a, g) { var x = a, y = g.fard.d; while (y) { var t = y; y = x % y; x = t; } return a / x * g.fard.d; }, 1);
      var sih = others.map(function (g) { return g.fard.n * (L / g.fard.d); }), gg = sih.reduce(function (a, b) { while (b) { var t = b; b = a % b; a = t; } return a; });
      var rb = sih.reduce(function (a, b) { return a + b; }, 0) / gg;
      ac += '<li><b>الرد:</b> ' + (spg ? 'يأخذ ' + M.nm(spg.key, 1) + ' فرضه ' + M.frs(spg.fard) + ' من مسألة الزوجية، ويقسم الباقي على مسألة الرد من ' + rb + ' (نسب الفروض ' + others.map(function (g, i) { return sih[i] / gg; }).join(':') + ').' : 'يرد الباقي على أصحاب الفروض، فتصير المسألة من مجموع سهامهم <b>' + rb + '</b> (نسب الفروض ' + others.map(function (g, i) { return sih[i] / gg; }).join(':') + ').') + '</li>';
    }
    var T = B.tas, dT = HM ? 0 : dist;
    ac += '<li><b>تصحيح المسألة:</b> لتصح القسمة على رؤوس كل صنف دون كسر، تصح المسألة من <b>' + T + '</b> سهمًا (جامع المسألة).</li>';
    ac += '<li><b>جدول المسألة:</b><div class="tw"><table class="mw-t mw-ac"><thead><tr><th>الوارث</th><th>الفرض</th><th>من الأصل ' + asl + (B.awlTo ? '↗' + B.awlTo : '') + '</th><th>من التصحيح ' + T + '</th><th>الرؤوس</th><th>سهم الفرد</th>' + (dT ? '<th>للفرد (ريال)</th>' : '') + '</tr></thead><tbody>';
    var totalS = 0, totalM = 0;
    rows2.forEach(function (x) {
      var g = x.g, gs = g.share.n * (T / g.share.d); totalS += gs;
      var fardTxt = g.kind === 'asaba' ? 'ع' : (g.kind === 'arham' ? 'رحم' : (g.thirdOfRest ? '⅓ الباقي' : M.frs(g.fard) + (g.kind === 'fard+asaba' ? ' + ع' : '')));
      var base0 = x.s !== null ? x.s + (g.kind === 'fard+asaba' && restS > 0 && !R.flags.awl ? ' + ' + restS : '') : (g.kind === 'asaba' && !R.flags.awl ? Math.max(restS, 0) : (g.kind === 'arham' ? '—' : 0));
      g.each.forEach(function (e, i) {
        var ps = e.per.n * (T / e.per.d), amt = M.val(e.per) * dT; totalM += amt * e.count;
        ac += '<tr><td>' + M.nm(e.key, e.count) + '</td>' + (i === 0 ? '<td rowspan="' + g.each.length + '">' + fardTxt + '</td><td rowspan="' + g.each.length + '">' + base0 + '</td><td rowspan="' + g.each.length + '">' + gs + '</td>' : '') + '<td>' + e.count + '</td><td>' + ps + '</td>' + (dT ? '<td>' + money(amt) + '</td>' : '') + '</tr>';
      });
    });
    ac += '<tr class="res"><td colspan="3">المجموع</td><td>' + totalS + '</td><td colspan="2"></td>' + (dT ? '<td>' + money(totalM) + '</td>' : '') + '</tr></tbody></table></div><small>«ع» = الباقي تعصيبًا.</small></li>';
    if (dT) ac += '<li><b>القسمة:</b> قيمة السهم الواحد = ' + money(dist) + ' ÷ ' + T + ' = <b>' + money(dT / T) + '</b>، ثم يضرب سهم كل وارث في قيمة السهم.</li>';
    ac += '<li><b>التحقق:</b> مجموع السهام ' + totalS + ' = جامع المسألة ' + T + (totalS === T ? ' ✓' : ' (ينقص بقدر الموقوف للحمل أو ما لا عاصب له)') + (dT ? '، ومجموع المبالغ ' + money(totalM) + (Math.abs(totalM - dT) < 0.05 ? ' = الصافي ✓' : '') : '') + '.</li>';
    if (HM) {
      ac += '<li><b>الحمل:</b> حُسبت المسألة على كل احتمال، وأُعطي كل وارث أقل نصيبيه، وأوقف الباقي ' + fr(HM.reserve) + ' (' + pct(HM.reserve) + ') حتى الوضع (' + art(240) + '):<ul>';
      HM.runs.forEach(function (rr) { var parts = []; rr.r.groups.forEach(function (g) { g.each.forEach(function (e) { parts.push(M.nm(e.key, e.count) + ' ' + e.per.n + '/' + e.per.d); }); }); ac += '<li>إن ولد ' + rr.s.label + ': ' + parts.join('، ') + '</li>'; });
      ac += '</ul><small>جدول المسألة أعلاه على تقدير عدم الحمل، والنتيجة المختصرة تعطي كل وارث أقل نصيبيه.</small></li>';
    }
    ac += '</ol></details>';
    var d = sh + ac;
    html += d + '<button type="button" class="eos-print" onclick="window.print()">طباعة النتيجة أو حفظها PDF</button>';
    o.innerHTML = html; o.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  $('mw-reset').onclick = function () { Array.prototype.forEach.call(document.querySelectorAll('[data-heir]'), function (el) { el.value = 0; }); $('mw-out').hidden = true; };
})();
window.addEventListener('beforeprint', function () { document.querySelectorAll('#mw-out details').forEach(function (d) { d.open = true; }); });
