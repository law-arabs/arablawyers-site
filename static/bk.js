/* قسم الإفلاس: أداة اختيار الإجراء، وحاسبة توزيع حصيلة التصفية، وحاسبة تصويت الدائنين، وأداة تجهيز المطالبة — كبسولات قانونية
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
  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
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

  /* ---------------- 3) حاسبة نتيجة تصويت الدائنين ---------------- */
  var vt = $('bkv');
  if (vt) {
    var MODES = {
      ps: 'التسوية الوقائية (م31، م34)',
      ro: 'إعادة التنظيم المالي (م79، م80)',
      sps: 'التسوية الوقائية لصغار المدينين (م134)',
      sro: 'إعادة التنظيم المالي لصغار المدينين (م153، م154)',
      liq: 'قرار الدائنين في التصفية (م108، م109)'
    };
    var vlist = $('bkvrows');
    function vrow(d) {
      d = d || {};
      var r = document.createElement('div'); r.className = 'it bk-row bk-vrow';
      r.innerHTML = '<label>الدائن<input class="v-n" type="text" placeholder="مثال: بنك أ" value="' + esc(d.n || '') + '"></label>' +
        '<label class="v-cl">الفئة<input class="v-c" type="text" list="bkvcls" placeholder="مثال: غير مضمونين" value="' + esc(d.c || '') + '"></label>' +
        '<label>قيمة المطالبة المقبولة<input class="v-v" type="number" min="0" step="any" inputmode="decimal" value="' + (d.v || '') + '"></label>' +
        '<label>التصويت<select class="v-s"><option value="y"' + (d.s === 'y' ? ' selected' : '') + '>موافق</option><option value="n"' + (d.s === 'n' ? ' selected' : '') + '>رافض</option><option value="a"' + (d.s === 'a' ? ' selected' : '') + '>لم يصوت</option></select></label>' +
        '<span class="v-flags"><label><input class="v-r" type="checkbox"' + (d.r ? ' checked' : '') + '> طرف ذو علاقة</label>' +
        '<label class="v-secl"><input class="v-sec" type="checkbox"' + (d.sec ? ' checked' : '') + '> مضمون</label>' +
        '<label class="v-dpl"><input class="v-dp" type="checkbox"' + (d.dp ? ' checked' : '') + '> متنازع عليها</label></span>' +
        '<button type="button" class="it-x" aria-label="حذف">×</button>';
      r.querySelector('.it-x').addEventListener('click', function () { r.remove(); });
      vlist.appendChild(r); syncMode();
    }
    function syncMode() {
      var m = $('vmode').value;
      Array.prototype.forEach.call(vt.querySelectorAll('.v-cl'), function (e) { e.hidden = m === 'sps' || m === 'sro' || m === 'liq'; });
      Array.prototype.forEach.call(vt.querySelectorAll('.v-secl'), function (e) { e.hidden = m !== 'sro'; });
      Array.prototype.forEach.call(vt.querySelectorAll('.v-dpl'), function (e) { e.hidden = m !== 'liq'; });
      Array.prototype.forEach.call(vt.querySelectorAll('[data-modes]'), function (e) { e.hidden = e.getAttribute('data-modes').split(' ').indexOf(m) < 0; });
    }
    $('vmode').addEventListener('change', syncMode);
    $('bkvadd').addEventListener('click', function () { vrow({ s: 'y' }); });
    function vrows() {
      return Array.prototype.map.call(vlist.querySelectorAll('.bk-vrow'), function (r, i) {
        return { n: r.querySelector('.v-n').value.trim() || ('دائن ' + (i + 1)), c: r.querySelector('.v-c').value.trim() || 'الفئة الوحيدة',
          v: Math.max(0, parseFloat(r.querySelector('.v-v').value) || 0), s: r.querySelector('.v-s').value,
          r: r.querySelector('.v-r').checked, sec: r.querySelector('.v-sec').checked, dp: r.querySelector('.v-dp').checked };
      }).filter(function (x) { return x.v > 0; });
    }
    function vstate() { return { m: $('vmode').value, o: $('vown').value, cp: $('vcp').checked, r: vrows() }; }
    var pc = function (x, y) { return y ? (x / y * 100).toFixed(2) + '%' : '—'; };
    // اختبار الفئة: ثلثا ديون المصوتين، ومن ضمن الموافقين أكثر من نصف ديون غير ذوي العلاقة المصوتين (إن وجدوا)
    function testGroup(list) {
      var V = 0, Y = 0, NR = 0, NY = 0;
      list.forEach(function (x) { if (x.s === 'a') return; V += x.v; if (x.s === 'y') Y += x.v; if (!x.r) { NR += x.v; if (x.s === 'y') NY += x.v; } });
      var c1 = V > 0 && Y * 3 >= V * 2 - 1e-9, c2 = NR === 0 ? true : NY * 2 > NR;
      return { V: V, Y: Y, NR: NR, NY: NY, c1: c1, c2: c2, ok: V > 0 && c1 && c2, none: V === 0 };
    }
    function gRow(name, g) {
      return '<tr><td>' + esc(name) + '</td><td>' + fmt(g.V) + '</td><td>' + fmt(g.Y) + ' <small>(' + pc(g.Y, g.V) + ')</small></td><td>' +
        (g.NR ? fmt(g.NY) + ' من ' + fmt(g.NR) + ' <small>(' + pc(g.NY, g.NR) + ')</small>' : 'لا يوجد') + '</td><td>' + (g.none ? '⚠ لم يصوت أحد' : g.ok ? '✔ موافقة' : '✘ غير موافقة') + '</td></tr>';
    }
    var TH = '<div class="tw"><table class="eos-t bk-t"><thead><tr><th>الفئة</th><th>ديون المصوتين</th><th>الموافقون</th><th>موافقة غير ذوي العلاقة</th><th>النتيجة</th></tr></thead><tbody>';
    function vcompute() {
      var m = $('vmode').value, R = vrows(), det = [], h = '', verdict = '', ok = false;
      var out = $('bkvout'); out.hidden = false;
      if (!R.length) { out.innerHTML = '<p>أضف دائنًا واحدًا على الأقل بقيمة مطالبته.</p>'; return; }
      var own = $('vown').value;
      if (m === 'liq') {
        var allow = $('vcp').checked, used = R.filter(function (x) { return !x.dp || allow; }), ex = R.length - used.length;
        var V = 0, Y = 0; used.forEach(function (x) { if (x.s !== 'a') { V += x.v; if (x.s === 'y') Y += x.v; } });
        ok = V > 0 && Y * 2 > V;
        verdict = ok ? 'القرار صحيح: وافق عليه دائنون يمثلون أغلبية قيمة مطالبات المصوتين' : 'القرار غير صحيح: لم تتحقق أغلبية قيمة مطالبات المصوتين';
        det.push('يصح قرار الدائنين في التصفية إذا صوت عليه دائنون يمثلون أغلبية قيمة مطالبات الدائنين المصوتين (م108).');
        det.push('ديون المصوتين ' + fmt(V) + '، والموافقون ' + fmt(Y) + ' بنسبة ' + pc(Y, V) + '، والمطلوب أكثر من 50%.');
        if (ex) det.push('استُبعدت ' + ex + ' مطالبة متنازع عليها، لأنه لا يصوت إلا ذوو المطالبات غير المتنازع عليها ما لم تسمح المحكمة (م109).');
        else if (allow && R.some(function (x) { return x.dp; })) det.push('أُدخلت المطالبات المتنازع عليها لأن المحكمة سمحت بتصويت أصحابها (م109).');
        h += '<p class="big">' + (ok ? '✔ ' : '✘ ') + verdict + '</p>';
      } else if (m === 'sps' || m === 'sro') {
        var gs = m === 'sro' ? R.filter(function (x) { return !x.sec; }) : R, sec = m === 'sro' ? R.filter(function (x) { return x.sec; }) : [];
        var g = testGroup(gs), secOk = true;
        h += TH;
        if (m === 'sro') {
          var sy = sec.filter(function (x) { return x.s === 'y'; }).length;
          secOk = sec.length === 0 || sy === sec.length;
          h += '<tr><td>الدائنون المضمونون</td><td>' + fmt(sec.reduce(function (s, x) { return s + x.v; }, 0)) + '</td><td>' + sy + ' من ' + sec.length + ' دائن</td><td>—</td><td>' + (sec.length ? (secOk ? '✔ إجماع' : '✘ لا إجماع') : 'لا يوجد') + '</td></tr>';
          det.push('يُخصص للدائنين المضمونين فئة تصويت وللدائنين غير المضمونين فئة أخرى (م153).');
          det.push('يشترط موافقة الدائنين المضمونين بالإجماع (م154)، والحاسبة تعد من لم يصوت منهم غير موافق.');
        }
        h += gRow(m === 'sro' ? 'الدائنون غير المضمونين' : 'جميع الدائنين', g) + '</tbody></table></div>';
        det.push('يُقبل المقترح إذا وافق عليه دائنون تمثل مطالباتهم ثلثي قيمة ديون المصوتين: ' + fmt(g.Y) + ' من ' + fmt(g.V) + ' (' + pc(g.Y, g.V) + ')، والمطلوب 66.67% فأكثر ' + (g.c1 ? '✔' : '✘') + (m === 'sro' ? ' (م154)' : ' (م134)') + '.');
        det.push(g.NR ? 'ومن ضمنهم دائنون تمثل مطالباتهم أكثر من نصف ديون غير ذوي العلاقة: ' + fmt(g.NY) + ' من ' + fmt(g.NR) + ' (' + pc(g.NY, g.NR) + ') ' + (g.c2 ? '✔' : '✘') + '.' : 'لا يوجد بين المصوتين دائن من غير ذوي العلاقة، فلا يُطبق الشرط الثاني.');
        if (m === 'sps' && own === 'n') { det.push('صوت الملاك برفض المقترح، والدائنون يصوتون بعد قبول الملاك (م134).'); }
        ok = g.ok && secOk && !(m === 'sps' && own === 'n');
        verdict = ok ? 'المقترح مقبول' : 'المقترح غير مقبول';
        h = '<p class="big">' + (ok ? '✔ ' : '✘ ') + verdict + '</p>' + h;
        det.push(ok ? 'يسري المقترح المقبول من تاريخ إيداع نتيجة التصويت لدى المحكمة، ويصبح خطة ملزمة' + (m === 'sro' ? ' (م155).' : ' (م136).') : 'إذا تعذر التصويت في الموعد قضت المحكمة بما تراه، ومنه تحديد موعد آخر أو إنهاء الإجراء' + (m === 'sro' ? ' (م153).' : ' (م134).'));
        if (m === 'sps') det.push('للدائن الذي صوت بالرفض الاعتراض على الخطة أمام المحكمة خلال 14 يومًا من إيداع نتيجة التصويت إذا اعتقد بسبب معقول أنها تضره وتخل بمعايير العدالة (م137).');
      } else {
        var cls = {}, names = [];
        R.forEach(function (x) { if (!cls[x.c]) { cls[x.c] = []; names.push(x.c); } cls[x.c].push(x); });
        var res = names.map(function (n) { return { n: n, g: testGroup(cls[n]) }; });
        var okN = res.filter(function (x) { return x.g.ok; }).length, all = okN === res.length;
        h += TH + res.map(function (x) { return gRow(x.n, x.g); }).join('') + '</tbody></table></div>';
        res.forEach(function (x) {
          det.push('فئة «' + esc(x.n) + '»: الموافقون ' + fmt(x.g.Y) + ' من ديون المصوتين ' + fmt(x.g.V) + ' (' + pc(x.g.Y, x.g.V) + ') ' + (x.g.c1 ? '✔ بلغت الثلثين' : '✘ لم تبلغ الثلثين') +
            (x.g.NR ? '؛ وغير ذوي العلاقة الموافقون ' + fmt(x.g.NY) + ' من ' + fmt(x.g.NR) + ' (' + pc(x.g.NY, x.g.NR) + ') ' + (x.g.c2 ? '✔ أكثر من النصف' : '✘ ليست أكثر من النصف') : '') + (m === 'ps' ? ' (م31).' : ' (م79).'));
        });
        if (m === 'ps') {
          ok = all && own !== 'n';
          if (own === 'n') det.push('صوت الملاك برفض المقترح، ويصوت الدائنون بعد تصويت الملاك بقبوله (م31).');
          verdict = ok ? 'المقترح مقبول من جميع الفئات' : 'المقترح غير مقبول';
          det.push(ok ? 'يطلب المدين من المحكمة التصديق بعد إبلاغ الدائنين (م32)، وتصدق المحكمة بعد التحقق من القبول واستيفاء معايير العدالة (م34، م35).' : 'يُشترط في التسوية الوقائية أن توافق كل فئة من فئات الدائنين (م31).');
          det.push('للدائن الذي صوت بالرفض الاعتراض في جلسة التصديق بدعوى الإخلال بمعايير العدالة إذا اعتقد بسبب معقول أن المقترح يضره (م34).');
        } else {
          var TV = 0, TY = 0; res.forEach(function (x) { TV += x.g.V; TY += x.g.Y; });
          var b = okN >= 1 && TY * 2 >= TV - 1e-9 && TV > 0;
          if (all && own !== 'n') { ok = true; verdict = 'قبلت جميع الفئات: يطلب الأمين التصديق'; det.push('قبلت جميع فئات الدائنين' + (own === 'y' ? ' والملاك' : '') + ' المقترح، فيطلب الأمين التصديق، وتصدق المحكمة على المقترح المستوفي لمعايير العدالة (م80).'); }
          else if (b) { ok = true; verdict = 'يجوز التصديق بقرار المحكمة رغم رفض فئة أو أكثر'; det.push('قبلت ' + okN + ' فئة من ' + res.length + '، والموافقون في جميع الفئات ' + fmt(TY) + ' من ' + fmt(TV) + ' (' + pc(TY, TV) + ')، والمطلوب 50% على الأقل، فيجوز التصديق إذا رأت المحكمة أنه يحقق مصالح أغلبية الدائنين واستوفى معايير العدالة (م80).'); }
          else { verdict = 'لم تتحقق شروط التصديق'; det.push('لم تقبل جميع الفئات' + (own === 'n' ? ' والملاك' : '') + '، ولم تتحقق الحالة البديلة: قبول فئة واحدة على الأقل مع موافقة 50% من قيمة مطالبات المصوتين في جميع الفئات (م80). الموافقون ' + fmt(TY) + ' من ' + fmt(TV) + ' (' + pc(TY, TV) + ').'); }
          if (own === 'n') det.push('يصوت الدائنون في الموعد المحدد وإن رفض الملاك المقترح (المادة 46 من اللائحة التنفيذية)، لكن حالة قبول جميع الفئات والملاك لا تتحقق.');
          det.push('للدائن الذي صوت بالرفض الاعتراض في جلسة التصديق بدعوى الإخلال بمعايير العدالة (م80).');
        }
        h = '<p class="big">' + (ok ? '✔ ' : '✘ ') + verdict + '</p>' + h;
      }
      var abst = R.filter(function (x) { return x.s === 'a'; });
      if (abst.length) det.push('لم يُحسب ' + abst.length + ' دائن لم يصوت؛ لأن النسب تقاس على ديون المصوتين.');
      h += '<details class="eos-det" open><summary>التفصيل النظامي والحسابي</summary><ol>' + det.map(function (d) { return '<li>' + lk(d) + '</li>'; }).join('') + '</ol></details>';
      h += '<details class="eos-det"><summary>قائمة الدائنين (' + R.length + ')</summary><div class="tw"><table class="eos-t bk-t"><thead><tr><th>الدائن</th><th>' + (m === 'ps' || m === 'ro' ? 'الفئة' : 'الوصف') + '</th><th>المطالبة</th><th>التصويت</th></tr></thead><tbody>' +
        R.map(function (x) { return '<tr><td>' + esc(x.n) + (x.r ? ' <small>(ذو علاقة)</small>' : '') + '</td><td>' + (m === 'ps' || m === 'ro' ? esc(x.c) : m === 'sro' ? (x.sec ? 'مضمون' : 'غير مضمون') : m === 'liq' ? (x.dp ? 'متنازع عليها' : 'غير متنازع عليها') : '—') + '</td><td>' + fmt(x.v) + '</td><td>' + ({ y: 'موافق', n: 'رافض', a: 'لم يصوت' })[x.s] + '</td></tr>'; }).join('') + '</tbody></table></div></details>';
      h += '<p class="note">لا يصوت إلا الدائن الذي يرتب المقترح أثرًا في حقوقه وله مطالبة مدرجة في قائمة المطالبات المقبولة التي اعتمدتها المحكمة (م27، م76). وقاست الحاسبة شرط «أكثر من نصف ديون الأطراف غير ذوي العلاقة» على ديون غير ذوي العلاقة المصوتين في الفئة، اتساقًا مع قياس الثلثين على ديون المصوتين، والفصل في ذلك للمحكمة. والنتيجة تقديرية، والعبرة بمحضر التصويت وما تقضي به المحكمة التجارية.</p>';
      h += window.CalcTools ? CalcTools.BAR : '';
      out.innerHTML = lk(h);
      try { if (window.CalcTools) history.replaceState(null, '', CalcTools.enc(vstate())); } catch (x) {}
    }
    $('bkvgo').addEventListener('click', vcompute);
    if (window.CalcTools) {
      CalcTools.bind($('bkvout'), function () {
        var c = $('bkvout').cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.ct-bar'), function (e) { e.remove(); });
        Array.prototype.forEach.call(c.querySelectorAll('details'), function (e) { e.open = true; });
        return { title: 'نتيجة تصويت الدائنين وفق نظام الإفلاس', url: CalcTools.enc(vstate()), file: 'taswit-iflas-arablawyers.pdf',
          body: '<h2>بيانات التصويت</h2><dl class="pin"><div><dt>الإجراء</dt><dd>' + MODES[$('vmode').value].replace(/\s*\(.*\)$/, '') + '</dd></div><div><dt>عدد الدائنين</dt><dd>' + vrows().length + '</dd></div></dl><h2>النتيجة</h2>' + c.innerHTML,
          disclaimer: 'نتيجة تقديرية وفق نظام الإفلاس الصادر بالمرسوم الملكي رقم (م/50) وتاريخ 28/5/1439هـ وتعديلاته، والعبرة بمحضر التصويت وما تقضي به المحكمة التجارية.' };
      });
    }
    var vs = window.CalcTools && CalcTools.dec();
    if (vs && vs.r) { $('vmode').value = vs.m || 'ro'; $('vown').value = vs.o || ''; $('vcp').checked = !!vs.cp; vs.r.forEach(vrow); syncMode(); vcompute(); }
    else {
      vrow({ n: 'بنك أ', c: 'مضمونون', v: 4000000, s: 'y', sec: true });
      vrow({ n: 'بنك ب', c: 'مضمونون', v: 1500000, s: 'n', sec: true });
      vrow({ n: 'مورد 1', c: 'غير مضمونين', v: 900000, s: 'y' });
      vrow({ n: 'مورد 2', c: 'غير مضمونين', v: 400000, s: 'n' });
      vrow({ n: 'شريك مقرض', c: 'غير مضمونين', v: 700000, s: 'y', r: true });
      syncMode();
    }
  }

  /* ---------------- 4) أداة تجهيز مطالبة الدائن ---------------- */
  var cf = $('bkc');
  if (cf) {
    var PR = {
      ro: { t: 'إعادة التنظيم المالي', max: 90, to: 'أمين إعادة التنظيم المالي', ref: 'م56، م63' },
      liq: { t: 'التصفية', max: 90, to: 'أمين التصفية', ref: 'م56، م126' },
      sro: { t: 'إعادة التنظيم المالي لصغار المدينين', max: 60, to: 'الأمين', ref: 'م150' },
      sliq: { t: 'التصفية لصغار المدينين', max: 60, to: 'الأمين', ref: 'م150، م166' },
      adm: { t: 'التصفية الإدارية', max: 60, to: 'لجنة الإفلاس', ref: 'م172' },
      ps: { t: 'التسوية الوقائية', max: 0, to: 'المحكمة (طلب إدراج المطالبة)', ref: '' }
    };
    var DOCS = [['d1', 'العقد أو أمر الشراء أو الاتفاق المنشئ للدين'], ['d2', 'الفواتير أو المستخلصات وما يثبت التسليم أو التنفيذ'], ['d3', 'كشف حساب أو مطابقة رصيد موقعة'], ['d4', 'الحكم أو السند التنفيذي أو الورقة التجارية (إن وجدت)'], ['d5', 'مستندات الضمان: الرهن أو الكفالة أو غيرهما'], ['d6', 'المطالبات والمراسلات السابقة مع المدين'], ['d7', 'ما يثبت صفة مقدم المطالبة: السجل التجاري أو الوكالة أو التفويض']];
    var D = function (id) { var v = ($(id) || {}).value; return v ? new Date(v + 'T00:00:00') : null; };
    var dstr = function (d) { return d.toLocaleDateString('ar-SA-u-ca-gregory-nu-latn', { year: 'numeric', month: 'long', day: 'numeric' }) + ' (' + d.toLocaleDateString('ar-SA-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'long', day: 'numeric' }) + ')'; };
    var addD = function (d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; };
    var dayDiff = function (a, b) { return Math.round((b - a) / 864e5); };
    var dn = function (n) { return n === 0 ? 'أقل من يوم' : n === 1 ? 'يوم واحد' : n === 2 ? 'يومان' : n <= 10 ? n + ' أيام' : n + ' يومًا'; };
    function csync() {
      var p = $('cproc').value, t = $('ctype').value, sc = $('csec').checked;
      $('cduewrap').hidden = t !== 'later'; $('csecwrap').hidden = !sc;
      $('cdlwrap').hidden = p === 'ps';
      $('cpsnote').hidden = p !== 'ps';
    }
    ['cproc', 'ctype', 'csec'].forEach(function (i) { $(i).addEventListener('change', csync); }); csync();
    function cstate() {
      var s = {}; Array.prototype.forEach.call(cf.querySelectorAll('input,select'), function (e) { if (e.id) s[e.id] = e.type === 'checkbox' ? (e.checked ? 1 : 0) : e.value; }); return s;
    }
    function ccompute() {
      var p = $('cproc').value, P = PR[p], out = $('bkcout'), h = '', chk = [], warn = [], next = [];
      var amt = num('camt'), rec = num('crec'), t = $('ctype').value, sc = $('csec').checked;
      var today = new Date(); today.setHours(0, 0, 0, 0);
      var ann = D('cann'), dl = D('cdl');
      // 1) الموعد
      var dh = '';
      if (p === 'ps') {
        if (ann) { var e14 = addD(ann, 14), r14 = dayDiff(today, e14); dh = '<p>آخر موعد لطلب إدراج المطالبة لدى المحكمة: <b>' + dstr(e14) + '</b> — ' + (r14 >= 0 ? 'الباقي ' + dn(r14) : 'انقضى منذ ' + dn(-r14)) + '.</p>'; }
        else dh = '<p>أدخل تاريخ إعلان المدين افتتاح التسوية الوقائية لمعرفة آخر موعد لطلب الإدراج.</p>';
        next.push('في التسوية الوقائية لا تُقدم المطالبة إلى أمين؛ فالمدين يحدد الدائنين في المقترح، ومن لم تُدرج مطالبته يتقدم إلى المحكمة بطلب إدراجها خلال 14 يومًا من إعلان المدين افتتاح الإجراء (المادة 33 من اللائحة التنفيذية).');
        next.push('وتُدرج في المقترح بعد موافقة المحكمة مطالبات الدائنين التي لم تُضمَّن فيه لسبب عائد للمدين (م30).');
      } else {
        if (ann) {
          var mx = addD(ann, P.max), end = dl || mx, rem = dayDiff(today, end);
          dh = '<p>آخر موعد لتقديم المطالبة: <b>' + dstr(end) + '</b>' + (dl ? ' (بحسب الإعلان)' : ' (الحد الأعلى النظامي؛ وقد يحدد الإعلان مدة أقصر)') + ' — ' + (rem >= 0 ? '<b>الباقي ' + dn(rem) + '</b>' : '<b>انقضى منذ ' + dn(-rem) + '</b>') + '.</p>';
          if (dl && dl > mx) warn.push('الموعد المدخل يتجاوز الحد الأعلى النظامي (' + P.max + ' يومًا من الإعلان أو التبليغ)، فراجع التاريخ (' + P.ref + ').');
          if (rem < 0) {
            if (p === 'ro') warn.push('المطالبة المتأخرة تُستبعد من التصويت على المقترح إلا إذا أثبت الدائن للمحكمة قبل التصويت أنه قدمها ولم تصل لسبب خارج عن إرادته، أو أن المدين أو الأمين أسقطها من القائمة (م64).');
            if (p === 'liq') warn.push('تقبل المطالبة المتأخرة في التصفية قبل التوزيع النهائي، فينظر فيها الأمين ويوصي بشأنها للمحكمة (م112).');
          } else if (rem <= 7) warn.push('الموعد قريب: قدّم المطالبة فورًا ولو بقيمة تقديرية، ثم استكمل المستندات (م63).');
        } else dh = '<p>أدخل تاريخ الإعلان أو التبليغ لحساب آخر موعد. الحد الأعلى للمدة في ' + P.t + ': ' + P.max + ' يومًا (' + P.ref + ').</p>';
      }
      // 2) فحص الاكتمال وفق م63
      var C = function (ok, t) { chk.push([ok, t]); };
      C(!!$('cname').value.trim(), 'اسم الدائن وصفته');
      C(!!$('cdeb').value.trim(), 'اسم المدين');
      C(amt > 0, 'بيان بقيمة المطالبة في تاريخ حكم افتتاح الإجراء (م63)');
      if (t === 'later') C(!!$('cdue').value, 'الدين الذي لم يستحق بعد وموعد استحقاقه (م63)');
      if (t === 'cond' || t === 'cont' || $('cest').checked) C(amt > 0 && $('cest').checked, 'قيمة تقديرية للمطالبة غير المحددة بدقة، ويتحقق الأمين من قيمتها الفعلية (م63)');
      if (sc) { C(!!$('cstype').value.trim(), 'تحديد أن المطالبة مضمونة وطبيعة الضمانات (م63)'); C(num('csval') > 0, 'تقدير قيمة الأصل محل الضمان، ويدرجه الأمين في قائمة المطالبات (م68)'); }
      var dc = DOCS.filter(function (d) { return $(d[0]).checked; }).length;
      C(dc > 0, 'الوثائق المؤيدة للمطالبة (م63) — المحدد: ' + dc + ' من ' + DOCS.length);
      if ($('cgua').checked) C(rec > 0 || $('cnorec').checked, 'خصم ما استوفاه الدائن من الضامن أو غيره (م111)');
      var done = chk.filter(function (x) { return x[0]; }).length, sc100 = Math.round(done / chk.length * 100);
      var net = Math.max(0, amt - rec);
      h += '<p class="big">' + (sc100 === 100 ? '✔ المطالبة مكتملة البيانات' : 'اكتمال المطالبة ' + sc100 + '%') + '</p>';
      h += '<p>الإجراء: ' + P.t + ' — تُقدم إلى: ' + P.to + '.</p>' + dh;
      h += '<dl class="bk-sum"><div><dt>قيمة المطالبة</dt><dd>' + fmt(amt) + '</dd></div>' + (rec ? '<div><dt>المستوفى من الضامن أو غيره</dt><dd>' + fmt(rec) + '</dd></div><div><dt>صافي المطالبة</dt><dd>' + fmt(net) + '</dd></div>' : '') +
        '<div><dt>نوع الدين</dt><dd>' + ({ due: 'حال', later: 'آجل' + ($('cdue').value ? ' يستحق في ' + dstr(D('cdue')) : ''), cond: 'موقوف على شرط', cont: 'محتمل' })[t] + ($('cest').checked ? '، بقيمة تقديرية' : '') + '</dd></div>' +
        '<div><dt>الضمان</dt><dd>' + (sc ? esc($('cstype').value || 'مضمون') + (num('csval') ? '، قيمة الأصل التقديرية ' + fmt(num('csval')) : '') : 'غير مضمون') + '</dd></div>' +
        '<div><dt>العلاقة بالمدين</dt><dd>' + ($('crel').checked ? 'طرف ذو علاقة' : 'ليس طرفًا ذا علاقة') + '</dd></div></dl>';
      h += '<h3>فحص الاكتمال</h3><ul class="bk-chk">' + chk.map(function (x) { return '<li class="' + (x[0] ? 'ok' : 'no') + '">' + (x[0] ? '✔ ' : '✘ ') + x[1] + '</li>'; }).join('') + '</ul>';
      if (sc && num('csval') && num('csval') < amt) warn.push('قيمة الضمان أقل من الدين؛ في التصفية يُعامل ما لا تغطيه حصيلة بيع الأصل الضامن دينًا غير مضمون (م197).');
      if ($('crel').checked) warn.push('الطرف ذو العلاقة يُحسب في نصاب الثلثين، لكن لا يُعتد به في شرط موافقة أكثر من نصف ديون غير ذوي العلاقة (م31، م79).');
      if ($('cset').checked) warn.push('إذا كان للمدين دين على الدائن فبيّن ذلك؛ فالأمين يحدد الديون القابلة للمقاصة في قائمة المطالبات (م68).');
      if (warn.length) h += '<h3>تنبيهات</h3><ul class="bk-warn-l">' + warn.map(function (w) { return '<li>' + w + '</li>'; }).join('') + '</ul>';
      if (p !== 'ps') {
        next.push('قدّم المطالبة إلى ' + P.to + ' وفق النموذج المحدد خلال المدة (المادة 13 من اللائحة التنفيذية)، ويُعلن الافتتاح على موقع لجنة الإفلاس (المادة 6 من اللائحة التنفيذية).');
        next.push('للأمين أن يطلب منك معلومة أو وثيقة إضافية تؤيد المطالبة أو تثبت تعديل طبيعة الدين أو مبلغه (م59)، فتابع طلبات الاستكمال.');
        next.push('يعد الأمين قائمة المطالبات بتوصيته في كل مطالبة بالقبول أو الرفض أو العرض على خبير، ويقدمها إلى المحكمة خلال 14 يومًا من انتهاء مدة التقديم (م68).');
        next.push('إذا أوصى الأمين برفض مطالبتك أو عرضها على خبير بلّغك خلال 5 أيام، ولك أن تطلب من المحكمة النظر فيها (م68).');
        if (p === 'ro' || p === 'sro') next.push('بعد اعتماد قائمة المطالبات المقبولة يحق لك التصويت على المقترح إذا رتب أثرًا في حقوقك (م76)، ويُبلَّغ الدائنون بموعد التصويت قبل حلوله بـ21 يومًا على الأقل (م77).');
        if (p === 'liq' || p === 'sliq' || p === 'adm') next.push('في التصفية يبلغك الأمين بقرار التوزيع قبل 30 يومًا على الأقل من إجرائه، ولك الاعتراض عليه أمام المحكمة خلال 21 يومًا من التبليغ (م116).');
      }
      h += '<h3>الخطوات التالية</h3><ol>' + next.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ol>';
      if (dc) h += '<h3>المستندات المرفقة</h3><ul>' + DOCS.filter(function (d) { return $(d[0]).checked; }).map(function (d) { return '<li>' + d[1] + '</li>'; }).join('') + '</ul>';
      h += '<p class="note">الأداة تساعدك على تجهيز المطالبة وفحص اكتمالها ولا تقدمها؛ والتقديم يكون إلى الأمين أو لجنة الإفلاس وفق النموذج المحدد. والمستندات المقترحة عملية، والمعيار النظامي ما في ' + a(63) + ' وما يطلبه الأمين.</p>';
      h += window.CalcTools ? CalcTools.BAR : '';
      out.innerHTML = lk(h); out.hidden = false;
      try { if (window.CalcTools) history.replaceState(null, '', CalcTools.enc(cstate())); } catch (x) {}
    }
    $('bkcgo').addEventListener('click', ccompute);
    if (window.CalcTools) {
      CalcTools.bind($('bkcout'), function () {
        var c = $('bkcout').cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.ct-bar'), function (e) { e.remove(); });
        return { title: 'ملخص مطالبة دائن في إجراء إفلاس', url: CalcTools.enc(cstate()), file: 'mutalaba-iflas-arablawyers.pdf',
          body: '<h2>الدائن والمدين</h2><dl class="pin"><div><dt>الدائن</dt><dd>' + esc($('cname').value || '—') + '</dd></div><div><dt>المدين</dt><dd>' + esc($('cdeb').value || '—') + '</dd></div><div><dt>الإجراء</dt><dd>' + PR[$('cproc').value].t + '</dd></div></dl><h2>المطالبة</h2>' + c.innerHTML,
          disclaimer: 'ملخص توعوي لتجهيز المطالبة وفق نظام الإفلاس الصادر بالمرسوم الملكي رقم (م/50) وتاريخ 28/5/1439هـ وتعديلاته ولائحته التنفيذية، ولا يغني عن نموذج المطالبة المعتمد.' };
      });
    }
    var cs = window.CalcTools && CalcTools.dec();
    if (cs) { Object.keys(cs).forEach(function (k) { var e = $(k); if (!e) return; if (e.type === 'checkbox') e.checked = !!cs[k]; else e.value = cs[k]; }); csync(); ccompute(); }
  }
})();
