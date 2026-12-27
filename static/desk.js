/* مكتب المشترك (يُحمَّل بعد الدخول من auth.js): ملفات القضايا، والتظليل، والمتابعة والتنبيه، والمواعيد، ومشاركة الملف مع الفريق، والتصدير Word وPDF.
   كل البيانات في Firestore تحت users/{uid} ولا يراها إلا صاحبها، والملف المشترك في shared/{id} لأعضائه وحدهم (firestore.rules). */
(function () {
  'use strict';
  var A = null, F = {}, W = {}, D = {}, R = {}, S = {}, ready = false, topics = null, fps = null, cur = null;
  var law = document.querySelector('.law'), VER = (window.ALAUTH || {}).ver || '';
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var each = function (l, f) { Array.prototype.forEach.call(l, f); };
  var el = function (tag, cls, h) { var e = document.createElement(tag); if (cls) e.className = cls; if (h != null) e.innerHTML = h; return e; };
  var now = function () { return A.firebase.firestore.FieldValue.serverTimestamp(); };
  var enc = function (s) { return encodeURIComponent(s).replace(/\./g, '%2E'); };
  var me = function (c) { return A.db.collection('users').doc(A.user.uid).collection(c); };
  var mail = function () { return (A.user.email || '').trim().toLowerCase(); };
  var myName = function () { return (A.user.displayName || mail().split('@')[0] || '').slice(0, 120); };
  var keys = function (o) { return Object.keys(o); };
  var byName = function (o) { return keys(o).sort(function (a, b) { return String(o[a].name).localeCompare(String(o[b].name), 'ar'); }); };
  function toast(t) { var x = el('div', 'dk-toast'); x.setAttribute('role', 'status'); x.textContent = t; document.body.appendChild(x); setTimeout(function () { x.remove(); }, 3200); }
  var oops = function () { toast('ما انحفظ، جرّب مرة ثانية.'); };
  function js(src, test) { return test() ? Promise.resolve() : new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src + '?v=' + VER; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  var docx = function () { return js('/static/docx.js', function () { return !!window.ALDOCX; }); };
  var get = function (u) { return fetch(u + '?v=' + VER).then(function (r) { if (!r.ok) throw 0; return r.json(); }); };

  // ---- التواريخ ----
  function todayIso() { return new Date(Date.now() + 3 * 36e5).toISOString().slice(0, 10); } // توقيت الرياض
  function left(d) { return Math.round((Date.parse(d + 'T00:00:00Z') - Date.parse(todayIso() + 'T00:00:00Z')) / 864e5); }
  function dfmt(d, o) { try { return new Intl.DateTimeFormat('ar-SA-u-ca-' + (o || 'gregory') + '-nu-latn', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' }).format(new Date(d + 'T00:00:00Z')); } catch (e) { return d; } }
  var both = function (d) { return dfmt(d) + 'م (' + dfmt(d, 'islamic-umalqura') + ')'; };
  function leftTxt(n) { return n < 0 ? 'انقضى' : n === 0 ? 'اليوم' : n === 1 ? 'غدًا' : n === 2 ? 'بعد يومين' : 'بعد ' + n + (n <= 10 ? ' أيام' : ' يومًا'); }

  // ---- نافذة عامة ----
  function dialog(title, html) {
    var d = el('dialog', 'al-modal dk-dlg', '<form method="dialog" class="x"><button aria-label="إغلاق">×</button></form><h2>' + esc(title) + '</h2>' + html);
    d.setAttribute('dir', 'rtl'); d.setAttribute('aria-label', title); document.body.appendChild(d); d.addEventListener('close', function () { d.remove(); });
    if (d.showModal) d.showModal(); else d.setAttribute('open', ''); return d;
  }

  // ---- ملفات القضايا ----
  function newFolder(name) {
    name = String(name || '').trim().slice(0, 120); if (!name) return Promise.reject();
    var ref = me('folders').doc(), d = { name: name, note: '', at: now() };
    return ref.set(d).then(function () { F[ref.id] = d; return ref.id; });
  }
  var inFolder = function (id) { return keys(A.items).filter(function (k) { return (A.items[k].folders || []).indexOf(id) > -1; }).map(function (k) { return A.items[k]; }); };
  function idOf(d) { return d.law + '#' + d.aid; }
  // حفظ مادة أو وثيقة مع تعديل حقول بعينها دون مساس ببقيتها
  function save(base, patch) {
    var id = idOf(base), old = A.items[id], d = old ? {} : { law: base.law, title: (base.title || '').slice(0, 500), aid: base.aid, label: (base.label || '').slice(0, 300), note: '', at: now() };
    if (!old && base.url) { d.url = base.url; d.kind = base.kind || 'page'; }
    for (var k in patch) d[k] = patch[k];
    return me('items').doc(enc(id)).set(d, { merge: true }).then(function () { var n = A.items[id] = A.items[id] || {}; for (var k in d) n[k] = d[k]; A.changed(id); return n; });
  }
  function sharedPut(sid, d) {
    var x = { law: d.law, title: d.title || '', aid: d.aid, label: d.label || '', note: '', at: now(), uid: A.user.uid, by: myName() };
    if (d.url) { x.url = d.url; x.kind = d.kind || 'page'; }
    return A.db.collection('shared').doc(sid).collection('items').doc(enc(idOf(d))).set(x).then(function () { if (S[sid].items) S[sid].items[enc(idOf(d))] = x; });
  }
  function picker(base) {
    var d = dialog('إضافة إلى ملف قضية', '<p class="dk-sub">' + esc(base.label ? base.label + ' من ' + base.title : base.title) + '</p><div class="dk-list"></div>' +
      '<form class="dk-new"><input type="text" maxlength="120" placeholder="اسم ملف جديد، مثل: قضية المقاولة" aria-label="اسم ملف جديد"><button class="btn sm">إنشاء وإضافة</button></form><p class="msg" aria-live="polite"></p>');
    var box = d.querySelector('.dk-list'), msg = d.querySelector('.msg');
    function draw() {
      var it = A.items[idOf(base)] || {}, on = it.folders || [];
      box.innerHTML = byName(F).map(function (f) { return '<label><input type="checkbox" value="' + f + '"' + (on.indexOf(f) > -1 ? ' checked' : '') + '> ' + esc(F[f].name) + '</label>'; }).join('') +
        byName(S).map(function (s) { return '<label class="sh"><button type="button" class="btn sm ghost" data-s="' + s + '">أضف</button> ' + esc(S[s].name) + ' <small>ملف مشترك</small></label>'; }).join('') ||
        '<p class="acc-empty">ما عندك ملفات إلى الآن. اكتب اسم أول ملف تحت.</p>';
      each(box.querySelectorAll('input'), function (i) {
        i.onchange = function () {
          var l = ((A.items[idOf(base)] || {}).folders || []).filter(function (x) { return x !== i.value && F[x]; }); if (i.checked) l.push(i.value);
          if (l.length > 20) { i.checked = false; msg.textContent = 'الحد عشرون ملفًا للمادة الواحدة.'; return; }
          save(base, { folders: l }).then(function () { msg.textContent = i.checked ? 'أُضيفت.' : 'أُزيلت من الملف.'; }).catch(function () { i.checked = !i.checked; msg.textContent = 'ما انحفظ.'; });
        };
      });
      each(box.querySelectorAll('[data-s]'), function (b) { b.onclick = function () { sharedPut(b.getAttribute('data-s'), base).then(function () { msg.textContent = 'انضافت للملف المشترك. وملاحظاتك الخاصة ما تنتقل له.'; }).catch(function () { msg.textContent = 'ما انضافت، جرّب مرة ثانية.'; }); }; });
    }
    d.querySelector('.dk-new').onsubmit = function (e) {
      e.preventDefault(); var i = this.querySelector('input');
      newFolder(i.value).then(function (id) { i.value = ''; return save(base, { folders: ((A.items[idOf(base)] || {}).folders || []).concat(id).slice(-20) }); }).then(function () { msg.textContent = 'أُنشئ الملف وأُضيفت.'; draw(); }).catch(function () { msg.textContent = 'اكتب اسم الملف ثم أعد المحاولة.'; });
    };
    draw();
  }

  // ---- التظليل ----
  // يُحفظ موضع العبارة ونصها؛ فإذا تغيّر نص المادة بُحث عن العبارة نفسها، وإن لم توجد بقيت في «حسابي» دون عرضها على المادة
  var COL = { y: 'أصفر', g: 'أخضر', b: 'أزرق', p: 'وردي' };
  var hls = function (d) { try { var l = JSON.parse((d && d.hl) || '[]'); return Array.isArray(l) ? l : []; } catch (e) { return []; } };
  var box = function (a) { return a.querySelector('.abody .v-cur') || a.querySelector('.abody > p'); };
  function unpaint(b) { each(b.querySelectorAll('mark.hl'), function (m) { while (m.firstChild) m.parentNode.insertBefore(m.firstChild, m); m.remove(); }); b.normalize(); }
  function paint(a) {
    var b = box(a); if (!b || !A) return; unpaint(b);
    var t = b.textContent;
    hls(A.items[A.slug + '#' + a.id]).forEach(function (h, i) {
      var s = h.s; if (t.substr(s, h.q.length) !== h.q) s = t.indexOf(h.q); if (s < 0) return;
      var e = s + h.q.length, pos = 0, tw = document.createTreeWalker(b, NodeFilter.SHOW_TEXT), n, parts = [];
      while ((n = tw.nextNode())) { var L = n.nodeValue.length; if (pos < e && pos + L > s) parts.push([n, Math.max(0, s - pos), Math.min(L, e - pos)]); pos += L; }
      parts.forEach(function (p) { var r = document.createRange(); r.setStart(p[0], p[1]); r.setEnd(p[0], p[2]); var m = el('mark', 'hl ' + (COL[h.c] ? h.c : 'y')); m.setAttribute('data-i', i); try { r.surroundContents(m); } catch (x) {} });
    });
  }
  function base(a) { var h = a.querySelector('.ah a') || a.querySelector('.ah'); return { law: A.slug, title: A.title, aid: a.id, label: h ? h.textContent.trim() : '' }; }
  function setHl(a, list) {
    var v = JSON.stringify(list); if (v.length > 30000) { toast('بلغت الحد الأقصى للتظليل في هذه المادة.'); return; }
    save(base(a), { hl: v }).then(function () { paint(a); }).catch(oops);
  }
  var bar = null;
  function hideBar() { if (bar) { bar.remove(); bar = null; } }
  function showBar(rect, html, bind) {
    hideBar(); bar = el('div', 'dk-bar', html); bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', 'أدوات النص المحدد'); document.body.appendChild(bar);
    var w = bar.offsetWidth, x = Math.min(Math.max(8, rect.left + rect.width / 2 - w / 2), innerWidth - w - 8), y = rect.bottom + 10;
    if (y + bar.offsetHeight > innerHeight - 8) y = Math.max(8, rect.top - bar.offsetHeight - 10);
    bar.style.left = x + scrollX + 'px'; bar.style.top = y + scrollY + 'px';
    bar.onmousedown = function (e) { e.preventDefault(); }; bind(bar);
  }
  var dots = keys(COL).map(function (c) { return '<button type="button" class="c ' + c + '" data-c="' + c + '" title="تظليل ' + COL[c] + '" aria-label="تظليل ' + COL[c] + '"></button>'; }).join('');
  var citeOf = function () { return (law && law.getAttribute('data-cite')) || (A && A.title) || ''; };
  function onSel() {
    var s = getSelection(); if (!A || !law || !s || s.isCollapsed || !s.rangeCount) { return; }
    var r = s.getRangeAt(0), n = r.commonAncestorContainer, a = (n.nodeType === 1 ? n : n.parentNode).closest('.law-art'); if (!a || !law.contains(a)) return;
    var b = box(a); if (!b || !b.contains(r.startContainer) || !b.contains(r.endContainer)) return;
    var pre = document.createRange(); pre.selectNodeContents(b); pre.setEnd(r.startContainer, r.startOffset);
    var st = pre.toString().length, q = r.toString(), lead = q.length - q.replace(/^\s+/, '').length; q = q.trim(); st += lead; if (q.length < 2) return;
    showBar(r.getBoundingClientRect(), dots + '<button type="button" class="t" data-x="copy">نسخ بالإحالة</button><button type="button" class="t" data-x="file">ملف قضية</button>', function (k) {
      k.onclick = function (e) {
        var c = e.target.getAttribute('data-c'), x = e.target.getAttribute('data-x'); if (!c && !x) return;
        if (c) {
          var end = st + q.length, l = hls(A.items[A.slug + '#' + a.id]).filter(function (h) { return h.s + h.q.length <= st || h.s >= end; });
          l.push({ s: st, q: q, c: c }); l.sort(function (m, o) { return m.s - o.s; }); setHl(a, l);
        } else if (x === 'copy') copy('«' + q + '» (' + base(a).label + ' من ' + citeOf() + ')');
        else picker(base(a));
        s.removeAllRanges(); hideBar();
      };
    });
  }
  function copy(t) { if (navigator.clipboard && isSecureContext) navigator.clipboard.writeText(t).then(function () { toast('نُسخ النص بإحالته.'); }, function () { prompt('انسخ:', t); }); else prompt('انسخ:', t); }
  if (law) {
    var tm = null, sched = function () { clearTimeout(tm); tm = setTimeout(onSel, 250); };
    document.addEventListener('selectionchange', function () { var s = getSelection(); if (s && !s.isCollapsed) sched(); else if (bar && !bar.getAttribute('data-m')) hideBar(); });
    document.addEventListener('scroll', function () { if (bar && bar.getAttribute('data-m')) hideBar(); }, { passive: true });
    document.addEventListener('click', function (e) {
      if (bar && bar.contains(e.target)) return;
      var m = e.target.closest && e.target.closest('.law mark.hl'); if (!m || !A || e.target.closest('a')) { if (bar && bar.getAttribute('data-m')) hideBar(); return; }
      if (!getSelection().isCollapsed) return;
      var a = m.closest('.law-art'), i = +m.getAttribute('data-i');
      showBar(m.getBoundingClientRect(), dots + '<button type="button" class="t" data-x="rm">إزالة التظليل</button>', function (k) {
        k.setAttribute('data-m', '1');
        k.onclick = function (ev) { var l = hls(A.items[A.slug + '#' + a.id]), c = ev.target.getAttribute('data-c'); if (!l[i]) return; if (c) l[i].c = c; else if (ev.target.getAttribute('data-x')) l.splice(i, 1); else return; setHl(a, l); hideBar(); };
      });
    });
  }

  // ---- المتابعة ----
  var fid = function (k, key) { return enc(k + ':' + key).slice(0, 1400); };
  function follow(kind, key, title, fp) {
    var id = fid(kind, key), d = { kind: kind, key: key, title: String(title || key).slice(0, 500), fp: fp || '', at: now() };
    return me('follows').doc(id).set(d).then(function () { W[id] = d; });
  }
  function unfollow(id) { return me('follows').doc(id).delete().then(function () { delete W[id]; }); }
  function lawBtn() {
    var b = document.querySelector('.flw'); if (!b || !law) return;
    var id = fid('law', A.slug), on = !!W[id], fp = law.getAttribute('data-fp') || '';
    b.setAttribute('aria-pressed', on); b.textContent = on ? '🔔 تتابع هذه الوثيقة' : '🔔 تابع تعديلاتها';
    if (on && W[id].fp && fp && W[id].fp !== fp) {
      var n = el('p', 'note dk-chg', '<b>تغيّر النص المعروض لهذه الوثيقة منذ آخر اطلاع لك.</b> راجع بطاقة «حالة النص» والمواد الموسومة بالتعديل.');
      var info = document.querySelector('ul.info'); if (info && !document.querySelector('.dk-chg')) info.after(n);
      me('follows').doc(id).update({ fp: fp }).then(function () { W[id].fp = fp; }).catch(function () {});
    }
  }
  function toggleLaw() {
    var id = fid('law', A.slug);
    (W[id] ? unfollow(id) : follow('law', A.slug, A.title, law.getAttribute('data-fp'))).then(function () { lawBtn(); toast(W[id] ? 'أبشر. نرسل لك على بريدك إذا تغيّر نصها أو صدر شي يخصها.' : 'أوقفتَ المتابعة.'); }).catch(oops);
  }

  // ---- المواعيد ----
  function addDeadline(d) {
    var ref = me('deadlines').doc(), x = { folder: d.folder || '', title: String(d.title).slice(0, 200), date: d.date, basis: String(d.basis || '').slice(0, 1000), url: (d.url || '').slice(0, 700), done: false, at: now() };
    return ref.set(x).then(function () { D[ref.id] = x; return ref.id; });
  }
  function ics(list) {
    var q = function (s) { return String(s || '').replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/([,;])/g, '\\$1'); };
    var fold = function (l) { var o = '', n = 0, e = new TextEncoder(); Array.from(l).forEach(function (c) { var b = e.encode(c).length; if (n + b > 73) { o += '\r\n '; n = 1; } o += c; n += b; }); return o; };
    var st = new Date().toISOString().replace(/[-:]|\.\d+/g, '');
    var L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//arablawyers.xyz//deadlines//AR', 'CALSCALE:GREGORIAN'];
    list.forEach(function (d, i) {
      var nx = new Date(Date.parse(d.date + 'T00:00:00Z') + 864e5).toISOString().slice(0, 10);
      L.push('BEGIN:VEVENT', 'UID:' + st + '-' + i + '@arablawyers.xyz', 'DTSTAMP:' + st, 'DTSTART;VALUE=DATE:' + d.date.replace(/-/g, ''), 'DTEND;VALUE=DATE:' + nx.replace(/-/g, ''), 'SUMMARY:' + q(d.title), 'DESCRIPTION:' + q(d.basis));
      [7, 3, 1].forEach(function (k) { L.push('BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + q(d.title), 'TRIGGER:-P' + k + 'D', 'END:VALARM'); });
      L.push('END:VEVENT');
    });
    L.push('END:VCALENDAR');
    down('مواعيد.ics', new Blob([L.map(fold).join('\r\n') + '\r\n'], { type: 'text/calendar' }));
  }
  function down(n, b) { var a = el('a'); a.href = URL.createObjectURL(b); a.download = n; document.body.appendChild(a); a.click(); a.remove(); }
  var folderOpts = function (sel) { return '<option value="">بلا ملف</option>' + byName(F).map(function (f) { return '<option value="' + f + '"' + (f === sel ? ' selected' : '') + '>' + esc(F[f].name) + '</option>'; }).join(''); };
  // نافذة إضافة موعد، وتستعملها حاسبة المهل أيضًا
  function deadlineDlg(p, done) {
    p = p || {};
    var d = dialog('إضافة موعد', '<form class="dk-form"><label>الموعد<input name="t" maxlength="200" required value="' + esc(p.title) + '" placeholder="مثل: آخر يوم للاعتراض"></label><label>التاريخ<input name="d" type="date" required value="' + esc(p.date) + '"></label>' +
      '<label>ملف القضية<select name="f">' + folderOpts(p.folder) + '</select></label><label>أو أنشئ ملفًا جديدًا<input name="n" maxlength="120" placeholder="اسم الملف"></label><label>السند أو ملاحظة<textarea name="b" rows="3" maxlength="1000">' + esc(p.basis) + '</textarea></label>' +
      '<p class="note">نذكّرك على بريدك الموثق قبل الموعد بسبعة أيام وثلاثة ويوم، وفي يومه. والتذكير يساعدك، بس لا تعتمد عليه وحده في حفظ مواعيدك.</p><button class="btn">حفظ الموعد</button><p class="msg" aria-live="polite"></p></form>');
    var f = d.querySelector('.dk-form');
    f.onsubmit = function (e) {
      e.preventDefault(); var nm = f.n.value.trim();
      (nm ? newFolder(nm) : Promise.resolve(f.f.value)).then(function (fo) { return addDeadline({ title: f.t.value.trim(), date: f.d.value, basis: f.b.value.trim(), url: p.url, folder: fo }); })
        .then(function () { d.close(); toast('انحفظ الموعد في "حسابي".'); if (done) done(); }).catch(function () { d.querySelector('.msg').textContent = 'ما انحفظ. تأكد من الموعد والتاريخ.'; });
    };
  }

  // ---- النماذج ونتائج الحاسبات ----
  function saveDraft(p, done) { // {kind, key, title, data, url}
    var d = dialog('حفظ في ملف قضية', '<form class="dk-form"><label>الاسم<input name="t" maxlength="200" required value="' + esc(p.title) + '"></label><label>ملف القضية<select name="f">' + folderOpts('') + '</select></label><label>أو أنشئ ملفًا جديدًا<input name="n" maxlength="120"></label>' +
      '<p class="note">تُحفظ البيانات التي كتبتها في حسابك (Firebase من Google، وقد تُعالج خارج المملكة) لتعود إليها، ولا يطّلع عليها غيرك. لا تحفظ أرقام هوية أو حسابات بنكية.</p><button class="btn">حفظ</button><p class="msg" aria-live="polite"></p></form>'), f = d.querySelector('.dk-form');
    f.onsubmit = function (e) {
      e.preventDefault(); var nm = f.n.value.trim();
      (nm ? newFolder(nm) : Promise.resolve(f.f.value)).then(function (fo) {
        var ref = me('drafts').doc(), x = { folder: fo, kind: p.kind, key: p.key || '', title: f.t.value.trim().slice(0, 200), data: p.data || '', url: p.url || '', at: now() };
        return ref.set(x).then(function () { R[ref.id] = x; return ref.id; });
      }).then(function (id) { d.close(); toast('انحفظ، وتلقاه في "حسابي".'); if (done) done(id); }).catch(function () { d.querySelector('.msg').textContent = 'ما انحفظ.'; });
    };
  }

  function updateDraft(id, data) { return me('drafts').doc(id).update({ data: data }).then(function () { R[id].data = data; toast('حُفظت التعديلات.'); }).catch(oops); }

  // ---- التصدير ----
  function page(u) { return fetch(u).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (t) { return new DOMParser().parseFromString(t, 'text/html'); }); }
  var href = function (d) { return d.law === '@doc' ? d.url : '/saudi-laws/' + encodeURIComponent(d.law) + '#' + d.aid; };
  var STAMP = function () { return 'أُعد من arablawyers.xyz بتاريخ ' + both(todayIso()) + '. نصوص الأنظمة منقولة للاطلاع، والمرجع في النص النافذ وتعديلاته هيئة الخبراء بمجلس الوزراء.'; };
  function runs(text, hl) { // تقسيم النص بحسب التظليل. مواضع التظليل محسوبة على النص بلا فواصل أسطر
    if (!hl.length) return [{ t: text }];
    var flat = text.replace(/\n/g, ''), map = [], i; for (i = 0; i < text.length; i++) if (text[i] !== '\n') map.push(i); map.push(text.length);
    var cuts = []; hl.forEach(function (h) { var q = h.q.replace(/\n/g, ''), s = flat.substr(h.s, q.length) === q ? h.s : flat.indexOf(q); if (s > -1) cuts.push([map[s], map[s + q.length - 1] + 1, h.c]); });
    cuts.sort(function (a, b) { return a[0] - b[0]; }); var out = [], p = 0;
    cuts.forEach(function (c) { if (c[0] < p) return; if (c[0] > p) out.push({ t: text.slice(p, c[0]) }); out.push({ t: text.slice(c[0], c[1]), hl: c[2] }); p = c[1]; });
    if (p < text.length) out.push({ t: text.slice(p) }); return out;
  }
  function rawText(b) { var c = b.cloneNode(true); each(c.querySelectorAll('br'), function (x) { x.replaceWith('\n'); }); return c.textContent; }
  function artBlocks(doc, d, out) {
    var a = doc.getElementById(d.aid), L = doc.querySelector('.law'), b = a && box(a), cite = (L && L.getAttribute('data-cite')) || d.title;
    var srcA = doc.querySelector('.lstat a[href^="http"]'), fn = d.label + ' من ' + cite + (srcA ? '. المصدر: ' + srcA.textContent.trim() : '') + '. ' + location.origin + decodeURI(href(d));
    out.push({ k: 'h2', r: [{ t: d.label + ((a && a.querySelector('.abadge')) ? ' (' + a.querySelector('.abadge').textContent + ')' : '') }] });
    if (!b) { out.push({ k: 'p', r: [{ t: 'لم يعد نص هذه المادة في موضعه من المكتبة، فراجع صفحة النظام.', fn: fn }] }); }
    else {
      var r = runs(rawText(b), hls(d)); r[r.length - 1].fn = fn; out.push({ k: 'q', r: r });
      var am = a.querySelector(':scope > .notes.amend'); if (am) out.push({ k: 'small', r: [{ t: window.ALDOCX.textOf(am) }] });
    }
  }
  function collect(name, note, items, dls) {
    var out = [{ k: 'title', r: [{ t: name }] }, { k: 'small', r: [{ t: STAMP() }] }], groups = {}, docs = [], miss = 0;
    if (note) { out.push({ k: 'h1', r: [{ t: 'ملاحظات الملف' }] }); note.split(/\n+/).forEach(function (l) { out.push({ k: 'p', r: [{ t: l }] }); }); }
    if (dls.length) { out.push({ k: 'h1', r: [{ t: 'المواعيد' }] }); dls.forEach(function (x) { out.push({ k: 'li', r: [{ t: (x.done ? '✓ ' : '• ') + x.title + ': ', b: 1 }, { t: both(x.date) + (x.basis ? '. ' + x.basis : '') }] }); }); }
    items.forEach(function (d) { if (d.law === '@doc') docs.push(d); else (groups[d.law] = groups[d.law] || []).push(d); });
    var seq = Promise.resolve();
    keys(groups).forEach(function (k) {
      seq = seq.then(function () { return page('/saudi-laws/' + encodeURIComponent(k)); }).then(function (doc) {
        out.push({ k: 'h1', r: [{ t: groups[k][0].title }] });
        groups[k].sort(function (a, b) { return (parseInt(a.aid.replace(/\D/g, ''), 10) || 0) - (parseInt(b.aid.replace(/\D/g, ''), 10) || 0); }).forEach(function (d) { artBlocks(doc, d, out); noteBlk(d, out); });
      }, function () { miss++; out.push({ k: 'h1', r: [{ t: groups[k][0].title }] }); groups[k].forEach(function (d) { out.push({ k: 'p', r: [{ t: d.label + ' (تعذر جلب النص)', a: location.origin + href(d) }] }); noteBlk(d, out); }); });
    });
    docs.forEach(function (d, i) {
      seq = seq.then(function () { if (!i) out.push({ k: 'h1', r: [{ t: 'أحكام ووثائق أخرى' }] }); return d.kind === 'order' ? page(d.url).catch(function () { miss++; return null; }) : null; }).then(function (doc) {
        var u = /^https?:/.test(d.url || '') ? d.url : location.origin + (d.url || ''), o = doc && doc.querySelector('.obody');
        out.push({ k: 'h2', r: [{ t: d.title, fn: (d.label ? d.label + '. ' : '') + u }] });
        if (d.label) out.push({ k: 'small', r: [{ t: d.label }] });
        if (o) window.ALDOCX.textOf(o).split(/\n+/).forEach(function (l) { out.push({ k: 'q', r: [{ t: l }] }); }); else out.push({ k: 'p', r: [{ t: 'رابط الوثيقة', a: u }] });
        noteBlk(d, out);
      });
    });
    return seq.then(function () { if (miss) toast('تعذر جلب نص ' + miss + ' من الوثائق، وذُكر رابطها في المستند.'); return out; });
  }
  function noteBlk(d, out) { if (d.note) out.push({ k: 'p', r: [{ t: 'ملاحظة: ', b: 1 }, { t: d.note }] }); }
  function exportSet(kind, name, note, items, dls, btn) {
    var w = kind === 'pdf' ? window.open('', '_blank') : null, t = btn && btn.textContent; if (btn) { btn.disabled = true; btn.textContent = 'جارٍ التجهيز…'; }
    if (w) w.document.write('<p dir="rtl" style="font-family:sans-serif;padding:20px">جارٍ تجهيز المستند…</p>');
    docx().then(function () { return collect(name, note, items, dls); }).then(function (b) { if (kind === 'pdf') { if (!window.ALDOCX.print(name, b, w)) toast('اسمح بالنوافذ المنبثقة ثم أعد المحاولة.'); } else window.ALDOCX.save(name, b); })
      .catch(function () { if (w) w.close(); toast('ما نزل الملف، جرّب مرة ثانية.'); }).then(function () { if (btn) { btn.disabled = false; btn.textContent = t; } });
  }
  // تصدير صفحة النظام المفتوحة (كاملًا أو نطاق مواد) إلى Word
  function exportLaw(arts, sub) {
    docx().then(function () {
      var out = [{ k: 'title', r: [{ t: A.title }] }]; if (sub) out.push({ k: 'h2', r: [{ t: sub }] });
      out.push({ k: 'small', r: [{ t: citeOf() + '. ' + STAMP() }] });
      var set = arts ? Array.prototype.slice.call(arts) : null;
      each(law.children, function (n) {
        if (n.classList.contains('law-art')) { if (set && set.indexOf(n) < 0) return; artBlocks(document, Object.assign(base(n), { hl: (A.items[A.slug + '#' + n.id] || {}).hl }), out); }
        else if (!set && /^H[2-4]$/.test(n.tagName)) out.push({ k: 'h1', r: [{ t: n.textContent }] });
      });
      if (!set) out.forEach(function (b) { b.r.forEach(function (r) { delete r.fn; }); }); // النظام كاملًا: المصدر مذكور في رأسه، فلا حاشية لكل مادة
      window.ALDOCX.save(A.title + (sub ? ' - ' + sub : ''), out);
    }).catch(function () { toast('تعذر التصدير.'); });
  }

  // ---- تحويل الملف إلى طلب رأي مكتوب ----
  function opinion(name, note, items, dls) {
    var d = dialog('اطلب رأيًا مكتوبًا في هذا الملف', '<p>نجهّز لك نص الطلب من محتوى الملف، وتراجعه وتعدّله في نموذج الطلب. وما يوصل المكتب شي إلا لما تضغط أنت "إرسال الطلب".</p><form class="dk-form">' +
      '<label class="ck"><input type="checkbox" name="a" checked> أسماء المواد والوثائق (' + items.length + ')</label><label class="ck"><input type="checkbox" name="d"' + (dls.length ? ' checked' : '') + '> المواعيد (' + dls.length + ')</label>' +
      '<label class="ck"><input type="checkbox" name="n"> ملاحظاتي الخاصة على الملف والمواد</label><button class="btn">متابعة إلى نموذج الطلب</button></form>'), f = d.querySelector('.dk-form');
    f.onsubmit = function (e) {
      e.preventDefault(); var t = ['المطلوب: (اكتب سؤالك هنا)', ''];
      if (f.n.checked && note) t.push('ملاحظات الملف: ' + note);
      if (f.d.checked) dls.filter(function (x) { return !x.done; }).forEach(function (x) { t.push('موعد: ' + x.title + '، ' + both(x.date)); });
      if (f.a.checked) items.forEach(function (x) { t.push('- ' + (x.law === '@doc' ? x.title : x.label + ' من ' + x.title) + (f.n.checked && x.note ? ' (ملاحظتي: ' + x.note + ')' : '')); });
      var s = t.join('\n'), cut = s.length > 3900; if (cut) s = s.slice(0, 3850) + '\n(اختُصر لطوله)';
      sessionStorage.setItem('al_req', JSON.stringify({ subject: name.slice(0, 150), details: s })); location.href = '/request?s=opinion&from=case';
    };
  }

  // ---- المشاركة ----
  function share(id) {
    var f = F[id], n = inFolder(id).length;
    var d = dialog('مشاركة «' + f.name + '» مع فريقك', '<p>يُنشأ ملف مشترك فيه المواد والوثائق (' + n + '). <b>ملاحظاتك وتظليلك ومواعيدك الخاصة لا تُنقل</b>، ويكتب الفريق ملاحظاته في الملف المشترك.</p>' +
      '<form class="dk-form"><label>بريد كل عضو في سطر (20 على الأكثر)<textarea name="m" rows="4" dir="ltr" required></textarea></label><p class="note">يرى الملفَّ من دخل الموقع ببريد مطابق وموثق، ويرى الأعضاء عناوين بريد بعضهم. لا نرسل دعوات؛ أبلغهم أنت.</p><button class="btn">إنشاء الملف المشترك</button><p class="msg" aria-live="polite"></p></form>'), fm = d.querySelector('.dk-form');
    fm.onsubmit = function (e) {
      e.preventDefault(); var m = mails(fm.m.value), msg = d.querySelector('.msg'); if (!m) { msg.textContent = 'تحقق من عناوين البريد.'; return; }
      if (!A.user.emailVerified) { msg.textContent = 'أكّد بريدك أولًا من رسالة التأكيد، ثم أعد المحاولة.'; return; }
      var ref = A.db.collection('shared').doc(), x = { uid: A.user.uid, by: myName(), name: f.name, note: '', members: m, at: now() };
      ref.set(x).then(function () { S[ref.id] = x; x.items = {}; return Promise.all(inFolder(id).map(function (it) { return sharedPut(ref.id, it); })); })
        .then(function () { d.close(); toast('أُنشئ الملف المشترك.'); cur = 's:' + ref.id; A.render(); }).catch(function () { msg.textContent = 'تعذر إنشاء الملف المشترك أو بعض مواده.'; });
    };
  }
  function mails(v) { var l = v.split(/[\s,،;]+/).map(function (x) { return x.trim().toLowerCase(); }).filter(Boolean).filter(function (x, i, a) { return a.indexOf(x) === i && x !== mail(); }); return l.length && l.length <= 20 && l.every(function (x) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(x); }) ? l : null; }
  function loadShared(sid) { return A.db.collection('shared').doc(sid).collection('items').get().then(function (s) { var o = {}; s.forEach(function (d) { o[d.id] = d.data(); }); S[sid].items = o; }); }

  // ---- العرض في «حسابي» ----
  var hlHtml = function (d) { var l = hls(d); return l.length ? '<ul class="dk-hl">' + l.map(function (h) { return '<li><mark class="hl ' + (COL[h.c] ? h.c : 'y') + '">' + esc(h.q) + '</mark></li>'; }).join('') + '</ul>' : ''; };
  function dlList(l) {
    return l.length ? '<ul class="dk-dl">' + l.map(function (k) {
      var d = D[k], n = left(d.date); return '<li data-k="' + k + '" class="' + (d.done ? 'dn' : n < 0 ? 'ps' : n <= 7 ? 'nr' : '') + '"><label><input type="checkbox"' + (d.done ? ' checked' : '') + ' aria-label="أُنجز"> <b>' + esc(d.title) + '</b></label><span>' + esc(both(d.date)) + ' <em>' + (d.done ? 'أُنجز' : leftTxt(n)) + '</em></span>' +
        (d.basis ? '<small>' + esc(d.basis) + '</small>' : '') + (d.folder && F[d.folder] && cur !== d.folder ? '<small>ملف: ' + esc(F[d.folder].name) + '</small>' : '') + '<button type="button" class="lnk rmd">حذف</button></li>';
    }).join('') + '</ul>' : '<p class="acc-empty">ما عندك مواعيد. أضف موعد، أو احسبه من <a href="/tools/deadlines">حاسبة المهل النظامية</a>.</p>';
  }
  var sortD = function (f) { return keys(D).filter(function (k) { return !f || D[k].folder === f; }).sort(function (a, b) { return (D[a].done ? 1 : 0) - (D[b].done ? 1 : 0) || (D[a].date < D[b].date ? -1 : 1); }); };
  function bindD(r) {
    each(r.querySelectorAll('.dk-dl li'), function (li) {
      var k = li.getAttribute('data-k');
      li.querySelector('input').onchange = function () { var v = this.checked; me('deadlines').doc(k).update({ done: v }).then(function () { D[k].done = v; A.render(); }).catch(oops); };
      li.querySelector('.rmd').onclick = function () { if (confirm('حذف هذا الموعد؟')) me('deadlines').doc(k).delete().then(function () { delete D[k]; A.render(); }).catch(oops); };
    });
  }
  var draftsOf = function (f) { return keys(R).filter(function (k) { return !f || R[k].folder === f; }); };
  function drList(l) { return l.length ? '<ul class="dk-it">' + l.map(function (k) { var d = R[k]; return '<li data-k="' + k + '"><a href="' + esc(/^\/(?!\/)/.test(d.url) ? d.url + (d.kind === 'tpl' ? '?d=' + k : /^#s=[\w%.~-]+$/.test(d.data || '') ? d.data : '') : '/account') + '">' + esc(d.title) + '</a><small>' + (d.kind === 'tpl' ? 'نموذج' : 'حاسبة') + '</small><button type="button" class="lnk rmr">حذف</button></li>'; }).join('') + '</ul>' : ''; }
  function bindR(r) { each(r.querySelectorAll('.rmr'), function (b) { b.onclick = function () { var k = b.parentNode.getAttribute('data-k'); if (confirm('حذف هذا المحفوظ؟')) me('drafts').doc(k).delete().then(function () { delete R[k]; A.render(); }).catch(oops); }; }); }

  function render(root) {
    if (!ready) { root.innerHTML = '<section class="acc-card"><p>جارٍ تحميل ملفاتك…</p></section>'; return; }
    if (cur && !(cur.indexOf('s:') ? F[cur] : S[cur.slice(2)])) cur = null;
    if (cur) return cur.indexOf('s:') === 0 ? renderShared(root, cur.slice(2)) : renderFolder(root, cur);
    var loose = draftsOf().filter(function (k) { return !F[R[k].folder]; });
    root.innerHTML = '<section class="acc-card" id="cases"><div class="acc-hd"><h2>ملفات القضايا</h2><form class="dk-new"><input type="text" maxlength="120" placeholder="ملف جديد، مثل: قضية المقاولة" aria-label="اسم ملف جديد"><button class="btn sm">إنشاء</button></form></div>' +
      (keys(F).length + keys(S).length ? '<div class="dk-fs">' + byName(F).map(function (f) { var n = sortD(f).filter(function (k) { return !D[k].done && left(D[k].date) >= 0; })[0]; return '<button type="button" data-f="' + f + '"><b>📁 ' + esc(F[f].name) + '</b><small>' + inFolder(f).length + ' مادة ووثيقة' + (n ? ' · أقرب موعد ' + leftTxt(left(D[n].date)) : '') + '</small></button>'; }).join('') +
        byName(S).map(function (s) { return '<button type="button" data-f="s:' + s + '"><b>👥 ' + esc(S[s].name) + '</b><small>ملف مشترك' + (S[s].uid === A.user.uid ? '، أنت مالكه' : ' من ' + esc(S[s].by)) + '</small></button>'; }).join('') + '</div>'
        : '<p class="acc-empty">اجمع في ملف واحد مواد قضيتك وأحكامها وملاحظاتك ومواعيدها، ونزّله Word بالإحالات. أنشئ ملف، أو اضغط "📁 ملف قضية" تحت أي مادة.</p>') + '</section>' +
      '<section class="acc-card" id="deadlines"><div class="acc-hd"><h2>المواعيد</h2><span><button type="button" class="btn sm ad">إضافة موعد</button> ' + (sortD().length ? '<button type="button" class="btn sm ghost ic">تنزيل للتقويم</button>' : '') + '</span></div>' + dlList(sortD()) + '</section>' +
      (loose.length ? '<section class="acc-card"><h2>نماذج وحسابات محفوظة</h2>' + drList(loose) + '</section>' : '') +
      '<section class="acc-card" id="follows"><h2>اللي تتابعه</h2>' + (keys(W).length ? '<ul class="dk-it dk-w">' + keys(W).map(function (k) { var w = W[k]; return '<li data-k="' + esc(k) + '">' + (w.kind === 'law' ? '<a href="/saudi-laws/' + encodeURIComponent(w.key) + '">' + esc(w.title) + '</a>' : '<span>' + esc(w.title) + '</span>') + '<small>' + (w.kind === 'law' ? 'وثيقة' : w.kind === 'topic' ? 'موضوع' : 'عبارة') + '</small><button type="button" class="lnk rmw">إيقاف</button></li>'; }).join('') + '</ul>' : '<p class="acc-empty">تابع نظامًا من زر «تابع تعديلاته» في صفحته، أو موضوعًا أو عبارة من هنا، فتصلك رسالة إذا تغيّر نصه أو صدر ما يتصل به.</p>') +
      '<form class="dk-new dk-tp"><select aria-label="موضوع"><option value="">اختر موضوعًا…</option></select><span>أو</span><input type="text" maxlength="100" placeholder="عبارة في العنوان، مثل: الاستثمار الأجنبي" aria-label="عبارة"><button class="btn sm">تابع</button></form>' +
      '<label class="dk-al"><input type="checkbox"' + (A.alerts() ? ' checked' : '') + '> أرسلوا لي تنبيهات المتابعة والمواعيد على بريدي</label></section>';
    root.querySelector('.dk-new').onsubmit = function (e) { e.preventDefault(); newFolder(this.querySelector('input').value).then(function (id) { cur = id; A.render(); }).catch(function () { toast('اكتب اسم الملف.'); }); };
    each(root.querySelectorAll('[data-f]'), function (b) { b.onclick = function () { cur = b.getAttribute('data-f'); A.render(); document.getElementById('al-desk').scrollIntoView({ block: 'start' }); }; });
    root.querySelector('.ad').onclick = function () { deadlineDlg({}, A.render); };
    var ic = root.querySelector('.ic'); if (ic) ic.onclick = function () { ics(sortD().map(function (k) { return D[k]; }).filter(function (d) { return !d.done; })); };
    each(root.querySelectorAll('.rmw'), function (b) { b.onclick = function () { unfollow(b.parentNode.getAttribute('data-k')).then(A.render).catch(oops); }; });
    root.querySelector('.dk-al input').onchange = function () { var c = this; A.setAlerts(c.checked).then(function () { toast(c.checked ? 'فُعّلت التنبيهات.' : 'أُوقفت التنبيهات.'); }).catch(function () { c.checked = !c.checked; oops(); }); };
    var tp = root.querySelector('.dk-tp'), sel = tp.querySelector('select');
    var fill = function () { sel.insertAdjacentHTML('beforeend', '<optgroup label="مجالات الأنظمة">' + topics.folders.map(function (x) { return '<option>' + esc(x) + '</option>'; }).join('') + '</optgroup><optgroup label="موضوعات الأوامر والقرارات">' + topics.topics.map(function (x) { return '<option>' + esc(x) + '</option>'; }).join('') + '</optgroup>'); };
    if (topics) fill(); else get('/data/topics.json').then(function (t) { topics = t; fill(); }).catch(function () {});
    tp.onsubmit = function (e) { e.preventDefault(); var w = tp.querySelector('input').value.trim(), v = sel.value; if (w && w.length < 3) return toast('اكتب عبارة من ثلاثة أحرف فأكثر.'); if (!w && !v) return; follow(w ? 'word' : 'topic', w || v, w || v).then(A.render).catch(oops); };
    bindD(root); bindR(root);
    // ما تغيّر نصه منذ آخر اطلاع
    var lw = keys(W).filter(function (k) { return W[k].kind === 'law'; });
    if (lw.length) (fps ? Promise.resolve(fps) : get('/data/law-fp.json').then(function (x) { return (fps = x); })).then(function (x) {
      each(root.querySelectorAll('.dk-w li'), function (li) { var w = W[li.getAttribute('data-k')]; if (w && w.kind === 'law' && w.fp && x[w.key] && x[w.key] !== w.fp) li.querySelector('small').insertAdjacentHTML('afterend', '<em class="dk-new-t">تغيّر نصها منذ آخر اطلاع لك</em>'); });
    }).catch(function () {});
  }
  function itemLi(d, k, extra, rm) {
    var u = href(d) || '';
    return '<li data-k="' + esc(k) + '"><a href="' + esc(/^(https:\/\/|\/(?!\/))/.test(u) ? u : '#') + '"' + (/^https/.test(u) ? ' target="_blank" rel="noopener"' : '') + '>' + esc(d.law === '@doc' ? d.title : d.label) + '</a><small>' + esc(d.law === '@doc' ? d.label : d.title) + '</small>' + (rm ? '<button type="button" class="lnk rmi">إخراج</button>' : '') + hlHtml(d) + (d.note ? '<p class="nt">' + esc(d.note).replace(/\n/g, '<br>') + '</p>' : '') + (extra || '') + '</li>';
  }
  var acts = '<button type="button" class="btn sm ew">تصدير Word</button><button type="button" class="btn sm ghost ep">PDF أو طباعة</button><button type="button" class="btn sm ghost op">اطلب رأيًا مكتوبًا</button>';
  function renderFolder(root, id) {
    var f = F[id], it = inFolder(id), dl = sortD(id);
    root.innerHTML = '<section class="acc-card dk-one"><button type="button" class="lnk bk">→ كل الملفات</button><div class="acc-hd"><h2>📁 ' + esc(f.name) + '</h2><span class="dk-acts">' + acts + '<button type="button" class="btn sm ghost sh">مشاركة مع الفريق</button></span></div>' +
      '<label class="dk-nl">ملاحظات الملف<textarea rows="4" maxlength="10000" placeholder="اكتب الوقائع باختصار أو خطة شغلك (ما يشوفها غيرك)">' + esc(f.note) + '</textarea></label><p><button type="button" class="btn sm sn">حفظ الملاحظات</button> <button type="button" class="lnk rn">تغيير الاسم</button> <button type="button" class="lnk danger dl">حذف الملف</button></p>' +
      '<h3>المواد والوثائق (' + it.length + ')</h3>' + (it.length ? '<ul class="dk-it">' + it.map(function (d) { return itemLi(d, idOf(d), '', 1); }).join('') + '</ul>' : '<p class="acc-empty">أضف موادَّ من <a href="/saudi-laws/">مكتبة الأنظمة</a> أو وثائق من <a href="/orders/">الأوامر والتعاميم</a> بزر «📁 ملف قضية».</p>') +
      '<div class="acc-hd"><h3>المواعيد</h3><button type="button" class="btn sm ad">إضافة موعد</button></div>' + dlList(dl) + (draftsOf(id).length ? '<h3>نماذج وحسابات</h3>' + drList(draftsOf(id)) : '') + '</section>';
    var q = function (s) { return root.querySelector(s); }, dls = function () { return dl.map(function (k) { return D[k]; }); };
    q('.bk').onclick = function () { cur = null; A.render(); };
    q('.sn').onclick = function () { var v = q('.dk-nl textarea').value; me('folders').doc(id).update({ note: v }).then(function () { f.note = v; toast('حُفظت الملاحظات.'); }).catch(oops); };
    q('.rn').onclick = function () { var v = (prompt('اسم الملف:', f.name) || '').trim().slice(0, 120); if (v) me('folders').doc(id).update({ name: v }).then(function () { f.name = v; A.render(); }).catch(oops); };
    q('.dl').onclick = function () {
      if (!confirm('حذف ملف «' + f.name + '» وملاحظاته ومواعيده ونماذجه؟ تبقى المواد في محفوظاتك.')) return;
      var b = A.db.batch(), rel = it.slice(0, 200), dr = draftsOf(id).slice(0, 100), dd = dl.slice(0, 150); b.delete(me('folders').doc(id));
      rel.forEach(function (d) { b.update(me('items').doc(enc(idOf(d))), { folders: d.folders.filter(function (x) { return x !== id; }) }); });
      dd.forEach(function (k) { b.delete(me('deadlines').doc(k)); }); dr.forEach(function (k) { b.delete(me('drafts').doc(k)); });
      b.commit().then(function () { delete F[id]; rel.forEach(function (d) { d.folders = d.folders.filter(function (x) { return x !== id; }); }); dd.forEach(function (k) { delete D[k]; }); dr.forEach(function (k) { delete R[k]; }); cur = null; A.render(); }).catch(oops);
    };
    q('.ew').onclick = function () { exportSet('word', f.name, f.note, it, dls(), this); }; q('.ep').onclick = function () { exportSet('pdf', f.name, f.note, it, dls(), this); };
    q('.op').onclick = function () { opinion(f.name, f.note, it, dls()); }; q('.sh').onclick = function () { share(id); }; q('.ad').onclick = function () { deadlineDlg({ folder: id }, A.render); };
    each(root.querySelectorAll('.rmi'), function (b) { b.onclick = function () { var d = A.items[b.parentNode.getAttribute('data-k')]; save(d, { folders: d.folders.filter(function (x) { return x !== id; }) }).then(A.render).catch(oops); }; });
    bindD(root); bindR(root);
  }
  function renderShared(root, sid) {
    var s = S[sid], own = s.uid === A.user.uid, ref = A.db.collection('shared').doc(sid);
    if (!s.items) { root.innerHTML = '<section class="acc-card"><p>جارٍ التحميل…</p></section>'; loadShared(sid).then(A.render).catch(function () { toast('تعذر فتح الملف المشترك.'); cur = null; A.render(); }); return; }
    var ks = keys(s.items), it = ks.map(function (k) { return s.items[k]; });
    root.innerHTML = '<section class="acc-card dk-one"><button type="button" class="lnk bk">→ كل الملفات</button><div class="acc-hd"><h2>👥 ' + esc(s.name) + '</h2><span class="dk-acts">' + acts + '</span></div><p class="dk-sub">مالك الملف: ' + esc(s.by) + '. الأعضاء: <span dir="ltr">' + esc(s.members.join(', ') || '-') + '</span></p>' +
      (own ? '<p><button type="button" class="lnk mb">تعديل الأعضاء</button> <button type="button" class="lnk danger dl">حذف الملف المشترك</button></p>' : '<p><button type="button" class="lnk danger lv">الخروج من الملف</button></p>') +
      (ks.length ? '<ul class="dk-it">' + ks.map(function (k) { var d = s.items[k]; return itemLi(d, k, '<div class="dk-sn"><small>أضافها: ' + esc(d.by) + '</small><button type="button" class="lnk en">' + (d.note ? 'تعديل الملاحظة' : 'ملاحظة للفريق') + '</button><div hidden><textarea rows="3" maxlength="10000">' + esc(d.note) + '</textarea><button type="button" class="btn sm">حفظ</button></div></div>', own || d.uid === A.user.uid); }).join('') + '</ul>' : '<p class="acc-empty">الملف فارغ. أضف إليه من زر «📁 ملف قضية» تحت أي مادة.</p>') + '</section>';
    var q = function (x) { return root.querySelector(x); };
    q('.bk').onclick = function () { cur = null; s.items = null; A.render(); };
    q('.ew').onclick = function () { exportSet('word', s.name, '', it, [], this); }; q('.ep').onclick = function () { exportSet('pdf', s.name, '', it, [], this); }; q('.op').onclick = function () { opinion(s.name, '', it, []); };
    if (own) {
      q('.mb').onclick = function () { var v = prompt('بريد الأعضاء مفصولًا بفواصل:', s.members.join(', ')); if (v === null) return; var m = v.trim() ? mails(v) : []; if (!m) return toast('تحقق من عناوين البريد.'); ref.update({ members: m }).then(function () { s.members = m; A.render(); }).catch(oops); };
      q('.dl').onclick = function () { if (confirm('حذف الملف المشترك لدى كل الأعضاء؟')) wipe(ref.collection('items')).then(function () { return ref.delete(); }).then(function () { delete S[sid]; cur = null; A.render(); }).catch(oops); };
    } else q('.lv').onclick = function () { if (confirm('الخروج من هذا الملف؟')) ref.update({ members: s.members.filter(function (x) { return x !== mail(); }) }).then(function () { delete S[sid]; cur = null; A.render(); }).catch(oops); };
    each(root.querySelectorAll('.dk-it > li'), function (li) {
      var k = li.getAttribute('data-k'), d = s.items[k], bx = li.querySelector('.dk-sn > div'), rm = li.querySelector('.rmi');
      li.querySelector('.en').onclick = function () { bx.hidden = !bx.hidden; };
      bx.querySelector('.btn').onclick = function () { var v = bx.querySelector('textarea').value; ref.collection('items').doc(k).update({ note: v }).then(function () { d.note = v; A.render(); }).catch(oops); };
      if (rm) rm.onclick = function () { ref.collection('items').doc(k).delete().then(function () { delete s.items[k]; A.render(); }).catch(oops); };
    });
  }
  // حذف مجموعة على دفعات (حد Firestore خمسمئة عملية في الدفعة)
  function wipe(c) { return c.limit(400).get().then(function (s) { if (s.empty) return; var b = A.db.batch(); s.forEach(function (d) { b.delete(d.ref); }); return b.commit().then(function () { return wipe(c); }); }); }
  function wipeAll() {
    return Promise.all(['folders', 'follows', 'deadlines', 'drafts'].map(function (c) { return wipe(me(c)); })).then(function () {
      return A.db.collection('shared').where('uid', '==', A.user.uid).get().then(function (s) { var l = []; s.forEach(function (d) { l.push(wipe(d.ref.collection('items')).then(function () { return d.ref.delete(); })); }); return Promise.all(l); });
    }).then(function () {
      if (!A.user.emailVerified) return;
      return A.db.collection('shared').where('members', 'array-contains', mail()).get().then(function (s) { var l = []; s.forEach(function (d) { l.push(d.ref.update({ members: d.data().members.filter(function (x) { return x !== mail(); }) })); }); return Promise.all(l); });
    });
  }
  function dump() { var c = function (o) { return keys(o).map(function (k) { var x = {}; for (var j in o[k]) if (j !== 'at' && j !== 'items') x[j] = o[k][j]; x.id = k; return x; }); }; return { folders: c(F), follows: c(W), deadlines: c(D), drafts: c(R), shared: c(S) }; }

  // ---- البدء والخروج ----
  function init(ctx) {
    A = ctx; F = {}; W = {}; D = {}; R = {}; S = {}; ready = false; cur = null; var u = A.user;
    var load = function (c, o) { return me(c).get().then(function (s) { s.forEach(function (d) { o[d.id] = d.data(); }); }); };
    var q = A.db.collection('shared'), add = function (s) { s.forEach(function (d) { S[d.id] = d.data(); }); };
    if (law) each(law.querySelectorAll('.law-art'), paint);
    return Promise.all([load('folders', F), load('follows', W), load('deadlines', D), load('drafts', R),
      q.where('uid', '==', u.uid).get().then(add).catch(function () {}), u.emailVerified ? q.where('members', 'array-contains', mail()).get().then(add).catch(function () {}) : 0])
      .catch(function () { toast('تعذر تحميل بعض ملفاتك.'); }).then(function () { if (!A || A.user !== u) return; ready = true; lawBtn(); A.render(); document.dispatchEvent(new Event('al-desk')); });
  }
  function off() { hideBar(); if (law && A) each(law.querySelectorAll('.law-art'), function (a) { var b = box(a); if (b) unpaint(b); }); A = null; ready = false; }
  window.ALDESK = { init: init, off: off, render: render, picker: picker, toggleLaw: toggleLaw, exportLaw: exportLaw, deadline: deadlineDlg, ics: ics, saveDraft: saveDraft, updateDraft: updateDraft, draft: function (k) { return R[k]; }, wipeAll: wipeAll, dump: dump, wipe: wipe, hlHtml: hlHtml, base: base, repaint: paint, isReady: function () { return ready; } };
})();
