/* النماذج الإرشادية: نموذج يُملأ في المتصفح، ومعاينة حية، وطباعة ونسخ — كبسولات قانونية
   لا تُرسل البيانات إلى أي خادم ولا تُحفظ في الرابط. */
(function () {
  'use strict';
  var box = document.getElementById('tpl'); if (!box) return;
  var E = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var GM = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var HFMT = null; try { HFMT = new Intl.DateTimeFormat('ar-SA-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' }); } catch (e) {}
  function dt(v) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || ''); if (!m) return '';
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    return (+m[3]) + ' ' + GM[+m[2] - 1] + ' ' + m[1] + 'م' + (HFMT ? ' (الموافق ' + HFMT.format(d) + ')' : '');
  }
  var money = function (v) { var n = parseFloat(String(v || '').replace(/[,،\s]/g, '')); return isFinite(n) && n > 0 ? n.toLocaleString('en-US', { maximumFractionDigits: 2 }) + ' ريال' : ''; };
  var blank = function (v, w) { return v ? E(v) : '<span class="tp-b">' + (w || '..........') + '</span>'; };
  var today = new Date(); var iso = today.getFullYear() + '-' + ('0' + (today.getMonth() + 1)).slice(-2) + '-' + ('0' + today.getDate()).slice(-2);

  var T = {
    resignation: {
      title: 'طلب استقالة',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الخطاب', 'date', iso],
        ['emp', 'اسم المنشأة (صاحب العمل)', 'text', ''], ['to', 'يوجَّه إلى', 'text', 'إدارة الموارد البشرية'],
        ['name', 'اسم العامل', 'text', ''], ['job', 'المسمى الوظيفي', 'text', ''], ['eno', 'الرقم الوظيفي (اختياري)', 'text', ''],
        ['start', 'تاريخ الالتحاق بالعمل', 'date', ''], ['reason', 'سبب الاستقالة (اختياري)', 'text', ''],
        ['cert', 'طلب شهادة خدمة', 'check', '1']
      ],
      render: function (v) {
        return '<p>المحترمين / ' + blank(v.emp) + '<br>' + E(v.to || '') + '</p>' +
          '<p>السلام عليكم ورحمة الله وبركاته، وبعد:</p>' +
          '<p>أتقدم إليكم أنا ' + blank(v.name) + '، ' + blank(v.job) + (v.eno ? '، الرقم الوظيفي (' + E(v.eno) + ')' : '') +
          '، العامل لديكم منذ ' + blank(dt(v.start)) + '، بطلب الاستقالة من العمل' + (v.reason ? '، وذلك ' + E(v.reason) : '') + '.</p>' +
          '<p>وأرجو التكرم بقبول طلبي، وتصفية جميع مستحقاتي النظامية خلال المدة المقررة في المادة (88) من نظام العمل' +
          (v.cert ? '، وتزويدي بشهادة خدمة وفق المادة (64) من النظام' : '') + '.</p>' +
          '<p>شاكرًا لكم حسن التعاون خلال فترة عملي.</p>';
      },
      sign: 'مقدم الطلب'
    },
    'end-of-service-claim': {
      title: 'مطالبة بتسوية مستحقات نهاية الخدمة',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الخطاب', 'date', iso],
        ['emp', 'اسم المنشأة (صاحب العمل)', 'text', ''], ['to', 'يوجَّه إلى', 'text', 'إدارة الموارد البشرية'],
        ['name', 'اسم العامل', 'text', ''], ['job', 'المسمى الوظيفي', 'text', ''],
        ['start', 'تاريخ الالتحاق بالعمل', 'date', ''], ['end', 'تاريخ انتهاء العلاقة', 'date', ''],
        ['why', 'سبب انتهاء العلاقة', 'select', 'انتهاء مدة العقد|إنهاء العقد من صاحب العمل|اتفاق الطرفين|استقالتي|إنهائي العقد غير محدد المدة بإشعار'],
        ['i1', 'مكافأة نهاية الخدمة', 'check', '1'], ['i2', 'الأجور المتأخرة', 'check', ''], ['i3', 'أجر الإجازات المستحقة غير المستعملة', 'check', ''],
        ['i4', 'تعويض مهلة الإشعار', 'check', ''], ['other', 'مستحقات أخرى (اختياري)', 'text', ''],
        ['amt', 'إجمالي المبلغ المطالب به تقديرًا (اختياري)', 'text', ''], ['days', 'مهلة السداد بالأيام', 'number', '7']
      ],
      render: function (v) {
        var items = [v.i1 && 'مكافأة نهاية الخدمة عن كامل مدة خدمتي', v.i2 && 'الأجور المتأخرة', v.i3 && 'أجر الإجازات المستحقة التي لم أستعملها', v.i4 && 'تعويض مهلة الإشعار', v.other && E(v.other)].filter(Boolean);
        var mine = /استقالتي|إنهائي/.test(v.why || '');
        return '<p>المحترمين / ' + blank(v.emp) + '<br>' + E(v.to || '') + '</p>' +
          '<p>السلام عليكم ورحمة الله وبركاته، وبعد:</p>' +
          '<p>أفيدكم أنا ' + blank(v.name) + '، ' + blank(v.job) + '، بأني عملت لديكم من ' + blank(dt(v.start)) + ' حتى ' + blank(dt(v.end)) +
          '، وقد انتهت علاقة العمل بسبب ' + E(v.why || '') + '.</p>' +
          '<p>ولما كانت المادة (88) من نظام العمل توجب على صاحب العمل تصفية حقوق العامل خلال ' + (mine ? 'أسبوعين' : 'أسبوع') +
          ' على الأكثر من تاريخ انتهاء العلاقة العقدية، فإني أطالبكم بصرف المستحقات الآتية:</p>' +
          (items.length ? '<ol>' + items.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ol>' : '<p>' + blank('', '.............................................') + '</p>') +
          (money(v.amt) ? '<p>ويبلغ إجماليها بحسب تقديري ' + money(v.amt) + '، مع احتفاظي بحقي في أي مبلغ يثبت استحقاقه بعد التسوية.</p>' : '') +
          '<p>وأرجو صرفها خلال (' + E(v.days || '7') + ') أيام من تاريخ هذا الخطاب، وإلا اضطررت إلى اتخاذ الإجراءات النظامية لدى الجهة المختصة.</p>';
      },
      sign: 'مقدم المطالبة'
    },
    'debt-demand': {
      title: 'مطالبة ودية بسداد دين',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الخطاب', 'date', iso],
        ['cr', 'اسم الدائن (المرسِل)', 'text', ''], ['db', 'اسم المدين (المرسَل إليه)', 'text', ''],
        ['amt', 'مبلغ الدين بالريال', 'text', ''],
        ['src', 'سبب الدين', 'select', 'فاتورة|عقد|سند لأمر|شيك|قرض|اتفاقية تسوية'], ['ref', 'رقم المستند (اختياري)', 'text', ''], ['sdate', 'تاريخ المستند', 'date', ''],
        ['due', 'تاريخ الاستحقاق', 'date', ''], ['days', 'مهلة السداد بالأيام', 'number', '10'], ['pay', 'طريقة السداد (اختياري)', 'text', '']
      ],
      render: function (v) {
        return '<p>المحترم / ' + blank(v.db) + '</p>' +
          '<p>السلام عليكم ورحمة الله وبركاته، وبعد:</p>' +
          '<p>نفيدكم بأن في ذمتكم لـ' + blank(v.cr) + ' مبلغًا قدره ' + blank(money(v.amt)) + '، مستحقًا بموجب ' + E(v.src || '') +
          (v.ref ? ' رقم (' + E(v.ref) + ')' : '') + (v.sdate ? ' المؤرخ في ' + dt(v.sdate) : '') +
          '، وقد حلّ أجل سداده في ' + blank(dt(v.due)) + ' ولم يُسدَّد حتى تاريخه.</p>' +
          '<p>لذا نطالبكم وديًا بسداد كامل المبلغ خلال (' + E(v.days || '10') + ') أيام من تاريخ استلامكم هذا الخطاب' + (v.pay ? '، ' + E(v.pay) : '') + '.</p>' +
          '<p>وفي حال عدم السداد خلال المهلة نحتفظ بحقنا في اتخاذ الإجراءات النظامية لدى الجهة المختصة دون حاجة إلى إشعار آخر.</p>';
      },
      sign: 'الدائن'
    }
  };
  var key = box.getAttribute('data-t'), t = T[key]; if (!t) return;

  // بناء النموذج
  var form = document.createElement('div'); form.className = 'eos tp-form';
  form.innerHTML = t.fields.map(function (f) {
    var id = 'tp_' + f[0], lab = '<span>' + E(f[1]) + '</span>';
    if (f[2] === 'check') return '<label class="ck"><input type="checkbox" id="' + id + '"' + (f[3] ? ' checked' : '') + '> ' + E(f[1]) + '</label>';
    if (f[2] === 'select') return '<label>' + lab + '<select id="' + id + '">' + f[3].split('|').map(function (o) { return '<option>' + E(o) + '</option>'; }).join('') + '</select></label>';
    return '<label>' + lab + '<input id="' + id + '" type="' + f[2] + '"' + (f[2] === 'number' ? ' min="1" max="90" inputmode="numeric"' : '') + ' value="' + E(f[3]) + '"></label>';
  }).join('') +
    '<label class="ck"><input type="checkbox" id="tp_src" checked> إظهار سطر صغير بمصدر النموذج أسفل الخطاب</label>' +
    '<div class="tp-acts"><button type="button" class="btn" id="tp_print">طباعة أو حفظ PDF</button><button type="button" class="btn ghost" id="tp_copy">نسخ النص</button></div>';
  var prev = document.createElement('article'); prev.className = 'tp-letter'; prev.setAttribute('aria-live', 'polite');
  box.appendChild(form); box.appendChild(prev);
  if (window.CalcTools && CalcTools.initDates) CalcTools.initDates();

  function vals() {
    var v = {};
    t.fields.forEach(function (f) { var el = document.getElementById('tp_' + f[0]); v[f[0]] = f[2] === 'check' ? el.checked : (el.value || '').trim(); });
    return v;
  }
  function letter(v) {
    return '<div class="tp-head"><span>' + (v.city ? E(v.city) + '، ' : '') + (dt(v.date) || '') + '</span></div>' +
      '<h2 class="tp-t">' + E(t.title) + '</h2>' + t.render(v) +
      '<p>وتقبلوا وافر التحية والتقدير.</p>' +
      '<div class="tp-sign"><p><b>' + E(t.sign) + ':</b> ' + blank(v.name || v.cr) + '</p><p><b>التوقيع:</b> ........................</p></div>' +
      (document.getElementById('tp_src').checked ? '<p class="tp-from">نموذج إرشادي عام من موقع الطلحي للمحاماة arablawyers.xyz، ويُراجع قبل استعماله بحسب الحالة.</p>' : '');
  }
  function upd() { prev.innerHTML = letter(vals()); }
  form.addEventListener('input', upd); form.addEventListener('change', upd); upd();

  document.getElementById('tp_print').addEventListener('click', function () {
    var w = null; try { w = window.open('', '_blank'); } catch (e) {}
    if (!w) { window.print(); return; }
    w.document.open();
    w.document.write('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>' + E(t.title) + '</title><link rel="stylesheet" href="/static/report.css"></head><body class="rep rep-page tp-print">' +
      '<div class="rep-bar"><button onclick="window.print()">طباعة</button><button onclick="window.close()">إغلاق</button></div><article class="tp-letter">' + letter(vals()) + '</article></body></html>');
    w.document.close();
    var go = function () { try { (w.document.fonts ? w.document.fonts.ready : Promise.resolve()).then(function () { setTimeout(function () { w.focus(); w.print(); }, 250); }); } catch (e) { w.print(); } };
    if (w.document.readyState === 'complete') go(); else w.addEventListener('load', go);
  });
  document.getElementById('tp_copy').addEventListener('click', function () {
    var tmp = document.createElement('div'); tmp.innerHTML = letter(vals());
    Array.prototype.forEach.call(tmp.querySelectorAll('p,h2,li,div'), function (n) { n.appendChild(document.createTextNode('\n')); });
    var txt = tmp.textContent.replace(/\n{3,}/g, '\n\n').trim();
    var done = function () { if (window.CalcTools) CalcTools.toast('نُسخ نص الخطاب'); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(txt).then(done, function () {});
  });
})();
