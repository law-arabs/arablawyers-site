/* دردشة خدمة العملاء: فهم السؤال داخل المتصفح (بلا إرسال). دوال خالصة تُختبر في tools/tests/support.test.js. — الطلحي للمحاماة */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.ALSC = make(); })(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function set(s) { var o = Object.create(null); s.split(/\s+/).forEach(function (w) { if (w) o[norm(w)] = 1; }); return o; }
  /** توحيد الهمزات والتاء المربوطة والأرقام وحذف التشكيل والتطويل وتكرار الحروف. */
  function norm(s) {
    return String(s || '').toLowerCase().replace(/[\u064B-\u065F\u0670\u0640\u200c-\u200f]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
      .replace(/[٠-٩]/g, function (d) { return d.charCodeAt(0) - 0x660; }).replace(/[۰-۹]/g, function (d) { return d.charCodeAt(0) - 0x6F0; })
      .replace(/(.)\1{2,}/g, '$1').replace(/[^\u0621-\u064Aa-z0-9_]+/g, ' ').trim();
  }
  // ألفاظ السؤال والوصل بالفصحى واللهجات: لا تدل على موضوع
  var STOP = set('في من على عن الى مع هل ما ماذا لماذا ليش ليه كيف وش ايش ايه شنو شو وشو هذا هذه هذي ده دي ذلك تلك الذي التي اللي انا انت انتم انتو احنا نحن هو هي هم ان او و ثم بس لكن اذا لو لا لم لن ليس مو مب مش موب قد كان كانت يكون تكون عند عندي عندكم عندك لي لك لكم له لها لنا فيه فيها منه منها به بها كل بعض اي ايا كذا كده يعني طيب الان الحين دلوقتي هلا هلق بعد قبل ابغى ابغا ابي اريد عايز عاوز بدي ودي حاب احتاج محتاج ممكن لازم ضروري لو سمحت سمحتم فضلك فضلكم يا اخي اخوي استاذ حضرتك مره جدا كثير شوي حتى حق حقي تبع بتاع يوم كنت صار يصير شي شيء حاجه وين فين اين متي كم بكم مين منو the a an is are i you to do of for my it in on and can what how me please هنا هناك تقدرون اقدر تقدر يقدر استطيع يمكن يمكنني اعرف ابا السلام عليكم مرحبا سلام');
  var SAME = { // ألفاظ تتبادل في كلام الناس
    'فلوس': 'مبلغ', 'مصاري': 'مبلغ', 'قروش': 'مبلغ', 'رسوم': 'سعر', 'اسعار': 'سعر', 'اتعاب': 'سعر', 'تكلف': 'سعر', 'تكاليف': 'سعر', 'كلف': 'سعر', 'ثمن': 'سعر', 'قيم': 'سعر', 'تسعير': 'سعر', 'بكام': 'سعر',
    'باسورد': 'مرور', 'باسوورد': 'مرور', 'password': 'مرور', 'سر': 'سر', 'ايميل': 'بريد', 'ايميلات': 'بريد', 'email': 'بريد', 'جيميل': 'بريد', 'gmail': 'بريد',
    'اكسل': 'excel', 'اكسيل': 'excel', 'وورد': 'word', 'ورد': 'word', 'بي': 'بي', 'تنزيل': 'تحميل', 'نزل': 'تحميل', 'انزل': 'تحميل', 'حمل': 'تحميل', 'احمل': 'تحميل', 'يتحمل': 'تحميل', 'ينزل': 'تحميل', 'داونلود': 'تحميل',
    'دخل': 'دخول', 'ادخل': 'دخول', 'يدخل': 'دخول', 'لوجن': 'دخول', 'login': 'دخول', 'سجل': 'تسجيل', 'اسجل': 'تسجيل', 'يسجل': 'تسجيل', 'اكونت': 'حساب', 'account': 'حساب',
    'الغي': 'الغاء', 'كنسل': 'الغاء', 'كنسله': 'الغاء', 'اكنسل': 'الغاء', 'امسح': 'حذف', 'مسح': 'حذف', 'احذف': 'حذف', 'ازيل': 'حذف', 'ارجع': 'استرداد', 'استرجاع': 'استرداد', 'استرجع': 'استرداد', 'ترجيع': 'استرداد', 'رجع': 'استرداد', 'رجعوا': 'استرداد',
    'ادفع': 'دفع', 'سداد': 'دفع', 'اسدد': 'دفع', 'سدد': 'دفع', 'تدفع': 'دفع', 'pay': 'دفع', 'payment': 'دفع', 'مجان': 'مجاني', 'ببلاش': 'مجاني', 'بلاش': 'مجاني', 'free': 'مجاني',
    'استفسار': 'سوال', 'اسئل': 'سوال', 'سوالي': 'سوال', 'جوال': 'هاتف', 'تلفون': 'هاتف', 'تليفون': 'هاتف', 'موبايل': 'هاتف', 'محمول': 'هاتف', 'phone': 'هاتف', 'تيليجرام': 'تلجرام', 'تليجرام': 'تلجرام', 'whatsapp': 'واتساب', 'واتس': 'واتساب', 'وتساب': 'واتساب',
    'عنوان': 'موقعكم', 'لوكيشن': 'موقعكم', 'مقر': 'موقعكم', 'مقركم': 'موقعكم', 'مكانكم': 'موقعكم', 'مكتبكم': 'موقعكم', 'google': 'جوجل', 'قوقل': 'جوجل', 'غوغل': 'جوجل', 'المواريث': 'ميراث', 'مواريث': 'ميراث', 'ورث': 'ميراث',
    'بطي': 'بطيء', 'يعلق': 'معلق', 'علق': 'معلق', 'يهنق': 'معلق', 'هنج': 'معلق', 'تابليكيشن': 'تطبيق', 'ابليكيشن': 'تطبيق', 'app': 'تطبيق', 'ابلكيشن': 'تطبيق', 'مستند': 'مستندات', 'اوراق': 'مستندات', 'ملفات': 'مستندات', 'وثايق': 'مستندات', 'ارفع': 'رفع', 'ارفق': 'رفع', 'ارفاق': 'رفع'
  };
  var stems = Object.create(null);
  function stem(w) {
    if (stems[w]) return stems[w];
    var x = w;
    if (!/^[a-z0-9_]+$/.test(x)) {
      if (SAME[x]) return stems[w] = SAME[x];
      x = x.replace(/^(?:وال|فال|بال|كال|لل|ال)(?=..)/, '');
      if (SAME[x]) return stems[w] = SAME[x];
      if (x.length > 4) x = x.replace(/^[وف](?=...)/, '');
      if (x.length > 4) x = x.replace(/(?:كم|هم|ها|نا|ني|وا|ين|ون|ات|تي|يه|ته)$/, '');
      if (x.length > 3) x = x.replace(/[هيك]$/, '');
    }
    return stems[w] = SAME[x] || x;
  }
  var rx = function (s) { return new RegExp('(?:^| )(?:[وف])?(?:' + s + ')'); };
  var HELLO = /^(?:(?:ال)?سلام(?: عليكم)?(?: ورحمه الله)?(?: وبركاته)?|مرحبا|اهلا|اهلين|هلا|هلا والله|هاي|هلو|صباح (?:الخير|النور)|مساء (?:الخير|النور)|الو|يا هلا|كيف الحال|كيفك|hi|hello|hey|سلام|تحيه طيبه)(?: .{0,6})?$/;
  var THANKS = /^(?:شكرا.*|مشكور.*|يعطيك(?:م)? العافيه.*|جزاك(?:م)? الله.*|الله يعافيك.*|تسلم.*|تمام|اوك|اوكي|ok|okay|طيب|خلاص|ممتاز|تمام شكرا|thanks.*|thank you.*|الف شكر.*|متشكر.*|كفو)$/;
  // كلام عام بلا موضوع: يُعرض عليه أن يختار
  var VAGUE = /^(?:(?:عندي|لدي|معي|معاي|ابي|ابغي|ابغا|اريد|عايز|بدي|ممكن|لو سمحت) )*(?:سوال|استفسار|اسال|استفسر|مساعده|ساعدني|ساعدوني|help|question)$/;
  var TECH = /^(?:(?:عندي|لدي|معي|معاي|فيه|في|واجهت|تواجهني|واجهتني) )*(?:مشكله|مشاكل|خلل|عطل)(?: (?:تقنيه|تقني|فنيه|بالموقع|في الموقع))?$/;
  var DANGER = rx('(?:بيقتلني|يقتلني|يهددني بالقتل|هددني بالقتل|يضربني|يضربنا|بيضربني|يعنفني|يحبسني في|محبوسه في|انتحر|انتحار|اقتل نفسي|انهي حياتي|اموت نفسي|ابغي اموت|ابي اموت|عايز اموت|kill myself|suicide|he will kill me)');
  // ---- المصنّف المدرَّب (tools/support_train.js): جذوع الكلمات ومقاطع الحروف في خانات ثابتة ----
  var BUCKETS = 4096, KIND = { LEGAL: 'legal', LAWYER: 'lawyer', NONE: 'none' };
  function slot(s) { for (var h = 2166136261, i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); h ^= h >>> 15; return (h >>> 0) % BUCKETS; }
  function features(text) {
    var o = Object.create(null), ws = norm(text).split(' ').filter(Boolean), put = function (k, v) { var i = slot(k); o[i] = (o[i] || 0) + v; }, prev = '';
    ws.forEach(function (w) {
      var s = stem(w), stop = !!STOP[w]; put('w' + s, stop ? .9 : 1.2);
      if (prev) put('b' + prev + '_' + s, .5); prev = s;
      if (!stop) { var c = '<' + w + '>'; for (var n = 3; n < 6; n++) for (var i = 0; i + n <= c.length; i++) put('c' + c.substr(i, n), .6); }
    });
    var ks = Object.keys(o), len = Math.sqrt(ks.reduce(function (a, k) { return a + o[k] * o[k]; }, 0)) || 1;
    return ks.map(function (k) { return [+k, o[k] / len]; });
  }
  function load(m) {
    var raw = typeof atob === 'function' ? atob(m.w) : Buffer.from(m.w, 'base64').toString('binary'), w = new Int8Array(raw.length * 2); // كل بايت وزنان من 4 بت
    for (var i = 0; i < raw.length; i++) { var c = raw.charCodeAt(i); w[2 * i] = (c >> 4) - 8; w[2 * i + 1] = (c & 15) - 8; }
    return { labels: m.labels, scale: m.scale, bias: m.bias, w: w };
  }
  function classify(M, text) {
    var f = features(text), L = M.labels.length, z = M.bias.slice(), m = -1e9, s = 0, k;
    f.forEach(function (x) { for (var k = 0, o = x[0] * L; k < L; k++) z[k] += M.w[o + k] * M.scale * x[1]; });
    for (k = 0; k < L; k++) if (z[k] > m) m = z[k];
    for (k = 0; k < L; k++) s += z[k] = Math.exp(z[k] - m);
    return z.map(function (v, i) { return { id: M.labels[i], p: v / s }; }).sort(function (a, b) { return b.p - a.p; });
  }
  /** M نموذج محمَّل بـload، ويعيد {type, id?, ids?}: answer أو pick أو legal أو lawyer أو hello أو thanks أو tech أو danger أو none.
      answer حين يرجح جواب واحد، وpick حين يتقارب أكثر من جواب فيختار الزائر، وlegal لمسألة نظامية لا يجيب عنها هذا الرد الآلي. */
  function understand(M, text) {
    var q = norm(text); if (!q) return { type: 'none' };
    if (DANGER.test(q)) return { type: 'danger' };
    if (HELLO.test(q) || VAGUE.test(q)) return { type: 'hello' };
    if (THANKS.test(q)) return { type: 'thanks' };
    if (TECH.test(q)) return { type: 'tech' };
    var c = classify(M, text), top = c[0], own = c.filter(function (x) { return !KIND[x.id]; });
    var ids = own.slice(0, 3).filter(function (x) { return x.p >= Math.max(.05, own[0].p * .3); }).map(function (x) { return x.id; });
    if (KIND[top.id] && top.p >= (top.id === 'NONE' ? .45 : .35)) return { type: KIND[top.id], ids: ids, p: top.p };
    if (!KIND[top.id] && (top.p >= .42 || (top.p >= .2 && ids.length === 1 && c[1].p < top.p * .4))) return { type: 'answer', id: top.id, ids: ids.slice(1), p: top.p };
    if (own[0].p >= .1) return { type: 'pick', ids: ids, law: c.slice(0, 3).some(function (x) { return x.id === 'LEGAL' && x.p > .08; }), p: top.p };
    return { type: 'none', ids: [], p: top.p };
  }
  /** بيان دال على شخص: لا يُنقل إلى نموذج الطلب ولا يُرسل. */
  function hide(t) {
    return String(t || '').replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, '[بريد محجوب]').replace(/\b(?:SA|sa)\s?\d{2}[\s\d]{10,30}/g, '[حساب محجوب]').replace(/(?:[+＋]?[\d٠-٩][\s-]?){8,}/g, '[رقم محجوب] ').trim();
  }
  return { norm: norm, understand: understand, BUCKETS: BUCKETS, KIND: KIND, features: features, load: load, classify: classify, hide: hide };
});
