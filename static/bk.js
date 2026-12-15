/* قسم الإفلاس: أداة اختيار الإجراء المناسب وحاسبة توزيع حصيلة التصفية — كبسولات قانونية
   المرجع: نظام الإفلاس الصادر بالمرسوم الملكي رقم (م/50) وتاريخ 28/5/1439هـ وتعديلاته، وقرارات لجنة الإفلاس. */
(function () {
  'use strict';
  var $ = function (i) { return document.getElementById(i); };
  var LAW = (document.querySelector('[data-law]') || { getAttribute: function () { return '/saudi-laws/'; } }).getAttribute('data-law');
  function a(n) { return '<a class="lawref" href="' + LAW + '#a' + n + '">المادة (' + n + ')</a>'; }
  function ln(n) { return '<a class="lawref" href="' + LAW + '#a' + n + '">' + n + '</a>'; }
  function lk(t) {
    return t.replace(/\((م\d+(?:،\s*م\d+)*)\)/g, function (m, g) {
      var ns = g.match(/\d+/g);
      return '(' + (ns.length === 1 ? 'المادة ' : ns.length === 2 ? 'المادتان ' : 'المواد ') + ns.map(ln).join(' و') + ')';
    });
  }
  function fmt(x) { return (Math.round(x * 100) / 100).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 2 }) + ' ريال'; }
  function num(id) { var v = parseFloat(String(($(id) || {}).value || '').replace(/[,\s]/g, '').replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); })); return isFinite(v) && v > 0 ? v : 0; }
  function val(n) { var e = document.querySelector('input[name="' + n + '"]:checked'); return e ? e.value : ''; }

  /* ---------------- 1) أداة اختيار الإجراء ---------------- */
  var sel = $('bksel');
  if (sel) {
    var syncRole = function () {
      var r = val('role');
      Array.prototype.forEach.call(sel.querySelectorAll('[data-for]'), function (e) { e.hidden = e.getAttribute('data-for').split(' ').indexOf(r) < 0; });
    };
    Array.prototype.forEach.call(sel.querySelectorAll('input[name="role"]'), function (e) { e.addEventListener('change', syncRole); });
    syncRole();

    $('bkgo').addEventListener('click', function () {
      var role = val('role'), st = val('st'), small = val('small') === 'y', viable = val('viable'), cover = val('cover');
      var usedPS = $('usedps').checked, usedRO = $('usedro').checked, reg = val('reg') === 'y';
      var R = []; // {t, ok, why[], how, arts}
      var distressed = !!st, defaulted = st === 'def' || st === 'bk';
      var noteReg = reg ? 'لأن المدين كيان منظم، لا يُقيد الطلب إلا بعد موافقة الجهة المختصة، وتصدر قرارها خلال 30 يومًا، ومضيها دون قرار موافقة ضمنية (م3).' : '';
      function add(t, ok, why, how, warn) { R.push({ t: t, ok: ok, why: why, how: how, warn: warn }); }

      if (!st) { $('bkout').hidden = false; $('bkout').innerHTML = '<p>اختر وصف الوضع المالي للمدين أولًا.</p>'; return; }

      // التسوية الوقائية: للمدين وحده (م13)
      if (role === 'debtor') {
        var ps = [];
        if (usedPS) ps.push('سبق الخضوع للتسوية الوقائية أو التسوية الوقائية لصغار المدينين خلال 12 شهرًا (م13)');
        if (viable === 'n') ps.push('يشترط أن يترجح للمحكمة إمكانية استمرار النشاط وتسوية المطالبات خلال مدة معقولة (م15)');
        add(small ? 'التسوية الوقائية لصغار المدينين' : 'التسوية الوقائية', !ps.length, ps.length ? ps : [
          'متاحة للمدين المضطرب ماليًا أو المتعثر أو المفلس (م13' + (small ? '، م129' : '') + ').',
          'يحتفظ المدين بإدارة نشاطه، ويعد بنفسه مقترح التسوية ويعرضه على الدائنين (تعريف الإجراء في م1).',
          small ? 'المدين الصغير يصدر قرار افتتاح الإجراء بنفسه وفق نموذج لجنة الإفلاس ويودعه في سجل الإفلاس، ويصوت الدائنون فئة واحدة، وله أن يختار التسوية الوقائية العادية بدلًا منه (م128).'
                : 'تعليق المطالبات ليس تلقائيًا: يطلبه المدين مع تقرير أمين مرخص، ولا يزيد على 180 يومًا (م17، م18).'
        ], small ? 'يُصدر المدين القرار بالنموذج المعتمد ويودعه في سجل الإفلاس على موقع لجنة الإفلاس.' : 'يُقدَّم الطلب إلى المحكمة التجارية مع المقترح والمعلومات والوثائق (م14)، وتنظر المحكمة فيه خلال 40 يومًا من القيد (م15).');
      } else {
        add('التسوية الوقائية', false, ['لا يطلبها إلا المدين نفسه (م13).'], '');
      }

      // إعادة التنظيم المالي (م42) / لصغار المدينين (م143–145)
      var ro = [];
      if (usedRO) ro.push('سبق الخضوع لإعادة التنظيم المالي أو إعادة التنظيم المالي لصغار المدينين خلال 12 شهرًا (م42)');
      if (viable === 'n') ro.push('الإجراء يفترض إمكانية استمرار النشاط؛ فإذا تعذر استمراره فالأنسب إجراءات التصفية');
      add(small ? 'إعادة التنظيم المالي لصغار المدينين' : 'إعادة التنظيم المالي', !ro.length, ro.length ? ro : [
        'يطلبه المدين أو الدائن أو الجهة المختصة متى كان المدين مضطربًا ماليًا أو متعثرًا أو مفلسًا (م42' + (small ? '، م143، م144' : '') + ').',
        'يدير المدين نشاطه تحت إشراف أمين تعينه المحكمة، ويعد المقترح بمساعدته (م57، م75).',
        small ? 'تُعلق المطالبات تلقائيًا بقيد الإجراء أو افتتاحه 180 يومًا، ويجوز تمديدها بما لا يزيد على 120 يومًا (م147).'
              : 'تُعلق المطالبات تلقائيًا بقيد الطلب أو الافتتاح 180 يومًا، ويجوز تمديدها بما لا يزيد على 180 يومًا (م46).'
      ], small ? (role === 'creditor' ? 'يقدم الدائن طلب الافتتاح إلى المحكمة التجارية مع المعلومات والوثائق (م145).' : 'يتفق المدين أو الجهة المختصة مع أمين مدرج بقائمة أمناء الإفلاس، فيصدر قرار الافتتاح ويتولى الأمين الإيداع القضائي، ولا يسري القرار إلا بعده (م145، م146).') : 'يُقدَّم الطلب إلى المحكمة التجارية مع المعلومات والوثائق (م43).');

      // التصفية (م92، م93، م99) / لصغار المدينين (م161، م162)
      var lq = [], lqw = [];
      if (!defaulted) lq.push('لا تُفتتح إلا إذا كان المدين متعثرًا أو مفلسًا (م92' + (small ? '، م162' : '') + ')');
      if (viable === 'y') lq.push('ترفض المحكمة الطلب إذا ترجح لديها إمكانية استمرار نشاط المدين (م99)');
      if (cover === 'n') lq.push('أصول المدين لا تكفي لمصروفات التصفية؛ والإجراء المناسب حينئذ التصفية الإدارية (م99، م168)');
      if (role === 'creditor') {
        if (!$('c1').checked) lq.push('يشترط أن يكون الدين حال الأجل ومحدد المقدار والسبب (م93)');
        if (!$('c2').checked) lq.push('يشترط ألا يقل الدين أو مجموع ديون مقدمي الطلب عن 50,000 ريال، وهو الحد الذي حددته لجنة الإفلاس (م93)');
        if (!$('c3').checked) lq.push('يشترط أن يكون الدين بسند تنفيذي أو ورقة عادية، وأن يثبت الدائن مطالبته المدين قبل 28 يومًا من قيد الطلب دون سداد أو منازعة (م93)');
        if ($('c4').checked) lq.push('نازع المدين في الدين قبل الطلب، فلا يُقيد طلب الدائن، ويعد الطلب حينئذ إساءة استغلال لإجراء التصفية (م94)');
      }
      if (cover === 'u') lqw.push('تحقق من كفاية الأصول لمصروفات الإجراء؛ فإن لم تكفِ فالمسار التصفية الإدارية (م99، م168).');
      add(small ? 'التصفية لصغار المدينين' : 'التصفية', !lq.length, lq.length ? lq : [
        'يطلبها المدين أو الدائن أو الجهة المختصة إذا كان المدين متعثرًا أو مفلسًا وتعذر استمرار نشاطه وكانت أصوله تكفي لمصروفات الإجراء (م92، م99' + (small ? '، م162' : '') + ').',
        'تُغل يد المدين عن إدارة نشاطه فور تعيين الأمين، ويحل الأمين محله (م100).',
        'يبيع الأمين أصول التفليسة ويوزع حصيلتها على الدائنين بحسب أولوية الديون (م196).'
      ].concat(small ? ['يلتزم الأمين بطلب إنهاء الإجراء خلال 12 شهرًا من افتتاحه عند اكتمال البيع والتوزيع (م165).'] : []),
        small ? 'يصدر المدين أو الجهة المختصة قرار الافتتاح ويتولى الأمين المتفق معه الإيداع القضائي، أما الدائن فيقدم طلبه إلى المحكمة (م1، م161).' : 'يُقدَّم الطلب إلى المحكمة التجارية، وتحدد جلسة خلال 40 يومًا من القيد (م93، م99).', lqw);

      // التصفية الإدارية (م168)
      var ad = [];
      if (role === 'creditor') ad.push('لا يطلبها الدائن؛ يطلبها المدين أو الجهة المختصة (م168)');
      if (!defaulted) ad.push('يشترط أن يكون المدين متعثرًا أو مفلسًا (م168)');
      if (cover === 'y') ad.push('أصول المدين تكفي لمصروفات التصفية، فالمسار المناسب التصفية العادية أو لصغار المدينين');
      add('التصفية الإدارية', !ad.length, ad.length ? ad : [
        'للمدين المتعثر أو المفلس الذي لا تكفي أصوله لمصروفات التصفية أو التصفية لصغار المدينين (م168).',
        'تديرها لجنة الإفلاس بدلًا من الأمين (م171).',
        'لا يتوقع منها عائد يوزع على الدائنين في الغالب، وغايتها إنهاء الوضع بانتظام.'
      ], 'يُقدَّم الطلب إلى المحكمة التجارية مع المعلومات والوثائق (م168).');

      var okN = R.filter(function (x) { return x.ok; }).length;
      var h = '<p class="big">' + (okN ? okN + ' ' + (okN === 1 ? 'إجراء متاح' : 'إجراءات متاحة') : 'لا يظهر إجراء متاح بحسب إجاباتك') + '</p>';
      h += '<p>' + (role === 'creditor' ? 'بصفتك دائنًا' : role === 'auth' ? 'بصفتك الجهة المختصة بالإشراف على المدين' : 'بصفتك مدينًا') + (small ? '، والمدين «مدين صغير» لا تتجاوز ديونه مليوني ريال بحسب معيار لجنة الإفلاس' : '') + '.</p>';
      if (noteReg) h += '<p class="bk-warn">⚠ ' + lk(noteReg) + '</p>';
      if (viable !== 'n' && okN) h += '<p>القاعدة العامة: إذا أمكن استمرار النشاط فإجراءات الإنقاذ (التسوية الوقائية وإعادة التنظيم المالي) مقدمة، وإلا فإجراءات التصفية.</p>';
      h += R.map(function (x) {
        return '<div class="bk-r ' + (x.ok ? 'ok' : 'no') + '"><h3>' + (x.ok ? '✓ ' : '✗ ') + x.t + '</h3><ul>' + x.why.map(function (w) { return '<li>' + lk(w) + '</li>'; }).join('') + '</ul>' +
          (x.ok && x.how ? '<p class="bk-how"><b>كيف؟</b> ' + lk(x.how) + '</p>' : '') + (x.warn && x.warn.length ? '<p class="bk-warn">⚠ ' + lk(x.warn.join(' ')) + '</p>' : '') + '</div>';
      }).join('');
      h += '<p class="note">نتيجة توعوية مبنية على إجاباتك ونصوص نظام الإفلاس، والفصل في الطلب للمحكمة التجارية. تُقدم الطلبات عبر بوابة القضاء التجاري في موقع وزارة العدل، ويمكن الاطلاع على أدلة لجنة الإفلاس في موقعها الرسمي.</p>';
      $('bkout').innerHTML = h; $('bkout').hidden = false;
      $('bkout').scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }

  /* ---------------- 2) حاسبة توزيع حصيلة التصفية ---------------- */
  var dist = $('bkd');
  if (dist) {
    var CL = [
      ['a', 'أ- دين مضمون ضمانًا عينيًا (رهن)'],
      ['b', 'ب- تمويل مضمون حصل عليه المدين أثناء الإجراء'],
      ['c', 'ج- أجر 30 يومًا لعمال المدين'],
      ['d', 'د- نفقة أسرية مقررة بنص أو حكم'],
      ['e', 'هـ- مصروفات استمرار النشاط أثناء الإجراء'],
      ['f', 'و- أجور العمال السابقة (فيما زاد على 30 يومًا)'],
      ['g', 'ز- دين غير مضمون'],
      ['h', 'ح- رسوم وضرائب ومستحقات حكومية غير مضمونة']
    ];
    var NAME = {}; CL.forEach(function (c) { NAME[c[0]] = c[1]; });
    var list = $('bkrows');
    function row(d) {
      d = d || {};
      var r = document.createElement('div'); r.className = 'it bk-row';
      r.innerHTML = '<label>الدائن<input class="r-n" type="text" placeholder="مثال: بنك أ" value="' + (d.n || '').replace(/"/g, '&quot;') + '"></label>' +
        '<label>درجة الأولوية<select class="r-c">' + CL.map(function (c) { return '<option value="' + c[0] + '"' + (d.c === c[0] ? ' selected' : '') + '>' + c[1] + '</option>'; }).join('') + '</select></label>' +
        '<label>مبلغ الدين<input class="r-v" type="number" min="0" step="any" inputmode="decimal" value="' + (d.v || '') + '"></label>' +
        '<label class="r-ck">حصيلة بيع الأصل الضامن<input class="r-k" type="number" min="0" step="any" inputmode="decimal" value="' + (d.k || '') + '"></label>' +
        '<button type="button" class="it-x" aria-label="حذف">×</button>';
      var sync = function () { r.querySelector('.r-ck').hidden = r.querySelector('.r-c').value !== 'a'; };
      r.querySelector('.r-c').addEventListener('change', sync); sync();
      r.querySelector('.it-x').addEventListener('click', function () { r.remove(); });
      list.appendChild(r);
    }
    $('bkadd').addEventListener('click', function () { row({ c: 'g' }); });
    function rows() {
      return Array.prototype.map.call(list.querySelectorAll('.bk-row'), function (r, i) {
        var g = function (s) { return parseFloat(r.querySelector(s).value) || 0; };
        return { n: r.querySelector('.r-n').value.trim() || ('دائن ' + (i + 1)), c: r.querySelector('.r-c').value, v: Math.max(0, g('.r-v')), k: Math.max(0, g('.r-k')) };
      }).filter(function (x) { return x.v > 0; });
    }
    function state() { return { p: $('pool').value, f: $('fees').value, r: rows() }; }
    function compute() {
      var P = num('pool'), F = num('fees'), R = rows();
      if (!R.length) { $('bkdout').hidden = false; $('bkdout').innerHTML = '<p>أضف دائنًا واحدًا على الأقل بمبلغ دينه.</p>'; return; }
      var det = [], claims = [];
      var pool = P, surplus = 0;
      // 1) الديون المضمونة تستوفى من حصيلة الأصل الضامن (م196/أ، م197)
      R.forEach(function (x) {
        if (x.c === 'a') {
          var paid = Math.min(x.k, x.v), ex = x.k - x.v;
          claims.push({ n: x.n, c: 'a', v: x.v, paid: paid });
          if (ex > 0) { surplus += ex; det.push(x.n + ': حصيلة الأصل الضامن ' + fmt(x.k) + ' تزيد على الدين بمبلغ ' + fmt(ex) + ' يُضاف إلى حساب أصول التفليسة (م197).'); }
          if (ex < 0) { claims.push({ n: x.n + ' (المتبقي غير المضمون)', c: 'g', v: -ex, paid: 0, derived: true }); det.push(x.n + ': حصيلة الأصل الضامن لا تكفي، فيُعامل المتبقي ' + fmt(-ex) + ' دينًا غير مضمون (م197).'); }
        } else claims.push({ n: x.n, c: x.c, v: x.v, paid: 0 });
      });
      pool += surplus;
      // 2) أتعاب الأمين والخبير ومصروفات البيع أولًا (م195)
      var feesPaid = Math.min(F, pool); pool -= feesPaid;
      det.push('الحصيلة المتاحة للتوزيع: ' + (surplus ? fmt(P) + ' + فائض الضمانات ' + fmt(surplus) + ' = ' + fmt(P + surplus) : fmt(P)) + '.');
      if (F) det.push('تُستوفى أولًا أتعاب الأمين والخبير ومصروفات بيع الأصول: ' + fmt(feesPaid) + (feesPaid < F ? ' (لم تكفِ الحصيلة لكامل المصروفات)' : '') + ' (م195).');
      // 3) بقية الدرجات بالترتيب، وقسمة الغرماء داخل الدرجة (م196، م198)
      'bcdefgh'.split('').forEach(function (c) {
        var cl = claims.filter(function (x) { return x.c === c; });
        if (!cl.length) return;
        var tot = cl.reduce(function (s, x) { return s + x.v; }, 0);
        if (pool <= 0) { det.push(NAME[c] + ': مجموعها ' + fmt(tot) + '، ولم يبق من الحصيلة شيء.'); return; }
        if (pool >= tot) { cl.forEach(function (x) { x.paid = x.v; }); pool -= tot; det.push(NAME[c] + ': تُسدد كاملة ' + fmt(tot) + '، والمتبقي ' + fmt(pool) + '.'); }
        else { var r = pool / tot; cl.forEach(function (x) { x.paid = x.v * r; }); det.push(NAME[c] + ': مجموعها ' + fmt(tot) + ' والمتبقي ' + fmt(pool) + '، فتُقسم قسمة غرماء بنسبة ' + (r * 100).toFixed(2) + '% لكل دائن (م198).'); pool = 0; }
      });
      var totC = R.reduce(function (s, x) { return s + x.v; }, 0);
      var totP = claims.reduce(function (s, x) { return s + x.paid; }, 0);
      var order = 'abcdefgh';
      claims.sort(function (x, y) { return order.indexOf(x.c) - order.indexOf(y.c); });
      var h = '<p class="big">' + fmt(totP) + '</p><p>مجموع ما يُوزع على الدائنين من أصل ديون قدرها ' + fmt(totC) + ' (نسبة السداد ' + (totC ? (totP / totC * 100).toFixed(1) : 0) + '%).</p>';
      h += '<div class="tw"><table class="eos-t bk-t"><thead><tr><th>الدائن ودرجة الأولوية</th><th>المستحق له</th><th>الدين</th><th>المتبقي دون سداد</th></tr></thead><tbody>' +
        claims.map(function (x) { return '<tr><td>' + x.n.replace(/</g, '&lt;') + '<br><small>' + NAME[x.c] + '</small></td><td>' + fmt(x.paid) + ' <small>(' + (x.v ? (x.paid / x.v * 100).toFixed(1) : 0) + '%)</small></td><td>' + fmt(x.v) + '</td><td>' + fmt(x.v - x.paid) + '</td></tr>'; }).join('') +
        '<tr class="ded"><td>أتعاب ومصروفات الإجراء (م195)</td><td>' + fmt(feesPaid) + '</td><td></td><td></td></tr>' +
        (pool > 0 ? '<tr class="res"><td>الفائض بعد سداد جميع الديون يُرد إلى المدين (م119)</td><td>' + fmt(pool) + '</td><td></td><td></td></tr>' : '') + '</tbody></table></div>';
      h += '<details class="eos-det" open><summary>التفصيل الحسابي</summary><ol>' + det.map(function (d) { return '<li>' + lk(d.replace(/\(م(\d+)(\/[^)]*)?\)/g, '(م$1)')) + '</li>'; }).join('') + '</ol></details>';
      h += '<p class="note">ترتيب الأولوية من ' + a(196) + ' من نظام الإفلاس، ويتقدم عليه ما في ' + a(195) + '. ويكون ترتيب الديون داخل الدرجة الواحدة وفق الأنظمة ذات العلاقة (المادة 76 من اللائحة التنفيذية)، والحاسبة تفترض تساويها فتقسمها قسمة غرماء. والنتيجة تقديرية، والعبرة بقرار التوزيع الذي يصدره الأمين (م116) وما تقضي به المحكمة.</p>';
      h += window.CalcTools ? CalcTools.BAR : '';
      $('bkdout').innerHTML = lk(h); $('bkdout').hidden = false;
      try { if (window.CalcTools) history.replaceState(null, '', CalcTools.enc(state())); } catch (x) {}
    }
    $('bkdgo').addEventListener('click', compute);
    if (window.CalcTools) {
      CalcTools.bind($('bkdout'), function () {
        var c = $('bkdout').cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.ct-bar'), function (e) { e.remove(); });
        return { title: 'توزيع حصيلة التصفية وفق نظام الإفلاس', url: CalcTools.enc(state()), file: 'tawzee-iflas-arablawyers.pdf',
          body: '<h2>بيانات المسألة</h2><dl class="pin"><div><dt>حصيلة الأصول غير المرهونة</dt><dd>' + fmt(num('pool')) + '</dd></div><div><dt>أتعاب ومصروفات الإجراء</dt><dd>' + fmt(num('fees')) + '</dd></div><div><dt>عدد الدائنين</dt><dd>' + rows().length + '</dd></div></dl><h2>النتيجة</h2>' + c.innerHTML,
          disclaimer: 'نتيجة تقديرية وفق نظام الإفلاس الصادر بالمرسوم الملكي رقم (م/50) وتاريخ 28/5/1439هـ وتعديلاته، والعبرة بقرار التوزيع وما تقضي به المحكمة التجارية.' };
      });
    }
    var st = window.CalcTools && CalcTools.dec();
    if (st && st.r) { $('pool').value = st.p || ''; $('fees').value = st.f || ''; st.r.forEach(row); compute(); }
    else { row({ n: 'بنك (رهن عقار)', c: 'a' }); row({ n: 'أجور العمال 30 يومًا', c: 'c' }); row({ n: 'مورد', c: 'g' }); }
  }
})();
