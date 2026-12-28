/* وضع المالك ولوحة تحكمه (/owner) — يُحمَّل من auth.js فقط بعد التحقق من أن الحساب من حسابات المالك (owners في content/auth.json).
   البيانات: /data/owner-stats.json (إحصاءات المحتوى العام عند كل بناء)، وFirestore users/{uid} (بطاقات الحسابات، بقواعد تسمح للمالك وحده)،
   وواجهة GitHub العامة (آخر عمليات النشر والتعديلات). لا مفاتيح ولا أسرار في هذا الملف. — كبسولات قانونية */
(function () {
  'use strict';
  var REPO = 'law-arabs/arablawyers-site', CMS = '/admin/#/collections/';
  var LINKS = [
    ['المحتوى والنشر', [
      ['/admin/', 'لوحة تحرير المحتوى (CMS)', 'المقالات والإعدادات والتصنيفات؛ كل حفظ يُنشر خلال دقيقتين'],
      [CMS + 'articles/new', 'إضافة مقال جديد', 'يُفتح نموذج المقال في لوحة التحرير'],
      [CMS + 'settings/entries/site', 'إعدادات الموقع', 'الوصف، النص الترحيبي، روابط المنصات وواتساب'],
      [CMS + 'settings/entries/auth', 'إعدادات الحساب والتسجيل', 'حجب المواد، عدد المواد المكشوفة، فيسبوك، الأدوات'],
      ['https://github.com/' + REPO + '/actions', 'عمليات النشر (GitHub Actions)', 'حالة كل نشر، وإعادة التشغيل يدويًا'],
      ['https://github.com/' + REPO, 'مستودع الموقع', 'الملفات والسجل الكامل للتعديلات']]],
    ['الزوار والبحث', [
      ['https://dash.cloudflare.com/?to=/:account/web-analytics', 'إحصاءات الزوار (Cloudflare)', 'الزيارات والصفحات والدول والمصادر'],
      ['https://search.google.com/search-console?resource_id=sc-domain:arablawyers.xyz', 'Google Search Console', 'كلمات البحث والظهور والفهرسة'],
      ['https://www.bing.com/webmasters', 'Bing Webmaster', 'الفهرسة في Bing'],
      ['https://pagespeed.web.dev/analysis?url=https%3A%2F%2Farablawyers.xyz%2F', 'سرعة الموقع (PageSpeed)', 'أداء الصفحة الرئيسية على الجوال والحاسوب']]],
    ['الحسابات والتسجيل', [
      ['https://console.firebase.google.com/project/arablawyers-site/authentication/users', 'مستخدمو Firebase', 'الحسابات المسجلة وتعطيلها أو حذفها'],
      ['https://console.firebase.google.com/project/arablawyers-site/firestore', 'قاعدة البيانات (Firestore)', 'البيانات والقواعد'],
      ['https://developers.facebook.com/apps/1949813799717588/', 'تطبيق Meta «كبسولات قانونية»', 'الدخول بفيسبوك ونشر التطبيق']]],
    ['المنصات', [
      ['https://platform.postiz.com/', 'Postiz', 'جدولة النشر على المنصات'],
      ['https://www.facebook.com/ArabLawyersCom/', 'صفحة فيسبوك', ''], ['https://x.com/ArabLawyersCom', 'X', ''],
      ['https://www.instagram.com/arablawyerscom/', 'إنستغرام', ''], ['https://studio.youtube.com/', 'YouTube Studio', 'قناة @arablawyerscom'],
      ['https://www.tiktok.com/@arablawyerscom', 'تيك توك', '']]]
  ];
  var PROV = { 'google.com': 'Google', 'facebook.com': 'فيسبوك', 'password': 'البريد' };
  var GATE = { none: 'النص مفتوح كله', partial: 'أول المواد مكشوفة ثم يُطلب الدخول', full: 'كل المواد بعد الدخول' };
  // مشترك البريد اليومي: news=true، أو (newsletter=all) كل حساب ببريد ما لم يُلغِ
  function isSub(u) { var m = (ctx && ctx.cfg && ctx.cfg.news) || 'off'; return !!u.email && (u.news === true || (m === 'all' && u.news !== false)); }
  var ctx = null, stats = null, users = null, usersErr = '', gh = { runs: null, commits: null };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var num = function (n) { return (n || 0).toLocaleString('ar-SA-u-nu-latn'); };
  var toDate = function (v) { return v && v.toDate ? v.toDate() : (v ? new Date(v) : null); };
  var fmt = function (v, t) { var d = toDate(v); if (!d || isNaN(d)) return '—'; return d.toLocaleString('ar-SA-u-ca-gregory-nu-latn', t ? { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' } : { year: 'numeric', month: 'short', day: 'numeric' }); };
  var ago = function (v) {
    var d = toDate(v); if (!d || isNaN(d)) return '—'; var s = (Date.now() - d) / 1000;
    if (s < 3600) return 'قبل ' + Math.max(1, Math.round(s / 60)) + ' دقيقة'; if (s < 86400) return 'قبل ' + Math.round(s / 3600) + ' ساعة';
    return 'قبل ' + Math.round(s / 86400) + ' يوم';
  };
  var days = function (d) { return (Date.now() - new Date(d)) / 864e5; };
  var pref = function (k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v) localStorage.setItem(k, '1'); else localStorage.removeItem(k); } catch (e) { return null; } };

  // ---------- شريط المالك في كل الصفحات ----------
  var bar = null;
  function editHref() {
    var m = location.pathname.match(/^\/articles\/([a-z0-9-]+?)(?:\.html)?\/?$/);
    if (m) return [CMS + 'articles/entries/' + m[1], 'تحرير هذا المقال'];
    if (location.pathname === '/' || location.pathname === '/about' || location.pathname === '/contact') return [CMS + 'settings/entries/site', 'تحرير إعدادات الموقع'];
    return null;
  }
  function drawBar() {
    if (bar || pref('al_owner_hidebar')) return;
    var e = editHref();
    bar = document.createElement('div'); bar.className = 'ow-bar'; bar.setAttribute('dir', 'rtl');
    bar.innerHTML = '<button type="button" class="ow-t" aria-expanded="false" title="وضع المالك">👑 <span>المالك</span></button><div class="ow-m" hidden>' +
      '<p class="ow-who">' + esc(ctx.user.displayName || ctx.user.email) + '<small>وضع المالك مفعّل' + (pref('al_owner_track') ? '' : ' · زياراتك لا تُحتسب') + '</small></p>' +
      (location.pathname !== '/owner' ? '<a href="/owner">📊 لوحة التحكم</a>' : '') +
      (e ? '<a href="' + e[0] + '">✎ ' + e[1] + '</a>' : '') +
      '<a href="' + CMS + 'articles/new">＋ مقال جديد</a><a href="/admin/">🗂 لوحة تحرير المحتوى</a>' +
      '<a href="https://dash.cloudflare.com/?to=/:account/web-analytics" target="_blank" rel="noopener">📈 إحصاءات الزوار</a>' +
      '<a href="https://github.com/' + REPO + '/actions" target="_blank" rel="noopener">🚀 حالة النشر</a>' +
      '<p class="ow-art" hidden></p>' +
      '<button type="button" class="lnk ow-h">إخفاء الشريط (يُعاد من لوحة التحكم)</button></div>';
    document.body.appendChild(bar);
    var t = bar.querySelector('.ow-t'), m = bar.querySelector('.ow-m');
    t.onclick = function () { m.hidden = !m.hidden; t.setAttribute('aria-expanded', String(!m.hidden)); };
    bar.querySelector('.ow-h').onclick = function () { pref('al_owner_hidebar', 1); bar.remove(); bar = null; };
    // حالة المقال الحالي: ما ينقصه
    var am = location.pathname.match(/^\/articles\/([a-z0-9-]+?)(?:\.html)?\/?$/);
    if (am) loadStats().then(function () {
      var a = (stats.articles || []).filter(function (x) { return x.s === am[1]; })[0]; if (!a || !bar) return;
      var miss = artGaps(a), p = bar.querySelector('.ow-art');
      p.innerHTML = miss.length ? '<b>ينقص هذا المقال:</b> ' + miss.join('، ') : '<b>✓ المقال مكتمل العناصر</b>';
      p.hidden = false;
    });
  }
  function artGaps(a) {
    var g = [];
    if (!a.cover) g.push('الغلاف'); if (!a.video) g.push('ريل يوتيوب');
    if (!a.laws && a.j !== 'eg') g.push('ربط الأنظمة'); if (a.tl > 65) g.push('العنوان أطول من 65'); if (!a.desc || a.desc > 160) g.push('الوصف');
    if (a.w < 300) g.push('النص قصير'); return g;
  }

  // ---------- مصادر البيانات ----------
  var stP = null;
  function loadStats() { return stP || (stP = fetch('/data/owner-stats.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (d) { stats = d; }).catch(function () { stats = { articles: [] }; })); }
  function loadUsers() {
    return ctx.db.collection('users').orderBy('last', 'desc').limit(2000).get().then(function (s) {
      users = []; s.forEach(function (d) { var x = d.data(); x.uid = d.id; users.push(x); }); usersErr = '';
    }).catch(function (e) { users = []; usersErr = (e && e.code) === 'permission-denied' ? 'perm' : 'err'; });
  }
  function loadGH() {
    var j = function (u) { return fetch('https://api.github.com/repos/' + REPO + u, { headers: { Accept: 'application/vnd.github+json' } }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); };
    return Promise.all([j('/actions/runs?per_page=10'), j('/commits?per_page=12')]).then(function (r) { gh.runs = r[0] && r[0].workflow_runs || []; gh.commits = r[1] || []; });
  }

  // ---------- لوحة التحكم ----------
  var TABS = [['ov', 'نظرة عامة'], ['ct', 'المحتوى'], ['us', 'المستخدمون'], ['rq', 'طلبات الخدمة'], ['of', 'المكاتب'], ['ai', 'المساعد'], ['dp', 'النشر'], ['st', 'الإعدادات'], ['ln', 'روابط الإدارة']];
  var tab = (location.hash || '').replace('#', '') || 'ov';
  function dash() {
    var box = document.getElementById('al-owner'); if (!box) return;
    box.innerHTML = '<div class="ow-head"><div><p class="kicker">لوحة تحكم المالك</p><h1>أهلًا ' + esc((ctx.user.displayName || '').split(' ')[0] || 'بك') + '</h1>' +
      '<p class="ow-sub">كل ما يخص الموقع في مكان واحد. هذه الصفحة لا تظهر لغيرك ولا تُفهرس.</p></div>' +
      '<div class="ow-acts"><a class="btn" href="' + CMS + 'articles/new">＋ مقال جديد</a><a class="btn ghost" href="/admin/">لوحة التحرير</a><button type="button" class="btn ghost ow-rf">تحديث</button></div></div>' +
      '<nav class="ow-tabs" role="tablist">' + TABS.map(function (t) { return '<button type="button" role="tab" data-t="' + t[0] + '" aria-selected="' + (t[0] === tab) + '">' + t[1] + '</button>'; }).join('') + '</nav>' +
      '<div class="ow-body"><p>جارٍ تحميل البيانات…</p></div>';
    Array.prototype.forEach.call(box.querySelectorAll('.ow-tabs button'), function (b) {
      b.onclick = function () { tab = b.getAttribute('data-t'); history.replaceState(null, '', '#' + tab); Array.prototype.forEach.call(box.querySelectorAll('.ow-tabs button'), function (x) { x.setAttribute('aria-selected', String(x === b)); }); render(); };
    });
    box.querySelector('.ow-rf').onclick = function () { stP = null; users = null; Promise.all([loadStats(), loadUsers(), loadGH()]).then(render); };
    Promise.all([loadStats(), loadUsers(), loadGH()]).then(render);
  }
  function kpi(v, l, s) { return '<div class="ow-k"><b>' + v + '</b><span>' + l + '</span>' + (s ? '<small>' + s + '</small>' : '') + '</div>'; }
  function bars(rows) {
    var mx = Math.max.apply(null, rows.map(function (r) { return r[1]; }).concat([1]));
    return '<div class="ow-bars">' + rows.map(function (r) { return '<div class="ow-br"><span>' + esc(r[0]) + '</span><i style="--w:' + (r[1] / mx * 100).toFixed(1) + '%"></i><b>' + num(r[1]) + '</b></div>'; }).join('') + '</div>';
  }
  function cols(rows, n) {
    var mx = Math.max.apply(null, rows.map(function (r) { return r[1]; }).concat([1]));
    return '<div class="ow-cols" style="--n:' + n + '">' + rows.map(function (r) { return '<div title="' + esc(r[0] + ': ' + r[1]) + '"><i style="--h:' + (r[1] / mx * 100).toFixed(1) + '%"></i><small>' + esc(r[2] || '') + '</small></div>'; }).join('') + '</div>';
  }
  function series(list, key, n) {
    var out = [];
    for (var i = n - 1; i >= 0; i--) {
      var d = new Date(Date.now() - i * 864e5), k = d.toISOString().slice(0, 10);
      out.push([k, list.filter(function (x) { var v = key(x); return v && v.slice(0, 10) === k; }).length, i % 7 === 0 ? (d.getDate() + '/' + (d.getMonth() + 1)) : '']);
    }
    return out;
  }
  function iso(v) { var d = toDate(v); return d && !isNaN(d) ? new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString() : ''; }
  function card(h, body, extra) { return '<section class="acc-card ow-c"' + (extra || '') + '><h2>' + h + '</h2>' + body + '</section>'; }
  function runBadge(r) {
    var st = r.status !== 'completed' ? ['⏳', 'جارٍ', 'run'] : r.conclusion === 'success' ? ['✓', 'نجح', 'ok'] : r.conclusion === 'cancelled' ? ['–', 'أُلغي', 'mu'] : ['✕', 'فشل', 'bad'];
    return '<span class="ow-b ' + st[2] + '">' + st[0] + ' ' + st[1] + '</span>';
  }

  function render() {
    var box = document.querySelector('#al-owner .ow-body'); if (!box) return;
    var A = (stats && stats.articles) || [], U = users || [];
    if (tab === 'ov') {
      var a7 = A.filter(function (a) { return days(a.d) <= 7; }).length, a30 = A.filter(function (a) { return days(a.d) <= 30; }).length;
      var u7 = U.filter(function (u) { return u.since && days(toDate(u.since)) <= 7; }).length, act7 = U.filter(function (u) { return u.last && days(toDate(u.last)) <= 7; }).length;
      var last = gh.runs && gh.runs[0], gaps = A.filter(function (a) { return artGaps(a).filter(function (g) { return g !== 'ريل يوتيوب'; }).length; }).length;
      var alerts = [];
      if (usersErr === 'perm') alerts.push('قواعد Firestore المنشورة لا تسمح بعد بقراءة الحسابات؛ انشر firestore.rules من وحدة تحكم Firebase.');
      if (last && last.status === 'completed' && last.conclusion === 'failure') alerts.push('آخر عملية نشر فشلت: <a href="' + esc(last.html_url) + '" target="_blank" rel="noopener">افتح التفاصيل</a>.');
      if (A.length && days(A[0].d) > 1.5) alerts.push('لم يُنشر مقال جديد منذ ' + esc(A[0].d) + '.');
      if (gaps) alerts.push(num(gaps) + ' مقالًا ينقصها عنصر أساسي (غلاف، ربط بالأنظمة، طول العنوان أو الوصف، قِصر النص). راجع تبويب «المحتوى».');
      if (stats && stats.auth && !stats.auth.facebook) alerts.push('الدخول بفيسبوك ما زال مخفيًا عن الزوار حتى يُنشر تطبيق Meta (facebook: false).');
      box.innerHTML =
        (alerts.length ? '<div class="ow-alerts">' + alerts.map(function (t) { return '<p>⚠ ' + t + '</p>'; }).join('') + '</div>' : '<div class="ow-alerts ok"><p>✓ لا تنبيهات: الموقع يعمل والنشر سليم.</p></div>') +
        '<div class="ow-kpis">' +
        kpi(num(A.length), 'مقالًا', num(a7) + ' هذا الأسبوع · ' + num(a30) + ' خلال 30 يومًا') +
        kpi(usersErr ? '—' : num(U.length), 'مستخدمًا مسجلًا', usersErr ? 'تعذرت القراءة' : num(u7) + ' جديد · ' + num(act7) + ' نشط هذا الأسبوع') +
        kpi(usersErr ? '—' : num(U.filter(isSub).length), 'مشتركًا في البريد اليومي', usersErr ? 'تعذرت القراءة' : 'تصلهم رسالة الجديد كل صباح') +
        kpi(num(stats && stats.laws), 'نظامًا ولائحة', num(stats && stats.law_articles) + ' مادة') +
        kpi(num(stats && stats.orders), 'أمرًا وتعميمًا', num(stats && stats.projects) + ' مشروع نظام') +
        kpi(num(stats && stats.prec_rulings), 'حكمًا قضائيًا', num(stats && stats.prec_refs) + ' استنادًا إلى المواد') +
        kpi(num(stats && stats.madda), 'صفحة مادة مستقلة', num(stats && stats.bog) + ' مبدأ للإدارية العليا') +
        kpi(num(stats && stats.pages), 'صفحة في خريطة الموقع', '') +
        kpi(last ? runBadge(last) : '—', 'آخر نشر', last ? ago(last.updated_at) : '') +
        '</div>' +
        '<div class="ow-grid">' +
        card('المقالات المنشورة (آخر 60 يومًا)', cols(series(A, function (a) { return a.d; }, 60), 60)) +
        card('التسجيلات الجديدة (آخر 60 يومًا)', usersErr ? '<p class="ow-mu">غير متاحة.</p>' : cols(series(U, function (u) { return iso(u.since); }, 60), 60)) +
        '</div><div class="ow-grid">' +
        card('أحدث المقالات', '<ul class="ow-list">' + A.slice(0, 8).map(function (a) { return '<li><a href="/articles/' + a.s + '">' + esc(a.t) + '</a><small>' + esc(a.d) + ' · <a href="' + CMS + 'articles/entries/' + a.s + '">تحرير</a></small></li>'; }).join('') + '</ul>') +
        card('آخر المسجلين', usersErr ? '<p class="ow-mu">غير متاحة.</p>' : '<ul class="ow-list">' + U.slice().sort(function (x, y) { return (toDate(y.since) || 0) - (toDate(x.since) || 0); }).slice(0, 8).map(function (u) { return '<li><span>' + esc(u.name || (u.email || '').split('@')[0] || '—') + '</span><small>' + esc(PROV[u.provider] || u.provider || '') + ' · ' + esc(fmt(u.since)) + '</small></li>'; }).join('') + '</ul>') +
        '</div>';
    } else if (tab === 'ct') {
      var byCat = {}; A.forEach(function (a) { byCat[a.cn] = (byCat[a.cn] || 0) + 1; });
      var eg = A.filter(function (a) { return a.j === 'eg'; }).length;
      var cnt = function (f) { return A.filter(f).length; };
      box.innerHTML = '<div class="ow-kpis">' + kpi(num(A.length), 'مقالًا', num(A.length - eg) + ' سعودي · ' + num(eg) + ' مصري') +
        kpi(num(cnt(function (a) { return a.video; })), 'مقالًا فيه ريل', num(A.length - cnt(function (a) { return a.video; })) + ' بلا ريل') +
        kpi(num(cnt(function (a) { return a.laws; })), 'مقالًا مربوطًا بالمكتبة', '') +
        kpi(num(Math.round(A.reduce(function (s, a) { return s + a.w; }, 0) / (A.length || 1))), 'كلمة متوسط المقال', '') + '</div>' +
        '<div class="ow-grid">' + card('المقالات حسب التصنيف', bars(Object.keys(byCat).map(function (k) { return [k, byCat[k]]; }).sort(function (x, y) { return y[1] - x[1]; }))) +
        card('آخر الأنظمة المضافة أو المحدثة', '<ul class="ow-list">' + ((stats && stats.laws_recent) || []).map(function (l) { return '<li><a href="/saudi-laws/' + encodeURIComponent(l.s) + '">' + esc(l.t) + '</a><small>' + esc(l.u) + '</small></li>'; }).join('') + '</ul>') + '</div>' +
        card('كل المقالات', '<div class="ow-tools"><input type="search" class="ow-q" placeholder="ابحث في العناوين…" aria-label="بحث"><label><input type="checkbox" class="ow-gp"> الناقصة فقط</label></div>' +
          '<div class="ow-tw"><table class="ow-t"><thead><tr><th>المقال</th><th>التاريخ</th><th>التصنيف</th><th>الكلمات</th><th>ما ينقصه</th><th></th></tr></thead><tbody>' +
          A.map(function (a) {
            var g = artGaps(a);
            return '<tr data-q="' + esc((a.t + ' ' + a.s).toLowerCase()) + '" data-g="' + g.length + '"><td><a href="/articles/' + a.s + '">' + esc(a.t) + '</a>' + (a.j === 'eg' ? ' <span class="ow-b mu">مصري</span>' : '') + '</td><td>' + esc(a.d) + '</td><td>' + esc(a.cn) + '</td><td>' + num(a.w) + '</td>' +
              '<td>' + (g.length ? '<span class="ow-gap">' + g.join('، ') + '</span>' : '<span class="ow-b ok">✓ مكتمل</span>') + '</td><td><a href="' + CMS + 'articles/entries/' + a.s + '">تحرير</a></td></tr>';
          }).join('') + '</tbody></table></div>');
      var q = box.querySelector('.ow-q'), gp = box.querySelector('.ow-gp');
      var f = function () { var v = q.value.trim().toLowerCase(); Array.prototype.forEach.call(box.querySelectorAll('.ow-t tbody tr'), function (r) { r.hidden = (v && r.getAttribute('data-q').indexOf(v) < 0) || (gp.checked && r.getAttribute('data-g') === '0'); }); };
      q.oninput = f; gp.onchange = f;
    } else if (tab === 'us') {
      if (usersErr) {
        box.innerHTML = card('المستخدمون', usersErr === 'perm' ? '<p>قاعدة البيانات ترفض القراءة: يلزم نشر القواعد الجديدة (firestore.rules) من <a href="https://console.firebase.google.com/project/arablawyers-site/firestore/rules" target="_blank" rel="noopener">وحدة تحكم Firebase</a>.</p>' : '<p>تعذر تحميل المستخدمين الآن.</p>');
        return;
      }
      var pv = {}; U.forEach(function (u) { var k = PROV[u.provider] || u.provider || 'غير معروف'; pv[k] = (pv[k] || 0) + 1; });
      var n7 = U.filter(function (u) { return u.since && days(toDate(u.since)) <= 7; }).length, n30 = U.filter(function (u) { return u.since && days(toDate(u.since)) <= 30; }).length;
      var a1 = U.filter(function (u) { return u.last && days(toDate(u.last)) <= 1; }).length, a7b = U.filter(function (u) { return u.last && days(toDate(u.last)) <= 7; }).length;
      var sv = U.reduce(function (s, u) { return s + (u.saved || 0); }, 0);
      box.innerHTML = '<div class="ow-kpis">' + kpi(num(U.length), 'مستخدمًا', num(n7) + ' هذا الأسبوع · ' + num(n30) + ' خلال 30 يومًا') + kpi(num(a1), 'نشط اليوم', num(a7b) + ' نشط هذا الأسبوع') +
        kpi(num(sv), 'مادة محفوظة', 'إجمالي محفوظات المستخدمين') + kpi(num(U.filter(isSub).length), 'مشتركًا في البريد اليومي', num(U.filter(function (u) { return u.news === false; }).length) + ' رفض أو ألغى') + '</div>' +
        '<div class="ow-grid">' + card('وسيلة الدخول', bars(Object.keys(pv).map(function (k) { return [k, pv[k]]; }))) + card('التسجيلات (آخر 60 يومًا)', cols(series(U, function (u) { return iso(u.since); }, 60), 60)) + '</div>' +
        card('كل الحسابات', '<div class="ow-tools"><input type="search" class="ow-q" placeholder="ابحث بالاسم أو البريد…" aria-label="بحث"><button type="button" class="btn sm ow-csv">تنزيل CSV</button></div>' +
          '<div class="ow-tw"><table class="ow-t"><thead><tr><th>الاسم</th><th>البريد</th><th>الدخول عبر</th><th>التسجيل</th><th>آخر دخول</th><th>محفوظات</th><th>البريد اليومي</th></tr></thead><tbody>' +
          U.map(function (u) {
            return '<tr data-q="' + esc(((u.name || '') + ' ' + (u.email || '')).toLowerCase()) + '"><td>' + esc(u.name || '—') + '</td><td dir="ltr">' + esc(u.email || '—') + '</td><td>' + esc(PROV[u.provider] || u.provider || '—') + '</td><td>' + esc(fmt(u.since)) + '</td><td title="' + esc(fmt(u.last, 1)) + '">' + esc(ago(u.last)) + '</td><td>' + num(u.saved) + '</td><td>' + (isSub(u) ? '✓' : '✗') + '</td></tr>';
          }).join('') + '</tbody></table></div><p class="ow-mu">لا تظهر هنا المواد المحفوظة ولا الملاحظات الخاصة للمستخدمين؛ فهي لأصحابها وحدهم. ولتعطيل حساب أو حذفه: <a href="https://console.firebase.google.com/project/arablawyers-site/authentication/users" target="_blank" rel="noopener">مستخدمو Firebase</a>.</p>');
      var uq = box.querySelector('.ow-q'); uq.oninput = function () { var v = uq.value.trim().toLowerCase(); Array.prototype.forEach.call(box.querySelectorAll('.ow-t tbody tr'), function (r) { r.hidden = v && r.getAttribute('data-q').indexOf(v) < 0; }); };
      box.querySelector('.ow-csv').onclick = function () {
        var c = function (v) { return '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"'; };
        var rows = [['name', 'email', 'provider', 'registered', 'last_login', 'saved', 'newsletter']].concat(U.map(function (u) { return [u.name, u.email, u.provider, iso(u.since).slice(0, 10), iso(u.last).slice(0, 16), u.saved || 0, isSub(u) ? 'yes' : 'no']; }));
        var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + rows.map(function (r) { return r.map(c).join(','); }).join('\n')], { type: 'text/csv' }));
        a.download = 'arablawyers-users-' + new Date().toISOString().slice(0, 10) + '.csv'; document.body.appendChild(a); a.click(); a.remove();
      };
    } else if (tab === 'dp') {
      box.innerHTML = '<div class="ow-kpis">' + kpi(stats && stats.built ? ago(stats.built) : '—', 'آخر بناء للموقع', stats ? esc(fmt(stats.built, 1)) + (stats.sha ? ' · ' + esc(stats.sha) : '') : '') + '</div>' +
        '<div class="ow-grid">' +
        card('عمليات النشر الأخيرة', gh.runs && gh.runs.length ? '<ul class="ow-list">' + gh.runs.map(function (r) { return '<li><span>' + runBadge(r) + ' <a href="' + esc(r.html_url) + '" target="_blank" rel="noopener">' + esc((r.display_title || r.name || '').slice(0, 80)) + '</a></span><small>' + esc(ago(r.created_at)) + '</small></li>'; }).join('') + '</ul>' : '<p class="ow-mu">تعذر الوصول إلى GitHub الآن.</p>') +
        card('آخر التعديلات على الموقع', gh.commits && gh.commits.length ? '<ul class="ow-list">' + gh.commits.map(function (c) { return '<li><a href="' + esc(c.html_url) + '" target="_blank" rel="noopener">' + esc((c.commit.message || '').split('\n')[0].slice(0, 90)) + '</a><small>' + esc(ago(c.commit.author && c.commit.author.date)) + '</small></li>'; }).join('') + '</ul>' : '<p class="ow-mu">تعذر الوصول إلى GitHub الآن.</p>') +
        '</div>' + card('إعادة النشر يدويًا', '<p>كل حفظ في لوحة التحرير يُنشر تلقائيًا خلال دقيقتين. ولإعادة بناء الموقع دون تعديل: افتح <a href="https://github.com/' + REPO + '/actions/workflows/pages.yml" target="_blank" rel="noopener">سير عمل النشر</a> واضغط «Run workflow».</p>');
    } else if (tab === 'st') {
      var au = (stats && stats.auth) || {}, h = ctx.hash;
      box.innerHTML = '<div class="ow-grid">' +
        card('الحساب والتسجيل في الموقع', '<dl class="ow-dl"><dt>حجب نصوص الأنظمة</dt><dd>' + esc(GATE[au.gate] || au.gate || '—') + (au.gate === 'partial' ? ' (أول ' + num(au.free_articles) + ' مواد)' : '') + '</dd>' +
          '<dt>الحاسبات والأدوات</dt><dd>' + (au.gate_tools ? 'النتيجة بعد الدخول' : 'مفتوحة') + '</dd><dt>الدخول بفيسبوك</dt><dd>' + (au.facebook ? 'ظاهر للزوار' : 'مخفي (للاختبار: ?fbtest=1)') + '</dd></dl>' +
          '<a class="btn sm" href="' + CMS + 'settings/entries/auth">تعديل هذه الإعدادات</a>') +
        card('هذا الجهاز', '<label class="ow-sw"><input type="checkbox" class="ow-trk"' + (pref('al_owner_track') ? '' : ' checked') + '> لا تحتسب زياراتي من هذا المتصفح في إحصاءات الزوار</label>' +
          '<label class="ow-sw"><input type="checkbox" class="ow-bar-s"' + (pref('al_owner_hidebar') ? '' : ' checked') + '> أظهر شريط المالك 👑 في صفحات الموقع</label><p class="ow-mu ow-saved" aria-live="polite"></p>') +
        '</div>' +
        card('حسابات المالك', '<p>أنت داخل الآن بحساب <b dir="ltr">' + esc(ctx.user.email) + '</b> (' + esc(PROV[(ctx.user.providerData[0] || {}).providerId] || '') + ').</p>' +
          '<p>يُعرف المالك ببصمة مشفّرة لبريده لا بالبريد نفسه، فلا يظهر بريدك في ملفات الموقع العامة. ولإضافة حساب آخر لك (بريد آخر أو حساب فيسبوك ببريد موثق): ادخل به وافتح هذه الصفحة فتظهر بصمته، ثم تُضاف إلى owners في content/auth.json وإلى firestore.rules.</p>' +
          '<p class="ow-mu">بصمة هذا الحساب: <code dir="ltr">' + esc(h.slice(0, 16)) + '…</code></p>');
      box.querySelector('.ow-trk').onchange = function () { pref('al_owner_track', !this.checked); box.querySelector('.ow-saved').textContent = 'حُفظ. يسري من الصفحة التالية.'; };
      box.querySelector('.ow-bar-s').onchange = function () { pref('al_owner_hidebar', !this.checked); if (this.checked) drawBar(); else if (bar) { bar.remove(); bar = null; } box.querySelector('.ow-saved').textContent = 'حُفظ.'; };
    } else if (tab === 'rq') {
      // طلبات الخدمة من /request (Firestore requests/{id}). المالك يغيّر الحالة والملاحظة الداخلية فقط، وفق firestore.rules.
      var RS = [['new', 'جديد'], ['review', 'قيد المراجعة'], ['accepted', 'مقبول'], ['paid', 'مدفوع، قيد التنفيذ'], ['done', 'مكتمل'], ['declined', 'معتذر عنه'], ['refunded', 'رُدّ المبلغ']];
      box.innerHTML = '<p>جارٍ تحميل الطلبات…</p>';
      ctx.db.collection('requests').orderBy('at', 'desc').limit(500).get().then(function (s) {
        var R = []; s.forEach(function (d) { var x = d.data(); x.id = d.id; R.push(x); });
        var n = function (k) { return R.filter(function (x) { return x.status === k; }).length; };
        box.innerHTML = '<div class="ow-kpis">' + kpi(num(R.length), 'طلبًا', '') + kpi(num(n('new')), 'جديدًا', 'لم يُراجع') + kpi(num(n('review')), 'قيد المراجعة', '') + kpi(num(n('accepted')), 'مقبولًا', num(n('done')) + ' مكتمل') + '</div>' +
          (R.length ? R.map(function (x) {
            return '<section class="acc-card ow-c" data-id="' + esc(x.id) + '"><h2>' + esc(x.subject) + '</h2>' +
              '<p class="ow-mu">' + esc(x.svc === 'support' ? 'بلاغ دعم من الموقع' : x.svc) + ' · ' + esc(fmt(x.at, 1)) + ' · ' + esc(x.name || '') + ' · <span dir="ltr">' + esc(x.phone) + '</span> · <span dir="ltr">' + esc(x.email || '') + '</span></p>' +
              '<p style="white-space:pre-wrap">' + esc(x.details) + '</p>' +
              (x.parties ? '<p><b>الأطراف الآخرون (لفحص التعارض):</b> ' + esc(x.parties) + '</p>' : '') +
              (x.startNow ? '<p class="ow-b">طلب العميل البدء في التنفيذ فورًا، وأُشعر بسقوط حق العدول عند اكتمال التنفيذ.</p>' : '<p class="ow-b">لم يطلب البدء الفوري: لا يبدأ التنفيذ قبل انقضاء سبعة أيام من التعاقد.</p>') +
              (x.withdrawn ? '<p class="ow-b">⚠ أبلغ العميل بالعدول ' + esc(fmt(x.withdrawnAt, 1)) + ': يُرد المبلغ خلال 14 يومًا بطريقة الدفع نفسها.</p>' : '') +
              (x.agreed ? '<p class="ow-b ok">✓ وافق العميل على ' + (/^ai-/.test(x.svc) ? 'شروط الباقة ' : 'عقد الأتعاب ') + esc(fmt(x.agreedAt, 1)) + ' (إصدار ' + esc(x.agreedVer || '') + ')</p>' : '') +
              '<label>الحالة <select class="rq-s">' + RS.map(function (o) { return '<option value="' + o[0] + '"' + (o[0] === x.status ? ' selected' : '') + '>' + o[1] + '</option>'; }).join('') + '</select></label>' +
              '<label>رابط الدفع (يظهر للعميل بعد موافقته على العقد؛ https فقط)<input class="rq-p" dir="ltr" maxlength="500" value="' + esc(x.payUrl || '') + '"></label>' +
              '<label>ملاحظة داخلية (لا تظهر للعميل)<textarea class="rq-n" rows="2" maxlength="4000">' + esc(x.note || '') + '</textarea></label>' +
              '<button type="button" class="btn ghost rq-v">حفظ</button> <small class="rq-m"></small></section>';
          }).join('') : card('طلبات الخدمة', '<p class="ow-mu">لا طلبات بعد.</p>'));
        Array.prototype.forEach.call(box.querySelectorAll('.rq-v'), function (b) {
          b.onclick = function () {
            var c = b.closest('section'), m = c.querySelector('.rq-m');
            ctx.db.collection('requests').doc(c.getAttribute('data-id')).update({ status: c.querySelector('.rq-s').value, note: c.querySelector('.rq-n').value, payUrl: c.querySelector('.rq-p').value.trim() })
              .then(function () { m.textContent = 'حُفظ.'; }).catch(function () { m.textContent = 'تعذر الحفظ.'; });
          };
        });
      }).catch(function (e) {
        box.innerHTML = card('طلبات الخدمة', (e && e.code) === 'permission-denied'
          ? '<p>قاعدة البيانات ترفض القراءة: يلزم نشر القواعد الجديدة (firestore.rules) من <a href="https://console.firebase.google.com/project/arablawyers-site/firestore/rules" target="_blank" rel="noopener">وحدة تحكم Firebase</a>.</p>'
          : '<p>تعذر تحميل الطلبات الآن.</p>');
      });
    } else if (tab === 'of') {
      // مكاتب برنامج الإدارة: بيانات التشغيل وحدها، والمحتوى معمّى لا يُقرأ من هنا. تُفعَّل المدة بعد السداد
      box.innerHTML = '<p>جارٍ تحميل المكاتب…</p>';
      // ومعها طلبات الاشتراك القائمة: كل طلب بجانب مكتب صاحبه، ومن سدد ولم ينشئ مكتبًا يظهر وحده
      Promise.all([ctx.db.collection('offices').get(), ctx.db.collection('requests').get().catch(function () { return { forEach: function () {} }; })]).then(function (two) {
        // مساحة ملفات كل مكتب من usage/files، ومجموعها أمام حد الخطة المجانية (1 غيغابايت للقاعدة كلها)
        return Promise.all(two[0].docs.map(function (d) { return d.ref.collection('usage').doc('files').get().then(function (f) { return [d.id, f.exists ? f.data().b || 0 : 0]; }).catch(function () { return [d.id, 0]; }); })).then(function (f) { two.push(f); return two; });
      }).then(function (two) {
        var FS = {}, FT = 0, mb = function (b) { return (b / 1048576).toFixed(1); }; two[2].forEach(function (f) { FS[f[0]] = f[1]; FT += f[1]; });
        var s = two[0], RQ = {}, PL = { 'plan-office-m': 'الشهري للبرنامج', 'plan-office-y': 'السنوي للبرنامج', 'plan-monthly': 'الشهري مع الاستشارات', 'plan-yearly': 'السنوي مع الاستشارات' }, RS = { 'new': 'جديد', review: 'قيد المراجعة', accepted: 'مقبول، بانتظار السداد', paid: 'وصل السداد: فعّل الاشتراك ثم اجعل الطلب «مكتمل»' };
        two[1].forEach(function (d) { var x = d.data(), o = RQ[x.uid]; if (/^plan-/.test(x.svc) && RS[x.status] && !x.withdrawn && (!o || (toDate(x.at) || 0) > (toDate(o.at) || 0))) RQ[x.uid] = x; });
        var R = [], by = {}, now = Date.now(); U.forEach(function (u) { by[u.uid] = u; }); s.forEach(function (d) { var x = d.data(); x.id = d.id; x.u = toDate(x.until) || new Date(0); R.push(x); });
        R.sort(function (a, b) { return (toDate(b.at) || 0) - (toDate(a.at) || 0); });
        var nm = function (id) { var u = by[id] || {}; return esc(u.name || '') + ' <span dir="ltr">' + esc(u.email || id) + '</span>'; }, n = function (f) { return R.filter(f).length; };
        var lone = Object.keys(RQ).filter(function (u) { return !R.some(function (x) { return x.id === u; }); });
        box.innerHTML = '<div class="ow-kpis">' + kpi(num(R.length), 'مكتبًا', '') + kpi(num(n(function (x) { return x.plan === 'sub' && x.u > now; })), 'اشتراكًا ساريًا', '') + kpi(num(n(function (x) { return x.plan === 'trial' && x.u > now; })), 'في التجربة', '') + kpi(num(n(function (x) { return x.u <= now; })), 'انتهت مدته', '') + kpi(mb(FT), 'ميغابايت ملفات من 1024', FT > 600 * 1048576 ? 'اقتربت القاعدة من حد الخطة المجانية' : '') + '</div>' +
          (lone.length ? card('طلبات اشتراك لم يُنشئ أصحابها مكتبًا', '<p class="ow-mu">لا يُفعَّل الاشتراك إلا على مكتب قائم. اطلب من صاحب الطلب إنشاء مكتبه من /office بالحساب نفسه.</p><ul>' + lone.map(function (u) { return '<li>' + nm(u) + ': ' + esc((PL[RQ[u].svc] || '') + '، ' + RS[RQ[u].status]) + '</li>'; }).join('') + '</ul>') : '') +
          (R.length ? R.map(function (x) {
            return '<section class="acc-card ow-c" data-id="' + esc(x.id) + '"><h2>' + nm(x.id) + '</h2><p class="ow-mu">أُنشئ ' + esc(fmt(x.at)) + (x.closing ? ' · قيد الإغلاق' : '') + '</p>' + (RQ[x.id] ? '<p><b>طلب الاشتراك ' + esc(PL[RQ[x.id].svc] || '') + ':</b> ' + esc(RS[RQ[x.id].status]) + '</p>' : '') +
              '<label>الخطة <select class="of-p"><option value="trial">تجربة</option><option value="sub"' + (x.plan === 'sub' ? ' selected' : '') + '>اشتراك</option></select></label>' +
              '<label>سارٍ حتى <input type="date" class="of-u" value="' + esc(iso(x.u).slice(0, 10)) + '"></label><label>المستخدمون <input type="number" min="1" max="60" class="of-s" value="' + esc(x.seats) + '"></label>' +
              '<label>حصة الاشتراك من المساعد في الشهر، بالدولار (0: الحصة العامة للأسئلة، ولا صياغة) <input type="number" min="0" class="of-a" value="' + esc(x.ai || 0) + '"></label>' +
              '<label>مساحة الملفات بالميغابايت (المستعمل ' + mb(FS[x.id] || 0) + ') <input type="number" min="0" max="100000" class="of-f" placeholder="' + (x.plan === 'sub' ? 100 : 20) + '" value="' + esc(x.fq == null ? '' : x.fq) + '"></label>' +
              '<p>الأعضاء (علّم من تحققت من ترخيصه):</p>' + x.uids.map(function (u) { return '<label class="ow-sw"><input type="checkbox" class="of-v" value="' + esc(u) + '"' + ((x.ver || []).indexOf(u) > -1 ? ' checked' : '') + '> ' + nm(u) + ' (' + esc({ admin: 'مدير', lawyer: 'محامٍ', trainee: 'متدرب', staff: 'إداري', finance: 'محاسب' }[x.roles[u]] || '') + ')</label>'; }).join('') +
              '<button type="button" class="btn sm of-m" data-n="1" data-s="3">فعّل الاشتراك الشهري</button> <button type="button" class="btn sm of-m" data-n="12" data-s="6">فعّل الاشتراك السنوي</button> <button type="button" class="btn ghost of-w">حفظ</button> <small class="rq-m" aria-live="polite"></small></section>';
          }).join('') : card('المكاتب', '<p class="ow-mu">لا مكاتب بعد.</p>'));
        Array.prototype.forEach.call(box.querySelectorAll('section[data-id]'), function (c) {
          var g = function (k) { return c.querySelector(k); };
          // التفعيل يملأ الخانات من آخر المدة السارية أو من اليوم، ثم يُضغط «حفظ»
          Array.prototype.forEach.call(c.querySelectorAll('.of-m'), function (b) { b.onclick = function () { var d = new Date(Math.max(now, g('.of-p').value === 'sub' && g('.of-u').value ? new Date(g('.of-u').value + 'T12:00') : 0)); var dd = d.getDate(); d.setMonth(d.getMonth() + +b.dataset.n); if (d.getDate() !== dd) d.setDate(0); g('.of-u').value = iso(d).slice(0, 10); g('.of-p').value = 'sub'; g('.of-s').value = Math.max(+b.dataset.s, c.querySelectorAll('.of-v').length); g('.rq-m').textContent = 'راجع المدة ثم اضغط «حفظ».'; }; });
          g('.of-w').onclick = function () {
            var q = g('.of-f').value;
            ctx.db.collection('offices').doc(c.getAttribute('data-id')).update(Object.assign(q === '' ? {} : { fq: Math.round(+q) }, { plan: g('.of-p').value, until: new Date(g('.of-u').value + 'T23:59:59'), seats: Math.round(+g('.of-s').value), ai: +g('.of-a').value || 0, ver: Array.prototype.map.call(c.querySelectorAll('.of-v:checked'), function (i) { return i.value; }) }))
              .then(function () { g('.rq-m').textContent = 'حُفظ.'; }).catch(function () { g('.rq-m').textContent = 'تعذر الحفظ. راجع القيم.'; });
          };
        });
      }).catch(function () { box.innerHTML = card('المكاتب', '<p>تعذر تحميل المكاتب. إن تكرر ذلك فتأكد من نشر firestore.rules من وحدة تحكم Firebase.</p>'); });
    } else if (tab === 'ai') {
      // المساعد: اشتراكات الأفراد (subs)، ومسودات غير المحامين قبل تسليمها (reviews). docs/ASSISTANT.md
      box.innerHTML = '<p>جارٍ التحميل…</p>';
      var js = function (u) { return new Promise(function (ok, no) { var e = document.createElement('script'); e.src = u; e.onload = ok; e.onerror = no; document.head.appendChild(e); }); };
      var who = {}; U.forEach(function (u) { who[u.uid] = u; });
      var ow = function (id) { var u = who[id] || {}; return esc(u.name || '') + ' <span dir="ltr">' + esc(u.email || id) + '</span>'; };
      Promise.all([ctx.db.collection('subs').get(), ctx.db.collection('reviews').where('status', '==', 'new').get(), window.ALDRAFT || js('/static/assistant-doc.js'), fetch('/static/assistant.css').then(function (r) { return r.text(); }), ctx.db.collection('requests').get().catch(function () { return { forEach: function () {} }; })]).then(function (z) {
        var S = [], R = [], now = Date.now(); z[0].forEach(function (d) { var x = d.data(); x.id = d.id; x.u = toDate(x.until) || new Date(0); S.push(x); }); z[1].forEach(function (d) { var x = d.data(); x.id = d.id; R.push(x); });
        // طلبات باقات المساعد القائمة: تظهر مع صاحبها، ومن لا اشتراك له يُضاف له صف ليُفعَّل
        var AP = window.ALPLANS || [], RQ = {}, RS = { 'new': 'جديد', review: 'قيد المراجعة', accepted: 'مقبول، بانتظار الموافقة والسداد', paid: 'وصل السداد: فعّل الباقة، وأبقِ الطلب «مدفوع» سبعة أيام ليبقى زر العدول لصاحبه' };
        z[4].forEach(function (d) { var x = d.data(), o = RQ[x.uid]; if (/^ai-/.test(x.svc) && RS[x.status] && !x.withdrawn && (!o || (toDate(x.at) || 0) > (toDate(o.at) || 0))) RQ[x.uid] = x; });
        Object.keys(RQ).forEach(function (u) { if (!S.some(function (x) { return x.id === u; })) S.push({ id: u, u: new Date(0) }); });
        var pl = function (svc) { var m = /^ai-(\w+)-([my])$/.exec(svc) || [], p = AP.filter(function (x) { return x.id === m[1]; })[0]; return (p ? p.t : svc) + (m[2] === 'y' ? ' السنوية' : ' الشهرية'); };
        S.sort(function (a, b) { return a.u - b.u; }); R.sort(function (a, b) { return (toDate(a.at) || 0) - (toDate(b.at) || 0); });
        if (!document.getElementById('ow-ask')) document.head.insertAdjacentHTML('beforeend', '<style id="ow-ask">' + z[3] + '</style>');
        var row = function (x) { return '<section class="acc-card ow-c" data-sub="' + esc(x.id) + '"><h2>' + ow(x.id) + '</h2>' + (RQ[x.id] ? '<p><b>طلب الباقة ' + esc(pl(RQ[x.id].svc)) + ':</b> ' + esc(RS[RQ[x.id].status]) + '</p>' : '') + (AP.length ? '<p>تفعيل: ' + AP.map(function (p) { return '<button type="button" class="btn sm as-p" data-usd="' + (+p.usd) + '" data-n="1">' + esc(p.t) + ' شهرًا</button> <button type="button" class="btn sm ghost as-p" data-usd="' + (+p.usd) + '" data-n="12">سنة</button>'; }).join(' ') + '</p>' : '') + '<label>سارٍ حتى <input type="date" class="as-u" value="' + esc(x.u > 0 ? iso(x.u).slice(0, 10) : '') + '"></label><label class="ow-sw"><input type="checkbox" class="as-l"' + (x.lawyer ? ' checked' : '') + '> محامٍ تحققت من ترخيصه (يتسلم مسوداته فورًا)</label><label>حده في الشهر بالدولار <input type="number" min="0" max="200" class="as-a" value="' + esc(x.ai || 0) + '"></label><button type="button" class="btn ghost as-w">حفظ</button> <small class="rq-m" aria-live="polite"></small></section>'; };
        box.innerHTML = '<div class="ow-kpis">' + kpi(num(R.length), 'مسودة تنتظر المراجعة', '') + kpi(num(S.filter(function (x) { return x.u > now; }).length), 'اشتراكًا ساريًا', '') + '</div>' +
          card('إضافة مشترك', '<form class="as-new"><label>بريد الحساب <input type="email" dir="ltr" required></label> <button class="btn sm">إضافة</button> <small class="rq-m" aria-live="polite"></small></form><p class="ow-mu">الحد 0 يعني الحد العام في content/assistant.json (subUsd). ولا يعمل شيء من هذا ما دام subs=false فيه.</p>') +
          R.map(function (x, i) { return '<section class="acc-card ow-c" data-rev="' + i + '"><h2>' + esc(x.kind || 'مسودة') + '</h2><p class="ow-mu">' + ow(x.uid) + ' · ' + esc(fmt(x.at, 1)) + '</p><details><summary>طلبه</summary><p style="white-space:pre-wrap">' + esc(x.ask) + '</p></details><div class="ar-g"></div><div class="al-doc" contenteditable="true"></div><details><summary>المصادر</summary><ol class="ar-s"></ol></details><label>ملاحظة تظهر له <textarea class="ar-n" rows="2" maxlength="4000"></textarea></label><label>اسم المحامي المراجع <input class="ar-b" maxlength="120" value="' + esc(ctx.user.displayName || '') + '"></label><button type="button" class="btn ar-y">اعتماد وتسليم</button> <button type="button" class="btn ghost ar-x">رفض</button> <small class="rq-m" aria-live="polite"></small></section>'; }).join('') + S.map(row).join('');
        R.forEach(function (x, i) {
          var c = box.querySelector('[data-rev="' + i + '"]'), g = function (k) { return c.querySelector(k); }, o = {}; try { o = JSON.parse(x.draft); } catch (e) {}
          // المسودة مكتوبة برمز صاحبها، فلا يوثق بشكلها
          ['sections', 'gaps', 'sources'].forEach(function (k) { if (!o || !Array.isArray(o[k])) { o = o || {}; o[k] = []; } }); o.sections = o.sections.filter(function (s) { return s && Array.isArray(s.paragraphs); });
          var con = (o.sections || []).filter(function (s) { return s.kind === 'contrary'; });
          try { g('.al-doc').innerHTML = ALDRAFT.html(ALDRAFT.build(o)); } catch (e) { o = {}; con = []; g('.al-doc').innerHTML = '<p>تعذر عرض المسودة.</p>'; }
          g('.ar-g').innerHTML = ((o.gaps || []).length || con.length ? '<ul>' + (o.gaps || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + con.map(function (s) { return s.paragraphs.map(function (p) { return '<li><b>اتجاه مخالف:</b> ' + esc(p.text) + '</li>'; }).join(''); }).join('') + '</ul>' : '');
          g('.ar-s').innerHTML = (o.sources || []).map(function (s) { return '<li value="' + (+s.n || 0) + '">' + (/^https:\/\//.test(s.url || '') ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + (s.status ? ' · ' + esc(s.status) : '') + '</li>'; }).join('');
          var put = function (d) { d.done = new Date().toISOString(); d.note = g('.ar-n').value.trim(); d.by = g('.ar-b').value.trim(); if (d.status === 'approved' && !d.by) { g('.rq-m').textContent = 'اكتب اسم المحامي المراجع.'; return; } ctx.db.collection('reviews').doc(x.id).update(d).then(function () { c.innerHTML = '<p>' + (d.status === 'approved' ? 'اعتُمدت وظهرت لصاحبها في «مستنداتي المعتمدة».' : 'رُفضت.') + '</p>'; }, function () { g('.rq-m').textContent = 'تعذر الحفظ.'; }); };
          // المراجع مسؤول عما يعتمده، فلا يُسلَّم مستند فيه موضع لم يُستكمل دون علمه
          g('.ar-y').onclick = function () { var b = ALDRAFT.read(g('.al-doc')).filter(function (p, k) { return !(k === 0 && p.k === 'small'); }), n = (ALDRAFT.plain(b).match(/\[[^\[\]]{2,160}\]/g) || []).length; if (n && !this.dataset.ok) { this.dataset.ok = 1; g('.rq-m').textContent = 'بقي ' + n + ' موضعًا بين معقوفين لصاحب الطلب أن يكمله. اضغط ثانية للتأكيد.'; return; } put({ status: 'approved', final: JSON.stringify(b) }); };
          g('.ar-x').onclick = function () { put({ status: 'declined' }); };
        });
        var bind = function (c) {
          // تملأ الخانات من آخر المدة المحفوظة السارية، أو من اليوم فتنتهي قبل مثله بيوم، ثم يُضغط «حفظ»
          Array.prototype.forEach.call(c.querySelectorAll('.as-p'), function (b) { b.onclick = function () {
            var f = c.querySelector('.as-u'), old = f.defaultValue ? new Date(f.defaultValue + 'T12:00') : 0, live = old && old >= new Date(iso(new Date()).slice(0, 10) + 'T00:00'), d = live ? old : new Date(Date.now() - 864e5), dd = d.getDate();
            d.setMonth(d.getMonth() + +b.dataset.n); if (d.getDate() !== dd) d.setDate(0);
            f.value = iso(d).slice(0, 10); c.querySelector('.as-a').value = b.dataset.usd; c.querySelector('.rq-m').textContent = (live ? 'مُدّد من آخر المدة السارية. ' : '') + 'راجع المدة والحصة ثم اضغط «حفظ».';
          }; });
          c.querySelector('.as-w').onclick = function () { var g = function (k) { return c.querySelector(k); }, m = g('.rq-m'); if (!g('.as-u').value) { m.textContent = 'حدد نهاية الاشتراك.'; return; } ctx.db.collection('subs').doc(c.getAttribute('data-sub')).set({ until: new Date(g('.as-u').value + 'T23:59:59'), lawyer: g('.as-l').checked, ai: +g('.as-a').value || 0, at: new Date() }).then(function () { g('.as-u').defaultValue = g('.as-u').value; m.textContent = 'حُفظ.'; }, function () { m.textContent = 'تعذر الحفظ.'; }); }; };
        Array.prototype.forEach.call(box.querySelectorAll('[data-sub]'), bind);
        box.querySelector('.as-new').onsubmit = function (e) { e.preventDefault(); var v = this.querySelector('input').value.trim().toLowerCase(), u = U.filter(function (x) { return (x.email || '').toLowerCase() === v; })[0], m = this.querySelector('.rq-m'); if (!u) { m.textContent = 'لا حساب بهذا البريد. يسجل المشترك في الموقع أولًا.'; return; } if (box.querySelector('[data-sub="' + u.uid + '"]')) { m.textContent = 'هو مضاف أدناه.'; return; } m.textContent = 'أُضيف في آخر الصفحة. حدد مدته ثم احفظ.'; box.insertAdjacentHTML('beforeend', row({ id: u.uid, u: new Date(0) })); bind(box.lastElementChild); };
      }).catch(function () { box.innerHTML = card('المساعد', '<p>تعذر التحميل. إن تكرر ذلك فتأكد من نشر firestore.rules من وحدة تحكم Firebase.</p>'); });
    } else if (tab === 'ln') {
      box.innerHTML = LINKS.map(function (g) {
        return card(g[0], '<div class="ow-links">' + g[1].map(function (l) { var ext = /^https?:/.test(l[0]); return '<a href="' + esc(l[0]) + '"' + (ext ? ' target="_blank" rel="noopener"' : '') + '><b>' + esc(l[1]) + '</b>' + (l[2] ? '<small>' + esc(l[2]) + '</small>' : '') + '</a>'; }).join('') + '</div>');
      }).join('');
    }
  }

  window.ALOWNER = {
    init: function (c) { ctx = c; drawBar(); dash(); },
    off: function () { if (bar) { bar.remove(); bar = null; } }
  };
})();
