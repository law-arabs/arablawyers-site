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

  var SALAM = '<p>السلام عليكم ورحمة الله وبركاته، وبعد:</p>';
  function to(a, b) { return '<p>المحترمين / ' + blank(a) + (b ? '<br>' + E(b) : '') + '</p>'; }
  var split = function (t) { return String(t || '').split(/\n+/).map(function (x) { return x.trim(); }).filter(Boolean); };
  function lines(t) { var l = split(t); return l.length ? '<ol>' + l.map(function (x) { return '<li>' + E(x) + '</li>'; }).join('') + '</ol>' : '<ol><li>' + blank('', '.............................................') + '</li></ol>'; }
  function paras(t) { var l = split(t); return l.length ? l.map(function (x) { return '<p>' + E(x) + '</p>'; }).join('') : '<p>' + blank('', '.............................................') + '</p>'; }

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
    },
    'resignation-withdrawal': {
      title: 'عدول عن طلب استقالة',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الخطاب', 'date', iso], ['emp', 'اسم المنشأة (صاحب العمل)', 'text', ''], ['to', 'يوجَّه إلى', 'text', 'إدارة الموارد البشرية'],
        ['name', 'اسم العامل', 'text', ''], ['job', 'المسمى الوظيفي', 'text', ''], ['rdate', 'تاريخ تقديم طلب الاستقالة', 'date', '']
      ],
      render: function (v) {
        return to(v.emp, v.to) + SALAM + '<p>أشير إلى طلب الاستقالة الذي قدمته إليكم أنا ' + blank(v.name) + '، ' + blank(v.job) + '، بتاريخ ' + blank(dt(v.rdate)) + '.</p>' +
          '<p>وأفيدكم بعدولي عن هذا الطلب، ولم يصلني حتى تاريخ هذا الخطاب قبولكم له، وذلك خلال مدة السبعة الأيام المقررة للعدول في المادة (التاسعة والسبعين مكرر) من نظام العمل. وعليه يبقى عقد العمل ساريًا بيننا بشروطه.</p>' +
          '<p>وأرجو إثبات تاريخ استلامكم هذا الخطاب.</p>';
      }, sign: 'العامل'
    },
    'service-certificate': {
      title: 'طلب شهادة خدمة وإعادة الوثائق',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الخطاب', 'date', iso], ['emp', 'اسم المنشأة (صاحب العمل)', 'text', ''], ['to', 'يوجَّه إلى', 'text', 'إدارة الموارد البشرية'],
        ['name', 'اسم العامل', 'text', ''], ['job', 'المسمى الوظيفي', 'text', ''], ['start', 'تاريخ الالتحاق بالعمل', 'date', ''], ['end', 'تاريخ انتهاء العلاقة', 'date', ''],
        ['docs', 'طلب إعادة وثائق مودعة لديهم', 'check', ''], ['dl', 'بيان الوثائق (إن وجدت)', 'text', '']
      ],
      render: function (v) {
        return to(v.emp, v.to) + SALAM + '<p>عملت لديكم أنا ' + blank(v.name) + '، ' + blank(v.job) + '، من ' + blank(dt(v.start)) + ' حتى ' + blank(dt(v.end)) + '.</p>' +
          '<p>واستنادًا إلى المادة (64) من نظام العمل، أرجو تزويدي دون مقابل بشهادة خدمة توضح تاريخ التحاقي بالعمل، وتاريخ انتهاء علاقتي به، ومهنتي، ومقدار أجري الأخير.</p>' +
          (v.docs ? '<p>كما أرجو إعادة ما أودعته لديكم من شهادات ووثائق' + (v.dl ? '، وهي: ' + E(v.dl) : '') + '.</p>' : '');
      }, sign: 'مقدم الطلب'
    },
    'penalty-grievance': {
      title: 'تظلم من قرار جزاء تأديبي',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ التظلم', 'date', iso], ['emp', 'اسم المنشأة (صاحب العمل)', 'text', ''], ['to', 'يوجَّه إلى الجهة المختصة لدى صاحب العمل', 'text', 'إدارة الموارد البشرية'],
        ['name', 'اسم العامل', 'text', ''], ['job', 'المسمى الوظيفي', 'text', ''], ['pen', 'الجزاء الموقَّع', 'text', ''], ['pno', 'رقم القرار (اختياري)', 'text', ''], ['pdate', 'تاريخ إبلاغك بالقرار', 'date', ''],
        ['why', 'أسباب التظلم (سبب في كل سطر)', 'area', ''], ['att', 'المرفقات (اختياري)', 'text', '']
      ],
      render: function (v) {
        return to(v.emp, v.to) + SALAM + '<p>أُبلغت أنا ' + blank(v.name) + '، ' + blank(v.job) + '، بتاريخ ' + blank(dt(v.pdate)) + ' بقراركم' + (v.pno ? ' رقم (' + E(v.pno) + ')' : '') + ' بتوقيع الجزاء الآتي: ' + blank(v.pen) + '.</p>' +
          '<p>وأتظلم من هذا القرار خلال المدة المقررة في المادة (72) من نظام العمل، للأسباب الآتية:</p>' + lines(v.why) +
          '<p>لذا أطلب إلغاء القرار وما ترتب عليه من آثار، والرد على هذا التظلم كتابة خلال خمسة عشر يومًا من تقديمه. وأحتفظ بحقي في الاعتراض أمام المحكمة العمالية.</p>' + (v.att ? '<p>المرفقات: ' + E(v.att) + '.</p>' : '');
      }, sign: 'المتظلم'
    },
    'admin-grievance': {
      title: 'تظلم من قرار إداري',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ التظلم', 'date', iso], ['emp', 'الجهة مصدرة القرار', 'text', ''],
        ['name', 'اسم المتظلم', 'text', ''], ['dec', 'موضوع القرار', 'text', ''], ['dno', 'رقم القرار (اختياري)', 'text', ''], ['ddate', 'تاريخ القرار', 'date', ''], ['kdate', 'تاريخ العلم بالقرار', 'date', ''],
        ['facts', 'الوقائع باختصار', 'area', ''], ['why', 'أسباب التظلم (سبب في كل سطر)', 'area', ''], ['req', 'المطلوب', 'text', 'إلغاء القرار وما ترتب عليه من آثار'], ['att', 'المرفقات (اختياري)', 'text', '']
      ],
      render: function (v) {
        return to(v.emp, '') + SALAM + '<p>أتقدم أنا ' + blank(v.name) + ' بالتظلم من القرار' + (v.dno ? ' رقم (' + E(v.dno) + ')' : '') + ' الصادر بتاريخ ' + blank(dt(v.ddate)) + ' بشأن ' + blank(v.dec) + '، وقد علمت به بتاريخ ' + blank(dt(v.kdate)) + '.</p>' +
          '<p><b>الوقائع:</b></p>' + paras(v.facts) + '<p><b>أسباب التظلم:</b></p>' + lines(v.why) + '<p><b>المطلوب:</b> ' + blank(v.req) + '.</p>' +
          '<p>ويُقدَّم هذا التظلم وفق المادة (8) من نظام المرافعات أمام ديوان المظالم.</p>' + (v.att ? '<p>المرفقات: ' + E(v.att) + '.</p>' : '');
      }, sign: 'المتظلم'
    },
    'default-notice': {
      title: 'إعذار بتنفيذ التزام',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الإعذار', 'date', iso], ['cr', 'اسم المُعذِر (صاحب الحق)', 'text', ''], ['db', 'اسم المُعذَر (المدين بالالتزام)', 'text', ''],
        ['con', 'العقد (نوعه وموضوعه)', 'text', ''], ['cdate', 'تاريخ العقد', 'date', ''], ['ob', 'الالتزام الذي لم يُنفَّذ', 'area', ''], ['cl', 'رقم البند في العقد (اختياري)', 'text', ''], ['days', 'المهلة بالأيام', 'number', '15'],
        ['act', 'ما ستطلبه عند عدم التنفيذ', 'select', 'تنفيذ العقد مع التعويض إن كان له مقتض|فسخ العقد مع التعويض إن كان له مقتض']
      ],
      render: function (v) {
        return '<p>المحترم / ' + blank(v.db) + '</p>' + SALAM + '<p>أبرم ' + blank(v.cr) + ' معكم ' + blank(v.con) + ' بتاريخ ' + blank(dt(v.cdate)) + '، والتزمتم بموجبه' + (v.cl ? ' في البند (' + E(v.cl) + ')' : '') + ' بما يأتي ولم تنفذوه:</p>' + paras(v.ob) +
          '<p>وعليه نعذركم بهذا الخطاب، ونطلب تنفيذ التزامكم كاملًا خلال (' + E(v.days || '15') + ') يومًا من تاريخ استلامه.</p>' +
          '<p>فإن لم تفعلوا فسنطلب ' + E(v.act) + '، وفق المادة (107) من نظام المعاملات المدنية، دون حاجة إلى إعذار آخر.</p>';
      }, sign: 'المُعذِر'
    },
    'promissory-note': {
      title: 'سند لأمر', bare: true,
      fields: [
        ['place', 'مكان إنشاء السند', 'text', 'جدة'], ['date', 'تاريخ إنشاء السند', 'date', iso], ['amt', 'المبلغ بالريال رقمًا', 'text', ''], ['amtw', 'المبلغ كتابة', 'text', ''],
        ['ben', 'اسم المستفيد (من يجب الوفاء له)', 'text', ''], ['due', 'ميعاد الاستحقاق (إن تُرك كان واجب الوفاء لدى الاطلاع)', 'date', ''], ['pay', 'مكان الوفاء', 'text', 'جدة'], ['name', 'اسم المحرر (المتعهد بالوفاء)', 'text', ''], ['addr', 'عنوان المحرر', 'text', '']
      ],
      render: function (v) {
        return '<p>مكان الإنشاء: ' + blank(v.place) + '<br>تاريخ الإنشاء: ' + blank(dt(v.date)) + '<br>المبلغ: ' + blank(money(v.amt)) + '</p>' +
          '<p>أتعهد أنا الموقع أدناه، ' + blank(v.name) + '، بأن أدفع بموجب هذا السند لأمر ' + blank(v.ben) + ' مبلغًا قدره ' + blank(v.amtw ? v.amtw + ' ريال سعودي' : '') + ' (' + blank(money(v.amt)) + ')، ' +
          (v.due ? 'في تاريخ ' + dt(v.due) : 'لدى الاطلاع') + '، ومكان الوفاء: ' + blank(v.pay) + '.</p><p>عنوان المحرر: ' + blank(v.addr) + '</p>';
      }, sign: 'المحرر'
    },
    'data-request': {
      title: 'طلب ممارسة حق من حقوق صاحب البيانات الشخصية',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الطلب', 'date', iso], ['emp', 'الجهة التي لديها بياناتك', 'text', ''], ['name', 'اسم صاحب البيانات', 'text', ''], ['rel', 'علاقتك بالجهة (عميل، موظف سابق…)', 'text', ''],
        ['r1', 'العلم بمسوغ جمع بياناتي والغرض منه', 'check', '1'], ['r2', 'الحصول على نسخة من بياناتي', 'check', '1'], ['r3', 'تصحيح بياناتي أو تحديثها', 'check', ''], ['r3t', 'البيان المطلوب تصحيحه', 'text', ''], ['r4', 'إتلاف ما انتهت الحاجة إليه من بياناتي', 'check', ''], ['con', 'وسيلة تواصل للرد', 'text', '']
      ],
      render: function (v) {
        var l = [v.r1 && 'إحاطتي بالمسوغ المعتبر لجمع بياناتي الشخصية والغرض من ذلك (الفقرة 1).', v.r2 && 'تمكيني من الاطلاع على بياناتي المتوافرة لديكم والحصول على نسخة منها بصيغة واضحة (الفقرة 2).', v.r3 && 'تصحيح بياناتي أو إتمامها أو تحديثها (الفقرة 3)' + (v.r3t ? '، وذلك في: ' + E(v.r3t) : '') + '.', v.r4 && 'إتلاف ما انتهت الحاجة إليه من بياناتي (الفقرة 4).'].filter(Boolean);
        return to(v.emp, '') + SALAM + '<p>أنا ' + blank(v.name) + (v.rel ? '، ' + E(v.rel) : '') + '، أطلب بصفتي صاحب البيانات الشخصية، واستنادًا إلى المادة (4) من نظام حماية البيانات الشخصية، ما يأتي:</p>' +
          (l.length ? '<ol>' + l.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ol>' : '<p>' + blank('') + '</p>') + '<p>وأرجو الرد كتابة' + (v.con ? ' على: ' + E(v.con) : '') + '، مع بيان السبب النظامي إن رُفض الطلب كله أو بعضه.</p>';
      }, sign: 'صاحب البيانات'
    },
    'online-purchase-withdrawal': {
      title: 'إشعار بفسخ شراء من متجر إلكتروني',
      fields: [
        ['city', 'المدينة', 'text', 'جدة'], ['date', 'تاريخ الإشعار', 'date', iso], ['emp', 'اسم المتجر الإلكتروني', 'text', ''], ['name', 'اسم المستهلك', 'text', ''], ['ono', 'رقم الطلب', 'text', ''],
        ['item', 'المنتج أو الخدمة', 'text', ''], ['rdate', 'تاريخ تسلم المنتج أو التعاقد على الخدمة', 'date', ''], ['amt', 'المبلغ المدفوع بالريال', 'text', '']
      ],
      render: function (v) {
        return to(v.emp, 'خدمة العملاء') + SALAM + '<p>اشتريت من متجركم أنا ' + blank(v.name) + ' ' + blank(v.item) + ' بموجب الطلب رقم (' + blank(v.ono) + ')، بمبلغ ' + blank(money(v.amt)) + '، وكان التسلم أو التعاقد بتاريخ ' + blank(dt(v.rdate)) + '.</p>' +
          '<p>وأشعركم بفسخ العقد خلال الأيام السبعة المقررة في المادة (13) من نظام التجارة الإلكترونية، وأقر بأني لم أستعمل المنتج ولم أنتفع بالخدمة. وأرجو تأكيد استلام هذا الإشعار، وبيان طريقة إعادة المنتج، ورد المبلغ المدفوع.</p>';
      }, sign: 'المستهلك'
    },
    'statement-of-claim': {
      title: 'صحيفة دعوى', end: 'والله الموفق.',
      fields: [
        ['court', 'المحكمة المرفوعة أمامها الدعوى', 'text', ''], ['date', 'تاريخ تقديم الصحيفة', 'date', iso], ['name', 'اسم المدعي كاملًا', 'text', ''], ['pi', 'مهنة المدعي ومكان إقامته وعمله', 'text', ''], ['rep', 'ممثل المدعي وصفته (إن وجد)', 'text', ''],
        ['db', 'اسم المدعى عليه كاملًا', 'text', ''], ['di', 'ما يتوافر عن مهنة المدعى عليه ومكان إقامته وعمله', 'text', ''], ['sub', 'موضوع الدعوى', 'text', ''],
        ['facts', 'الوقائع مرتبة بتواريخها (واقعة في كل سطر)', 'area', ''], ['ev', 'الأسانيد والبينات (بيّنة في كل سطر)', 'area', ''], ['req', 'الطلبات (طلب في كل سطر)', 'area', '']
      ],
      render: function (v) {
        return '<p>أصحاب الفضيلة / رئيس وقضاة ' + blank(v.court) + '</p>' + SALAM + '<p><b>المدعي:</b> ' + blank(v.name) + '، رقم الهوية: ' + blank('') + (v.pi ? '، ' + E(v.pi) : '') + (v.rep ? '. ويمثله: ' + E(v.rep) : '') + '.<br><b>المدعى عليه:</b> ' + blank(v.db) + (v.di ? '، ' + E(v.di) : '') + '.<br><b>موضوع الدعوى:</b> ' + blank(v.sub) + '.</p>' +
          '<p><b>أولًا: الوقائع</b></p>' + lines(v.facts) + '<p><b>ثانيًا: الأسانيد والبينات</b></p>' + lines(v.ev) + '<p><b>ثالثًا: الطلبات</b></p>' + lines(v.req);
      }, sign: 'المدعي أو من يمثله'
    },
    'appeal-memo': {
      title: 'مذكرة اعتراض بطلب الاستئناف', end: 'والله الموفق.',
      fields: [
        ['court', 'المحكمة التي أصدرت الحكم', 'text', ''], ['date', 'تاريخ إيداع المذكرة', 'date', iso], ['name', 'اسم المعترض', 'text', ''], ['cap', 'صفته في الدعوى', 'select', 'المدعى عليه|المدعي|متدخل في الدعوى'], ['db', 'اسم المعترض ضده', 'text', ''],
        ['jno', 'رقم الحكم أو الصك', 'text', ''], ['jdate', 'تاريخ الحكم', 'date', ''], ['rdate', 'تاريخ تسلم صورة الحكم', 'date', ''], ['rul', 'منطوق الحكم كما ورد في الصك', 'area', ''],
        ['why', 'أسباب الاعتراض (سبب في كل سطر)', 'area', ''], ['req', 'الطلبات (طلب في كل سطر)', 'area', 'قبول الاعتراض شكلًا لتقديمه في الميعاد.']
      ],
      render: function (v) {
        return '<p>أصحاب الفضيلة / رئيس وقضاة محكمة الاستئناف<br>بواسطة: ' + blank(v.court) + '</p>' + SALAM + '<p>يعترض ' + blank(v.name) + '، ' + E(v.cap) + '، ضد ' + blank(v.db) + '، على الحكم رقم (' + blank(v.jno) + ') الصادر بتاريخ ' + blank(dt(v.jdate)) + '، وقد تُسلمت صورته بتاريخ ' + blank(dt(v.rdate)) + '.</p>' +
          '<p><b>أولًا: منطوق الحكم المعترض عليه</b></p>' + paras(v.rul) + '<p><b>ثانيًا: أسباب الاعتراض</b></p>' + lines(v.why) + '<p><b>ثالثًا: الطلبات</b></p>' + lines(v.req);
      }, sign: 'المعترض أو من يمثله'
    }
  };

  // النماذج المكتوبة نصًّا (content/templates، صيغتها في tools/templates.py): الوصف في #tpl-def، وهذا يحوله إلى نموذج
  var ORD = ['الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع', 'العاشر', 'الحادي عشر', 'الثاني عشر', 'الثالث عشر', 'الرابع عشر', 'الخامس عشر',
    'السادس عشر', 'السابع عشر', 'الثامن عشر', 'التاسع عشر', 'العشرون', 'الحادي والعشرون', 'الثاني والعشرون', 'الثالث والعشرون', 'الرابع والعشرون', 'الخامس والعشرون'];
  function fromSpec(d) {
    var F = {}; d.f.forEach(function (f) { F[f[0]] = f; if (f[3] === 'today') f[3] = iso; if (f[2] === 'select') f[3] = f[3].split('/').join('|'); });
    function val(v, id) { var x = v[id], k = F[id][2]; return k === 'date' ? dt(x) : k === 'money' ? money(x) : k === 'check' ? (x ? 'نعم' : '') : x; }
    function inl(s, v) {
      return E(s).replace(/\{(\w+)(?:\|([^{}]*))?\}/g, function (_, id, opt) { var x = val(v, id); return opt === undefined ? blank(x) : x ? opt.split('$').join(E(x)) : ''; }).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
    }
    return {
      title: d.title, fields: d.f, bare: !d.head, end: d.end, signs: d.s,
      render: function (v) {
        var out = '', ol = '', n = 0;
        d.b.forEach(function (ln) {
          var m, ok = true;
          while ((m = /^([?!])(\w+)(?:=([^ ]+))? /.exec(ln))) { ok = ok && (m[3] ? v[m[2]] === m[3].replace(/_/g, ' ') : !!val(v, m[2]) === (m[1] === '?')); ln = ln.slice(m[0].length); }
          if (!ok) return;
          if (/^\+ /.test(ln)) { ol += '<li>' + inl(ln.slice(2), v) + '</li>'; return; }
          if (ol) { out += '<ol>' + ol + '</ol>'; ol = ''; }
          if (/^\* \w+$/.test(ln)) out += lines(v[ln.slice(2)]);
          else if (/^> \w+$/.test(ln)) out += paras(v[ln.slice(2)]);
          else if (/^@/.test(ln)) {
            var k = ln.slice(1), p = d.p[k];
            out += '<p><b>' + E(p[0]) + ' (' + E(p[1]) + '):</b> ' + blank(v[k]) + '، رقم الهوية أو السجل التجاري: ' + blank('') + (v[k + '_ad'] ? '، وعنوانه: ' + E(v[k + '_ad']) : '') + (v[k + '_rep'] ? '، ويمثله: ' + E(v[k + '_rep']) : '') + '.</p>';
          } else if (/^## /.test(ln)) out += '<p><b>البند ' + ORD[n++] + ': ' + inl(ln.slice(3), v) + '</b></p>';
          else if (/^# /.test(ln)) out += '<p><b>' + inl(ln.slice(2), v) + '</b></p>';
          else if (inl(ln, v).trim()) out += '<p>' + inl(ln, v) + '</p>';
        });
        return out + (ol ? '<ol>' + ol + '</ol>' : '');
      }
    };
  }
  var key = box.getAttribute('data-t'), t = T[key], def = document.getElementById('tpl-def');
  if (!t && def) t = fromSpec(JSON.parse(def.textContent));
  if (!t) return;
  box.innerHTML = '';

  // بناء النموذج
  var form = document.createElement('div'); form.className = 'eos tp-form';
  form.innerHTML = t.fields.map(function (f) {
    var id = 'tp_' + f[0], lab = '<span>' + E(f[1]) + '</span>';
    if (f[2] === 'check') return '<label class="ck"><input type="checkbox" id="' + id + '"' + (f[3] ? ' checked' : '') + '> ' + E(f[1]) + '</label>';
    if (f[2] === 'select') return '<label>' + lab + '<select id="' + id + '">' + f[3].split('|').map(function (o) { return '<option>' + E(o) + '</option>'; }).join('') + '</select></label>';
    if (f[2] === 'area') return '<label class="tp-w">' + lab + '<textarea id="' + id + '" rows="4">' + E(f[3]) + '</textarea></label>';
    return '<label>' + lab + '<input id="' + id + '" type="' + (f[2] === 'money' ? 'text' : f[2]) + '"' + (f[2] === 'money' ? ' inputmode="decimal"' : f[2] === 'number' && t.signs ? ' min="1" inputmode="numeric"' : f[2] === 'number' ? ' min="1" max="90" inputmode="numeric"' : '') + ' value="' + E(f[3]) + '"></label>';
  }).join('') +
    '<label class="ck"><input type="checkbox" id="tp_src" checked> إظهار سطر صغير بمصدر النموذج أسفل الخطاب</label>' +
    '<div class="tp-acts"><button type="button" class="btn" id="tp_print">طباعة أو حفظ PDF</button><button type="button" class="btn ghost" id="tp_copy">نسخ النص</button><button type="button" class="btn ghost" id="tp_word">تنزيل Word</button><button type="button" class="btn ghost" id="tp_case">📁 حفظ في ملف قضية</button></div>';
  var prev = document.createElement('article'); prev.className = 'tp-letter'; prev.setAttribute('aria-live', 'polite');
  box.appendChild(form); box.appendChild(prev);
  if (window.CalcTools && CalcTools.initDates) CalcTools.initDates();

  function vals() {
    var v = {};
    t.fields.forEach(function (f) { var el = document.getElementById('tp_' + f[0]); v[f[0]] = f[2] === 'check' ? el.checked : (el.value || '').trim(); });
    return v;
  }
  function letter(v) {
    return (t.bare ? '' : '<div class="tp-head"><span>') + (t.bare ? '' : (v.city ? E(v.city) + '، ' : '') + (dt(v.date) || '') + '</span></div>') +
      '<h2 class="tp-t">' + E(t.title) + '</h2>' + t.render(v) +
      (t.bare || t.end === '' ? '' : '<p>' + (t.end || 'وتقبلوا وافر التحية والتقدير.') + '</p>') +
      (t.signs ? '<div class="tp-signs">' + t.signs.map(function (s) { return '<div class="tp-sign"><p><b>' + E(s[0]) + ':</b> ' + blank(s[1] ? v[s[1]] : '') + '</p><p><b>التوقيع:</b> ........................</p></div>'; }).join('') + '</div>' :
      '<div class="tp-sign"><p><b>' + E(t.sign) + ':</b> ' + blank(v.name || v.cr) + '</p><p><b>التوقيع:</b> ........................</p></div>') +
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

  // ---- تنزيل Word (static/docx.js) والحفظ في ملف القضية (static/desk.js) ----
  var VQ = ((document.querySelector('script[src*="tpl.js"]') || {}).src || '').split('?')[1] || '';
  var toast = function (m) { if (window.CalcTools) CalcTools.toast(m); };
  function blocks() {
    var box = document.createElement('div'), out = []; box.innerHTML = letter(vals());
    function runs(n, b) { // العناصر الداخلية: <b> و<br> والفراغات المنقطة
      var r = []; Array.prototype.forEach.call(n.childNodes, function (c) {
        if (c.nodeType === 3) r.push({ t: c.nodeValue, b: b }); else if (c.tagName === 'BR') r.push({ t: '\n' }); else r = r.concat(runs(c, b || c.tagName === 'B'));
      }); return r;
    }
    (function walk(n) {
      Array.prototype.forEach.call(n.children, function (c) {
        var g = c.tagName;
        if (c.className === 'tp-head') out.push({ k: 'left', r: runs(c) });
        else if (g === 'H2') out.push({ k: 'title', r: runs(c) });
        else if (g === 'OL') Array.prototype.forEach.call(c.children, function (li, i) { out.push({ k: 'li', r: [{ t: (i + 1) + '. ' }].concat(runs(li)) }); });
        else if (g === 'P') out.push({ k: c.className === 'tp-from' ? 'small' : 'p', r: runs(c) });
        else walk(c);
      });
    })(box);
    return out;
  }
  document.getElementById('tp_word').addEventListener('click', function () {
    var go = function () { window.ALDOCX.save(t.title, blocks()); };
    if (window.ALDOCX) return go();
    var s = document.createElement('script'); s.src = '/static/docx.js?' + VQ; s.onload = go; s.onerror = function () { toast('تعذر تجهيز الملف.'); }; document.head.appendChild(s);
  });
  var did = (/[?&]d=([\w-]+)/.exec(location.search) || [])[1] || null, cb = document.getElementById('tp_case');
  function who() { var v = vals(); return v.name || v.cr || (t.signs && t.signs[0][1] && v[t.signs[0][1]]) || ''; }
  function data() { var v = vals(); v._src = document.getElementById('tp_src').checked; return JSON.stringify(v); }
  cb.addEventListener('click', function () {
    if (!window.ALCTX) return toast('الحفظ غير متاح الآن.');
    ALCTX.need('سجّل دخولك لحفظ النموذج', function () {
      var s = data(); if (s.length > 20000) return toast('النص أطول من الحد المسموح للحفظ. نزّله ملف Word.');
      if (did && ALDESK.draft(did)) return ALDESK.updateDraft(did, s);
      ALDESK.saveDraft({ kind: 'tpl', key: key, title: t.title + (who() ? ' - ' + who() : ''), data: s, url: '/templates/' + key }, function (id) { did = id; cb.textContent = '📁 حفظ التعديلات'; });
    });
  });
  function load() {
    var d = window.ALDESK && ALDESK.draft(did); if (!d || d.key !== key) { toast('لم نجد هذا النموذج المحفوظ في حسابك.'); did = null; return; }
    var v = {}; try { v = JSON.parse(d.data) || {}; } catch (e) {}
    t.fields.forEach(function (f) { var el = document.getElementById('tp_' + f[0]); if (!(f[0] in v)) return; if (f[2] === 'check') el.checked = !!v[f[0]]; else el.value = String(v[f[0]]); });
    if ('_src' in v) document.getElementById('tp_src').checked = !!v._src; upd(); cb.textContent = '📁 حفظ التعديلات';
  }
  if (did) (function wait(n) { if (window.ALCTX) ALCTX.need('سجّل دخولك لفتح نموذجك المحفوظ', load); else if (n) setTimeout(function () { wait(n - 1); }, 200); })(50);
})();
