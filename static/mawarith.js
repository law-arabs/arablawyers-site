/* واجهة حاسبة المواريث — كبسولات قانونية */
(function () {
  'use strict';
  var M = window.Mawarith, $ = function (i) { return document.getElementById(i); };
  var LAW = $('mw').getAttribute('data-law');
  var LN = 'نظام الأحوال الشخصية';
  var aL = function (n) { return '<a class="lawref" href="' + LAW + '#a' + n + '" target="_blank" rel="noopener">المادة (' + n + ')</a>'; };
  var art = function (n) { return aL(n) + ' من ' + LN; };
  var lk = function (t) { return String(t).replace(/\(([^()]*?م\d+[^()]*)\)/g, function (_, inner) { return '(' + inner.replace(/م(\d+)/g, function (_, n) { return aL(n); }) + ' من ' + LN + ')'; }); };
  var Q = {"a11_0": "يُوصِيكُمُ ٱللَّهُ فِيٓ أَوۡلَٰدِكُمۡ","a11_1": "لِلذَّكَرِ مِثۡلُ حَظِّ ٱلۡأُنثَيَيۡنِ","a11_2": "فَإِن كُنَّ نِسَآءٗ فَوۡقَ ٱثۡنَتَيۡنِ فَلَهُنَّ ثُلُثَا مَا تَرَكَ","a11_3": "وَإِن كَانَتۡ وَٰحِدَةٗ فَلَهَا ٱلنِّصۡفُ","a11_4": "وَلِأَبَوَيۡهِ لِكُلِّ وَٰحِدٖ مِّنۡهُمَا ٱلسُّدُسُ مِمَّا تَرَكَ إِن كَانَ لَهُۥ وَلَدٞ","a11_5": "فَإِن لَّمۡ يَكُن لَّهُۥ وَلَدٞ وَوَرِثَهُۥٓ أَبَوَاهُ فَلِأُمِّهِ ٱلثُّلُثُ","a11_6": "فَإِن كَانَ لَهُۥٓ إِخۡوَةٞ فَلِأُمِّهِ ٱلسُّدُسُ","a11_7": "مِنۢ بَعۡدِ وَصِيَّةٖ يُوصِي بِهَآ أَوۡ دَيۡنٍ","a12_0": "وَلَكُمۡ نِصۡفُ مَا تَرَكَ أَزۡوَٰجُكُمۡ إِن لَّمۡ يَكُن لَّهُنَّ وَلَدٞ","a12_1": "فَإِن كَانَ لَهُنَّ وَلَدٞ فَلَكُمُ ٱلرُّبُعُ مِمَّا تَرَكۡنَ","a12_3": "وَلَهُنَّ ٱلرُّبُعُ مِمَّا تَرَكۡتُمۡ إِن لَّمۡ يَكُن لَّكُمۡ وَلَدٞ","a12_4": "فَإِن كَانَ لَكُمۡ وَلَدٞ فَلَهُنَّ ٱلثُّمُنُ مِمَّا تَرَكۡتُم","a12_6": "وَإِن كَانَ رَجُلٞ يُورَثُ كَلَٰلَةً أَوِ ٱمۡرَأَةٞ وَلَهُۥٓ أَخٌ أَوۡ أُخۡتٞ فَلِكُلِّ وَٰحِدٖ مِّنۡهُمَا ٱلسُّدُسُ","a12_7": "فَإِن كَانُوٓاْ أَكۡثَرَ مِن ذَٰلِكَ فَهُمۡ شُرَكَآءُ فِي ٱلثُّلُثِ","a176_1": "إِنِ ٱمۡرُؤٌاْ هَلَكَ لَيۡسَ لَهُۥ وَلَدٞ وَلَهُۥٓ أُخۡتٞ فَلَهَا نِصۡفُ مَا تَرَكَ","a176_2": "وَهُوَ يَرِثُهَآ إِن لَّمۡ يَكُن لَّهَا وَلَدٞ","a176_3": "فَإِن كَانَتَا ٱثۡنَتَيۡنِ فَلَهُمَا ٱلثُّلُثَانِ مِمَّا تَرَكَ","a176_4": "وَإِن كَانُوٓاْ إِخۡوَةٗ رِّجَالٗا وَنِسَآءٗ فَلِلذَّكَرِ مِثۡلُ حَظِّ ٱلۡأُنثَيَيۡنِ","a75_1": "وَأُوْلُواْ ٱلۡأَرۡحَامِ بَعۡضُهُمۡ أَوۡلَىٰ بِبَعۡضٖ فِي كِتَٰبِ ٱللَّهِ"};

  var num = function (i) { var v = parseFloat(($(i) || {}).value); return isNaN(v) || v < 0 ? 0 : v; };
  var money = function (x) { return x.toLocaleString('ar-SA', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
  var pct = function (f) { return (M.val(f) * 100).toLocaleString('ar-SA', { maximumFractionDigits: 3 }) + '%'; };
  var fr = function (f) { return M.isZ(f) ? '0' : (f.n === f.d ? 'الكل' : '<span class="fr"><sup>' + f.n + '</sup>⁄<sub>' + f.d + '</sub></span>'); };

  // إظهار الزوج أو الزوجة بحسب جنس المتوفى
  function sexSync() { var m = $('sex').value === 'm'; $('row-wife').hidden = !m; $('row-husband').hidden = m; if (m) $('husband').value = 0; else $('wife').value = 0; }
  $('sex').addEventListener('change', sexSync); sexSync();
  $('haml').addEventListener('change', function () { $('haml-n').hidden = !$('haml').checked; });

  // ===== عناصر التركة =====
  var TYPES = [['cash', 'نقد وأرصدة بنكية', ''], ['re', 'عقار (أرض أو مبنى)', 'م²'], ['shares', 'أسهم وصكوك وأوراق مالية', 'سهم'], ['stake', 'حصص في شركات', 'حصة'],
    ['car', 'مركبات', 'مركبة'], ['gold', 'ذهب ومجوهرات', 'جرام'], ['mov', 'منقولات وأثاث ومعدات', ''], ['recv', 'ديون وحقوق للمتوفى عند الغير', ''], ['other', 'أموال أخرى', '']];
  var TN = {}; TYPES.forEach(function (t) { TN[t[0]] = t; });
  function addItem(it) {
    it = it || { t: 'cash' };
    var row = document.createElement('div'); row.className = 'it';
    row.innerHTML = '<label>نوع المال<select class="it-t">' + TYPES.map(function (t) { return '<option value="' + t[0] + '">' + t[1] + '</option>'; }).join('') + '</select></label>' +
      '<label>الوصف<input class="it-d" type="text" maxlength="60" placeholder="مثال: فيلا في جدة"></label>' +
      '<label class="it-ql">الكمية <span class="it-u"></span><input class="it-q" type="number" min="0" step="any" inputmode="decimal" placeholder="اختياري"></label>' +
      '<label>القيمة التقديرية (ريال)<input class="it-v" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>' +
      '<button type="button" class="it-x" aria-label="حذف العنصر">×</button>';
    $('est-items').appendChild(row);
    var sync = function () { var u = TN[row.querySelector('.it-t').value][2]; row.querySelector('.it-u').textContent = u ? '(' + u + ')' : ''; row.querySelector('.it-ql').hidden = !u; estTotal(); };
    row.querySelector('.it-t').value = it.t || 'cash'; row.querySelector('.it-d').value = it.d || ''; row.querySelector('.it-q').value = it.q || ''; row.querySelector('.it-v').value = it.v || '';
    row.querySelector('.it-t').addEventListener('change', sync); row.querySelector('.it-v').addEventListener('input', estTotal);
    row.querySelector('.it-x').onclick = function () { row.remove(); if (!$('est-items').children.length) addItem(); estTotal(); };
    sync();
  }
  function items() {
    return Array.prototype.map.call(document.querySelectorAll('#est-items .it'), function (r) {
      var t = r.querySelector('.it-t').value, v = parseFloat(r.querySelector('.it-v').value) || 0, q = parseFloat(r.querySelector('.it-q').value) || 0;
      return { t: t, d: r.querySelector('.it-d').value.trim(), q: TN[t][2] ? q : 0, v: v > 0 ? v : 0 };
    }).filter(function (x) { return x.v > 0 || x.q > 0; });
  }
  function estTotal() { var t = items().reduce(function (a, x) { return a + x.v; }, 0); $('est-total').textContent = t ? money(t) + ' ريال' : '—'; return t; }
  $('add-item').onclick = function () { addItem(); };
  addItem();
  var itName = function (x) { return x.d ? x.d : TN[x.t][1]; };
  var qfmt = function (x) { return x.toLocaleString('ar-SA', { maximumFractionDigits: 3 }); };

  function heirs() { var h = {}; Array.prototype.forEach.call(document.querySelectorAll('[data-heir]'), function (el) { var v = parseInt(el.value, 10) || 0; if (v > 0) h[el.id] = v; }); return h; }

  $('mw-go').onclick = function () {
    var o = $('mw-out'), h = heirs(); o.hidden = false;
    if (!Object.keys(h).length) { o.innerHTML = '<p>اختر الورثة الأحياء وقت وفاة المورث وأعدادهم.</p>'; return; }
    // الحقوق المتعلقة بالتركة بالترتيب (م198) والوصية في حدود الثلث (م190)
    var ITEMS = items(), est = ITEMS.reduce(function (a, x) { return a + x.v; }, 0) || num('est'), fun = num('fun'), debt = num('debt'), will = num('will'), net = Math.max(est - fun - debt, 0), wl = will, steps = [], warn = [];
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
    var T0 = B.tas, fardOf = function (g) { return g.kind === 'asaba' ? 'تعصيبًا' : (g.kind === 'arham' ? 'بالرحم' : (g.thirdOfRest ? 'ثلث الباقي' : M.frs(g.fard) + (g.kind === 'fard+asaba' ? ' + الباقي' : ''))); };
    html += '<h3>النتيجة المختصرة</h3><p class="mw-asl">أصل المسألة <b>' + B.asl + '</b>' + (B.awlTo ? '، وعالت إلى <b>' + B.awlTo + '</b>' : '') + (T0 !== (B.awlTo || B.asl) ? '، وصحّت من <b>' + T0 + '</b>' : '') + ' سهمًا' + (dist ? '، وقيمة السهم الواحد <b>' + money(dist / T0) + '</b> ريال' : '') + (HM ? ' (على تقدير عدم الحمل)' : '') + '.</p>';
    html += '<div class="tw"><table class="mw-t"><thead><tr><th>الوارث</th><th>العدد</th><th>الفرض</th>' + (HM ? '' : '<th>سهام الفرد من ' + T0 + '</th>') + '<th>نصيب الفرد</th><th>النسبة للفرد</th>' + (dist ? '<th>المستحق للفرد</th><th>مجموع الصنف</th>' : '') + '</tr></thead><tbody>';
    rows.forEach(function (r) {
      html += '<tr><td>' + M.nm(r.key, r.count) + '</td><td>' + r.count + '</td><td>' + fardOf(r.g) + '</td>' + (HM ? '' : '<td>' + (r.per.n * (T0 / r.per.d)) + '</td>') + '<td>' + fr(r.per) + '</td><td>' + pct(r.per) + '</td>' + (dist ? '<td class="num">' + money(M.val(r.per) * dist) + '</td><td class="num">' + money(M.val(r.total) * dist) + '</td>' : '') + '</tr>';
    });
    if (HM && M.cmp(HM.reserve, M.F(0)) > 0) html += '<tr class="res"><td>الموقوف للحمل</td><td>—</td><td>—</td><td>' + fr(HM.reserve) + '</td><td>' + pct(HM.reserve) + '</td>' + (dist ? '<td colspan="2" class="num">' + money(M.val(HM.reserve) * dist) + '</td>' : '') + '</tr>';
    if (dist) html += '<tr class="res"><td colspan="' + (HM ? 5 : 6) + '">المجموع</td><td colspan="2" class="num">' + money(dist) + '</td></tr>';
    html += '</tbody></table></div>';
    // نصيب كل وارث من عناصر التركة
    if (dist && ITEMS.length && (ITEMS.length > 1 || ITEMS[0].t !== 'cash')) {
      var D = est - dist, cashT = ITEMS.filter(function (x) { return x.t === 'cash'; }).reduce(function (a, x) { return a + x.v; }, 0), restT = est - cashT;
      var fc = cashT ? Math.max(cashT - D, 0) / cashT : 0, fo = D > cashT && restT ? (restT - (D - cashT)) / restT : 1;
      var NI = ITEMS.map(function (x) { var f = x.t === 'cash' ? fc : fo; return { x: x, f: f, v: x.v * f, q: x.q * f }; });
      var cell = function (ni, share) { var u = TN[ni.x.t][2]; return '<td class="num">' + money(ni.v * share) + (u && ni.q ? '<br><small>' + qfmt(ni.q * share) + ' ' + u + '</small>' : '') + '</td>'; };
      html += '<h3>نصيب كل وارث من عناصر التركة</h3><div class="tw"><table class="mw-t mw-it"><thead><tr><th>الوارث (للفرد)</th>' + NI.map(function (n) { return '<th>' + itName(n.x) + '</th>'; }).join('') + '<th>مجموع المستحق للفرد</th></tr></thead><tbody>';
      html += '<tr class="sub"><td>صافي العنصر بعد الحقوق</td>' + NI.map(function (n) { return cell(n, 1); }).join('') + '<td class="num">' + money(dist) + '</td></tr>';
      rows.forEach(function (r) { var sh = M.val(r.per); html += '<tr><td>' + M.nm(r.key, 1) + (r.count > 1 ? ' (لكل واحد من ' + r.count + ')' : '') + '</td>' + NI.map(function (n) { return cell(n, sh); }).join('') + '<td class="num"><b>' + money(sh * dist) + '</b></td></tr>'; });
      if (HM && M.cmp(HM.reserve, M.F(0)) > 0) { var rv = M.val(HM.reserve); html += '<tr class="res"><td>الموقوف للحمل</td>' + NI.map(function (n) { return cell(n, rv); }).join('') + '<td class="num">' + money(rv * dist) + '</td></tr>'; }
      html += '</tbody></table></div><p class="mw-note">افتُرض سداد التجهيز والديون والوصية من النقد أولًا، ثم من باقي العناصر بنسبة قيمها. ونصيب كل وارث في العقار والأسهم والحصص وغيرها حصة شائعة بالنسبة المبينة إلى أن تُقسم، وللورثة التراضي على أن يختص كل منهم بأعيان تعادل نصيبه، أو بيعها وقسمة ثمنها. والقيم تقديرية بحسب سعرها وقت القسمة.</p>';
    }
    if (R.blocked.length) html += '<p class="mw-blk"><b>لا يرثون:</b> ' + R.blocked.map(function (b) { return M.nm(b.key, b.count) + ' (' + lk(b.why) + ')'; }).join('، ') + '</p>';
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
    var qv = function (k, sura, aya) { return '<span class="ev"><span class="q">﴿' + Q[k] + '﴾</span> <span class="src">[سورة ' + sura + '، الآية ' + aya + ']</span></span>'; };
    var ev = function (t, src) { return '<span class="ev">' + t + (src ? ' <span class="src">[' + src + ']</span>' : '') + '</span>'; };
    var H_ILHAQ = ev('قال رسول الله ﷺ: «ألحقوا الفرائض بأهلها، فما بقي فهو لأولى رجل ذكر»', 'متفق عليه: رواه البخاري ومسلم عن ابن عباس رضي الله عنهما');
    var H_MAS = ev('قال ابن مسعود رضي الله عنه: أقضي فيها بما قضى النبي ﷺ: «للابنة النصف، ولابنة ابن السدس تكملة الثلثين، وما بقي فللأخت»', 'رواه البخاري');
    var H_JADDA = ev('قال المغيرة بن شعبة رضي الله عنه في ميراث الجدة: «حضرت رسول الله ﷺ أعطاها السدس»', 'رواه أبو داود والترمذي');
    var H_KHAL = ev('قال رسول الله ﷺ: «الخال وارث من لا وارث له»', 'رواه أبو داود والترمذي وابن ماجه، وقال الترمذي: حسن صحيح');
    var A_JAD = ev('قال ابن عباس رضي الله عنهما عن أبي بكر الصديق رضي الله عنه في الجد: «فإنه أنزله أبًا»', 'رواه البخاري');
    var A_UMAR = ev('قضى عمر بن الخطاب رضي الله عنه في المسألتين العُمَريتين بأن للأم ثلث الباقي بعد فرض أحد الزوجين، لئلا يزيد نصيبها على نصيب الأب', '');
    var dl = function (g) {
      var k = g.each[0].key, f = M.isZ(g.fard) ? '' : g.fard.n + '/' + g.fard.d, t = typ(g), w = g.why || '';
      if (g.kind === 'arham') return qv('a75_1', 'الأنفال', 75) + H_KHAL;
      if (k === 'gm_m' || k === 'gm_f' || k === 'gm_ff') return H_JADDA;
      if (g.thirdOfRest) return A_UMAR;
      if (k === 'husband') return f === '1/2' ? qv('a12_0', 'النساء', 12) : qv('a12_1', 'النساء', 12);
      if (k === 'wife') return f === '1/4' ? qv('a12_3', 'النساء', 12) : qv('a12_4', 'النساء', 12);
      if (k === 'mother') return f === '1/3' ? qv('a11_5', 'النساء', 11) : (/إخوة|الإخوة|جمع/.test(w) ? qv('a11_6', 'النساء', 11) : qv('a11_4', 'النساء', 11));
      if (k === 'father') return g.kind === 'fard' ? qv('a11_4', 'النساء', 11) : (g.kind === 'fard+asaba' ? qv('a11_4', 'النساء', 11) + H_ILHAQ : qv('a11_5', 'النساء', 11) + H_ILHAQ);
      if (k === 'grandfather') return A_JAD + (g.kind === 'asaba' ? H_ILHAQ : qv('a11_4', 'النساء', 11) + (g.kind === 'fard+asaba' ? H_ILHAQ : ''));
      if (k === 'daughter' || k === 'sdau' || k === 'ssdau') {
        if (t === 'تعصيب بالغير') return qv('a11_0', 'النساء', 11).replace('﴾</span>', ' ' + Q.a11_1 + '﴾</span>');
        if (f === '1/6') return H_MAS;
        var x = f === '1/2' ? qv('a11_3', 'النساء', 11) : qv('a11_2', 'النساء', 11);
        return k === 'daughter' ? x : x + ev('وبنات الابن كالبنات عند عدمهن بإجماع أهل العلم', '');
      }
      if (k === 'son' || k === 'sson' || k === 'ssson') return (g.mf && g.mf.females ? qv('a11_0', 'النساء', 11).replace('﴾</span>', ' ' + Q.a11_1 + '﴾</span>') : '') + H_ILHAQ;
      if (k === 'fs' || k === 'ps') {
        if (t === 'تعصيب مع الغير') return H_MAS;
        if (t === 'تعصيب بالغير') return qv('a176_4', 'النساء', 176);
        if (f === '1/6') return ev('قياسًا على بنت الابن مع البنت تكملة للثلثين', '') + H_MAS;
        return f === '1/2' ? qv('a176_1', 'النساء', 176) : qv('a176_3', 'النساء', 176);
      }
      if (k === 'fb' || k === 'pb') return (g.mf && g.mf.females ? qv('a176_4', 'النساء', 176) : qv('a176_2', 'النساء', 176)) + H_ILHAQ;
      if (k === 'mb' || k === 'ms') return f === '1/6' ? qv('a12_6', 'النساء', 12) : qv('a12_7', 'النساء', 12);
      return H_ILHAQ;
    };
    var hmNote = HM ? '<p class="mw-note">في المسألة حمل: التفصيل أدناه محلول على تقدير انفصال الحمل ميتًا، وما يُصرف الآن هو أقل النصيبين المبين في الجدول المختصر وفي فقرة «الحمل» آخر التفصيل الحسابي (' + art(240) + ').</p>' : '';
    var sh = '<details class="mw-det" open><summary>التفصيل الشرعي</summary>' + hmNote + '<ol>';
    sh += '<li><b>الحقوق المتعلقة بالتركة:</b> تجهيز الميت بالمعروف، ثم قضاء ديونه، ثم تنفيذ وصيته في حدود الثلث، ثم قسمة الباقي على الورثة (' + aL(198) + '، ' + art(190) + '). ويشترط للإرث موت المورث وحياة الوارث بعده وانتفاء الموانع كالقتل واختلاف الدين (' + aL(199) + '، ' + aL(200) + '، ' + art(202) + ').' + qv('a11_7', 'النساء', 11) + '</li>';
    sh += '<li><b>حصر الورثة:</b> الورثة المدخلون ' + (R.groups.length + R.blocked.length) + ' صنفًا؛ يرث منهم ' + R.groups.length + (R.blocked.length ? ' ويُحجب ' + R.blocked.length : ' ولا محجوب بينهم') + '.</li>';
    sh += '<li><b>بيان كل وارث:</b><div class="tw"><table class="mw-t mw-sh"><thead><tr><th>الوارث</th><th>نوع الإرث</th><th>النصيب</th><th>سبب الاستحقاق ودليله</th></tr></thead><tbody>';
    R.groups.forEach(function (g) {
      var share = g.kind === 'asaba' ? 'الباقي' : (g.kind === 'arham' ? fr(g.share) : (g.thirdOfRest ? 'ثلث الباقي' : M.frs(g.fard) + (g.kind === 'fard+asaba' ? ' + الباقي' : '')));
      sh += '<tr><td>' + gN(g) + '</td><td>' + typ(g) + '</td><td>' + share + '</td><td>' + lk(g.why) + (/\(م\d+/.test(g.why) ? '' : ' (' + art(g.art) + ')') + (g.note ? '. <em>' + g.note.replace(/\s*\(م[^)]*\)/g, '') + '</em>' : '') + (dl(g) ? '<div class="dl"><b>الدليل:</b>' + dl(g) + '</div>' : '') + '</td></tr>';
    });
    sh += '</tbody></table></div></li>';
    if (R.blocked.length) sh += '<li><b>المحجوبون:</b><ul>' + R.blocked.map(function (b) { return '<li>' + M.nm(b.key, b.count) + ': ' + lk(b.why) + '</li>'; }).join('') + '</ul><small>ومن حُجب لا يحجب غيره إلا في عدد الإخوة الذي يحجب الأم إلى السدس (' + aL(213) + '، ' + art(222) + ').</small></li>';
    var sp = [];
    if (R.flags.umariyya) sp.push('<b>العُمَرية:</b> انحصر الإرث في الأبوين وأحد الزوجين، فأخذت الأم ثلث الباقي بعد فرض الزوج أو الزوجة حتى لا تزيد على الأب (' + art(213) + ').');
    if (R.flags.awl) sp.push('<b>العول:</b> زادت سهام الفروض على أصل المسألة، فزيد الأصل إلى مجموع السهام ونقص نصيب كل صاحب فرض بنسبة فرضه (' + art(230) + '). وأول من قضى بالعول عمر بن الخطاب رضي الله عنه.');
    if (R.flags.radd) sp.push('<b>الرد:</b> بقي شيء بعد الفروض ولا عاصب، فرُد الباقي على أصحاب الفروض غير الزوجين بنسبة فروضهم (' + art(231) + ').' + qv('a75_1', 'الأنفال', 75));
    if (R.flags.raddSpouse) sp.push('<b>الرد على أحد الزوجين:</b> لم يوجد وارث بفرض أو تعصيب أو رحم غيره، فرُد عليه الباقي (' + 'الفقرة (2) من ' + art(231) + ').');
    if (R.flags.exhausted) sp.push('<b>استغراق الفروض:</b> لم يبق شيء للعاصب فسقط، ولا يشارك الأشقاء الإخوة لأم في المشرّكة (' + art(227) + ').');
    if (R.flags.arham) sp.push('<b>ذوو الأرحام:</b> لا صاحب فرض ولا عاصب غير الزوجين، فنُزّل كل منهم منزلة من أدلى به، وقُسم نصيبه بينهم بالتساوي (' + aL(234) + '، ' + aL(235) + '، ' + art(236) + ').');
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
    html += d + CalcTools.BAR;
    o.innerHTML = html;
    try { history.replaceState(null, '', CalcTools.enc(state())); } catch (e) {}
    if (!restoring) o.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  function state() {
    return { sex: $('sex').value, fun: num('fun'), debt: num('debt'), will: num('will'), wh: $('willheir').checked ? 1 : 0, wo: $('willok').checked ? 1 : 0,
      hm: $('haml').checked ? 1 : 0, hc: $('haml-c').value, h: heirs(), it: items(), est: items().length ? 0 : num('est') };
  }
  function summary() {
    var st = state(), hs = Object.keys(st.h).map(function (k) { return M.nm(k, st.h[k]) + (st.h[k] > 1 ? ' (' + st.h[k] + ')' : ''); }).join('، ');
    var its = st.it.map(function (x) { var u = TN[x.t][2]; return '<tr><td>' + TN[x.t][1] + '</td><td>' + (x.d || '—') + '</td><td>' + (u && x.q ? qfmt(x.q) + ' ' + u : '—') + '</td><td class="num">' + money(x.v) + '</td></tr>'; }).join('');
    return '<h2>بيانات المسألة</h2><dl class="pin"><div><dt>المتوفى</dt><dd>' + (st.sex === 'm' ? 'ذكر' : 'أنثى') + '</dd></div><div><dt>تجهيز الميت</dt><dd>' + money(st.fun) + '</dd></div><div><dt>الديون</dt><dd>' + money(st.debt) + '</dd></div><div><dt>الوصية</dt><dd>' + money(st.will) + (st.wh ? ' (لوارث)' : '') + (st.wo ? '، أجازها الورثة' : '') + '</dd></div><div><dt>الحمل</dt><dd>' + (st.hm ? 'يوجد حمل (' + st.hc + ')' : 'لا') + '</dd></div></dl>' +
      '<p><b>الورثة المدخلون:</b> ' + (hs || '—') + '</p>' + (its ? '<table><thead><tr><th>نوع المال</th><th>الوصف</th><th>الكمية</th><th>القيمة (ريال)</th></tr></thead><tbody>' + its + '</tbody></table>' : '');
  }
  CalcTools.bind($('mw-out'), function () {
    var c = $('mw-out').cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.ct-bar'), function (e) { e.remove(); }); Array.prototype.forEach.call(c.querySelectorAll('details'), function (e) { e.open = true; });
    return { title: 'حاسبة المواريث وفق نظام الأحوال الشخصية', url: CalcTools.enc(state()), file: 'mawarith-arablawyers.pdf', body: summary() + c.innerHTML,
      disclaimer: 'نتيجة تقديرية وفق نظام الأحوال الشخصية الصادر بالمرسوم الملكي رقم (م/73) وتاريخ 6/8/1443هـ، منسوخًا من جريدة أم القرى. والمرجع حصر الورثة والصك الصادر من المحكمة المختصة.' };
  });
  var restoring = false;
  (function () {
    var st = CalcTools.dec(); if (!st) return;
    restoring = true;
    $('sex').value = st.sex === 'f' ? 'f' : 'm'; sexSync();
    ['fun', 'debt', 'will'].forEach(function (k) { if (st[k]) $(k).value = st[k]; });
    $('willheir').checked = !!st.wh; $('willok').checked = !!st.wo; $('haml').checked = !!st.hm; $('haml-n').hidden = !st.hm; if (st.hc) $('haml-c').value = st.hc;
    Object.keys(st.h || {}).forEach(function (k) { if ($(k)) $(k).value = st.h[k]; });
    if (st.it && st.it.length) { $('est-items').innerHTML = ''; st.it.forEach(addItem); } else if (st.est) { $('est-items').innerHTML = ''; addItem({ t: 'cash', v: st.est }); }
    $('mw-go').click(); restoring = false;
  })();
  $('mw-reset').onclick = function () { Array.prototype.forEach.call(document.querySelectorAll('[data-heir]'), function (el) { el.value = 0; }); $('mw-out').hidden = true; };
})();
window.addEventListener('beforeprint', function () { document.querySelectorAll('#mw-out details').forEach(function (d) { d.open = true; }); });
