/* برنامج إدارة المكتب (/office): فوق static/office-core.js (التعمية وFirestore) وstatic/office-ui.js. وما يليه في static/office-pro.js: المهل ونتيجة الجلسة والقوالب والبحث والتقارير والاستيراد. القواعد في firestore.rules (offices/{oid}).
   S.recs وS.fin سجلات مفكوكة في ذاكرة الصفحة وحدها. كل حفظ: تعمية ثم كتابة السجل وقيده في سجل العمليات في عملية واحدة.
   ?demo=1 يعمل ببيانات افتراضية في الذاكرة، بلا حساب ولا اتصال. */
(function () {
  'use strict';
  var U = window.DU, esc = U.esc, pad = U.pad, iso = U.iso, today = U.today, days = U.days, fmt = U.fmt, hij = U.hij, dual = U.dual, when = U.when, num = U.num, mon = U.mon, nz = U.nz, url = U.url, ms = U.ms, tag = U.tag, UL = U.UL, toast = U.toast, download = U.download;
  var root = document.getElementById('app'), CFG = JSON.parse(document.querySelector('meta[name="al-of"]').content), DEMO = /[?&]demo=1/.test(location.search);
  function fresh() { return { recs: {}, fin: {}, mem: {}, portal: {}, inv: [], off: null, oid: '', uid: '', name: '', head: '', key: null, raw: null, view: 'dash', arg: '', q: '', f: {}, subs: [], cal: null, ready: false }; }
  var S = fresh(), fb, timer, idle, lockMin = 15;
  function vals(o) { return Object.keys(o).map(function (k) { return o[k]; }); }
  function sum(a, f) { return Math.round(a.reduce(function (s, x) { return s + (f(x) || 0); }, 0) * 100) / 100; }
  function add() { return sum([].slice.call(arguments), function (x) { return x; }); }
  function ic(p) { return '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + p + '"/></svg>'; }

  // ---- الأدوار ----
  var ROLE = { admin: 'مدير المكتب', lawyer: 'محامٍ', trainee: 'محامٍ متدرب', staff: 'إداري', finance: 'محاسب' };
  function role(u) { return S.off ? S.off.roles[u || S.uid] || '' : ''; }
  function isA() { return role() === 'admin'; }
  function isL() { return isA() || role() === 'lawyer'; }
  function canFin() { return isA() || role() === 'finance'; }
  // ساعة الجهاز قد تكون مقدمة أو مؤخرة، فتُحسب المدة بوقت الخادم المأخوذ من رمز الدخول
  var OFF = 0;
  function now() { return Date.now() + OFF; }
  async function setClock(u) { try { var o = Date.parse((await u.getIdTokenResult(true)).issuedAtTime) - Date.now(); OFF = Math.abs(o) > 12e4 ? o : 0; } catch (e) {} }
  function on() { return DEMO || navigator.onLine !== false; } // دون اتصال: قراءة فقط
  function live() { return on() && !!S.off && !S.off.closing && ms(S.off.until) > now(); }
  function canW(t) { return live() && (t && DT[t].c === 'fin' ? canFin() : role() !== 'finance'); }
  function who(u) { return S.mem[u] || (u ? 'عضو سابق' : ''); }

  // ---- تعريف السجلات: k المفتاح، l العنوان، t النوع، r إلزامي، w عرض كامل، h تنبيه ----
  var COURTS = ['المحكمة العامة', 'المحكمة التجارية', 'المحكمة العمالية', 'محكمة الأحوال الشخصية', 'المحكمة الجزائية', 'محكمة التنفيذ', 'المحكمة الإدارية', 'محكمة الاستئناف', 'محكمة الاستئناف الإدارية', 'المحكمة العليا', 'المحكمة الإدارية العليا', 'هيئة تحكيم', 'لجنة شبه قضائية'];
  var STAGE = ['قبل القيد', 'الدرجة الأولى', 'الاستئناف', 'النقض', 'التماس إعادة النظر', 'التنفيذ', 'صلح أو تسوية', 'تحكيم'];
  var STATUS = { open: 'قائمة', lead: 'محتملة لم تُقبل', hold: 'موقوفة', done: 'منتهية' };
  var MK = { lit: 'قضية', con: 'استشارة', ctr: 'عقد', cor: 'خدمة شركات', col: 'تحصيل', oth: 'ملف آخر' };
  var OUT = { '': 'لم تُسجَّل', w: 'لصالح العميل', p: 'لصالح العميل جزئيًا', l: 'ضد العميل', s: 'صلح', x: 'ترك أو شطب' };
  var EV = { hearing: 'جلسة', deadline: 'مهلة نظامية', meeting: 'اجتماع', other: 'موعد آخر', act: 'إجراء أو ملاحظة' };
  var DT = {
    client: { n: 'عميل', p: 'العملاء', c: 'recs', f: [
      { k: 'kind', l: 'الصفة', t: 'sel', o: { p: 'فرد', c: 'منشأة' } }, { k: 'name', l: 'الاسم', r: 1 }, { k: 'nid', l: 'رقم الهوية أو السجل', h: 'اختياري، ولا تدخله إلا عند الحاجة' }, { k: 'phone', l: 'الجوال', d: 'ltr' }, { k: 'email', l: 'البريد', d: 'ltr' }, { k: 'rep', l: 'الممثل النظامي أو جهة الاتصال' },
      { k: 'poa', l: 'رقم الوكالة' }, { k: 'poaExp', l: 'انتهاء الوكالة', t: 'date' }, { k: 'poas', l: 'وكالات أخرى', t: 'rows', o: [['n', 'رقم الوكالة'], ['e', 'تاريخ انتهائها', 'date'], ['s', 'نطاقها أو الوكيل فيها']] }, { k: 'addr', l: 'العنوان', w: 1 }, { k: 'notes', l: 'ملاحظات', t: 'area' }, { k: 'x', l: 'مقيّد: لا يراه ولا يرى قضاياه إلا المحامون ومدير المكتب', t: 'chk' }] },
    'case': { n: 'قضية', p: 'القضايا', c: 'recs', f: [
      { k: 'title', l: 'عنوان القضية', r: 1, w: 1 }, { k: 'client', l: 'العميل', t: 'ref', o: 'client', r: 1 }, { k: 'mk', l: 'نوع الملف', t: 'sel', o: MK }, { k: 'side', l: 'صفة العميل', t: 'list', o: ['مدعٍ', 'مدعى عليه', 'مستأنف', 'مستأنف ضده', 'طالب تنفيذ', 'منفذ ضده', 'محتكم', 'متهم', 'صاحب شأن'] },
      { k: 'opp', l: 'الخصوم', t: 'rows', o: [['n', 'اسم الخصم'], ['i', 'هوية أو سجل (اختياري)']] }, { k: 'oppLaw', l: 'وكيل الخصم' }, { k: 'no', l: 'رقم القضية', d: 'ltr' }, { k: 'ref', l: 'رقم الملف الداخلي', d: 'ltr' }, { k: 'court', l: 'المحكمة أو الجهة', t: 'list', o: COURTS }, { k: 'circ', l: 'الدائرة' },
      { k: 'type', l: 'نوع القضية', t: 'list', o: ['تجارية', 'عمالية', 'مدنية', 'عقارية', 'أحوال شخصية', 'جزائية', 'إدارية', 'تنفيذ', 'إفلاس', 'زكوية وضريبية', 'مصرفية وتمويلية', 'تأمينية'] }, { k: 'stage', l: 'المرحلة', t: 'sel', o: STAGE }, { k: 'status', l: 'الحالة', t: 'sel', o: STATUS },
      { k: 'lead', l: 'المحامي المسؤول', t: 'mem' }, { k: 'br', l: 'الفرع', t: 'list', o: brs, h: 'اختياري، للمكتب الذي له أكثر من فرع' }, { k: 'filed', l: 'تاريخ القيد', t: 'date' }, { k: 'value', l: 'قيمة المطالبة', t: 'num' }, { k: 'jdate', l: 'تاريخ تسلّم الحكم', t: 'date' }, { k: 'out', l: 'نتيجة القضية', t: 'sel', o: OUT }, { k: 'judg', l: 'منطوق الحكم أو ملخصه', t: 'area' }, { k: 'facts', l: 'ملخص الوقائع والطلبات', t: 'area' },
      { k: 'next', l: 'الإجراء التالي', w: 1 }, { k: 'need', l: 'مستندات مطلوبة من العميل (تظهر له في صفحته)', t: 'rows', o: [['t', 'المستند']] }, { k: 'exno', l: 'رقم طلب التنفيذ', d: 'ltr', g: 'التنفيذ' }, { k: 'examt', l: 'المبلغ المطلوب تنفيذه', t: 'num', g: 'التنفيذ' }, { k: 'excol', l: 'ما حُصّل', t: 'rows', o: [['d', 'التاريخ', 'date'], ['a', 'المبلغ', 'num'], ['n', 'البيان']], g: 'التنفيذ' }, { k: 'laws', l: 'المراجع النظامية', t: 'rows', o: [['t', 'النظام والمادة أو الحكم'], ['u', 'الرابط من المكتبة']] }, { k: 'x', l: 'مقيّدة: لا يراها ولا ما يتبعها إلا المحامون ومدير المكتب', t: 'chk' }] },
    event: { n: 'موعد', p: 'المواعيد', c: 'recs', f: [
      { k: 'kind', l: 'النوع', t: 'sel', o: EV }, { k: 'title', l: 'العنوان', r: 1 }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'who', l: 'المكلَّف', t: 'mem' }, { k: 'date', l: 'التاريخ', t: 'date', r: 1 }, { k: 'time', l: 'الوقت', t: 'time' }, { k: 'place', l: 'المكان أو رابط الجلسة عن بُعد', w: 1 }, { k: 'basis', l: 'سند المهلة (النظام والمادة)', w: 1 },
      { k: 'res', l: 'ما تم في الجلسة (داخلي)', t: 'area' }, { k: 'pub', l: 'ما يظهر للعميل عن هذا الموعد', t: 'area', h: 'لا يصل إلى العميل إلا بعد أن يضغط محامٍ «عاين وانشر للعميل» في القضية' }, { k: 'done', l: 'انتهى', t: 'chk' }] },
    task: { n: 'مهمة', p: 'المهام', c: 'recs', f: [{ k: 'title', l: 'المهمة', r: 1, w: 1 }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'who', l: 'المكلَّف', t: 'mem' }, { k: 'due', l: 'موعد الإنجاز', t: 'date' }, { k: 'pri', l: 'الأولوية', t: 'sel', o: { n: 'عادية', h: 'عاجلة' } }, { k: 'rep', l: 'التكرار', t: 'sel', o: { '': 'لا تتكرر', w: 'كل أسبوع', m: 'كل شهر', q: 'كل ثلاثة أشهر' }, h: 'تُنشأ المهمة التالية عند إنجاز هذه' }, { k: 'notes', l: 'تفاصيل', t: 'area' }, { k: 'done', l: 'أُنجزت', t: 'chk' }] },
    time: { n: 'وقت عمل', p: 'ساعات العمل', c: 'recs', f: [{ k: 'case', l: 'القضية', t: 'ref', o: 'case', r: 1 }, { k: 'who', l: 'من عمل', t: 'mem' }, { k: 'date', l: 'التاريخ', t: 'date', r: 1 }, { k: 'min', l: 'المدة بالدقائق', t: 'num', r: 1 }, { k: 'desc', l: 'وصف العمل', w: 1, r: 1 }, { k: 'rate', l: 'أجر الساعة (ريال)', t: 'num', h: 'اختياري، لتحويل الساعات إلى أتعاب' }, { k: 'bill', l: 'يُحتسب على العميل', t: 'chk' }] },
    doc: { n: 'مستند', p: 'المستندات', c: 'recs', f: [{ k: 'title', l: 'المستند', r: 1, w: 1 }, { k: 'client', l: 'العميل', t: 'ref', o: 'client' }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'kind', l: 'النوع', t: 'list', o: ['وكالة', 'عقد', 'صك حكم', 'محضر جلسة', 'مذكرة', 'مراسلة', 'هوية أو سجل', 'فاتورة أو سند', 'تقرير خبير'] }, { k: 'date', l: 'تاريخه', t: 'date' }, { k: 'dir', l: 'القيد في السجل', t: 'sel', o: { '': 'ليس مراسلة', i: 'وارد', o: 'صادر' } }, { k: 'rno', l: 'رقم القيد', d: 'ltr' }, { k: 'loc', l: 'مكان الحفظ أو رابطه', w: 1, h: 'مكان الأصل الورقي، أو رابطه إن كان في تخزين آخر' }, { k: 'pub', l: 'يظهر للعميل في صفحته بعد أن يضغط محامٍ «عاين وانشر للعميل»', t: 'chk' }, { k: 'orig', l: 'أصل تسلّمناه من العميل', t: 'chk' }, { k: 'back', l: 'تاريخ رد الأصل', t: 'date' }] },
    draft: { n: 'مسودة', p: 'المسودات والاعتماد', c: 'recs', f: [{ k: 'title', l: 'عنوان المسودة', r: 1, w: 1 }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'kind', l: 'النوع', t: 'list', o: ['لائحة دعوى', 'مذكرة جوابية', 'لائحة استئناف', 'مذكرة نقض', 'عقد', 'إنذار', 'رأي قانوني', 'خطاب'] }, { k: 'text', l: 'النص', t: 'area', big: 1 }, { k: 'laws', l: 'المراجع', t: 'rows', o: [['t', 'النظام والمادة أو الحكم'], ['u', 'الرابط']] }, { k: 'note', l: 'ملاحظات المراجعة', t: 'area' }] },
    fee: { n: 'اتفاق أتعاب', p: 'اتفاقات الأتعاب', c: 'fin', f: [{ k: 'client', l: 'العميل', t: 'ref', o: 'client', r: 1 }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'title', l: 'وصف الاتفاق', r: 1, w: 1 }, { k: 'kind', l: 'طريقة الأتعاب', t: 'sel', o: ['مبلغ مقطوع', 'أقساط', 'بالساعة', 'شهري', 'نسبة', 'أخرى'] }, { k: 'total', l: 'المبلغ المتفق عليه (ريال)', t: 'num', r: 1, h: 'المستحق على العميل كاملًا، شاملًا الضريبة إن وجدت' }, { k: 'date', l: 'تاريخ الاتفاق', t: 'date' }, { k: 'sched', l: 'الدفعات المستحقة', t: 'rows', o: [['d', 'التاريخ', 'date'], ['a', 'المبلغ', 'num']] }, { k: 'notes', l: 'ملاحظات', t: 'area' }] },
    pay: { n: 'سند قبض', p: 'المقبوضات', c: 'fin', f: [{ k: 'fee', l: 'اتفاق الأتعاب', t: 'ref', o: 'fee' }, { k: 'client', l: 'العميل', t: 'ref', o: 'client', r: 1 }, { k: 'date', l: 'التاريخ', t: 'date', r: 1 }, { k: 'a', l: 'المبلغ (ريال)', t: 'num', r: 1 }, { k: 'how', l: 'طريقة الدفع', t: 'list', o: ['تحويل بنكي', 'نقدًا', 'مدى', 'شيك', 'سداد'] }, { k: 'ref', l: 'رقم السند أو العملية' }, { k: 'notes', l: 'البيان', w: 1 }] },
    exp: { n: 'مصروف', p: 'المصروفات', c: 'fin', f: [{ k: 'title', l: 'المصروف', r: 1, w: 1 }, { k: 'client', l: 'العميل', t: 'ref', o: 'client' }, { k: 'case', l: 'القضية', t: 'ref', o: 'case' }, { k: 'date', l: 'التاريخ', t: 'date', r: 1 }, { k: 'a', l: 'المبلغ (ريال)', t: 'num', r: 1 }, { k: 'rb', l: 'يُسترد من العميل', t: 'chk' }] },
    trust: { n: 'أمانة', p: 'أمانات العملاء', c: 'fin', f: [{ k: 'client', l: 'العميل', t: 'ref', o: 'client', r: 1 }, { k: 'dir', l: 'الحركة', t: 'sel', o: { i: 'إيداع لدينا', o: 'صرف أو رد' } }, { k: 'date', l: 'التاريخ', t: 'date', r: 1 }, { k: 'a', l: 'المبلغ (ريال)', t: 'num', r: 1 }, { k: 'notes', l: 'البيان', w: 1 }] }
  };
  // القوالب سجلات من النوع نفسه فيها tpl (مهمة: قالب إجراءات، ومسودة: قالب نص)، فلا تظهر مع المهام والمسودات
  function all(t) { return vals(S[DT[t].c]).filter(function (r) { return r.t === t && !r.del && !r.tpl; }); }
  function tpls(t) { return vals(S.recs).filter(function (r) { return r.t === t && !r.del && r.tpl; }); }
  function isOpen(c) { return c.status !== 'done' && c.status !== 'lead'; }
  function of(t, k, id) { return all(t).filter(function (r) { return r[k] === id; }); }
  // الفروع كما كُتبت في القضايا: للتصنيف والتقارير وحدها، ولا تقيّد الاطلاع
  function brs() { var o = {}; all('case').forEach(function (c) { if (c.br) o[c.br] = 1; }); return Object.keys(o).sort(function (a, b) { return a.localeCompare(b, 'ar'); }); }
  function brF(k) { var a = brs(); return a.length ? flt(k, a, 'كل الفروع') : ''; }
  function get(id) { return S.recs[id] || S.fin[id] || null; }
  function label(r) { return r.t === 'client' ? r.name : r.title || r.desc || (r.ref ? DT[r.t].n + ' ' + r.ref : DT[r.t].n); }
  function lab(id) { var r = get(id); return r ? label(r) : id ? 'سجل مقيّد أو محذوف' : ''; }
  function by(k, d) { return function (a, b) { return (d || 1) * String(a[k] || '').localeCompare(String(b[k] || ''), 'ar', { numeric: true }); }; }
  function evd(a, b) { return (a.date + (a.time || '')).localeCompare(b.date + (b.time || '')); }

  // ---- الحفظ ----
  var META = ['id', 't', 'coll', 'del', 'by', 'cr', 'at', 'upd', 'st', 'ok'];
  function strip(r) { var o = {}; Object.keys(r).forEach(function (k) { if (META.indexOf(k) < 0) o[k] = r[k]; }); return o; }
  function P(c) { return ofc().collection(c); }
  function ofc() { return fb.db.collection('offices').doc(S.oid); }
  function aad(c, id) { return S.oid + '/' + c + '/' + id; }
  // التقييد يسري من العميل إلى قضاياه ومن القضية إلى ما يتبعها
  function restricted(t, d) {
    var c = d['case'] && S.recs[d['case']], k = d.client && S.recs[d.client];
    if (t === 'client') return !!d.x;
    if (t === 'case') return !!d.x || !!(k && k.x);
    return c ? restricted('case', c) : k ? !!k.x : !!d.x;
  }
  // الحقول الظاهرة التي تحتاجها القواعد والتذكير وحدها
  function plain(t, d, st) {
    var o = { x: DT[t].c === 'recs' && restricted(t, d) }, dt = t === 'event' ? d.date : t === 'task' ? d.due : '';
    if (t === 'event' || t === 'task') { var on = !!(S.off.rem && dt && !d.done); o.rd = on ? dt : ''; o.ru = on ? [d.who || S.uid] : []; }
    if (t === 'draft') { o.st = st || 'draft'; if (o.st === 'ok') o.ok = S.uid; }
    return o;
  }
  // items: [{c, id, t, d, old, act, del, st}]. الاستيراد بقيد واحد لكل دفعة، وغيره بقيد لكل سجل
  async function write(items, act) {
    if (DEMO) { items.forEach(function (i) { S[i.c][i.id] = Object.assign({}, i.d, { id: i.id, t: i.t, coll: i.c, del: !!i.del, by: S.uid, cr: i.old ? i.old.cr : S.uid, at: i.old ? i.old.at : new Date(), upd: new Date() }, plain(i.t, i.d, i.st)); }); draw(); return; }
    if (!on()) throw { say: 'لا يوجد اتصال بالإنترنت، فلم يُحفظ شيء.' }; var bulk = act === 'import', size = bulk ? 300 : 9;
    for (var k = 0; k < items.length; k += size) {
      var part = items.slice(k, k + size), b = fb.db.batch(), one = DW.id();
      if (bulk) b.set(P('log').doc(one), { uid: S.uid, act: act, t: part[0].t, rec: '', n: part.length, at: fb.now() });
      for (var j = 0; j < part.length; j++) {
        var i = part[j], lid = bulk ? one : DW.id();
        b.set(P(i.c).doc(i.id), Object.assign({ t: i.t, d: await DW.enc(S.key, i.d, aad(i.c, i.id)), del: !!i.del, by: S.uid, cr: i.old ? i.old.cr : S.uid, at: i.old ? i.old.at : fb.now(), upd: fb.now(), lid: lid }, plain(i.t, i.d, i.st)));
        if (!bulk) b.set(P('log').doc(lid), { uid: S.uid, act: i.act || act, t: i.t, rec: i.id, at: fb.now() });
      }
      await b.commit();
    }
    await FL.resync(items);
  }
  function log(act, t, rec, n) { if (DEMO) return Promise.resolve(); var o = { uid: S.uid, act: act, t: t || '', rec: rec || '', at: fb.now() }; if (n != null) o.n = n; return P('log').doc(DW.id()).set(o).catch(function () {}); }
  async function save(t, id, d, opt) {
    opt = opt || {}; var old = id && get(id), it = [{ c: DT[t].c, id: id || DW.id(), t: t, d: d, old: old, del: opt.del, st: opt.st, act: opt.act || (old ? 'update' : 'create') }];
    if (old && (t === 'case' || t === 'client')) {
      S.recs[id] = Object.assign({}, old, { x: restricted(t, d), client: d.client }); // ليُحسب تقييد التوابع على القيمة الجديدة
      vals(S.recs).forEach(function (r) { if (r.id !== id && restricted(r.t, r) !== !!r.x) it.push({ c: 'recs', id: r.id, t: r.t, d: strip(r), old: r, del: r.del, st: r.st, act: 'update' }); });
      try { await write(it); } catch (e) { S.recs[id] = old; throw e; }
    } else await write(it);
    return it[0].id;
  }

  // ---- النوافذ ----
  function dlg(title, html, cls) {
    var d = document.createElement('dialog'); d.className = cls || ''; d.setAttribute('aria-label', title);
    d.innerHTML = '<div class="dh"><h2>' + esc(title) + '</h2><button type="button" aria-label="إغلاق" data-x>×</button></div>' + html;
    document.body.appendChild(d); d.addEventListener('close', function () { d.remove(); }); d.querySelector('[data-x]').onclick = function () { d.close(); }; d.showModal(); return d;
  }
  // type: نص يجب كتابته كما هو قبل المتابعة
  // no2: زر ثانٍ يعيد false، والإغلاق دونه يعيد null
  function ask(title, html, yes, danger, type, no2) {
    return new Promise(function (ok) {
      var d = dlg(title, '<div>' + html + '</div>' + (type ? '<div class="f"><label class="w">للتأكيد اكتب: ' + esc(type) + '<input data-t autocomplete="off"></label></div>' : '') + '<div class="ac"><button type="button" class="b ' + (danger ? 'r' : '') + '" data-y' + (type ? ' disabled' : '') + '>' + esc(yes || 'متابعة') + '</button><button type="button" class="b g" data-n>' + (no2 || 'إلغاء') + '</button></div>', 'sm'), v = no2 ? null : false, y = d.querySelector('[data-y]');
      if (type) d.querySelector('[data-t]').oninput = function () { y.disabled = this.value.trim() !== type.trim(); };
      y.onclick = function () { v = true; d.close(); }; d.querySelector('[data-n]').onclick = function () { v = false; d.close(); }; d.addEventListener('close', function () { ok(v); });
    });
  }
  function errT(e) { return e && e.say ? e.say : e && e.code === 'permission-denied' ? 'صلاحيتك ما تسمح بهذي العملية، أو انتهت مدة الاشتراك.' : e && e.code === 'resource-exhausted' ? 'الخدمة عليها ضغط الحين. جرّب بعد شوي.' : 'ما انحفظ. شيّك على الاتصال وجرّب مرة ثانية.'; }
  // نموذج في نافذة أو بطاقة: يعطّل الزر أثناء التنفيذ ويعرض الخطأ. fn تعيد نص خطأ لإيقاف الحفظ
  function onForm(box, fn) {
    var form = box.querySelector('form'), er = box.querySelector('.er'), b = form.querySelector('button.b:not([type=button])');
    form.onsubmit = async function (e) { e.preventDefault(); er.textContent = ''; b.disabled = true; try { var m = await fn(form.elements); if (m) er.textContent = m; } catch (x) { er.textContent = errT(x); } finally { b.disabled = false; } };
  }
  function copyLink(d, u) { d.querySelector('[data-cp]').onclick = function () { navigator.clipboard.writeText(u).then(function () { toast('نُسخ'); }, function () { toast('حدد الرابط وانسخه بنفسك.'); }); }; }

  // ---- النماذج ----
  function opts(o, v, blank) { var a = Array.isArray(o) ? o.map(function (x) { return [x, x]; }) : Object.keys(o).map(function (k) { return [k, o[k]]; }); return (blank ? '<option value="">' + blank + '</option>' : '') + a.map(function (x) { return '<option value="' + esc(x[0]) + '"' + (x[0] === v ? ' selected' : '') + '>' + esc(x[1]) + '</option>'; }).join(''); }
  function rowH(o, v) { return '<div class="rw">' + o.map(function (c) { return '<input data-c="' + c[0] + '" type="' + (c[2] === 'date' ? 'date' : 'text') + '"' + (c[2] === 'num' ? ' inputmode="decimal"' : '') + ' aria-label="' + c[1] + '" placeholder="' + c[1] + '" value="' + esc(v ? v[c[0]] : '') + '">'; }).join('') + '<button type="button" class="b g s" data-rm aria-label="حذف السطر">×</button></div>'; }
  // خانة تاريخ ميلادية ومعها خانة هجرية (أم القرى)، وأيهما كُتب ملأ الأخرى
  function hs(v) { var d = v && window.ALDL.parse(v), h = d && window.ALDL.g2h(d); return h ? h.y + '/' + h.m + '/' + h.d : ''; }
  function DI(name, v, req) { return '<span class="di"><input type="date" name="' + name + '"' + (req ? ' required' : '') + ' value="' + esc(v) + '"><input type="text" data-hj inputmode="numeric" dir="ltr" autocomplete="off" aria-label="التاريخ الهجري" placeholder="هجري 1448/7/17" value="' + hs(v) + '"></span>'; }
  document.addEventListener('input', function (e) {
    var t = e.target, b = t.closest && t.closest('.di'), d; if (!b) return; var g = b.firstChild, h = b.lastChild;
    if (t === g) { h.value = hs(g.value); h.setCustomValidity(''); return; }
    d = /1[34]\d\d/.test(U.lat(h.value)) ? window.OFL.anyDate(h.value) : '';
    h.setCustomValidity(d || !h.value.trim() ? '' : 'اكتب التاريخ الهجري كاملًا: السنة ثم الشهر ثم اليوم، مثل 1448/7/17'); if (d || !h.value.trim()) g.value = d;
  }, true); // قبل مستمعات النماذج، لتقرأ التاريخ بعد ملئه
  function field(f, v, i) {
    var a = ' name="' + f.k + '"' + (f.r ? ' required' : '') + (f.d ? ' dir="' + f.d + '"' : ''), h, L = {};
    if (f.t === 'chk') return '<label class="ck w"><input type="checkbox" name="' + f.k + '"' + (v ? ' checked' : '') + '><span>' + f.l + '</span></label>';
    if (f.t === 'rows') return '<div class="w rows" data-k="' + f.k + '"><b style="font-size:14px">' + f.l + '</b><div>' + ((v && v.length) ? v : [null]).map(function (r) { return rowH(f.o, r); }).join('') + '</div><button type="button" class="l" data-add style="font-size:14px">أضف سطرًا</button></div>';
    if (f.t === 'area') h = '<textarea' + a + ' maxlength="60000" rows="' + (f.big ? 14 : 3) + '">' + esc(v) + '</textarea>';
    else if (f.t === 'sel') h = '<select' + a + '>' + opts(f.o, v) + '</select>';
    else if (f.t === 'mem') h = '<select' + a + '>' + opts(S.mem, v, 'غير محدد') + '</select>';
    else if (f.t === 'ref') { all(f.o).sort(by(f.o === 'client' ? 'name' : 'title')).forEach(function (r) { L[r.id] = label(r) + (f.o === 'case' && r.no ? ' (' + r.no + ')' : ''); }); if (v && !L[v]) L[v] = lab(v); h = '<select' + a + '>' + opts(L, v, f.r ? 'اختر…' : 'دون') + '</select>'; }
    else if (f.t === 'list') h = '<input' + a + ' list="dl' + i + '" value="' + esc(v) + '" autocomplete="off"><datalist id="dl' + i + '">' + (typeof f.o === 'function' ? f.o() : f.o).map(function (x) { return '<option value="' + esc(x) + '">'; }).join('') + '</datalist>';
    else if (f.t === 'date') h = DI(f.k, v, f.r);
    else h = '<input' + a + ' type="' + (f.t === 'time' ? f.t : 'text') + '"' + (f.t === 'num' ? ' inputmode="decimal"' : '') + ' maxlength="1000" value="' + esc(v) + '" autocomplete="off">';
    return '<label class="' + (f.w || f.t === 'area' ? 'w' : '') + '">' + f.l + (f.r ? ' <i>*</i>' : '') + h + (f.h ? '<small>' + f.h + '</small>' : '') + '</label>';
  }
  function fieldsOf(t) { return DT[t].f.filter(function (f) { return f.k !== 'x' || isL(); }); }
  function collect(form, t) {
    var o = {}; fieldsOf(t).forEach(function (f) {
      if (f.t === 'rows') { o[f.k] = [].map.call(form.querySelectorAll('[data-k="' + f.k + '"] .rw'), function (r) { var x = {}; f.o.forEach(function (c) { var v = r.querySelector('[data-c="' + c[0] + '"]').value.trim(); x[c[0]] = c[2] === 'num' && v ? num(v) : v; }); return x; }).filter(function (x) { return vals(x).some(Boolean); }); return; }
      var e = form.elements[f.k]; o[f.k] = f.t === 'chk' ? e.checked : f.t === 'num' ? (e.value.trim() ? num(e.value) : '') : e.value.trim();
    }); return o;
  }
  // الخانات ذات المجموعة (g) تُطوى تحت عنوانها ما لم تكن فيها قيمة
  function formH(F, v) {
    var G = {}, h = F.map(function (f, i) { var x = field(f, v[f.k], i); if (!f.g) return x; if (!G[f.g]) G[f.g] = { h: '', on: false }; G[f.g].h += x; var q = v[f.k]; if (Array.isArray(q) ? q.length : q) G[f.g].on = true; return ''; }).join('');
    return h + Object.keys(G).map(function (g) { return '<details class="w gr"' + (G[g].on || (g === 'التنفيذ' && v.stage === 'التنفيذ') ? ' open' : '') + '><summary>' + g + '</summary><div class="f">' + G[g].h + '</div></details>'; }).join('');
  }
  function edit(t, id, init) {
    var F = fieldsOf(t), old = id ? get(id) : null, v = Object.assign({}, init, old ? strip(old) : {}), has = function (k, y) { return F.some(function (f) { return f[k] === y; }); };
    if (!old) {
      if (has('k', 'date') && !v.date && t !== 'event' && t !== 'doc') v.date = today();
      if (has('t', 'mem') && !v.who && !v.lead) v[t === 'case' ? 'lead' : 'who'] = S.uid;
      if (t === 'time' && v.bill == null) { v.bill = true; var lr = all('time').filter(function (x) { return x.who === v.who && x.rate; }).sort(by('date', -1))[0]; if (lr) v.rate = lr.rate; } if (t === 'case' && !v.ref) v.ref = nextRef(); if (t === 'pay' && !v.ref) v.ref = 'ق-' + (vals(S.fin).filter(function (r) { return r.t === 'pay'; }).length + 1);
    }
    var ro = !canW(t) || (t === 'draft' && old && old.st === 'ok' && !isL());
    var d = dlg((ro ? '' : old ? 'تعديل ' : 'إضافة ') + DT[t].n, '<form><div class="f">' + formH(F, v) + '</div><div class="ac"><p class="er" role="alert"></p>' + (ro ? '' : '<button class="b">حفظ</button>') + '<button type="button" class="b g" data-c0>' + (ro ? 'إغلاق' : 'إلغاء') + '</button></div></form>');
    var form = d.querySelector('form'), dirty = false, stamp = old && ms(old.upd), fu = t === 'doc' ? FL.mount(form, old, ro) : null;
    if (ro) [].forEach.call(form.querySelectorAll('input,select,textarea,[data-add],[data-rm]'), function (e) { e.disabled = true; });
    form.addEventListener('input', function (e) { dirty = true; });
    form.addEventListener('click', function (e) {
      var a = e.target.closest('[data-add],[data-rm]'); if (!a) return; var w = a.closest('.rows'), f = F.filter(function (f) { return f.k === w.dataset.k; })[0];
      if (a.hasAttribute('data-add')) { w.querySelector(':scope > div').insertAdjacentHTML('beforeend', rowH(f.o)); w.querySelector('.rw:last-child input').focus(); } else { a.parentNode.remove(); dirty = true; }
    });
    if (t === 'pay') form.elements.fee.onchange = function () { var r = get(this.value); if (r) form.elements.client.value = r.client; };
    function leave() { return ro || !dirty || window.confirm('لم تحفظ ما كتبته. هل تغلق النافذة؟'); }
    d.addEventListener('cancel', function (e) { if (!leave()) e.preventDefault(); });
    d.querySelector('[data-x]').onclick = d.querySelector('[data-c0]').onclick = function () { if (leave()) d.close(); };
    if (!ro) onForm(d, async function () {
      var o = Object.assign({}, init, old ? strip(old) : {}, collect(form, t)), S0 = S;
      if (t === 'fee' && o.sched.length && Math.abs(sum(o.sched, function (x) { return x.a; }) - o.total) > 0.01) return 'مجموع الدفعات ' + mon(sum(o.sched, function (x) { return x.a; })) + ' ولا يساوي المبلغ المتفق عليه.';
      if (DT[t].c === 'fin' && !((t === 'fee' ? o.total : o.a) > 0)) return 'اكتب مبلغًا أكبر من صفر.';
      if (t === 'time' && !(o.min > 0)) return 'اكتب المدة بالدقائق.';
      if (t === 'draft') { delete o.apAt; delete o.apBy; }
      if (old && get(id) && ms(get(id).upd) !== stamp && !await ask('عُدّل هذا السجل الآن', '<p>عدّله ' + esc(who(get(id).by)) + ' وأنت تكتب. إذا تابعت حلّ ما كتبته محل تعديله.</p>', 'احفظ ما كتبتُه')) return;
      if ((t === 'client' || t === 'case') && !await conflictGate(t, id, o)) return;
      if (S !== S0) return;
      if (fu) { var er = d.querySelector('.er'); await fu.up(o, function (x) { er.textContent = x; }); er.textContent = ''; if (S !== S0) return fu.undo(); }
      try { var nid = await save(t, id, o, { st: t === 'draft' ? (old && old.st === 'review' ? 'review' : 'draft') : '', del: old && old.del }); } catch (x) { if (fu) fu.undo(); throw x; } if (fu) fu.done(); dirty = false; d.close(); toast('حُفظ');
      if (!id && (t === 'case' || t === 'client')) setTimeout(function () { if (S === S0 && S.recs[nid]) go(t, nid); }, 60);
    });
  }
  function nextRef() { var y = new Date().getFullYear(), n = 0; vals(S.recs).forEach(function (r) { var m = r.t === 'case' && String(r.ref || '').match(/^(\d{4})-(\d+)$/); if (m && +m[1] === y) n = Math.max(n, +m[2]); }); return y + '-' + ('00' + (n + 1)).slice(-Math.max(3, String(n + 1).length)); }

  // ---- تعارض المصالح (قواعد السلوك المهني للمحامين، المادتان 8 و12) ----
  var LAWC = '/saudi-laws/' + encodeURIComponent('قواعد_السلوك_المهني_للمحامين');
  function conflicts(q, skip) {
    var w = nz(q), out = []; if (w.length < 3) return out;
    function hit(s) { s = nz(s); return s && (s.indexOf(w) > -1 || (s.length > 5 && w.indexOf(s) > -1)); }
    vals(S.recs).forEach(function (r) {
      if (r.id === skip || r.del) return;
      if (r.t === 'client') { if (hit(r.name) || (r.nid && nz(r.nid) === w)) out.push({ k: 'client', r: r, s: 'عميل لدى المكتب' }); else if (hit(r.rep)) out.push({ k: 'rep', r: r, s: 'ممثل عميل لدى المكتب' }); }
      if (r.t === 'case') { (r.opp || []).forEach(function (o) { if (hit(o.n) || (o.i && nz(o.i) === w)) out.push({ k: 'opp', r: r, s: 'خصم: ' + o.n }); }); if (hit(r.oppLaw)) out.push({ k: 'ol', r: r, s: 'وكيل خصم' }); }
    }); return out;
  }
  async function conflictGate(t, id, o) {
    var h = [], seen = {};
    function look(q, kinds) { conflicts(q, id).forEach(function (c) { if (kinds.indexOf(c.k) > -1 && !seen[c.k + c.r.id]) { seen[c.k + c.r.id] = 1; h.push(c); } }); }
    if (t === 'client') { look(o.name, ['opp']); look(o.nid, ['opp']); } else (o.opp || []).forEach(function (p) { look(p.n, ['client', 'rep']); look(p.i, ['client', 'rep']); });
    return !h.length || ask('احتمال تعارض مصالح', '<ul class="ls">' + h.map(function (c) { return '<li><b>' + esc(label(c.r)) + '</b> ' + tag(c.s, 'r') + '</li>'; }).join('') + '</ul><p>راجع المادتين (8) و(12) من <a href="' + LAWC + '#a8" target="_blank" rel="noopener">قواعد السلوك المهني للمحامين</a> قبل قبول العمل.</p>', 'راجعتُ الأمر، احفظ');
  }

  // ---- الحسابات المالية ----
  function amt(x) { return x.a; }
  function feeState(f) { var p = sum(of('pay', 'fee', f.id), amt), due = sum((f.sched || []).filter(function (s) { return s.d && s.d < today(); }), amt); return { paid: p, left: Math.max(0, add(f.total, -p)), late: Math.max(0, add(due, -p)) }; }
  function bal(cid) { var a = sum(of('fee', 'client', cid), function (x) { return x.total; }), e = sum(of('exp', 'client', cid).filter(function (x) { return x.rb; }), amt), p = sum(of('pay', 'client', cid), amt); return { due: add(a, e), paid: p, left: add(a, e, -p), trust: sum(of('trust', 'client', cid), function (x) { return x.dir === 'o' ? -x.a : x.a; }) }; }

  // ---- مكونات العرض ----
  function B(a, t, c, x) { return '<button type="button" class="b ' + (c || '') + '" data-a="' + a + '"' + (x || '') + '>' + t + '</button>'; }
  function idA(id) { return ' data-id="' + id + '"'; }
  function addB(t, init, txt) { return canW(t) ? B('new', txt || 'إضافة ' + DT[t].n, '', ' data-t="' + t + '"' + (init ? ' data-i="' + esc(JSON.stringify(init)) + '"' : '')) : ''; }
  function L(id, t) { var r = get(id); return !id ? '' : r ? '<button type="button" class="l" data-a="open"' + idA(id) + '>' + esc(t || label(r)) + '</button>' : esc(lab(id)); }
  function docB(i) { return canW('doc') ? B('upf', 'ارفع ملفات', 's', ' data-i="' + esc(JSON.stringify(i)) + '"') + ' ' + addB('doc', i, 'سجّل مستندًا').replace('class="b "', 'class="b g s"') : ''; }
  function ops(r) { return !canW(r.t) ? '' : B('edit', 'تعديل', 'g s', idA(r.id)) + (isL() || DT[r.t].c === 'fin' ? ' ' + B('trash', 'حذف', 'r s', idA(r.id)) : ''); }
  function table(H, rows) { return rows.length ? '<div class="tw"><table class="rt"><thead><tr>' + H.map(function (h) { return '<th>' + h + '</th>'; }).join('') + '</tr></thead><tbody>' + rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td' + (H[i] ? ' data-l="' + H[i] + '"' + (c == null || c === '' ? ' class="ey"' : '') : ' class="op"') + '><span>' + (c == null ? '' : c) + '</span></td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>' : '<p class="em">لا توجد سجلات.</p>'; }
  function hd(t, right) { return '<div class="hd"><h1>' + t + '</h1>' + (right || '') + '</div>'; }
  function sec(t, body, btn) { return '<section class="c"><h2>' + t + (btn ? ' ' + btn : '') + '</h2>' + body + '</section>'; }
  function kpi(v, t, go0, w) { var c = w ? ' class="w"' : '', h = '<b>' + v + '</b><span>' + t + '</span>'; return go0 ? '<button type="button" data-a="go" data-v="' + go0 + '"' + c + '>' + h + '</button>' : '<div' + c + '>' + h + '</div>'; }
  function srch(p) { return '<input type="search" data-q placeholder="' + p + '" aria-label="' + p + '" value="' + esc(S.q) + '">'; }
  function flt(k, o, all0) { return '<select data-f="' + k + '" aria-label="' + all0 + '">' + opts(o, S.f[k], all0) + '</select>'; }
  function match(r) { return !S.q || nz(vals(strip(r)).map(function (v) { return Array.isArray(v) && v[0] && v[0].k && v[0].c ? v.map(function (f) { return f.n; }).join(' ') : typeof v === 'object' ? JSON.stringify(v) : v; }).join(' ') + ' ' + lab(r.client) + ' ' + lab(r['case'])).indexOf(nz(S.q)) > -1; }
  function evTag(e) { var n = days(e.date); return e.done ? tag('انتهى', 'x') : n < 0 ? tag('مضى ' + when(n), 'r') : tag(when(n), n <= 3 ? (e.kind === 'deadline' ? 'r' : 'y') : ''); }
  function evLi(e) {
    return '<li><button type="button" class="l" data-a="edit"' + idA(e.id) + '>' + esc(e.title) + '</button> ' + tag(EV[e.kind] || '', e.kind === 'deadline' ? 'r' : '') + '<span class="m">' + evTag(e) + '</span><small>' + esc([fmt(e.date) + (e.time ? ' الساعة ' + e.time : ''), hij(e.date), lab(e['case']), who(e.who)].filter(Boolean).join(' · ')) +
      (e.kind === 'hearing' && !e.done && days(e.date) <= 0 && canW() ? ' · <button type="button" class="l" data-a="outcome"' + idA(e.id) + '>سجّل نتيجة الجلسة</button>' : '') + (e.place ? ' · ' + (url(e.place) ? '<a href="' + esc(e.place) + '" target="_blank" rel="noopener noreferrer">رابط الجلسة</a>' : esc(e.place)) : '') + '</small></li>';
  }
  function tkLi(t) { var n = t.due && !t.done ? days(t.due) : null; return '<li><label class="ck"><input type="checkbox" data-a="tick"' + idA(t.id) + (t.done ? ' checked' : '') + (canW() ? '' : ' disabled') + ' aria-label="أُنجزت: ' + esc(t.title) + '"></label><button type="button" class="l" data-a="edit"' + idA(t.id) + '>' + esc(t.title) + '</button>' + (t.pri === 'h' ? ' ' + tag('عاجلة', 'r') : '') + '<span class="m">' + (n == null ? '' : tag(when(n), n < 0 ? 'r' : n < 3 ? 'y' : '')) + '</span><small>' + esc([who(t.who), lab(t['case'])].filter(Boolean).join(' · ')) + '</small></li>'; }
  function val(f, v) {
    return f.t === 'ref' ? L(v) : f.t === 'mem' ? esc(who(v)) : f.t === 'date' ? dual(v) : f.t === 'chk' ? (v ? 'نعم' : 'لا') : f.t === 'num' ? mon(v) : f.t === 'sel' ? esc(Array.isArray(f.o) ? v : f.o[v]) :
      f.t === 'rows' ? v.map(function (x) { return x.u && url(x.u) ? '<a href="' + esc(x.u) + '" target="_blank" rel="noopener noreferrer">' + esc(x.t || x.u) + '</a>' : esc(vals(x).filter(Boolean).join(' · ')); }).join('<br>') : url(v) ? '<a href="' + esc(v) + '" target="_blank" rel="noopener noreferrer">فتح الرابط</a>' : esc(v);
  }
  function DL(r) { return '<dl class="dl">' + DT[r.t].f.map(function (f) { var v = r[f.k]; return v == null || v === '' || (Array.isArray(v) && !v.length) || ['x', 'title', 'name'].indexOf(f.k) > -1 ? '' : '<div' + (f.t === 'area' || f.w ? ' class="w"' : '') + '><dt>' + f.l + '</dt><dd>' + val(f, v) + '</dd></div>'; }).join('') + '</dl>'; }
  function bars(o, f) { var k = Object.keys(o), mx = Math.max.apply(null, k.map(function (x) { return o[x]; }).concat(1)); return k.length ? '<div class="br">' + k.map(function (x) { return '<div><span>' + esc(x) + '</span><i style="width:' + Math.round(o[x] / mx * 100) + '%"></i><b>' + (f ? f(o[x]) : o[x]) + '</b></div>'; }).join('') + '</div>' : '<p class="em">لا توجد بيانات كافية.</p>'; }
  function count(a, f) { var o = {}; a.forEach(function (r) { var k = f(r) || 'غير محدد'; o[k] = (o[k] || 0) + 1; }); return o; }
  function hrs(m) { m = Math.round(m || 0); return Math.floor(m / 60) + ':' + pad(m % 60) + ' ساعة'; }
  function stTag(d) { return d.st === 'ok' ? tag('اعتمدها ' + (d.apBy || who(d.ok)), 'k') : d.st === 'review' ? tag('بانتظار الاعتماد', 'y') : tag('مسودة', 'x'); }
  function caseTag(c) { return tag(c.status === 'open' || !c.status ? (c.mk && c.mk !== 'lit' ? MK[c.mk] : c.stage) || 'قائمة' : STATUS[c.status], c.status === 'done' ? 'x' : c.status === 'hold' || c.status === 'lead' ? 'y' : ''); }
  function docLi(d) { return '<li><button type="button" class="l" data-a="edit"' + idA(d.id) + '>' + esc(d.title) + '</button> ' + (d.kind ? tag(d.kind) : '') + '<span class="m">' + (d.orig ? d.back ? tag('رُدّ الأصل', 'k') : tag('أصل لدينا', 'y') : '') + (d.pub ? ' ' + tag('للعميل', 'x') : '') + '</span><small>' + [esc(fmt(d.date)), locH(d)].filter(Boolean).join(' · ') + '</small>' + FL.chips(d) + '</li>'; }
  function locH(d) { return url(d.loc) ? '<a href="' + esc(d.loc) + '" target="_blank" rel="noopener noreferrer">فتح الملف</a>' : esc(d.loc); }
  function feeTag(s) { return s.late ? tag('متأخر ' + mon(s.late), 'r') : s.left ? tag('الباقي ' + mon(s.left), 'y') : tag('سُدد', 'k'); }
  function feeLi(f) { var s = feeState(f); return '<li>' + L(f.id, f.title) + '<span class="m">' + feeTag(s) + '</span><small>' + mon(f.total) + ' · المدفوع ' + mon(s.paid) + '</small></li>'; }

  // ---- الشاشات ----
  var NAV = [['dash', 'اليوم', 'M3 11l9-8 9 8v10h-6v-6H9v6H3z'], ['cases', 'القضايا', 'M12 3v18M5 7h14M5 7l-3 7h6zM19 7l-3 7h6zM8 21h8'], ['clients', 'العملاء', 'M18 21v-2a5 5 0 0 0-5-5h-2a5 5 0 0 0-5 5v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8'], ['cal', 'المواعيد', 'M4 5h16v16H4zM4 10h16M8 3v4M16 3v4'], ['tasks', 'المهام', 'M4 6l2 2 3-4M4 14l2 2 3-4M13 7h7M13 15h7'], ['drafts', 'المسودات', 'M5 3h9l5 5v13H5zM14 3v5h5M8 13h8M8 17h5'], ['docs', 'المستندات', 'M3 6h6l2 3h10v11H3z'], ['time', 'ساعات العمل', 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7v5l3 3'], ['fin', 'الأتعاب', 'M3 7h18v12H3zM3 11h18M7 15h4'], ['tpl', 'القوالب', 'M8 4h12v14H8zM4 8v13h12M11 9h6M11 13h6'], ['conf', 'فحص التعارض', 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20 20l-4-4'], ['rep', 'التقارير', 'M5 21V11M12 21V4M19 21v-7'], ['set', 'الإعدادات', 'M4 7h10M18 7h2M4 17h2M10 17h10M16 9V5M8 19v-4']];
  function navB(n, c, on) { return '<button type="button" data-a="go" data-v="' + n[0] + '"' + (on === n[0] ? ' aria-current="page"' : '') + '>' + ic(n[2]) + n[1] + (c ? '<em>' + c + '</em>' : '') + '</button>'; }
  function draw() { clearTimeout(timer); timer = setTimeout(paint, 30); }
  // وقت انتهاء المدة بساعة الجهاز
  function endAt() { var e = new Date(ms(S.off.until)), t = new Date(); return (e.toDateString() === t.toDateString() ? 'اليوم' : fmt(iso(e))) + ' الساعة ' + e.toLocaleTimeString('ar-SA-u-nu-latn', { hour: 'numeric', minute: '2-digit' }); }
  function notes() {
    var left = Math.ceil((ms(S.off.until) - now()) / 864e5), tr = S.off.plan === 'trial', n = '';
    if (DEMO) return '<p class="nt">هذه تجربة ببيانات افتراضية، وما تكتبه فيها يختفي بإغلاق الصفحة. <a href="/office">أنشئ مكتبك</a></p>';
    if (!on()) return '<p class="nt">أنت دون اتصال. تظهر آخر نسخة حُفظت على هذا الجهاز، للقراءة فقط.</p>';
    if (ms(S.off.until) <= now()) n = '<p class="nt e">انتهت ' + (tr ? 'التجربة' : 'مدة الاشتراك') + '. بياناتك محفوظة للقراءة والتصدير، وتعود الإضافة والتعديل عليها بعد <a href="/subscription">الاشتراك</a>.</p>';
    else if (tr && left <= 1) n = '<p class="nt">تنتهي تجربتك ' + endAt() + '. ولا يُخصم منك شيء تلقائيًا. <a href="/subscription">الاشتراك</a></p>';
    else if (left <= 7) n = '<p class="nt">يبقى ' + (left === 1 ? 'يوم واحد' : left === 2 ? 'يومان' : left + ' أيام') + ' على انتهاء ' + (tr ? 'التجربة' : 'الاشتراك') + '. <a href="/subscription">الاشتراك</a></p>';
    if (isA() && S.off.terms !== CFG.terms) n += '<p class="nt">حُدّثت شروط البرنامج. <a href="/office-terms" target="_blank">اقرأها</a> ' + B('terms', 'أقبلها', 's') + '</p>';
    return n;
  }
  function paint() {
    if (!S.ready) return; var mo = root.querySelector('.of.mo'), a = document.activeElement, fq = a && a.hasAttribute && a.hasAttribute('data-q'), ps = fq && a.selectionStart, sy = scrollY, sd = root.querySelector('.sd'), sx = sd ? sd.scrollLeft : 0;
    if (a && a.form && a.form.dataset.form === 'office') return; // لا يُعاد الرسم أثناء الكتابة في نموذج الإعدادات
    var late = all('task').filter(function (t) { return !t.done && t.who === S.uid && t.due && t.due <= today(); }).length, rv = isL() ? all('draft').filter(function (d) { return d.st === 'review'; }).length : 0;
    var on = { 'case': 'cases', client: 'clients' }[S.view] || S.view;
    var N0 = { tasks: late, drafts: rv, cases: isL() ? FL.inbox().length : 0 }, more = NAV.map(function (n) { return n[0]; }).indexOf(on) > -1 && ['dash', 'cases', 'cal', 'tasks'].indexOf(on) < 0;
    root.innerHTML = '<div class="of"><header class="tb"><b>' + esc(S.name || CFG.short) + '</b><button type="button" data-a="find" aria-label="ابحث في كل شيء">' + ic('M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20 20l-4-4') + '</button></header><div class="dk" data-a="menu"></div><nav class="sd" aria-label="أقسام البرنامج"><div class="nm">' + esc(S.name || CFG.short) + '</div><div class="rl">' + esc(ROLE[role()]) + '</div><button type="button" data-a="find" class="fnd" title="Ctrl+K">' + ic('M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14M20 20l-4-4') + 'ابحث في كل شيء</button>' +
      NAV.filter(function (n) { return n[0] !== 'fin' || canFin(); }).map(function (n) { var c = N0[n[0]] || 0; return (n[0] === 'time' ? '<div class="gl">المكتب</div>' : '') + navB(n, c, on); }).join('') +
      '<div class="sp"></div><button type="button" data-a="help">' + ic('M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 17h.01') + 'دليل الاستعمال</button><button type="button" data-a="lock">' + ic('M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3') + (DEMO ? 'إنهاء التجربة' : 'اقفل') + '</button></nav><main class="mn">' + notes() + (V[S.view] || V.dash)() + '</main><nav class="bn" aria-label="الأقسام الرئيسية">' + NAV.filter(function (n) { return ['dash', 'cases', 'cal', 'tasks'].indexOf(n[0]) > -1; }).map(function (n) { return navB(n, N0[n[0]] || 0, on); }).join('') + '<button type="button" data-a="menu" aria-expanded="false"' + (more ? ' aria-current="page"' : '') + '>' + ic('M4 7h16M4 12h16M4 17h16') + 'المزيد' + (rv ? '<em>' + rv + '</em>' : '') + '</button></nav></div>';
    if (fq) { var q = root.querySelector('[data-q]'); if (q) { q.focus(); try { q.setSelectionRange(ps, ps); } catch (e) {} } }
    if (mo && mo.dataset.v === S.view) root.firstChild.className = 'of mo'; root.firstChild.dataset.v = S.view; root.querySelector('.sd').scrollLeft = sx; scrollTo(0, sy);
  }
  function go(v, arg) { S.view = v; S.arg = arg || ''; S.q = ''; if (v !== 'fin') S.f = {}; history.replaceState(null, '', location.pathname + location.search + '#' + v + (arg ? '/' + arg : '')); paint(); scrollTo(0, 0); }
  // شرح البرنامج بالفيديو (static/tour.js) طوال مدة التجربة، ولمن أراده بعدها رابطه في الدليل
  function tour() {
    if (DEMO || S.off.plan !== 'trial' || localStorage.getItem('of_tour_' + S.oid)) return '';
    return sec('تعرّف على البرنامج', '<p class="em">شرح مصوّر قصير من شاشات البرنامج نفسها، ومعه نصه مكتوبًا.</p><div class="ac"><a class="b" href="/static/video/offices-w.mp4" data-tour="offices">شرح البرنامج</a><a class="b g" href="/static/video/clients-w.mp4" data-tour="clients">كيف تطلب خدمة قانونية</a></div>', B('hidetour', 'أخفه', 'g s'));
  }
  var V = {};
  V.dash = function () {
    var ev = all('event').filter(function (e) { return !e.done; }).sort(evd), up = ev.filter(function (e) { var n = days(e.date); return n >= 0 && n <= 14; }), past = ev.filter(function (e) { return days(e.date) < 0; });
    var tk = all('task').filter(function (t) { return !t.done && (isA() || t.who === S.uid); }).sort(function (a, b) { return (a.due || '9').localeCompare(b.due || '9'); }), dl = up.filter(function (e) { return e.kind === 'deadline'; }).length;
    var poa = PRO.poas().filter(function (p) { return p.e && days(p.e) <= 30; }).sort(by('e')), un = isL() ? all('case').filter(dirtyShare) : [], rv = isL() ? all('draft').filter(function (d) { return d.st === 'review'; }) : [];
    var late = canFin() ? all('fee').map(function (f) { return { f: f, s: feeState(f) }; }).filter(function (x) { return x.s.late > 0; }) : [], lb = Math.max(bkAt[S.oid] || 0, +localStorage.getItem('of_bk_' + S.oid) || 0);
    return hd(esc(fmt(today(), { weekday: 'long', day: 'numeric', month: 'long' })) + ' <small style="font-weight:400;font-size:15px;color:var(--mut)">' + esc(hij(today())) + '</small>', addB('event', { kind: 'hearing' }) + addB('case')) +
      tour() + PRO.start() +
      '<div class="kp">' + kpi(all('case').filter(isOpen).length, 'ملف قائم', 'cases') + kpi(up.filter(function (e) { return e.kind === 'hearing'; }).length, 'جلسة خلال 14 يومًا', 'cal') + kpi(dl, 'مهلة نظامية خلال 14 يومًا', 'cal', dl) + kpi(tk.length, 'مهمة مفتوحة', 'tasks') + (canFin() ? kpi(mon(sum(late, function (x) { return x.s.late; })), 'دفعات متأخرة', 'fin', late.length) : '') + '</div>' +
      '<div class="g2">' + FL.inboxH() + sec('المواعيد القادمة', UL(up.slice(0, 10), evLi)) + sec('المهام', UL(tk.slice(0, 10), tkLi)) +
      (rv.length ? sec('مسودات تنتظر اعتمادك', UL(rv, function (d) { return '<li>' + L(d.id) + '<span class="m">' + esc(who(d.cr)) + '</span></li>'; })) : '') +
      (past.length ? sec('مواعيد مضت ولم تُغلق', '<p class="em">افتح الموعد وسجّل ما تم فيه.</p>' + UL(past.slice(-8), evLi)) : '') +
      (late.length ? sec('دفعات متأخرة', UL(late.slice(0, 8), function (x) { return '<li>' + L(x.f.client) + '<span class="m">' + mon(x.s.late) + '</span><small>' + esc(x.f.title) + '</small></li>'; })) : '') +
      (poa.length ? sec('وكالات انتهت أو تنتهي خلال 30 يومًا', UL(poa, function (p) { return '<li>' + L(p.c.id) + '<span class="m">' + tag(when(days(p.e)), days(p.e) < 0 ? 'r' : 'y') + '</span>' + (p.n ? '<small>رقمها ' + esc(p.n) + '</small>' : '') + '</li>'; })) : '') +
      (un.length ? sec('مستجدات لم تُنشر للعملاء', UL(un, function (c) { return '<li>' + L(c.id) + '</li>'; })) : '') + '</div>' +
      (isA() && !DEMO && all('case').length && Date.now() - lb > 7 * 864e5 ? '<p class="nt">' + (lb ? 'آخر نسخة احتياطية للمكتب بتاريخ ' + esc(fmt(new Date(lb).toISOString().slice(0, 10))) + '، ومضى عليها أكثر من أسبوع.' : 'لم تُنزَّل نسخة احتياطية للمكتب بعد.') + ' ' + B('backup', 'نزّل نسخة الآن', 's') + '</p>' : '');
  };
  V.cases = function () {
    var a = all('case').filter(match).filter(function (c) { return (!S.f.st || (c.status || 'open') === S.f.st) && (!S.f.ld || c.lead === S.f.ld) && (!S.f.mk || (c.mk || 'lit') === S.f.mk) && (!S.f.br || c.br === S.f.br); }).sort(by('ref', -1));
    return hd('القضايا', srch('ابحث بالاسم أو الرقم أو الخصم') + flt('mk', MK, 'كل الملفات') + flt('st', STATUS, 'كل الحالات') + flt('ld', S.mem, 'كل المحامين') + brF('br') + addB('case')) + '<div class="c">' + table(['القضية', 'العميل', 'المحكمة', 'المرحلة', 'الموعد القادم', 'المسؤول'], a.map(function (c) {
      var n = of('event', 'case', c.id).filter(function (e) { return !e.done && days(e.date) >= 0; }).sort(evd)[0];
      return [L(c.id) + '<small>' + esc([c.ref, c.no && 'رقم القضية ' + c.no, c.br && 'فرع ' + c.br].filter(Boolean).join(' · ')) + '</small>' + (c.x ? tag('مقيّدة', 'y') : ''), L(c.client), esc(c.court), caseTag(c), n ? esc(fmt(n.date)) + '<small>' + esc(n.title) + '</small>' : '', esc(who(c.lead))];
    })) + '</div>';
  };
  // خلاصة أعلى القضية: ما يحتاجه المحامي قبل أن يقرأ التفاصيل
  function strip0(c) {
    var ev = of('event', 'case', c.id).filter(function (e) { return !e.done && e.kind !== 'act' && days(e.date) >= 0; }).sort(evd), k = function (t) { return ev.filter(function (e) { return e.kind === t; })[0]; }, h = k('hearing'), d = k('deadline'), n = of('task', 'case', c.id).filter(function (t) { return !t.done; }).length, f = canFin() ? of('fee', 'case', c.id) : [];
    function one(e, t, soon) { return '<div' + (e && days(e.date) <= soon ? ' class="w"' : '') + '><b>' + (e ? esc(when(days(e.date))) : 'لا يوجد') + '</b><span>' + t + (e ? '، ' + esc(fmt(e.date, { day: 'numeric', month: 'long' })) + (e.time ? ' ' + e.time : '') : '') + '</span></div>'; }
    return '<div class="kp cs">' + one(h, 'الجلسة القادمة', 1) + one(d, 'أقرب مهلة نظامية', 7) + '<div><b>' + n + '</b><span>مهام مفتوحة</span></div>' + (f.length ? '<div><b>' + mon(sum(f, function (x) { return feeState(x).left; })) + '</b><span>الباقي من الأتعاب</span></div>' : '') + '</div>';
  }
  V['case'] = function () {
    var c = S.recs[S.arg]; if (!c || c.t !== 'case') return V.cases(); var i = { 'case': c.id }, ev = of('event', 'case', c.id).filter(function (e) { return e.kind !== 'act'; }).sort(evd).reverse(), tm = of('time', 'case', c.id).sort(by('date', -1)), sh = c.shares || [], cl = get(c.client), w = isL() && live();
    var portal = !sh.length ? '<p class="em">أضف العميل ليرى مواعيد جلساته وما تختاره من مستجدات في صفحة خاصة به.</p>' : '<p>' + (dirtyShare(c) ? tag('توجد مستجدات لم تُنشر', 'y') : tag('ما نُشر مطابق لما لديك', 'k')) + '</p>' + UL(sh, function (s) {
      var p = S.portal[s.sid]; return '<li><b dir="ltr">' + esc(s.email) + '</b><span class="m">' + (isL() ? B('chat', FL.unread(p) ? 'رسالة جديدة' : 'المراسلة', FL.unread(p) ? 's' : 'g s', idA(c.id) + ' data-s="' + s.sid + '"') + ' ' + B('slink', 'الرابط', 'g s', idA(c.id) + ' data-s="' + s.sid + '"') + (w ? ' ' + B('unshare', 'إيقاف', 'r s', idA(c.id) + ' data-s="' + s.sid + '"') : '') : '') + '</span><small>' + (!p || !isL() ? '' : p.seen ? 'آخر اطلاع: ' + esc(fmt(iso(new Date(ms(p.seen))))) + (p.ok ? ' · يستقبل رسائل البريد' : ' · لم يفعّل رسائل البريد') : 'لم يفتحها بعد') + '</small></li>';
    }) + (w ? '<div class="ac">' + B('publish', 'عاين وانشر للعميل', 's', idA(c.id)) + '</div>' : '');
    return hd(esc(c.title) + (c.x ? ' ' + tag('مقيّدة', 'y') : ''), (canW() ? B('procs', 'طبّق قالب إجراءات', '', idA(c.id)) + B('deadline', 'احسب مهلة', '', idA(c.id)) : '') + B('print', 'اطبع التقرير', 'g', idA(c.id)) + B('word', 'Word', 'g', idA(c.id)) + ops(c)) + strip0(c) + '<div class="c">' + DL(c) + '</div>' + PRO.line(c) + '<div class="g2">' +
      sec('الجلسات والمواعيد', UL(ev, function (e) { return evLi(e).replace(/<\/li>$/, (e.res ? '<small style="color:inherit">ما تم: ' + esc(e.res) + '</small>' : '') + '</li>'); }) + (ev.length ? '<p>' + B('ics', 'نزّلها إلى تقويمك', 'g s', idA(c.id)) + '</p>' : '') , addB('event', Object.assign({ kind: 'hearing', title: 'جلسة ' + c.title, who: c.lead }, i), 'أضف')) +
      sec('المهام', UL(of('task', 'case', c.id).sort(function (a, b) { return (a.done ? 1 : 0) - (b.done ? 1 : 0) || (a.due || '9').localeCompare(b.due || '9'); }), tkLi), addB('task', i, 'أضف')) +
      PRO.acts(c) + PRO.exec(c) +
      sec('بوابة العميل', portal, w ? B('share', 'أضف العميل', 'g s', idA(c.id)) : '') +
      sec('المسودات', UL(of('draft', 'case', c.id), function (d) { return '<li>' + L(d.id) + '<span class="m">' + stTag(d) + '</span></li>'; }), (canW() ? B('lib', 'من نموذج', 'g s', idA(c.id)) + ' ' : '') + addB('draft', i, 'أضف')) +
      sec('المستندات', UL(of('doc', 'case', c.id), docLi), docB(Object.assign({ client: c.client }, i))) +
      sec('ساعات العمل', '<p>المجموع: ' + hrs(sum(tm, function (x) { return x.min; })) + '</p>' + UL(tm.slice(0, 8), function (t) { return '<li><button type="button" class="l" data-a="edit"' + idA(t.id) + '>' + esc(t.desc) + '</button><span class="m">' + hrs(t.min) + '</span><small>' + esc(fmt(t.date) + ' · ' + who(t.who)) + '</small></li>'; }), addB('time', i, 'أضف')) +
      (canFin() ? sec('الأتعاب', UL(of('fee', 'case', c.id), feeLi), addB('fee', { client: c.client, 'case': c.id }, 'أضف')) : '') +
      (cl && cl.phone ? sec('تذكير العميل بواتساب', '<p>تُفتح رسالة بموعد الجلسة القادمة في واتساب لديك، وتراجعها قبل إرسالها.</p>' + B('wa', 'جهّز الرسالة', 'g s', idA(c.id))) : '') + '</div>';
  };
  V.clients = function () {
    return hd('العملاء', srch('ابحث بالاسم أو الجوال') + B('poas', 'سجل الوكالات', 'g') + addB('client')) + '<div class="c">' + table(['العميل', 'التواصل', 'القضايا', 'الوكالة'].concat(canFin() ? ['الباقي عليه'] : [], ['']), all('client').filter(match).sort(by('name')).map(function (c) {
      return [L(c.id) + '<small>' + (c.kind === 'c' ? 'منشأة' : 'فرد') + '</small>' + (c.x ? tag('مقيّد', 'y') : ''), '<span dir="ltr">' + esc(c.phone) + '</span><small dir="ltr">' + esc(c.email) + '</small>', of('case', 'client', c.id).length, c.poaExp ? esc(fmt(c.poaExp)) + (days(c.poaExp) < 30 ? ' ' + tag(days(c.poaExp) < 0 ? 'انتهت' : 'تنتهي قريبًا', 'r') : '') : esc(c.poa)].concat(canFin() ? [mon(bal(c.id).left)] : [], [ops(c)]);
    })) + '</div>';
  };
  V.client = function () {
    var c = S.recs[S.arg]; if (!c || c.t !== 'client') return V.clients(); var b = canFin() && bal(c.id);
    return hd(esc(c.name) + (c.x ? ' ' + tag('مقيّد', 'y') : ''), B('crep', 'تقرير القضايا', '', idA(c.id)) + (b ? B('stmt', 'كشف حساب', 'g', idA(c.id)) : '') + ops(c)) + '<div class="c">' + DL(c) + '</div>' + (b ? '<div class="kp">' + kpi(mon(b.due), 'المستحق') + kpi(mon(b.paid), 'المدفوع') + kpi(mon(b.left), 'الباقي') + kpi(mon(b.trust), 'أمانات لدينا') + '</div>' : '') +
      '<div class="g2">' + sec('القضايا', UL(of('case', 'client', c.id), function (x) { return '<li>' + L(x.id) + '<span class="m">' + caseTag(x) + '</span></li>'; }), addB('case', { client: c.id }, 'أضف')) +
      sec('المستندات', UL(of('doc', 'client', c.id), docLi), docB({ client: c.id })) + (b ? sec('الأتعاب', UL(of('fee', 'client', c.id), feeLi), addB('fee', { client: c.id }, 'أضف')) : '') + '</div>';
  };
  V.cal = function () {
    var inB = function (r) { return !S.f.eb || (S.recs[r['case']] || {}).br === S.f.eb; }, m = S.cal || (S.cal = today().slice(0, 7)), y = +m.slice(0, 4), mo = +m.slice(5) - 1, f = new Date(y, mo, 1, 12), h = '', map = {}, evs = all('event').filter(match).filter(function (e) { return e.kind !== 'act' && (!S.f.ek || e.kind === S.f.ek) && (!S.f.ew || e.who === S.f.ew) && inB(e); }).sort(evd);
    evs.forEach(function (e) { (map[e.date] = map[e.date] || []).push(e); }); if (!S.f.ek) all('task').filter(match).forEach(function (t) { if (t.due && !t.done && (!S.f.ew || t.who === S.f.ew) && inB(t)) (map[t.due] = map[t.due] || []).push(t); });
    ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'].forEach(function (d) { h += '<div class="h">' + d + '</div>'; });
    for (var i = 0; i < 42; i++) {
      var d = new Date(y, mo, 1 - f.getDay() + i, 12), s = iso(d); if (i === 35 && d.getMonth() !== mo) break;
      h += '<div class="d' + (d.getMonth() !== mo ? ' o' : '') + (s === today() ? ' t' : '') + '"><b>' + d.getDate() + '<small>' + esc(hij(s, { day: 'numeric' })) + '</small></b>' + (map[s] || []).map(function (e) { return '<button type="button" data-a="edit"' + idA(e.id) + ' class="' + (e.kind === 'deadline' ? 'r' : '') + (e.done ? ' dn' : '') + '" title="' + esc(e.title) + '">' + esc((e.time ? e.time + ' ' : '') + e.title) + '</button>'; }).join('') + '</div>';
    }
    return hd('المواعيد', srch('ابحث في المواعيد') + flt('ek', { hearing: EV.hearing, deadline: EV.deadline, meeting: EV.meeting, other: EV.other }, 'كل الأنواع') + flt('ew', S.mem, 'كل الأعضاء') + brF('eb') + B('roll', 'رول الجلسات', 'g') + B('ics', 'نزّل التقويم', 'g') + (canW() ? B('deadline', 'احسب مهلة', 'g') : '') + addB('event')) + '<section class="c"><h2>' + B('mon', '→', 'g s', ' data-n="-1" aria-label="الشهر السابق" style="margin:0"') + esc(f.toLocaleDateString('ar-SA-u-ca-gregory-nu-latn', { month: 'long', year: 'numeric' })) + ' <small style="font-weight:400;color:var(--mut)">' + esc(hij(m + '-15', { month: 'long', year: 'numeric' })) + '</small>' + B('mon', '←', 'g s', ' data-n="1" aria-label="الشهر التالي" style="margin:0"') + '</h2><div class="cal">' + h + '</div></section>' + sec('القادم', UL(evs.filter(function (e) { return !e.done && days(e.date) >= 0; }).slice(0, 40), evLi));
  };
  V.tasks = function () {
    var a = all('task').filter(match).filter(function (t) { return !S.f.tw || t.who === S.f.tw; }).sort(function (x, y) { return (x.due || '9').localeCompare(y.due || '9'); });
    return hd('المهام', srch('ابحث في المهام') + flt('tw', S.mem, 'كل الأعضاء') + addB('task')) + '<div class="g2">' + sec('مفتوحة', UL(a.filter(function (t) { return !t.done; }), tkLi)) + sec('أُنجزت', UL(a.filter(function (t) { return t.done; }).slice(-30).reverse(), tkLi)) + '</div>';
  };
  V.drafts = function () {
    var a = all('draft').filter(match).filter(function (d) { return !S.f.ds || d.st === S.f.ds; }).sort(function (x, y) { return ms(y.upd) - ms(x.upd); });
    return hd('المسودات والاعتماد', srch('ابحث في المسودات') + flt('ds', { draft: 'مسودة', review: 'بانتظار الاعتماد', ok: 'معتمدة' }, 'كل الحالات') + (CFG.ai ? '<a class="b g" href="/assistant">المساعد النظامي</a>' : '') + (canW() ? B('lib', 'من نموذج', 'g') : '') + addB('draft')) + '<p class="nt">لا يعتمد المسودة إلا محامٍ أو مدير المكتب باسمه، وأي تعديل بعد الاعتماد يعيدها مسودة.</p><div class="c">' + table(['المسودة', 'القضية', 'كتبها', 'الحالة', ''], a.map(function (d) { return [L(d.id) + '<small>' + esc([d.kind, d.src].filter(Boolean).join(' · ')) + '</small>', L(d['case']), esc(who(d.cr)), stTag(d), B('open', 'افتح', 'g s', idA(d.id))]; })) + '</div>';
  };
  function draftView(d) {
    var w = live() && isL(), w0 = canW() && (d.st !== 'ok' || isL());
    var box = dlg(d.title, '<p>' + stTag(d) + ' <small>' + esc([d.kind, lab(d['case']), d.src].filter(Boolean).join(' · ')) + '</small></p>' + (d.st === 'ok' ? '<p class="nt o">اعتمدها ' + esc(d.apBy || who(d.ok)) + (d.apAt ? ' في ' + esc(fmt(d.apAt)) : '') + '.</p>' : '<p class="nt">نص لم يعتمده محامٍ بعد، فلا يُرسل ولا يُقدَّم.</p>') + '<div style="white-space:pre-wrap;line-height:2">' + esc(d.text) + '</div>' + ((d.laws || []).length ? '<h3>المراجع</h3><p>' + val({ t: 'rows' }, d.laws) + '</p>' : '') + (d.note ? '<h3>ملاحظات المراجعة</h3><p style="white-space:pre-wrap">' + esc(d.note) + '</p>' : '') + '<div class="ac">' +
      (w0 && d.st === 'draft' ? '<button type="button" class="b" data-d="review">اطلب الاعتماد</button>' : '') + (w && d.st !== 'ok' ? '<button type="button" class="b" data-d="ok">اعتمدها باسمي</button>' : '') + (w && d.st === 'review' ? '<button type="button" class="b g" data-d="draft">أعدها بملاحظات</button>' : '') + (w0 ? '<button type="button" class="b g" data-d="edit">تعديل</button>' : '') + '<button type="button" class="b g" data-d="word">Word</button>' + (w ? '<button type="button" class="b r" data-d="del">حذف</button>' : '') + '</div>');
    box.addEventListener('click', async function (e) {
      var b = e.target.closest('[data-d]'), a = b && b.dataset.d, o = strip(d); if (!a) return;
      if (a === 'edit' || a === 'del') { box.close(); return a === 'edit' ? edit('draft', d.id) : run('trash', { dataset: { id: d.id } }); }
      if (a === 'word') { ALDOCX.save(d.title, [{ k: 'title', r: [{ t: d.title }] }].concat(d.st === 'ok' ? [] : [{ k: 'small', r: [{ t: 'مسودة لم تُعتمد' }] }], String(d.text || '').split(/\n+/).map(function (p) { return { k: 'p', r: [{ t: p }] }; }), lawBlocks(d.laws))); return log('export', 'draft', d.id); }
      delete o.apAt; delete o.apBy; if (a === 'ok') { o.apAt = today(); o.apBy = who(S.uid); }
      b.disabled = true; try { await save('draft', d.id, o, { st: a, act: a === 'ok' ? 'approve' : 'update' }); box.close(); toast(a === 'ok' ? 'اعتُمدت باسمك' : a === 'review' ? 'طُلب الاعتماد' : 'أُعيدت مسودة'); if (a === 'draft') edit('draft', d.id); } catch (x) { b.disabled = false; toast(errT(x)); }
    });
  }
  V.docs = function () { return hd('المستندات', srch('ابحث في المستندات') + flt('do', { o: 'أصول لم تُرد', i: 'الوارد', s: 'الصادر' }, 'كل المستندات') + (canW('doc') ? B('upf', 'ارفع ملفات', '') : '') + addB('doc', null, 'سجّل مستندًا').replace('class="b "', 'class="b g"')) + '<div class="c">' + table(['المستند', 'العميل', 'القضية', 'مكان الحفظ', 'الأصل', ''], all('doc').filter(match).filter(function (d) { var k = S.f['do']; return !k || (k === 'o' ? d.orig && !d.back : d.dir === (k === 'i' ? 'i' : 'o')); }).sort(by('date', -1)).map(function (d) { return [esc(d.title) + (d.dir ? ' ' + tag((d.dir === 'i' ? 'وارد ' : 'صادر ') + (d.rno || ''), 'x') : '') + (d.pub ? ' ' + tag('للعميل', 'x') : '') + '<small>' + esc([d.kind, fmt(d.date)].filter(Boolean).join(' · ')) + '</small>' + FL.chips(d), L(d.client), L(d['case']), locH(d), d.orig ? d.back ? tag('رُدّ ' + fmt(d.back), 'k') : tag('لدينا', 'y') : '', ops(d)]; })) + '<p class="em">توجب المادة (22) من <a href="/saudi-laws/' + encodeURIComponent('نظام_المحاماة') + '#a22" target="_blank" rel="noopener">نظام المحاماة</a> على المحامي رد السندات والأوراق الأصلية إلى موكله عند طلبه بعد انقضاء التوكيل.</p></div>'; };
  V.time = function () {
    var a = all('time').filter(match).filter(function (t) { return !S.f.hw || t.who === S.f.hw; }).sort(by('date', -1)), run0 = sessionStorage.getItem('of_t'), m = function (t) { return t.min; };
    return hd('ساعات العمل', srch('ابحث') + flt('hw', S.mem, 'كل الأعضاء') + (canFin() && live() ? B('bill', 'حوّلها إلى أتعاب', 'g') : '') + (canW() ? B('clock', run0 ? 'أوقف العداد وسجّل الوقت' : 'ابدأ العداد', 'g') : '') + addB('time', null, 'سجّل وقتًا')) + '<div class="kp">' + kpi(hrs(sum(a, m)), 'المجموع') + kpi(hrs(sum(a.filter(function (t) { return t.bill; }), m)), 'يُحتسب على العملاء') + '</div><div class="c">' + table(['العمل', 'القضية', 'من', 'التاريخ', 'المدة', ''], a.map(function (t) { return [esc(t.desc) + (t.bill ? '' : ' ' + tag('داخلي', 'x')), L(t['case']), esc(who(t.who)), esc(fmt(t.date)), hrs(t.min), ops(t)]; })) + '</div>';
  };
  V.fin = function () {
    if (!canFin()) return V.dash(); var k = S.f.k || 'fee', y = today().slice(0, 4), a = all(k).filter(match).sort(by('date', -1)), st = all('fee').map(feeState), yr = function (t) { return sum(all(t).filter(function (p) { return p.date.slice(0, 4) === y; }), amt); }, late = sum(st, function (s) { return s.late; });
    var T = {
      fee: [['الاتفاق', 'العميل', 'المبلغ', 'المدفوع', 'الحالة', ''], function (f) { var s = feeState(f); return [L(f.id, f.title) + '<small>' + esc([f.kind, fmt(f.date)].filter(Boolean).join(' · ')) + '</small>', L(f.client), mon(f.total), mon(s.paid), feeTag(s), addB('pay', { fee: f.id, client: f.client }, 'سجّل دفعة').replace('class="b "', 'class="b s"') + ' ' + (s.left ? B('claim', 'مطالبة', 'g s', idA(f.id)) + ' ' : '') + ops(f)]; }],
      pay: [['السند', 'العميل', 'المبلغ', 'التاريخ', 'الطريقة', ''], function (p) { return [esc(p.ref || 'دون رقم'), L(p.client), mon(p.a), esc(fmt(p.date)), esc(p.how), B('rcpt', 'سند قبض', 's', idA(p.id)) + ' ' + ops(p)]; }],
      exp: [['المصروف', 'العميل', 'المبلغ', 'التاريخ', 'يُسترد', ''], function (p) { return [esc(p.title), L(p.client), mon(p.a), esc(fmt(p.date)), p.rb ? 'نعم' : 'لا', ops(p)]; }],
      trust: [['العميل', 'الحركة', 'المبلغ', 'التاريخ', 'البيان', ''], function (p) { return [L(p.client), p.dir === 'o' ? tag('صرف أو رد', 'y') : tag('إيداع', 'k'), mon(p.a), esc(fmt(p.date)), esc(p.notes), ops(p)]; }]
    };
    return hd('الأتعاب والحسابات', srch('ابحث') + '<select data-f="k" aria-label="القسم">' + Object.keys(T).map(function (x) { return '<option value="' + x + '"' + (x === k ? ' selected' : '') + '>' + DT[x].p + '</option>'; }).join('') + '</select>' + addB(k)) +
      '<div class="kp">' + kpi(mon(yr('pay')), 'قُبض هذا العام') + kpi(mon(sum(st, function (s) { return s.left; })), 'الباقي من الأتعاب') + kpi(mon(late), 'دفعات متأخرة', '', late) + kpi(mon(yr('exp')), 'مصروفات هذا العام') + '</div><div class="c">' + table(T[k][0], a.map(T[k][1])) + '</div>' +
      '<p class="em">السندات والكشوف هنا مستندات داخلية وليست فواتير ضريبية. وتوجب المادة (43) من <a href="' + LAWC + '#a43" target="_blank" rel="noopener">قواعد السلوك المهني للمحامين</a> الاحتفاظ بمستندات التعاملات المالية مدة لا تقل عن خمس سنوات.</p>';
  };
  V.conf = function () {
    var r = S.q.trim().length > 2 ? conflicts(S.q) : null;
    return hd('فحص تعارض المصالح') + '<div class="c"><p>اكتب اسم العميل المحتمل أو خصمه أو رقم هويته أو سجله قبل قبول العمل.</p><p><input type="search" data-q value="' + esc(S.q) + '" placeholder="الاسم أو الرقم" aria-label="الاسم أو الرقم" style="width:100%;padding:11px 14px;border:1px solid #cdd6e5;border-radius:12px"></p>' + (!r ? '' : r.length ? UL(r, function (c) { return '<li>' + L(c.r.id) + ' ' + tag(c.s, c.k === 'ol' ? 'y' : 'r') + '</li>'; }) : '<p class="nt o">لا تطابق في السجلات التي تطّلع عليها.</p>') + '<p class="em">يشمل البحث العملاء وممثليهم والخصوم ووكلاءهم في سجلات هذا البرنامج وحدها' + (isL() ? '' : '، ولا يشمل السجلات المقيّدة') + '. ولا يغني عن سؤال العميل ومراجعة المادتين (8) و(12) من <a href="' + LAWC + '#a8" target="_blank" rel="noopener">قواعد السلوك المهني للمحامين</a>.</p></div>';
  };
  V.rep = function () {
    var c = all('case'), op = c.filter(isOpen), m = {}, h = {}, rc = [], d = new Date();
    if (canFin()) {
      rc = all('client').map(function (x) { return [x, bal(x.id)]; }).filter(function (x) { return x[1].left > 0; }).sort(function (a, b) { return b[1].left - a[1].left; });
      for (var i = 5; i >= 0; i--) { var q = new Date(d.getFullYear(), d.getMonth() - i, 1, 12), k = iso(q).slice(0, 7); m[fmt(iso(q), { month: 'long', year: 'numeric' })] = sum(all('pay').filter(function (p) { return p.date.slice(0, 7) === k; }), amt); }
    }
    all('time').forEach(function (t) { if (days(t.date) > -30) h[who(t.who)] = (h[who(t.who)] || 0) + t.min; });
    return hd('التقارير', (role() === 'finance' ? '' : B('trep', 'سجل أعمال التدريب', 'g')) + (isA() ? B('csv', 'نزّل الجداول (CSV)', 'g') : '')) + '<div class="g2">' + sec('القضايا القائمة بحسب المرحلة', bars(count(op, function (x) { return x.stage; }))) + sec('القضايا القائمة بحسب المحامي', bars(count(op, function (x) { return who(x.lead); }))) + sec('كل القضايا بحسب النوع', bars(count(c, function (x) { return x.type; }))) + sec('ساعات العمل في آخر 30 يومًا', bars(h, hrs)) +
      (canFin() ? sec('المقبوض في آخر ستة أشهر', bars(m, mon)) + sec('أكبر المبالغ الباقية على العملاء', UL(rc.slice(0, 10), function (x) { return '<li>' + L(x[0].id) + '<span class="m">' + mon(x[1].left) + '</span></li>'; })) : '') + PRO.reps() + '</div>';
  };
  V.set = function () {
    var ad = isA(), us = S.off.uids, tr = ad ? vals(S.recs).concat(vals(S.fin)).filter(function (r) { return r.del; }) : [], LW = {}, sup = S.off.sup || {}, mg = ad && !DEMO;
    us.forEach(function (u) { if (role(u) === 'lawyer' || role(u) === 'admin') LW[u] = who(u); });
    var members = UL(us, function (u) {
      return '<li><b>' + esc(who(u)) + '</b> ' + ((S.off.ver || []).indexOf(u) > -1 ? tag('ترخيص متحقق منه', 'k') : '') + '<span class="m">' + (mg && u !== S.oid ? '<select data-role="' + u + '" aria-label="دور ' + esc(who(u)) + '">' + opts(ROLE, role(u)) + '</select> ' + (u === S.uid ? '' : B('kick', 'إزالة', 'r s', idA(u))) : tag(ROLE[role(u)])) + '</span>' + (role(u) === 'trainee' ? '<small>المشرف: ' + (mg ? '<select data-sup="' + u + '" aria-label="المحامي المشرف">' + opts(LW, sup[u], 'غير محدد') + '</select>' : esc(who(sup[u]) || 'غير محدد')) + '</small>' : '') + '</li>';
    }) + (S.inv.length ? '<h3>دعوات لم تُقبل</h3>' + UL(S.inv, function (i) { return '<li><b dir="ltr">' + esc(i.email) + '</b> ' + tag(ROLE[i.role]) + '<span class="m">' + B('uninv', 'إلغاء', 'r s', idA(i.id)) + '</span></li>'; }) : '') +
      '<details><summary>ما الذي يستطيعه كل دور؟</summary><ul><li><b>مدير المكتب:</b> كل شيء، ومنه الأعضاء وسجل العمليات والحذف النهائي.</li><li><b>محامٍ:</b> كل القضايا ومنها المقيّدة، واعتماد المسودات، والنشر للعميل. لا يرى الحسابات.</li><li><b>محامٍ متدرب وإداري:</b> إضافة وتعديل في غير المقيّد، دون حذف أو اعتماد أو نشر.</li><li><b>محاسب:</b> الأتعاب والحسابات، وقراءة العملاء والقضايا غير المقيّدة.</li></ul></details>';
    return hd('الإعدادات') + '<div class="g2">' + (ad ? sec('المكتب', '<form class="f" data-form="office"><label class="w">اسم المكتب<input name="name" maxlength="120" required value="' + esc(S.name) + '"></label><label class="w">بيانات الترويسة<textarea name="head" maxlength="600" rows="3">' + esc(S.head) + '</textarea><small>العنوان والهاتف ورقم الترخيص كما تظهر في المطبوعات.</small></label><label class="w">اسم المكتب في رسائل البريد إلى عملائه<input name="pub" maxlength="80" value="' + esc(S.off.pub) + '"><small>اختياري، ويُحفظ دون تعمية ليظهر في الرسالة. وإن تُرك فارغًا كُتب «مكتب المحاماة الذي يتولى قضيتك».</small></label><label class="ck w"><input type="checkbox" name="rem"' + (S.off.rem ? ' checked' : '') + '><span>ذكّر الأعضاء بالبريد بمواعيدهم ومهامهم قبل سبعة أيام وثلاثة ويوم وفي اليوم نفسه<br><small>يُحفظ لذلك تاريخ الموعد والمكلَّف به دون تعمية، ولا يُذكر في الرسالة عنوان ولا اسم.</small></span></label><div class="ac w"><button class="b">حفظ</button></div></form>') : '') +
      sec('الاشتراك', '<p>' + (S.off.plan === 'trial' ? tag('تجربة', 'y') : tag('اشتراك', 'k')) + ' حتى ' + esc(S.off.plan === 'trial' ? endAt() : fmt(iso(new Date(ms(S.off.until))))) + '</p><p>المستخدمون: ' + us.length + ' من ' + S.off.seats + '</p>' + PRO.sub() + '<a class="b g s" href="/subscription">الاشتراك والتجديد</a>') +
      sec('الأعضاء', members, ad && live() ? B('invite', 'ادعُ عضوًا', 's') : '') +
      FL.space() + sec('الأمان', '<p>تُقفل الصفحة بعد <select data-lock aria-label="مدة القفل بالدقائق">' + [5, 15, 30, 60].map(function (n) { return '<option' + (n === lockMin ? ' selected' : '') + '>' + n + '</option>'; }).join('') + '</select> دقيقة دون استعمال.</p>' + (DEMO || !('serviceWorker' in navigator) ? '' : '<label class="ck"><input type="checkbox" data-off' + (localStorage.getItem('of_off') ? ' checked' : '') + '><span>افتح المكتب للقراءة دون إنترنت على هذا الجهاز<br><small>تُحفظ عليه نسخة معمّاة لا تُفتح إلا بعبارة سرك. لا تفعّلها على جهاز يستعمله غيرك.</small></span></label>') + '<div class="ac">' + B('pass', 'غيّر عبارة السر', 'g s') + (S.uid === S.oid ? B('recov', 'رمز استرداد جديد', 'g s') : B('leave', 'غادر المكتب', 'r s')) + '</div>') +
      (ad ? sec('النسخ والاستيراد', '<p>النسخة الاحتياطية معمّاة، وتُفتح بعبارة سرك وقت تنزيلها أو برمز الاسترداد. وتشمل السجلات، ومعها الملفات المرفوعة إن أردت.</p><div class="ac">' + B('backup', 'نسخة احتياطية معمّاة', 's') + B('restore', 'استعادة نسخة', 'g s') + B('json', 'تصدير كامل مقروء', 'g s') + B('csv', 'جداول CSV', 'g s') + '</div><h3 style="margin-top:14px">الاستيراد</h3><p>من ملف Excel أو CSV، أو جدول تلصقه كما هو. تطابق الأعمدة قبل الاستيراد، وتُقبل التواريخ الهجرية.</p><div class="ac">' + B('imp', 'استورد العملاء', 's', ' data-t="client"') + B('imp', 'استورد القضايا', 's', ' data-t="case"') + B('imp', 'استورد المواعيد', 's', ' data-t="event"') + '</div>') +
        sec('السلة', UL(tr.slice(0, 50), function (r) { return '<li><b>' + esc(label(r)) + '</b> ' + tag(DT[r.t].n, 'x') + '<span class="m">' + (live() ? B('back', 'استرجاع', 'g s', idA(r.id)) + ' ' : '') + B('purge', 'حذف نهائي', 'r s', idA(r.id)) + '</span></li>'; })) +
        sec('سجل العمليات', '<p>من أضاف ومن عدّل ومن حذف ومن صدّر ومتى. لا يُعدَّل السجل ولا يُحذف ما بقي المكتب.</p>', B('log', 'اعرض', 'g s')) : '') +
      (S.uid === S.oid && !DEMO ? sec('إغلاق المكتب', '<p>يحذف كل البيانات وبوابات العملاء نهائيًا. نزّل نسخة قبل ذلك.</p>' + B('wipe', 'أغلق المكتب واحذف بياناته', 'r s')) : '') + '</div>';
  };

  // ---- بوابة العميل: نسخة منفصلة مما اختاره المكتب، معمّاة بمفتاح الرابط ----
  function snap(c) {
    var fs = FL.pubs(c), need = (c.need || []).map(function (n) { return n.t; }).filter(Boolean);
    return Object.assign({ v: 1, office: S.name, title: c.title, no: c.no || '', court: [c.court, c.circ].filter(Boolean).join('، '), stage: c.status === 'done' ? 'منتهية' : c.stage || '', msgs: c.msgs || [], events: of('event', 'case', c.id).filter(function (e) { return e.kind === 'hearing' || e.pub; }).sort(evd).map(function (e) { return { id: e.id, k: e.kind, t: e.kind === 'act' ? 'إجراء' : EV[e.kind], n: e.kind === 'hearing' ? '' : e.title, d: e.date, h: e.time || '', p: e.place || '', s: e.pub || '', x: !!e.done }; }) }, need.length ? { need: need } : {}, fs.length ? { files: fs } : {}); // need وfiles لا يُكتبان إلا إن وُجدا، فلا يتغير ما نُشر من قبل
  }
  function dirtyShare(c) { return (c.shares || []).some(function (s) { var p = S.portal[s.sid]; return p && p.snap !== JSON.stringify(snap(c)); }); }
  async function pushShare(c, s, create) {
    var j = snap(c), rd = j.events.filter(function (e) { return !e.x && e.k === 'hearing' && e.d >= today(); }).map(function (e) { return e.d; }).slice(0, 60);
    if (DEMO) { S.portal[s.sid] = Object.assign(S.portal[s.sid] || {}, { snap: JSON.stringify(j) }); return; }
    var g = await FL.grant(s, j.files || []), o = { d: await DW.enc(await DW.aes(DW.un64(s.key)), j, 'portal/' + s.sid), rd: rd, on: S.off.pub || '', nt: fb.now(), by: S.uid }, r = fb.db.collection('portal').doc(s.sid);
    await (create ? r.set(Object.assign({ oid: S.oid, email: s.email, at: fb.now() }, o)) : r.update(o)); await g.after();
  }
  function wa(p, t) { p = U.lat(p).replace(/\D/g, '').replace(/^00/, ''); if (/^05\d{8}$/.test(p)) p = '966' + p.slice(1); else if (/^5\d{8}$/.test(p)) p = '966' + p; return 'https://wa.me/' + p + '?text=' + encodeURIComponent(t); }
  function showLink(c, s) {
    var u = location.origin + '/client#' + s.sid + '.' + s.key.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), cl = get(c.client) || {};
    copyLink(dlg('رابط العميل', '<p>سلّم هذا الرابط لعميلك وحده. لا تُفتح الصفحة إلا بالرابط وبالدخول بالبريد <b dir="ltr">' + esc(s.email) + '</b> معًا.</p><div class="cd" style="font-size:13px">' + esc(u) + '</div><div class="ac"><button type="button" class="b" data-cp>انسخ الرابط</button>' + (cl.phone ? '<a class="b g" target="_blank" rel="noopener noreferrer" href="' + esc(wa(cl.phone, 'السلام عليكم ' + cl.name + '،\nيمكنك متابعة مواعيد قضيتك ومستجداتها من هذا الرابط الخاص بك، بالدخول بالبريد ' + s.email + ':\n' + u + '\n' + S.name)) + '">جهّز رسالة واتساب</a>' : '') + '</div>', 'sm'), u);
  }

  // ---- الطباعة وWord ----
  function print(html) { document.getElementById('pr').innerHTML = '<div class="lh"><b>' + esc(S.name) + '</b>' + esc(S.head).replace(/\n/g, '<br>') + '</div>' + html; setTimeout(function () { window.print(); }, 60); }
  function lawBlocks(a) { return !(a || []).length ? [] : [{ k: 'h1', r: [{ t: 'المراجع النظامية' }] }].concat(a.map(function (l) { return { k: 'li', r: [{ t: l.t || l.u, a: url(l.u) ? new URL(l.u, location.origin).href : '' }] }; })); }
  function caseBlocks(c) {
    var b = [{ k: 'title', r: [{ t: c.title }] }], ev = of('event', 'case', c.id).sort(evd); function put(k, t) { b.push({ k: k, r: [{ t: t }] }); }
    [['العميل', lab(c.client)], ['صفته', c.side], ['الخصوم', (c.opp || []).map(function (o) { return o.n; }).join('، ')], ['رقم القضية', c.no], ['المحكمة', [c.court, c.circ].filter(Boolean).join('، ')], ['المرحلة', c.stage], ['المحامي المسؤول', who(c.lead)], ['قيمة المطالبة', c.value ? mon(c.value) : ''], ['رقم طلب التنفيذ', c.exno], ['المطلوب تنفيذه', c.examt ? mon(c.examt) : ''], ['المحصَّل', (c.excol || []).length ? mon(sum(c.excol, amt)) : ''], ['الإجراء التالي', c.next]].forEach(function (x) { if (x[1]) b.push({ k: 'p', r: [{ t: x[0] + ': ', b: 1 }, { t: x[1] }] }); });
    if (c.facts) { put('h1', 'الوقائع والطلبات'); put('p', c.facts); } if (c.judg) { put('h1', 'الحكم'); put('p', c.judg); }
    if (ev.length) { put('h1', 'الجلسات والمواعيد'); ev.forEach(function (e) { b.push({ k: 'li', r: [{ t: fmt(e.date) + ' الموافق ' + hij(e.date) + ': ', b: 1 }, { t: EV[e.kind] + '، ' + e.title + (e.res ? '. ' + e.res : '') }] }); }); }
    return b.concat(lawBlocks(c.laws));
  }

  // ---- التصدير والاستيراد ----
  function cell(v) { v = String(v == null ? '' : v); if (/^[=+\-@\t\r]/.test(v) && !/^-?\d+(\.\d+)?$/.test(v)) v = "'" + v; return '"' + v.replace(/"/g, '""') + '"'; } // الفاصلة العليا تمنع تنفيذ الخلية معادلةً في Excel
  function csv(t, rows) { var F = DT[t].f; return '\ufeff' + [F.map(function (f) { return cell(f.l); }).join(',')].concat(rows.map(function (r) { return F.map(function (f) { var v = r[f.k]; return cell(f.t === 'ref' ? lab(v) : f.t === 'mem' ? who(v) : f.t === 'chk' ? (v ? 'نعم' : 'لا') : f.t === 'sel' && !Array.isArray(f.o) ? f.o[v] || '' : f.t === 'rows' ? (v || []).map(function (x) { return vals(x).filter(Boolean).join(' - '); }).join('؛ ') : v); }).join(','); })).join('\r\n'); }
  function pick(accept) { return new Promise(function (ok) { var i = document.createElement('input'); i.type = 'file'; i.accept = accept; i.id = 'fpick'; i.hidden = true; i.onchange = function () { i.remove(); ok(i.files[0] || null); }; var o = document.getElementById('fpick'); if (o) o.remove(); document.body.appendChild(i); i.click(); }); }
  async function backup(b) {
    if (DEMO) return toast('النسخ الاحتياطي متاح في مكتبك الفعلي.');
    var nf = vals(S.recs).reduce(function (n, r) { return n + (r.files || []).length; }, 0), wf = nf > 0 && await ask('نسخة احتياطية', '<p>في المكتب ' + nf + ' ملفًا مرفوعًا. هل تشملها النسخة؟ يكبر حجمها ويطول تجهيزها.</p>', 'نعم، مع الملفات', 0, '', 'السجلات فقط'); if (wf === null) return;
    var me = (await P('members').doc(S.uid).get()).data(), own = S.uid === S.oid ? me : (await P('members').doc(S.oid).get()).data() || {}, o = { fmt: 'office-backup-1', oid: S.oid, at: new Date().toISOString(), k: me.k, ku: S.uid, rk: own.rk || '', recs: [], fin: [] };
    for (var c of ['recs', 'fin']) (await P(c).get()).forEach(function (d) { var x = d.data(); o[c].push({ id: d.id, t: x.t, d: x.d, del: x.del }); });
    if (wf) { b.disabled = true; var z = await FL.raw(function (i, n) { b.textContent = 'تُجهّز الملفات ' + Math.round(i / n * 100) + '%'; }); download('office-backup-' + today() + '.zip', DF.zip([['backup.json', new TextEncoder().encode(JSON.stringify(o))]].concat(z)), 'application/zip'); }
    else download('office-backup-' + today() + '.json', JSON.stringify(o));
    localStorage.setItem('of_bk_' + S.oid, Date.now()); log('export', 'backup', '', o.recs.length + o.fin.length); toast('نُزّلت النسخة'); draw();
  }
  async function restore() {
    var f = await pick('.json,.zip,application/json,application/zip'), o, z = {}; if (!f) return; try { if (/\.zip$/i.test(f.name)) { z = DF.unzip(await f.arrayBuffer()); o = JSON.parse(new TextDecoder().decode(z['backup.json'])); } else o = JSON.parse(await f.text()); if (o.fmt !== 'office-backup-1') throw 0; } catch (e) { return toast('هذا الملف ليس نسخة احتياطية من البرنامج.'); }
    var d = dlg('استعادة نسخة', '<form class="f"><p class="w">نسخة ' + esc(fmt(String(o.at).slice(0, 10))) + '، وفيها ' + (o.recs.length + o.fin.length) + ' سجلًا. يُضاف ما ليس موجودًا الآن، ولا يُستبدل القائم. وتعود المسودات المعتمدة مسودات تحتاج إلى اعتماد.</p><label class="w">عبارة سرك وقت تنزيلها، أو رمز الاسترداد<input type="password" name="p" required autocomplete="off"></label><div class="ac w"><p class="er" role="alert"></p><button class="b">استعد</button></div></form>', 'sm');
    onForm(d, async function (e) {
      var p = e.p.value, raw, it = []; try { raw = await DW.unwrap(o.k, p, o.oid + '/k/' + o.ku); } catch (x) { try { raw = await DW.unwrap(o.rk, DW.normCode(p), o.oid + '/rk'); } catch (y) { return 'العبارة أو الرمز غير صحيح لهذه النسخة.'; } }
      var k = await DW.aes(raw), rank = { client: 0, 'case': 1 }, tmp = {};
      for (var c of ['recs', 'fin']) for (var r of o[c]) if (!get(r.id) && DT[r.t]) { var x = await DW.dec(k, r.d, o.oid + '/' + c + '/' + r.id); if (r.t === 'draft') { delete x.apAt; delete x.apBy; } if (r.t === 'case') delete x.shares; it.push({ c: c, id: r.id, t: r.t, d: x, del: r.del }); }
      it.sort(function (a, b) { return (rank[a.t] == null ? 2 : rank[a.t]) - (rank[b.t] == null ? 2 : rank[b.t]); });
      it.forEach(function (i) { if (i.c === 'recs') { S.recs[i.id] = tmp[i.id] = Object.assign({ id: i.id, t: i.t }, i.d); } }); // ليُحسب التقييد من العميل والقضية المستعادين
      try { if (it.length) await write(it, 'import'); } catch (x) { Object.keys(tmp).forEach(function (id) { if (S.recs[id] === tmp[id]) delete S.recs[id]; }); throw x; }
      var dc = vals(S.recs).filter(function (r) { return r.t === 'doc' && (r.files || []).length; }); if (Object.keys(z).length > 1) for (var q of dc) await FL.putRaw(z, q.files, restricted('doc', q));
      d.close(); toast('استُعيد ' + it.length + ' سجلًا');
    });
  }

  // ---- الأوامر (data-a) ----
  var NOREC = ['kick', 'uninv'];
  function run(a, b) { if (!A[a] || (b.dataset.id && NOREC.indexOf(a) < 0 && !get(b.dataset.id))) return; Promise.resolve(A[a](b)).catch(function (x) { toast(errT(x)); draw(); }); }
  var A = {
    menu: function () { var o = root.querySelector('.of').classList.toggle('mo'); root.querySelector('.bn [data-a=menu]').setAttribute('aria-expanded', o); },
    hidetour: function () { localStorage.setItem('of_tour_' + S.oid, 1); paint(); },
    go: function (b) { go(b.dataset.v); }, 'new': function (b) { edit(b.dataset.t, null, b.dataset.i ? JSON.parse(b.dataset.i) : null); },
    open: function (b) { var r = get(b.dataset.id); if (r.t === 'case' || r.t === 'client') go(r.t, r.id); else if (r.t === 'draft') draftView(r); else edit(r.t, r.id); }, edit: function (b) { var r = get(b.dataset.id); edit(r.t, r.id); },
    trash: async function (b) {
      var r = get(b.dataset.id), k = vals(S.recs).concat(vals(S.fin)).filter(function (x) { return !x.del && ((r.t === 'case' && x['case'] === r.id) || (r.t === 'client' && x.client === r.id)); }).length;
      if (!await ask('نقل إلى السلة', '<p>سيُنقل «' + esc(label(r)) + '» إلى السلة، ويستطيع مدير المكتب استرجاعه.' + (k ? ' ويبقى ما يرتبط به كما هو (' + k + ').' : '') + '</p>' + ((r.shares || []).length ? '<p class="nt">هذه القضية منشورة لعميل. أوقف وصوله أولًا إن لم ترد بقاءها ظاهرة له.</p>' : ''), 'انقله', 1)) return;
      await save(r.t, r.id, strip(r), { del: true, st: r.st, act: 'trash' }); if (S.arg === r.id) go(r.t === 'case' ? 'cases' : 'clients');
    },
    back: async function (b) { var r = get(b.dataset.id); await save(r.t, r.id, strip(r), { st: r.st === 'ok' ? 'draft' : r.st, act: 'restore' }); toast('استُرجع'); },
    purge: async function (b) {
      var r = get(b.dataset.id), f = r.coll === 'fin' && r.date && days(r.date) > -5 * 366; if ((r.shares || []).length) return toast('أوقف وصول العميل إلى القضية قبل حذفها نهائيًا.');
      if (!await ask('حذف نهائي', '<p>يُحذف «' + esc(label(r)) + '» نهائيًا ولا يمكن استرجاعه.</p>' + (f ? '<p class="nt e">لم تمض خمس سنوات على هذا القيد المالي. راجع مدة الاحتفاظ في المادة (43) من قواعد السلوك المهني للمحامين.</p>' : ''), 'احذف نهائيًا', 1)) return;
      if (DEMO) { delete S[r.coll][r.id]; return draw(); } await P(r.coll).doc(r.id).delete(); log('purge', r.t, r.id); if ((r.files || []).length) await FL.toss(r.files);
    },
    tick: async function (b) {
      var r = get(b.dataset.id), o = strip(r), n = o.rep && !r.done && r.due; o.done = !r.done; if (!n) return void await save('task', r.id, o);
      var d = window.OFL.nextRep(r.due, o.rep), nx = Object.assign(strip(r), { due: d, done: false }); delete o.rep; await write([{ c: 'recs', id: r.id, t: 'task', d: o, old: r }, { c: 'recs', id: DW.id(), t: 'task', d: nx, act: 'create' }], 'update'); toast('أُنجزت، والتالية ' + fmt(d));
    },
    mon: function (b) { var y = +S.cal.slice(0, 4), m = +S.cal.slice(5) - 1 + +b.dataset.n; S.cal = iso(new Date(y, m, 1, 12)).slice(0, 7); paint(); },
    clock: function () { var r = +sessionStorage.getItem('of_t') || 0; if (!r) { sessionStorage.setItem('of_t', Date.now()); toast('بدأ العداد'); } else { sessionStorage.removeItem('of_t'); edit('time', null, { min: Math.max(1, Math.round((Date.now() - r) / 60000)) }); } paint(); },
    ics: function (b) { var id = b.dataset.id, a = all('event').filter(function (e) { return !e.done && days(e.date) >= 0 && (!id || e['case'] === id); }); if (!a.length) return toast('لا توجد مواعيد قادمة.'); download('hearings.ics', U.ics(a.map(function (e) { return { id: e.id, n: EV[e.kind] + ': ' + e.title, d: e.date, h: e.time, p: e.place }; })), 'text/calendar'); },
    backup: backup, restore: restore, tplc: function (b) { download('template-' + b.dataset.t + '.csv', csv(b.dataset.t, []), 'text/csv'); },
    csv: async function () { if (!await ask('تنزيل الجداول', '<p>الملفات غير معمّاة، فاحفظها في مكان آمن. وقد يطلب المتصفح إذنك بتنزيل عدة ملفات.</p>', 'نزّلها')) return; Object.keys(DT).filter(function (t) { return all(t).length; }).forEach(function (t, i) { var x = csv(t, all(t)); setTimeout(function () { download('office-' + t + '-' + today() + '.csv', x, 'text/csv'); }, i * 350); }); log('export', 'csv'); },
    json: async function () { if (!await ask('تصدير كامل', '<p>الملف غير معمّى وفيه كل سجلات المكتب، فاحفظه في مكان آمن. والملفات المرفوعة تُنزَّل وحدها من «الملفات» في الإعدادات.</p>', 'صدّره')) return; var o = {}; Object.keys(DT).forEach(function (t) { o[t] = vals(S[DT[t].c]).filter(function (r) { return r.t === t; }).map(function (r) { var x = strip(r); delete x.shares; if (x.files) x.files = x.files.map(function (f) { return { name: f.n, size: f.s }; }); return Object.assign({ id: r.id, trashed: r.del }, r.st ? { status: r.st } : {}, x); }); }); download('office-export-' + today() + '.json', JSON.stringify({ office: S.name, at: new Date().toISOString(), members: S.mem, data: o }, null, 1)); log('export', 'json'); },
    word: function (b) { var c = get(b.dataset.id); ALDOCX.save(c.title, caseBlocks(c)); log('export', 'case', c.id); }, print: function (b) { print(ALDOCX.html(caseBlocks(get(b.dataset.id)))); },
    rcpt: function (b) {
      var p = get(b.dataset.id); print('<h1>سند قبض</h1><table>' + [['رقم السند', esc(p.ref)], ['التاريخ', dual(p.date)], ['استلمنا من', esc(lab(p.client))], ['المبلغ', mon(p.a)], ['طريقة الدفع', esc(p.how)], ['وذلك عن', esc(p.notes || (p.fee ? lab(p.fee) : 'أتعاب'))]].filter(function (x) { return x[1]; }).map(function (x) { return '<tr><th>' + x[0] + '</th><td>' + x[1] + '</td></tr>'; }).join('') + '</table><div class="sg"><span>المستلم: ....................</span><span>الختم والتوقيع: ....................</span></div><p class="fo">هذا السند إثبات قبض داخلي، وليس فاتورة ضريبية.</p>');
    },
    stmt: function (b) {
      var c = get(b.dataset.id), x = bal(c.id), r = 0, rows = of('fee', 'client', c.id).map(function (f) { return [f.date, f.title, f.total, 0]; }).concat(of('exp', 'client', c.id).filter(function (e) { return e.rb; }).map(function (e) { return [e.date, 'مصروف: ' + e.title, e.a, 0]; }), of('pay', 'client', c.id).map(function (p) { return [p.date, 'دفعة ' + (p.ref || ''), 0, p.a]; })).sort(function (p, q) { return (p[0] || '').localeCompare(q[0] || ''); });
      print('<h1>كشف حساب</h1><p>العميل: <b>' + esc(c.name) + '</b><br>حتى ' + esc(fmt(today())) + '</p><table><thead><tr><th>التاريخ</th><th>البيان</th><th>عليه</th><th>له</th><th>الرصيد</th></tr></thead><tbody>' + rows.map(function (q) { r = add(r, q[2], -q[3]); return '<tr><td>' + esc(fmt(q[0])) + '</td><td>' + esc(q[1]) + '</td><td>' + (q[2] ? mon(q[2]) : '') + '</td><td>' + (q[3] ? mon(q[3]) : '') + '</td><td>' + mon(r) + '</td></tr>'; }).join('') + '</tbody><tfoot><tr><td colspan="4">الباقي</td><td>' + mon(x.left) + '</td></tr></tfoot></table>' + (x.trust ? '<p>أمانات للعميل لدينا: ' + mon(x.trust) + '</p>' : '') + '<p class="fo">كشف داخلي بين المكتب وعميله، وليس فاتورة ضريبية.</p>');
    },
    wa: function (b) {
      var c = get(b.dataset.id), k = get(c.client), e = of('event', 'case', c.id).filter(function (x) { return !x.done && x.kind === 'hearing' && days(x.date) >= 0; }).sort(evd)[0]; if (!e) return toast('لا توجد جلسة قادمة في هذه القضية.');
      window.open(wa(k.phone, 'السلام عليكم ' + k.name + '،\nنذكّرك بجلسة قضيتك «' + c.title + '» يوم ' + fmt(e.date, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) + ' الموافق ' + hij(e.date) + (e.time ? '، الساعة ' + e.time : '') + (e.place ? '.\n' + e.place : '') + '\n' + S.name), '_blank', 'noopener,noreferrer');
    },
    share: function (b) {
      var c = get(b.dataset.id), k = get(c.client) || {}, d = dlg('إضافة العميل إلى البوابة', '<form class="f"><p class="w">يرى العميل عنوان القضية ورقمها ومحكمتها ومرحلتها ومواعيد جلساتها، وما تكتبه في خانة «ما يظهر للعميل» والرسائل. ولا يرى ما تم داخليًا ولا المهام ولا الحسابات.</p><label class="w">بريد العميل<input type="email" name="e" required dir="ltr" value="' + esc(k.email) + '"></label><div class="ac w"><p class="er" role="alert"></p><button class="b">أضف وأنشئ الرابط</button></div></form>', 'sm');
      onForm(d, async function (e) {
        var em = e.e.value.trim().toLowerCase(), s = { sid: DW.id(), key: DW.b64(DW.rnd(32)), email: em }, n = Object.assign({}, c, { shares: (c.shares || []).concat(s) }); if ((c.shares || []).some(function (x) { return x.email === em; })) return 'هذا البريد مضاف إلى القضية.';
        await pushShare(n, s, true); await save('case', c.id, strip(n), { act: 'share' }); d.close(); draw(); showLink(c, s);
      });
    },
    slink: function (b) { var c = get(b.dataset.id); showLink(c, c.shares.filter(function (s) { return s.sid === b.dataset.s; })[0]); },
    unshare: async function (b) { var c = get(b.dataset.id), sid = b.dataset.s, o = strip(c); if (!await ask('إيقاف وصول العميل', '<p>لن يستطيع العميل فتح ملخص القضية ولا ملفاتها بعد الآن. تُحفظ المراسلة معه نصًا في سجل إجراءات القضية، وتُحذف الملفات التي أرسلها ولم تحفظها في المستندات.</p>', 'أوقفه', 1)) return; var s0 = c.shares.filter(function (s) { return s.sid === sid; })[0]; await FL.archive(c, s0); if (!DEMO) await fb.db.collection('portal').doc(sid).delete(); o.shares = c.shares.filter(function (s) { return s.sid !== sid; }); await save('case', c.id, o, { act: 'unshare' }); },
    publish: function (b) {
      var c = get(b.dataset.id), d = dlg('ما سيراه العميل', '<form class="f"><label class="w">رسالة جديدة إلى العميل<textarea name="m" maxlength="3000" placeholder="اختياري: مستجد أو مستند مطلوب"></textarea></label><div class="w"><h3>المعاينة</h3>' + U.clientHtml(snap(c)) + '</div><div class="ac w"><p class="er" role="alert"></p><button class="b">انشر للعميل</button></div></form>');
      onForm(d, async function (e) { var m = e.m.value.trim(), n = c; if (m) { n = Object.assign({}, c, { msgs: [{ d: today(), t: m }].concat(c.msgs || []).slice(0, 50) }); await save('case', c.id, strip(n)); } for (var s of c.shares) await pushShare(n, s); d.close(); toast('نُشر للعميل'); draw(); });
    },
    log: async function () {
      if (DEMO) return toast('سجل العمليات متاح في مكتبك الفعلي.'); var q = await P('log').orderBy('at', 'desc').limit(300).get(), N = { create: 'أضاف', update: 'عدّل', trash: 'نقل إلى السلة', restore: 'استرجع', purge: 'حذف نهائيًا', 'import': 'كتب دفعة', 'export': 'صدّر', open: 'فتح المكتب', invite: 'دعا عضوًا', member: 'غيّر الأعضاء', approve: 'اعتمد', share: 'أضاف عميلًا إلى البوابة', unshare: 'أوقف بوابة عميل' };
      dlg('سجل العمليات، آخر 300', table(['من', 'العملية', 'السجل', 'الوقت'], q.docs.map(function (x) { var l = x.data(), r = get(l.rec); return [esc(who(l.uid)), N[l.act] || '', esc(l.rec ? (DT[l.t] ? DT[l.t].n + ': ' : '') + (r ? label(r) : 'سجل محذوف') : l.n && l.act !== 'open' ? l.n + ' سجلًا' : ''), l.at ? esc(l.at.toDate().toLocaleString('ar-SA-u-ca-gregory-nu-latn', { dateStyle: 'medium', timeStyle: 'short' })) : '']; })));
    },
    invite: function () {
      if (DEMO) return toast('الدعوات متاحة في مكتبك الفعلي.'); if (S.off.uids.length + S.inv.length >= S.off.seats) return toast('بلغت عدد المستخدمين في اشتراكك.');
      var d = dlg('دعوة عضو', '<form class="f"><label class="w">بريد العضو<input type="email" name="e" required dir="ltr"></label><label class="w">الدور<select name="r">' + opts(ROLE, 'lawyer') + '</select></label><div class="ac w"><p class="er" role="alert"></p><button class="b">أنشئ الدعوة</button></div></form>', 'sm');
      onForm(d, async function (e) {
        var em = e.e.value.trim().toLowerCase(), id = DW.id(), code = DW.normCode(DW.code()), u = location.origin + '/office#join=' + S.oid + '.' + id + '.' + code;
        await P('invites').doc(id).set({ email: em, role: e.r.value, k: await DW.wrap(S.raw, code, S.oid + '/i/' + id), exp: new Date(now() + 7 * 864e5), at: fb.now() }); log('invite'); d.close();
        copyLink(dlg('رابط الدعوة', '<p>أرسل هذا الرابط إلى العضو بنفسك، ففيه مفتاح الدخول ولن يظهر مرة أخرى. يعمل سبعة أيام ولمرة واحدة، ولا يُفتح إلا بالدخول بالبريد <b dir="ltr">' + esc(em) + '</b>.</p><div class="cd" style="font-size:13px">' + esc(u) + '</div><div class="ac"><button type="button" class="b" data-cp>انسخ الرابط</button></div>', 'sm'), u);
      });
    },
    uninv: function (b) { return P('invites').doc(b.dataset.id).delete(); },
    kick: async function (b) { var u = b.dataset.id, o = out(u); if (!await ask('إزالة عضو', '<p>لن يستطيع ' + esc(who(u)) + ' الوصول إلى بيانات المكتب بعد الآن، وتبقى السجلات التي كتبها. ولا تمنع الإزالة بقاء ما نسخه أو صدّره من قبل.</p>', 'أزله', 1)) return; await ofc().update(o); await P('members').doc(u).delete(); log('member'); toast('أُزيل'); },
    leave: async function () { if (!await ask('مغادرة المكتب', '<p>لن تستطيع الوصول إلى بيانات المكتب إلا بدعوة جديدة.</p>', 'غادر', 1)) return; var r = ofc(), m = P('members').doc(S.uid), o = out(S.uid); delete o['sup.' + S.uid]; await log('member'); await m.delete(); await r.update(o); unfeed(); relock(); },
    pass: function () {
      if (DEMO) return toast('متاح في مكتبك الفعلي.'); var d = dlg('عبارة سر جديدة', '<form class="au" style="margin:0;padding:0">' + PH + '<div class="ac"><p class="er" role="alert"></p><button class="b">حفظ</button></div></form>', 'sm');
      onForm(d, async function (e) { var m = okPass(e); if (m) return m; await P('members').doc(S.uid).update({ k: await DW.wrap(S.raw, e.p.value, S.oid + '/k/' + S.uid) }); d.close(); toast('غُيّرت عبارة السر'); });
    },
    recov: async function () { if (DEMO) return toast('متاح في مكتبك الفعلي.'); if (!await ask('رمز استرداد جديد', '<p>يبطل الرمز القديم فور إنشاء الجديد.</p>', 'أنشئ')) return; var c = DW.code(); await P('members').doc(S.uid).update({ rk: await DW.wrap(S.raw, DW.normCode(c), S.oid + '/rk') }); showCode(c); },
    terms: function () { return ofc().update({ terms: CFG.terms }); }, lock: function () { if (DEMO) location.href = '/law-office'; else relock(); },
    wipe: async function () {
      if (!await ask('إغلاق المكتب', '<p class="nt e">تُحذف كل بيانات المكتب وبوابات عملائه نهائيًا، ولا يستطيع أحد استعادتها إلا من نسخة نزّلتها. وتوجب المادة (43) من قواعد السلوك المهني الاحتفاظ بمستندات التعاملات المالية خمس سنوات على الأقل.</p>', 'أغلق واحذف نهائيًا', 1, S.name)) return;
      var oid = S.oid; if (!S.off.closing) await ofc().update({ closing: fb.now() }); unfeed(); lock(); wipeAll(oid);
    }
  };
  function out(u) { var o = {}; o['roles.' + u] = fb.F.FieldValue.delete(); o.uids = fb.F.FieldValue.arrayRemove(u); if ((S.off.sup || {})[u]) o['sup.' + u] = fb.F.FieldValue.delete(); return o; }
  async function wipeAll(oid) {
    var c = card('<h1>جارٍ حذف بيانات المكتب</h1><p>لا تغلق الصفحة حتى ينتهي الحذف.</p><p class="er" role="alert"></p>'), o = fb.db.collection('offices').doc(oid), s, bt;
    try {
      s = await fb.db.collection('portal').where('oid', '==', oid).get(); for (var p of s.docs) { var q = await p.ref.collection('msgs').get(); for (var m of q.docs) await m.ref.delete(); await p.ref.delete(); }
      await FL.wipe(oid);
      for (var n of ['recs', 'fin', 'invites', 'log', 'members']) do { s = await o.collection(n).limit(200).get(); bt = fb.db.batch(); s.forEach(function (d) { bt.delete(d.ref); }); if (s.size) await bt.commit(); } while (s.size === 200);
      await o.delete(); card('<h1>أُغلق المكتب</h1><p>حُذفت بياناته وبوابات عملائه.</p><div class="ac"><a class="b" href="/">العودة إلى الموقع</a></div>');
    } catch (e) { c.querySelector('.er').textContent = 'توقف الحذف قبل أن يكتمل. أعد تحميل الصفحة لإكماله.'; }
  }
  function watchInv() { if (isA()) S.subs.push(P('invites').onSnapshot(function (q) { S.inv = q.docs.map(function (d) { return Object.assign({ id: d.id }, d.data()); }).filter(function (i) { return ms(i.exp) > now(); }); draw(); }, function () {})); }

  document.addEventListener('click', function (e) { var b = e.target.closest && e.target.closest('[data-a]'); if (b && !b.disabled) run(b.dataset.a, b); });
  root.addEventListener('input', function (e) { if (e.target.hasAttribute('data-q')) { S.q = e.target.value; draw(); } });
  root.addEventListener('change', async function (e) {
    var t = e.target, d = t.dataset, o = {};
    try {
      if (d.f) { S.f[d.f] = t.value; paint(); }
      else if (d.role) { o['roles.' + d.role] = t.value; await ofc().update(o); log('member'); toast('غُيّر الدور'); }
      else if (d.sup) { o['sup.' + d.sup] = t.value || fb.F.FieldValue.delete(); await ofc().update(o); toast('حُفظ'); }
      else if (t.hasAttribute('data-off')) await offline(t.checked);
      else if (t.hasAttribute('data-lock')) { lockMin = +t.value; localStorage.setItem('of_lock', lockMin); touch(); }
    } catch (x) { toast(errT(x)); draw(); }
  });
  root.addEventListener('submit', async function (e) {
    if (e.target.dataset.form !== 'office') return; e.preventDefault(); var f = e.target.elements, b = e.target.querySelector('.b'), was = !!S.off.rem, on = f.rem.checked, n = { name: f.name.value.trim(), head: f.head.value.trim() }; b.focus(); b.disabled = true;
    try {
      if (DEMO) { S.name = n.name; S.head = n.head; } else await ofc().update({ n: await DW.enc(S.key, n, S.oid + '/n'), pub: f.pub.value.trim(), rem: on });
      if (was !== on) { // إعادة كتابة المواعيد القادمة بتاريخ التذكير أو دونه
        S.off.rem = on; var it = vals(S.recs).filter(function (r) { return !r.del && !r.done && ((r.t === 'event' && r.date >= today()) || (r.t === 'task' && r.due >= today())); }).map(function (r) { return { c: 'recs', id: r.id, t: r.t, d: strip(r), old: r }; }); if (it.length) await write(it, 'import');
      }
      toast('حُفظ'); e.target.dataset.form = ''; draw();
    } catch (x) { b.disabled = false; toast(errT(x)); }
  });

  // ---- الفتح والقفل ----
  function touch() { clearTimeout(idle); if (S.ready && !DEMO) idle = setTimeout(relock, lockMin * 60000); }
  ['pointerdown', 'keydown'].forEach(function (n) { document.addEventListener(n, touch, true); });
  // السجلات تصل من الخادم مرة واحدة لكل فتح للصفحة. فإذا قُفلت بقي في الذاكرة نصها المعمّى وحده ومتابعته، ومُحي المفتاح وما فُك،
  // فلا يُعاد تنزيلها عند إدخال عبارة السر. وكل قراءة من الخادم محسوبة على حد القاعدة اليومي.
  var feeds = {}, bkAt = {};
  function feed(k, q, on, err) {
    var f = feeds[k]; if (f) { f.on = on; f.err = err; if (f.m) on(Object.keys(f.m).map(function (id) { return { id: id, x: f.m[id] }; })); return 0; }
    f = feeds[k] = { on: on, err: err };
    f.un = q.onSnapshot(function (s) {
      var m = f.m = f.m || {}, a = s.docChanges().map(function (c) { var id = c.doc.id; if (c.type === 'removed') { delete m[id]; return { id: id }; } m[id] = c.doc.data({ serverTimestamps: 'estimate' }); return { id: id, x: m[id] }; });
      if (f.on) f.on(a);
    }, function (e) { delete feeds[k]; if (f.err) f.err(e); });
  }
  function unfeed() { Object.keys(feeds).forEach(function (k) { feeds[k].un(); }); feeds = {}; bkAt = {}; }
  function lock() { Object.keys(feeds).forEach(function (k) { feeds[k].on = feeds[k].err = null; }); S.subs.forEach(function (f) { f(); }); clearTimeout(idle); clearTimeout(timer); S = fresh(); [].forEach.call(document.querySelectorAll('dialog'), function (d) { d.close(); d.remove(); }); document.getElementById('pr').innerHTML = ''; root.innerHTML = ''; }
  function relock() { lock(); start(fb.auth.currentUser); }
  function card(h) { root.innerHTML = '<div class="au"><a class="br0" href="/law-office">' + esc(CFG.name) + '</a><div class="c">' + h + '</div></div>'; return root.querySelector('.c'); }
  var PH = '<label>عبارة السر<input type="password" name="p" required minlength="12" autocomplete="new-password"></label><label>أعد كتابتها<input type="password" name="q" required autocomplete="new-password"></label><p class="em">اثنا عشر حرفًا أو أكثر، والأفضل أربع كلمات ما لها علاقة ببعض. تفتح بها بيانات المكتب، وما توصلنا وما نقدر نرجّعها لك.</p>';
  var END = '<div class="ac"><p class="er" role="alert"></p>';
  function okPass(f) { var p = f.p.value; return p.length < 12 ? 'العبارة أقصر من 12 حرفًا.' : new Set(p).size < 6 ? 'العبارة سهل تخمينها، نوّع حروفها.' : p !== f.q.value ? 'العبارتين مو متطابقة.' : ''; }
  function showCode(c) {
    return new Promise(function (ok) {
      var d = dlg('رمز الاسترداد', '<p>احفظ هذا الرمز برّا الجهاز، مثلًا مطبوع في خزنة المكتب. إذا نسيت عبارة السر فهو طريقك الوحيد للبيانات، وما راح يطلع لك مرة ثانية.</p><div class="cd">' + c + '</div><div class="ac"><button type="button" class="b g" data-dl>نزّله ملفًا</button></div><label class="ck" style="margin-top:14px"><input type="checkbox" data-s><span>حفظتُ الرمز في مكان آمن</span></label><div class="ac"><button type="button" class="b" data-ok disabled>متابعة</button></div>', 'sm');
      d.querySelector('[data-x]').remove(); d.addEventListener('cancel', function (e) { e.preventDefault(); }); d.addEventListener('close', function () { ok(); });
      d.querySelector('[data-dl]').onclick = function () { download('recovery-code.txt', CFG.name + '\r\nرمز الاسترداد: ' + c + '\r\n' + today(), 'text/plain'); };
      d.querySelector('[data-s]').onchange = function () { d.querySelector('[data-ok]').disabled = !this.checked; }; d.querySelector('[data-ok]').onclick = function () { d.close(); };
    });
  }

  // القراءة دون إنترنت: اختيار لكل جهاز. يُحفظ عليه النص المعمّى وصفحة البرنامج، وتُفتح بعبارة السر. ويُمحى ذلك كله عند إيقافها أو الخروج أو انتهاء العضوية
  async function offline(v) {
    var w = navigator.serviceWorker && await Promise.race([navigator.serviceWorker.ready.then(function (r) { return r.active; }), new Promise(function (r) { setTimeout(r, 5000); })]); if (v && !w) { toast('هذا المتصفح لا يدعم القراءة دون إنترنت.'); return draw(); } if (w) w.postMessage({ office: v ? 1 : 0 });
    if (v) localStorage.setItem('of_off', 1); else { localStorage.removeItem('of_off'); unfeed(); S.subs.forEach(function (f) { f(); }); try { await fb.db.terminate(); await fb.db.clearPersistence(); } catch (e) {} } location.reload();
  }
  async function start(u) {
    if (!u) {
      if (localStorage.getItem('of_off')) return offline(0);
      if (sessionStorage.getItem('of_join')) return void card('<h1>انضم إلى مكتبك</h1><p>سجّل دخولك بالبريد اللي وصلته الدعوة.</p><div class="ac"><a class="b" href="/account?next=/office">تسجيل الدخول</a></div>');
      card('<h1>ابدأ تجربة ' + CFG.hours + ' ساعة</h1><p>حيّاك الله. البرنامج كامل بين يديك، حتى ' + CFG.seats + ' مستخدمين، وبدون بيانات دفع ولا خصم تلقائي.</p><ol class="stp"><li><b>أنشئ حسابك</b><span>بحساب Google، أو ببريدك وكلمة مرور.</span></li><li><b>سمّ مكتبك واختر عبارة السر</b><span>تتعمّى بها بياناتك في متصفحك، وما توصلنا.</span></li><li><b>أضف أول قضية</b><span>أو جيب عملاءك وقضاياك من ملف Excel.</span></li></ol><div class="ac"><a class="b" href="/account?next=/office&amp;new=1">أنشئ حسابك وابدأ</a><a class="b g" href="/office?demo=1">شوفه ببيانات افتراضية</a></div><p class="em sg">عندك حساب أو مكتب من قبل؟ <a href="/account?next=/office">تسجيل الدخول</a></p>'); return;
    }
    if (!u.emailVerified) {
      var v = card('<h1>أكّد بريدك أول</h1><p>أرسلنا لك رسالة التأكيد على <b dir="ltr">' + esc(u.email) + '</b>. افتح الرابط وارجع لنا هنا.</p><div class="ac"><button type="button" class="b" data-l>أكّدتُه</button><button type="button" class="b g" data-r>أعد الإرسال</button></div>');
      v.querySelector('[data-r]').onclick = function () { u.sendEmailVerification().then(function () { toast('أُرسلت الرسالة'); }, function () { toast('ما قدرنا نرسلها الحين. جرّب بعد شوي.'); }); };
      v.querySelector('[data-l]').onclick = function () { u.reload().then(function () { return u.getIdToken(true); }).then(function () { if (u.emailVerified) location.reload(); else toast('لسه ما وصلنا التأكيد.'); }); }; return;
    }
    var j = sessionStorage.getItem('of_join'), q; if (j) return join(u, j.split('.'));
    card('<p>جارٍ التحميل…</p>'); try { q = (await Promise.all([fb.db.collection('offices').where('uids', 'array-contains', u.uid).get(), setClock(u)]))[0]; } catch (e) { card('<h1>ما فيه اتصال</h1><p>شيّك على الإنترنت وحدّث الصفحة.</p>'); return; }
    if (q.empty && q.metadata.fromCache) return void card('<h1>ما فيه اتصال</h1><p>شيّك على الإنترنت وحدّث الصفحة.</p>');
    if (q.empty) { if (localStorage.getItem('of_off')) return offline(0); return create(u); } if (q.size === 1) return unlock(u, q.docs[0]);
    var c = card('<h1>اختر المكتب</h1><p>أنت عضو في أكثر من مكتب.</p><div class="ac">' + q.docs.map(function (d, i) { return '<button type="button" class="b g" data-i="' + i + '">' + (d.id === u.uid ? 'مكتبي' : 'مكتب أنت فيه ' + esc(ROLE[d.data().roles[u.uid]])) + '، منذ ' + esc(fmt(iso(new Date(ms(d.data().at))))) + '</button>'; }).join('') + '</div>');
    c.onclick = function (e) { var b = e.target.closest('[data-i]'); if (b) unlock(u, q.docs[b.dataset.i]); };
  }
  function create(u) {
    var c = card('<h1>أنشئ مكتبك</h1><p>تجربة ' + CFG.hours + ' ساعة تبدأ من إنشاء المكتب، حتى ' + CFG.seats + ' مستخدمين، وبدون بيانات دفع. وتقدر قبلها <a href="/office?demo=1">تشوف البرنامج ببيانات افتراضية</a>، وما تنحسب من المدة.</p><p>وإذا دعاك مكتب تنضم له، افتح رابط الدعوة اللي أرسله لك.</p><form><label>اسم المكتب أو المنشأة<input name="n" required maxlength="120"></label><label>اسمك مثل ما يطلع لزملائك<input name="m" required maxlength="80" value="' + esc(u.displayName) + '"></label>' + PH + '<label class="ck"><input type="checkbox" name="t" required><span>قرأت <a href="/office-terms" target="_blank">شروط البرنامج ومعالجة البيانات</a> وأقبلها عن المكتب</span></label>' + END + '<button class="b">أنشئ المكتب</button><a class="b g" href="/office?demo=1">جرّبه أول</a></div></form>');
    onForm(c, async function (f) {
      var m = okPass(f), raw = DW.rnd(32), key, oid = u.uid, code = DW.code(), o = fb.db.collection('offices').doc(oid), r = {}; if (m) return m; key = await DW.aes(raw); r[oid] = 'admin';
      var od = { uid: oid, n: await DW.enc(key, { name: f.n.value.trim(), head: '' }, oid + '/n'), roles: r, uids: [oid], plan: 'trial', until: new Date(now() + CFG.hours * 36e5), seats: CFG.seats, at: fb.now(), terms: CFG.terms };
      var md = { k: await DW.wrap(raw, f.p.value, oid + '/k/' + oid), n: await DW.enc(key, f.m.value.trim(), oid + '/m/' + oid), rk: await DW.wrap(raw, DW.normCode(code), oid + '/rk'), at: fb.now() };
      // تجربة واحدة لكل حساب: trials/{uid} يُكتب مرة ولا يُحذف. فإن سبق استعمالها أُنشئ المكتب منتهي المدة إلى أن يُفعَّل الاشتراك.
      // والمحاولة الثانية لقواعد Firestore المنشورة قبل إضافة trials، وترفضها القواعد الجديدة.
      var tries = [[1, od.until], [0, od.until], [0, fb.now()]], done = -1;
      for (var q = 0; q < 3 && done < 0; q++) {
        var bt = fb.db.batch(); if (tries[q][0]) bt.set(fb.db.collection('trials').doc(oid), { at: fb.now() });
        bt.set(o, Object.assign({}, od, { until: tries[q][1] })); bt.set(o.collection('members').doc(oid), md);
        try { await bt.commit(); done = q; } catch (x) { if (q === 2 || x.code !== 'permission-denied') throw x; }
      }
      if (done === 2) toast('لم تُفتح تجربة جديدة: سبق استعمالها بهذا الحساب. أُنشئ المكتب، وتُفتح الإضافة بعد الاشتراك.');
      await showCode(code); await enter(u, oid, raw); if (window.alTour) alTour('offices');
    });
  }
  function join(u, j) {
    var c = card('<h1>انضم إلى المكتب</h1><p>تدخل بالبريد <b dir="ltr">' + esc(u.email) + '</b>. اختر عبارة سر خاصة بك لفتح بيانات المكتب.</p><form><label>اسمك مثل ما يطلع لزملائك<input name="m" required maxlength="80" value="' + esc(u.displayName) + '"></label>' + PH + END + '<button class="b">انضم</button><button type="button" class="b g" data-n>إلغاء</button></div></form>');
    c.querySelector('[data-n]').onclick = function () { sessionStorage.removeItem('of_join'); start(u); };
    onForm(c, async function (f) {
      var m = okPass(f), raw, o = fb.db.collection('offices').doc(j[0]), iv = o.collection('invites').doc(j[1]), up = { uids: fb.F.FieldValue.arrayUnion(u.uid), ji: j[1] }, bt = fb.db.batch(); if (m) return m;
      try {
        var d = await iv.get(); if (!d.exists) throw 0; raw = await DW.unwrap(d.data().k, j[2], j[0] + '/i/' + j[1]); var key = await DW.aes(raw); up['roles.' + u.uid] = d.data().role;
        bt.update(o, up); bt.set(o.collection('members').doc(u.uid), { k: await DW.wrap(raw, f.p.value, j[0] + '/k/' + u.uid), n: await DW.enc(key, f.m.value.trim(), j[0] + '/m/' + u.uid), at: fb.now() }); bt.delete(iv); await bt.commit();
      } catch (x) { return x && x.code === 'unavailable' ? errT(x) : 'الدعوة ما تصلح: يمكن انتهت مدتها، أو استُعملت، أو راحت لبريد ثاني، أو اكتمل عدد المستخدمين، أو الرابط ناقص. اطلب دعوة جديدة.'; }
      sessionStorage.removeItem('of_join'); await enter(u, j[0], raw);
    });
  }
  async function unlock(u, od) {
    var oid = od.id, md, c; if (od.data().closing) { c = card('<h1>المكتب قيد الإغلاق</h1><p>' + (oid === u.uid ? 'بدأتَ حذف بيانات المكتب ولم يكتمل.' : 'أغلق مدير المكتب هذا المكتب.') + '</p>' + (oid === u.uid ? '<div class="ac"><button type="button" class="b r" data-w>أكمل الحذف</button></div>' : '')); if (oid === u.uid) c.querySelector('[data-w]').onclick = function () { wipeAll(oid); }; return; }
    try { md = (await od.ref.collection('members').doc(u.uid).get()).data(); } catch (e) {} if (!md) { card('<h1>ما قدرنا نفتح المكتب</h1><p>شيّك على الاتصال وحدّث الصفحة. وإذا تكررت، اطلب من مدير المكتب دعوة جديدة.</p>'); return; }
    c = card('<h1>افتح المكتب</h1><form><input type="text" name="u" autocomplete="username" value="' + esc(u.email) + '" hidden><label>عبارة السر<input type="password" name="p" required autocomplete="current-password"></label>' + END + '<button class="b">افتح</button>' + (md.rk ? '<button type="button" class="l" data-f>نسيت عبارة السر</button>' : '') + '</div>' + (md.rk ? '' : '<p class="em">إذا نسيت عبارة السر، اطلب من مدير المكتب يشيلك ويدعوك من جديد.</p>') + '</form>');
    c.querySelector('input[type=password]').focus();
    onForm(c, async function (f) { var raw; try { raw = await DW.unwrap(md.k, f.p.value, oid + '/k/' + u.uid); } catch (x) { return 'عبارة السر مو صحيحة.'; } await enter(u, oid, raw); });
    var fg = c.querySelector('[data-f]'); if (fg) fg.onclick = function () {
      c.innerHTML = '<h1>ارجع لحسابك في المكتب</h1><form><label>رمز الاسترداد<input name="c" required dir="ltr" autocomplete="off"></label>' + PH + END + '<button class="b">استعد الدخول</button></div></form>';
      onForm(c, async function (f) { var m = okPass(f), raw; if (m) return m; try { raw = await DW.unwrap(md.rk, DW.normCode(f.c.value), oid + '/rk'); } catch (x) { return 'رمز الاسترداد مو صحيح.'; } await od.ref.collection('members').doc(u.uid).update({ k: await DW.wrap(raw, f.p.value, oid + '/k/' + u.uid) }); await enter(u, oid, raw); });
    };
  }
  async function enter(u, oid, raw) {
    var my = S, bad = 0; S.uid = u.uid; S.oid = oid; S.raw = raw; S.key = await DW.aes(raw);
    function gone() { if (S === my) { unfeed(); relock(); } }
    async function office(d) {
      if (S !== my) return; if (!d.exists || d.data().uids.indexOf(my.uid) < 0 || d.data().closing) return gone();
      var o = d.data({ serverTimestamps: 'estimate' }), n = {}, r = role(); try { n = await DW.dec(my.key, o.n, oid + '/n'); } catch (e) {} if (S !== my) return;
      S.off = o; S.name = n.name || ''; S.head = n.head || ''; if (S.ready && role() !== r) return gone(); draw(); // تغيّر الدور يغيّر ما يُقرأ، فيُعاد الفتح
    }
    var cold = 0;
    function sub(c, q) {
      return new Promise(function (ok, no) {
        var chain = Promise.resolve();
        var k = [u.uid, oid, c, isL() ? 1 : 0].join('/'); if (!feeds[k]) cold = 1;
        feed(k, q, function (a) {
          chain = chain.then(async function () {
            for (var ch of a) {
              if (S !== my) return; var id = ch.id, x = ch.x, d; if (!x) { delete my[c][id]; continue; }
              try { d = await DW.dec(my.key, x.d, oid + '/' + c + '/' + id); } catch (e) { bad++; continue; }
              my[c][id] = Object.assign(d, { id: id, t: x.t, coll: c, del: x.del, by: x.by, cr: x.cr, at: x.at, upd: x.upd, x: x.x }, x.st ? { st: x.st, ok: x.ok || '' } : {});
            }
            draw(); ok();
          });
        }, function (e) { if (my.ready) gone(); else no(e); });
      });
    }
    await office(await ofc().get()); if (S !== my) return;
    S.subs.push(ofc().onSnapshot(office, gone));
    S.subs.push(P('members').onSnapshot(async function (q) { var m = {}; for (var d of q.docs) try { m[d.id] = await DW.dec(my.key, d.data().n, oid + '/m/' + d.id); } catch (e) { m[d.id] = 'عضو'; } if (S === my) { S.mem = m; draw(); } }, gone));
    await Promise.all([sub('recs', isL() ? P('recs') : P('recs').where('x', '==', false))].concat(canFin() ? [sub('fin', P('fin'))] : [])); if (S !== my) return;
    if (isL()) S.subs.push(fb.db.collection('portal').where('oid', '==', oid).onSnapshot(async function (q) {
      var m = {}, ks = {}; vals(my.recs).forEach(function (r) { (r.shares || []).forEach(function (s) { ks[s.sid] = s.key; }); });
      for (var d of q.docs) { var x = d.data({ serverTimestamps: 'estimate' }), o = { seen: x.seen, ok: x.ok, cm: x.cm, ord: x.ord }; if (ks[d.id]) try { o.snap = JSON.stringify(await DW.dec(await DW.aes(DW.un64(ks[d.id])), x.d, 'portal/' + d.id)); } catch (e) {} m[d.id] = o; }
      if (S === my) { S.portal = m; draw(); }
    }, function () {}));
    lockMin = +localStorage.getItem('of_lock') || 15; S.ready = true; touch(); log('open', '', '', cold ? vals(S.recs).length + vals(S.fin).length : 0); watchInv(); lastBk(); FL.watch(); route(); if (bad) toast('تعذرت قراءة ' + bad + ' سجلًا.'); takeDraft();
  }
  // آخر نسخة احتياطية نزّلها أحد مديري المكتب من أي جهاز، من سجل العمليات. تُقرأ مرة واحدة لكل فتح للصفحة
  function lastBk() {
    var oid = S.oid; if (!isA() || bkAt[oid] != null) return; bkAt[oid] = 0;
    P('log').where('act', '==', 'export').get().then(function (q) { q.forEach(function (d) { var x = d.data(); if (x.t === 'backup') bkAt[oid] = Math.max(bkAt[oid], ms(x.at)); }); if (S.oid === oid) draw(); }).catch(function () { delete bkAt[oid]; });
  }
  function route() { var h = location.hash.slice(1).split('/'); if (V[h[0]]) { S.view = h[0]; S.arg = h[1] || ''; } paint(); }
  addEventListener('hashchange', function () { if (S.ready) route(); });
  // مسودة قادمة من المساعد النظامي (sessionStorage: al_office_draft = {title, text, src:[{t, u}]})، وتُحذف من المتصفح فور استيرادها
  function takeDraft() {
    var s = sessionStorage.getItem('al_office_draft'), d; if (!s || !canW()) return; sessionStorage.removeItem('al_office_draft'); try { d = JSON.parse(s); } catch (e) { return; }
    go('drafts'); edit('draft', null, { title: String(d.title || '').slice(0, 300), text: String(d.text || '').slice(0, 60000), src: 'من المساعد النظامي', laws: (Array.isArray(d.src) ? d.src : []).slice(0, 40).map(function (x) { return { t: String(x.t || '').slice(0, 300), u: url(x.u) ? x.u : '' }; }) });
  }

  // ---- بيانات التجربة الافتراضية ----
  function demo() {
    var D = function (n) { return U.addD(today(), n); }, y = today().slice(0, 4); S.uid = S.oid = 'u1'; S.name = 'مكتب افتراضي للمحاماة'; S.head = 'بيانات افتراضية للتجربة'; S.mem = { u1: 'أ. نورة', u2: 'أ. خالد', u3: 'سعد (متدرب)', u4: 'هند (محاسبة)' };
    S.off = { roles: { u1: 'admin', u2: 'lawyer', u3: 'trainee', u4: 'finance' }, uids: ['u1', 'u2', 'u3', 'u4'], sup: { u3: 'u2' }, plan: 'sub', until: new Date(Date.now() + 3e10), seats: 6, terms: CFG.terms };
    function mk(t, id, d, st) { S[DT[t].c][id] = Object.assign({}, d, { id: id, t: t, coll: DT[t].c, del: false, by: 'u1', cr: st ? 'u3' : 'u1', at: new Date(), upd: new Date() }, plain(t, d, st), st === 'ok' ? { ok: 'u2' } : {}); }
    mk('client', 'c1', { kind: 'c', name: 'شركة النخيل (افتراضية)', phone: '0500000000', email: 'client1@example.com', rep: 'مدير الشركة', poa: '1111', poaExp: D(20) });
    mk('client', 'c2', { kind: 'p', name: 'عبدالله (عميل افتراضي)', phone: '0500000000', email: 'client2@example.com', poa: '2222', poaExp: D(200) }); mk('client', 'c3', { kind: 'c', name: 'مؤسسة البناء (افتراضية)' });
    mk('case', 'k1', { title: 'مطالبة بثمن بضاعة', client: 'c1', side: 'مدعٍ', opp: [{ n: 'مؤسسة الواحة (افتراضية)', i: '' }], no: '0000001', ref: y + '-001', court: 'المحكمة التجارية', circ: 'الدائرة الثالثة', type: 'تجارية', stage: 'الدرجة الأولى', status: 'open', br: 'جدة', lead: 'u2', filed: D(-60), value: 480000, next: 'إيداع المذكرة الجوابية', facts: 'توريد بضاعة بموجب عقد وفواتير مستلمة، ولم يُسدد الثمن.', need: [{ t: 'أصل محضر استلام البضاعة' }], msgs: [{ d: D(-3), t: 'قُدمت مذكرتنا في الموعد. نحتاج أصل محضر الاستلام قبل الجلسة.' }], shares: [{ sid: 'demo', key: 'AAAA', email: 'client1@example.com' }] });
    mk('case', 'k2', { title: 'مستحقات نهاية خدمة', client: 'c2', side: 'مدعٍ', opp: [{ n: 'شركة تشغيل (افتراضية)', i: '' }], no: '0000002', ref: y + '-002', court: 'المحكمة العمالية', type: 'عمالية', stage: 'الاستئناف', status: 'open', br: 'جدة', lead: 'u1', filed: D(-150), value: 96000, jdate: D(-24), judg: 'إلزام المدعى عليها بجزء من المستحقات (بيانات افتراضية).' });
    mk('case', 'k4', { title: 'تنفيذ حكم بأجرة', client: 'c2', side: 'طالب تنفيذ', opp: [{ n: 'مستأجر (افتراضي)', i: '' }], ref: y + '-004', court: 'محكمة التنفيذ', type: 'تنفيذ', stage: 'التنفيذ', status: 'open', br: 'الرياض', lead: 'u1', exno: '0000004', examt: 60000, excol: [{ d: D(-15), a: 20000, n: 'دفعة أولى' }], out: 'w' }); mk('case', 'k5', { title: 'استشارة في عقد توزيع', client: 'c1', mk: 'con', ref: y + '-005', stage: 'قبل القيد', status: 'open', br: 'جدة', lead: 'u2' });
    mk('case', 'k3', { title: 'نزاع مقاولة', client: 'c3', side: 'مدعى عليه', opp: [{ n: 'مالك المشروع', i: '' }], ref: y + '-003', court: 'المحكمة العامة', type: 'مدنية', stage: 'قبل القيد', status: 'open', br: 'الرياض', lead: 'u2', x: true });
    mk('event', 'e1', { kind: 'hearing', title: 'جلسة مطالبة بثمن بضاعة', 'case': 'k1', who: 'u2', date: D(2), time: '10:30', place: 'عن بُعد', pub: 'جلسة لنظر المذكرات' }); mk('event', 'e2', { kind: 'deadline', title: 'آخر موعد للاعتراض', 'case': 'k2', who: 'u1', date: D(6) });
    mk('event', 'e3', { kind: 'meeting', title: 'اجتماع مع العميل', 'case': 'k3', who: 'u2', date: D(1), time: '13:00' }); mk('event', 'e4', { kind: 'hearing', title: 'الجلسة الأولى', 'case': 'k1', who: 'u2', date: D(-20), time: '09:00', res: 'طلب المدعى عليه مهلة للرد.', pub: 'أُجلت لرد المدعى عليه', done: true });
    mk('event', 'e5', { kind: 'hearing', title: 'جلسة استئناف مستحقات نهاية خدمة', 'case': 'k2', who: 'u1', date: D(-1), time: '11:00', place: 'عن بُعد' }); mk('event', 'e6', { kind: 'act', title: 'اتصال بالعميل', 'case': 'k1', who: 'u2', date: D(-4), res: 'أكد وجود أصل محضر الاستلام لديه، وسيسلمه هذا الأسبوع.', done: true });
    mk('task', 't1', { title: 'مراجعة محاضر الاستلام', 'case': 'k1', who: 'u3', due: D(1), pri: 'h' }); mk('task', 't2', { title: 'حساب المستحقات', 'case': 'k2', who: 'u1', due: D(-1), pri: 'n' }); mk('task', 't4', { title: 'مراجعة الوكالات المنتهية', who: 'u1', due: D(12), pri: 'n', rep: 'm' }); mk('task', 'q1', { tpl: 1, title: 'تجهيز ملف مقاولة', steps: [{ t: 'جمع المستخلصات والمراسلات', n: 0 }, { t: 'جدول زمني للوقائع', n: 3 }, { t: 'تحديد نقاط الخبرة', n: 5 }] }); mk('task', 't3', { title: 'طلب مستندات المشروع', 'case': 'k3', who: 'u1', due: D(5), pri: 'n' });
    mk('draft', 'd1', { title: 'مذكرة جوابية في مطالبة بثمن بضاعة', 'case': 'k1', kind: 'مذكرة جوابية', text: 'نص افتراضي لمسودة كتبها المتدرب وتنتظر اعتماد المحامي المشرف.' }, 'review'); mk('draft', 'd2', { title: 'إنذار بالسداد', 'case': 'k3', kind: 'إنذار', text: 'نص افتراضي.', apAt: D(-8), apBy: 'أ. خالد' }, 'ok');
    mk('draft', 'q2', { tpl: 1, title: 'خطاب إحاطة بعد الجلسة', kind: 'خطاب', text: 'السادة/ {العميل}\nالسلام عليكم ورحمة الله وبركاته، وبعد:\nنحيطكم بما تم في القضية رقم {رقم القضية} لدى {المحكمة}، {الدائرة}، ضد {الخصم}.\n\nوتفضلوا بقبول التحية.\n{المكتب}' }, 'draft'); mk('doc', 'o1', { title: 'محضر استلام البضاعة', client: 'c1', 'case': 'k1', kind: 'فاتورة أو سند', date: D(-90), loc: 'خزانة 2، ملف 1', orig: true, pub: true, files: [{ id: 'fd1', n: 'محضر استلام البضاعة.png', m: 'image/png', s: 184320, k: '', c: [] }] }); mk('time', 'h1', { 'case': 'k1', who: 'u2', date: D(-2), min: 150, desc: 'إعداد المذكرة', bill: true, rate: 600 }); mk('time', 'h2', { 'case': 'k2', who: 'u1', date: D(-4), min: 90, desc: 'دراسة الحكم', bill: true }); mk('time', 'h3', { 'case': 'k1', who: 'u3', date: D(-3), min: 120, desc: 'فرز المستندات', bill: false });
    mk('fee', 'f1', { client: 'c1', 'case': 'k1', title: 'أتعاب المطالبة التجارية', kind: 'أقساط', total: 40000, date: D(-60), sched: [{ d: D(-60), a: 15000 }, { d: D(-10), a: 15000 }, { d: D(60), a: 10000 }] }); mk('fee', 'f2', { client: 'c2', 'case': 'k2', title: 'أتعاب الدعوى العمالية', kind: 'مبلغ مقطوع', total: 12000, date: D(-150), sched: [] });
    mk('pay', 'p1', { fee: 'f1', client: 'c1', date: D(-58), a: 15000, how: 'تحويل بنكي', ref: 'ق-1' }); mk('pay', 'p2', { fee: 'f2', client: 'c2', date: D(-140), a: 12000, how: 'مدى', ref: 'ق-2' }); mk('exp', 'x1', { title: 'أتعاب ترجمة', client: 'c1', 'case': 'k1', date: D(-30), a: 900, rb: true }); mk('trust', 'r1', { client: 'c1', dir: 'i', date: D(-40), a: 5000, notes: 'أمانة خبير' });
    var T0 = function (d, h) { return new Date(D(d) + 'T' + h + ':00'); }; S.chat = [{ id: 'g1', fr: 'c', at: T0(-2, '11:20'), t: 'السلام عليكم، أرفقت صورة سند التسليم الذي وجدته لدينا. هل يكفي؟', files: [{ id: 'fd2', n: 'سند التسليم.jpg', m: 'image/jpeg', s: 421888, k: '', c: [] }] }];
    S.portal.demo = { snap: JSON.stringify(snap(S.recs.k1)), seen: T0(-2, '11:20'), ok: true, cm: T0(-2, '11:20') }; S.ready = true; route();
  }

  // بقية الشاشات والأوامر في static/office-pro.js وstatic/office-files.js، وتصلها أدوات هذا الملف وحدها دون نشرها على window
  var XT = ({ get S() { return S; }, get fb() { return fb; }, DEMO: DEMO, CFG: CFG, DT: DT, EV: EV, MK: MK, OUT: OUT, STAGE: STAGE, STATUS: STATUS, LAWC: LAWC, A: A, V: V, vals: vals, sum: sum, add: add, all: all, tpls: tpls, of: of, get: get, label: label, lab: lab, by: by, evd: evd, strip: strip, isOpen: isOpen, isA: isA, isL: isL, canFin: canFin, canW: canW, live: live, who: who, write: write, save: save, log: log, dlg: dlg, ask: ask, onForm: onForm, opts: opts, DI: DI, rowH: rowH, edit: edit, go: go, draw: draw, paint: paint, B: B, idA: idA, addB: addB, L: L, table: table, hd: hd, sec: sec, bars: bars, count: count, hrs: hrs, amt: amt, feeState: feeState, bal: bal, evLi: evLi, wa: wa, print: print, csv: csv, pick: pick, cell: cell, caseTag: caseTag, srch: srch, match: match, errT: errT, restricted: restricted });
  var PRO = window.OFPRO(XT), FL = window.OFFILES(XT); delete window.OFPRO; delete window.OFFILES;

  if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function () {});
  var J = location.hash.match(/^#join=([\w-]+\.[\w-]+\.\w+)$/); if (J) { sessionStorage.setItem('of_join', J[1]); history.replaceState(null, '', '/office'); }
  if (DEMO) return demo();
  if (!window.isSecureContext || !window.crypto || !crypto.subtle) return void card('<h1>المتصفح غير مدعوم</h1><p>افتح الصفحة في متصفح حديث عبر اتصال آمن.</p>');
  ['online', 'offline'].forEach(function (n) { addEventListener(n, draw); });
  fb = DW.connect(!!localStorage.getItem('of_off')); fb.auth.onAuthStateChanged(function (u) { if (S.ready && u && u.uid === S.uid) return; unfeed(); lock(); start(u); });
})();
