/* ملفات المكتب ومراسلة العملاء (/office): رفع الملفات داخل سجل المستند، وعرضها، ومساحتها، وإتاحتها للعميل عند النشر، ومحادثة كل عميل.
   يستدعيه office.js بأدواته (X) كما يستدعي office-pro.js. التعمية والأجزاء في static/file-core.js. */
window.OFFILES = function (X) {
  'use strict';
  var U = window.DU, D = window.DW, F = window.DF, esc = U.esc, fmt = U.fmt, today = U.today, tag = U.tag, UL = U.UL, toast = U.toast, ms = U.ms, A = X.A, B = X.B, idA = X.idA, get = X.get, dlg = X.dlg;
  var DEMOF = X.DEMO ? { make: sample } : null;
  function o0(x) { return Object.assign({ db: X.fb && X.fb.db, now: X.fb && X.fb.now, F: X.fb && X.fb.F, pid: X.fb && X.fb.pid, oid: X.S.oid, uid: X.S.uid, demo: DEMOF }, x); }
  function errT(e) { return e.say || X.errT(e); }
  function quota() { var o = X.S.off; return ('fq' in o ? o.fq : o.plan === 'sub' ? 100 : 20) * 1048576; }
  // ورقة مرسومة لملفات التجربة الافتراضية، فلا يُنزَّل شيء
  function sample(f) {
    var c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 900; c.height = 1200; g.fillStyle = '#fff'; g.fillRect(0, 0, 900, 1200); g.fillStyle = '#0A2350'; g.direction = 'rtl'; g.textAlign = 'center'; g.font = '700 42px "IBM Plex Sans Arabic",Tahoma'; g.fillText(f.n.replace(/\.\w+$/, ''), 450, 170); g.font = '30px "IBM Plex Sans Arabic",Tahoma'; g.fillStyle = '#5a6477'; g.fillText('ملف افتراضي للتجربة', 450, 230); g.fillStyle = '#e3e8f1'; for (var i = 0; i < 16; i++) g.fillRect(i % 4 === 3 ? 330 : 110, 320 + i * 46, i % 4 === 3 ? 460 : 680, 14);
    return D.un64(c.toDataURL('image/png').split(',')[1]);
  }
  function each(fn) { X.vals(X.S.recs).forEach(function (r) { if (r.t === 'doc') (r.files || []).forEach(function (f) { fn(f, r); }); }); }
  function icon(f) { return '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + (F.kind(f.n).indexOf('image') === 0 ? 'M4 4h16v16H4zM4 16l5-5 4 4 3-3 4 4' : 'M6 3h8l4 4v14H6zM14 3v4h4') + '"/></svg>'; }
  function chip(f, a) { return '<button type="button" class="fc" ' + a + ' title="' + esc(f.n) + '">' + icon(f) + '<span>' + esc(f.n) + '</span><small>' + F.size(f.s) + '</small></button>'; }
  function chips(d) { return (d.files || []).length ? '<span class="fcs">' + d.files.map(function (f, i) { return chip(f, 'data-a="fv"' + idA(d.id) + ' data-n="' + i + '"'); }).join('') + '</span>' : ''; }
  async function open(f, b) { if (b) b.disabled = true; try { F.show(f, await F.load(o0(), f)); } catch (e) { toast(errT(e)); } finally { if (b) b.disabled = false; } }
  A.fv = function (b) { return open(get(b.dataset.id).files[+b.dataset.n], b); };

  // ---- اختيار الملفات: زر أو سحب وإفلات. يعيد {files(), shrink()} ----
  function picker(box, multi, change) {
    var a = [];
    box.innerHTML = '<div class="dz" tabindex="-1"><button type="button" class="b g s" data-ch>اختر ' + (multi ? 'ملفات' : 'ملفًا') + '</button><span>أو اسحبها إلى هنا. حتى ' + F.size(F.MAX) + ' للملف.</span></div><ul class="ls" data-l></ul><label class="ck"><input type="checkbox" data-sh checked><span>صغّر الصور الكبيرة <small>أزل العلامة إن أردت حفظ الصورة بدقتها الأصلية.</small></span></label>';
    var l = box.querySelector('[data-l]'), z = box.querySelector('.dz');
    function draw() { l.innerHTML = a.map(function (f, i) { return '<li>' + esc(F.clean(f.name)) + '<span class="m">' + F.size(f.size) + ' <button type="button" class="b r s" data-no="' + i + '" aria-label="أزل الملف">×</button></span></li>'; }).join(''); if (change) change(a); }
    function add(fs) { a = a.concat([].slice.call(fs)).slice(0, 20); draw(); }
    box.querySelector('[data-ch]').onclick = function () { var i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.accept = F.accept; i.hidden = true; box.appendChild(i); i.onchange = function () { add(i.files); i.remove(); }; i.click(); };
    l.onclick = function (e) { var b = e.target.closest('[data-no]'); if (b) { a.splice(+b.dataset.no, 1); draw(); } };
    ['dragover', 'dragleave', 'drop'].forEach(function (n) { z.addEventListener(n, function (e) { e.preventDefault(); z.classList.toggle('on', n === 'dragover'); if (n === 'drop') add(e.dataTransfer.files); }); });
    return { files: function () { return a; }, shrink: function () { return box.querySelector('[data-sh]').checked; } };
  }
  // يرفع الملفات ويعيد أوصافها. وإن تعذر أحدها حُذف ما رُفع معه
  async function upload(p, x, say) {
    var out = [], fs = p.files(), sum = 0, rs = [];
    for (var f of fs) { var r = await F.read(f, p.shrink()); sum += r.u.length; rs.push(r); }
    if (!X.DEMO && used() + sum > quota()) throw Object.assign(new Error(), { say: 'لا تكفي المساحة: بقي ' + F.size(Math.max(1, quota() - used())) + '. احذف ملفات لا تحتاجها، أو راسلنا لزيادة المساحة.' });
    try { for (var i = 0; i < rs.length; i++) out.push(await F.put(o0({ x: x, on: function (q) { say('يُرفع ' + (i + 1) + ' من ' + rs.length + ': ' + Math.round(q * 100) + '%'); } }), rs[i])); }
    catch (e) { out.forEach(function (f) { F.drop(o0(), f).catch(function () {}); }); throw e; }
    return out.map(function (f) { return Object.assign(f, { by: X.S.uid, at: today() }); });
  }
  function settle(fs) { fs.forEach(function (f) { F.free(f.c); }); }
  async function toss(fs) { for (var f of fs) try { await F.drop(o0(), f); } catch (e) {} } // ما تعذر حذفه يُستكمل عند الفتح التالي

  // ---- ملفات نموذج المستند ----
  function mount(form, old, ro) {
    var keep = ((old && old.files) || []).slice(), gone = [], w = document.createElement('div'), p; w.className = 'w'; w.innerHTML = '<b style="font-size:14px">الملفات</b><ul class="ls" data-k0></ul><div data-p0></div>'; form.querySelector('.f').insertBefore(w, form.querySelector('.f').children[1]);
    var k = w.querySelector('[data-k0]');
    function draw() { k.innerHTML = keep.map(function (f, i) { return '<li>' + chip(f, 'data-o="' + i + '"') + '<span class="m">' + (ro ? '' : '<button type="button" class="b r s" data-g="' + i + '">أزله</button>') + '</span></li>'; }).join(''); }
    draw(); if (!ro) p = picker(w.querySelector('[data-p0]'), 1, function () { form.dispatchEvent(new Event('input')); });
    k.onclick = function (e) { var b = e.target.closest('[data-o],[data-g]'); if (!b) return; if (b.dataset.o) return open(keep[+b.dataset.o], b); gone.push(keep.splice(+b.dataset.g, 1)[0]); draw(); form.dispatchEvent(new Event('input')); };
    return {
      up: async function (o, say) { this.add = p && p.files().length ? await upload(p, X.restricted('doc', o), say) : []; o.files = keep.concat(this.add); if (!o.files.length) delete o.files; },
      done: function () { settle(this.add); toss(gone); }, undo: function () { toss(this.add || []); }
    };
  }
  // رفع عدة ملفات إلى قضية أو عميل: سجل مستند لكل ملف، أو سجل واحد يجمعها
  A.upf = function (b) {
    var i = JSON.parse(b.dataset.i || '{}'), d = dlg('رفع ملفات', '<form class="f"><div class="w" data-p></div><label class="w">النوع<input name="k" list="dlk" autocomplete="off"><datalist id="dlk">' + X.DT.doc.f.filter(function (f) { return f.k === 'kind'; })[0].o.map(function (x) { return '<option value="' + x + '">'; }).join('') + '</datalist></label><label class="w">اسم المستند<input name="t" maxlength="200"><small>اختياري. إن كتبته جُمعت الملفات في مستند واحد، وإلا سُجّل كل ملف باسمه.</small></label><div class="ac w"><p class="er" role="alert"></p><button class="b">ارفع واحفظ</button></div></form>', 'sm'), p = picker(d.querySelector('[data-p]'), 1), er = d.querySelector('.er');
    X.onForm(d, async function (e) {
      if (!p.files().length) return 'اختر ملفًا واحدًا على الأقل.'; var fs, t = e.t.value.trim(), g = { client: i.client || '', 'case': i['case'] || '', kind: e.k.value.trim(), date: today() };
      try { fs = await upload(p, X.restricted('doc', g), function (s) { er.textContent = s; }); } catch (x) { return errT(x); }
      var recs = t ? [Object.assign({}, g, { title: t, files: fs })] : fs.map(function (f) { return Object.assign({}, g, { title: f.n.replace(/\.\w+$/, ''), files: [f] }); });
      try { await X.write(recs.map(function (r) { return { c: 'recs', id: D.id(), t: 'doc', d: r, act: 'create' }; }), 'create'); } catch (x) { toss(fs); throw x; }
      settle(fs); d.close(); toast('حُفظت الملفات');
    });
  };
  // تقييد القضية أو العميل بعد الرفع يسري على أجزاء الملفات
  async function resync(items) {
    if (X.DEMO) return; for (var i of items) if (i.t === 'doc' && i.old && (i.d.files || []).length && X.isL() && !!i.old.x !== !!X.restricted('doc', i.d)) await mark(i.d.files, { x: !!X.restricted('doc', i.d) });
  }
  async function mark(fs, ch) { var ids = []; fs.forEach(function (f) { f.c.forEach(function (c) { ids.push(c[0]); }); }); for (var i = 0; i < ids.length; i += 10) { var bt = X.fb.db.batch(); ids.slice(i, i + 10).forEach(function (id) { bt.update(X.fb.db.collection('offices').doc(X.S.oid).collection('blobs').doc(id), ch); }); await bt.commit(); } }

  // ---- المساحة ----
  function used() { return X.S.used || 0; }
  function space() {
    var n = 0; each(function () { n++; }); if (X.DEMO) return '';
    var q = quota(), p = Math.min(100, Math.round(used() / q * 100)); return X.sec('الملفات', '<p>المستعمل <b>' + (used() ? F.size(used()) : 'لا شيء') + '</b> من ' + F.size(q) + '، في ' + n + ' ملفًا.</p><div class="pg' + (p > 85 ? ' hi' : '') + '" role="img" aria-label="استُعمل ' + p + '%"><i style="width:' + p + '%"></i></div>' + (X.isA() ? '<div class="ac">' + B('fzip', 'نزّل كل الملفات', 'g s') + B('space', 'احذف البقايا', 'g s') + '</div><p class="em">«احذف البقايا» يحذف أجزاء رفعٍ لم يكتمل ولا يرتبط بها مستند.</p>' : ''));
  }
  function watch() {
    var my = X.S; my.subs.push(X.fb.db.collection('offices').doc(my.oid).collection('usage').doc('files').onSnapshot(function (d) { my.used = d.exists ? d.data({ serverTimestamps: 'estimate' }).b : 0; X.draw(); }, function () {}));
    var u = {}; each(function (f) { f.c.forEach(function (c) { u[c[0]] = 1; }); }); if (navigator.onLine) F.sweep(o0(), u);
  }
  A.space = async function (b) {
    b.disabled = true; var u = {}, sids = {}, n = 0, sz = 0; each(function (f) { f.c.forEach(function (c) { u[c[0]] = 1; }); }); X.all('case').concat(X.vals(X.S.recs).filter(function (r) { return r.t === 'case' && r.del; })).forEach(function (c) { (c.shares || []).forEach(function (s) { sids[s.sid] = s; }); });
    try {
      var a = await F.list(o0(), X.fb.auth.currentUser, X.fb.emu); for (var s of Object.keys(sids)) (await msgs(sids[s])).forEach(function (m) { (m.files || []).forEach(function (f) { f.c.forEach(function (c) { u[c[0]] = 1; }); }); });
      for (var x of a) if (!u[x.id] && Date.now() - x.at > 36e5) { await F.del1(o0(), x.id, x.s); n++; sz += x.s; }
      toast(n ? 'حُذفت بقايا حجمها ' + F.size(sz) : 'لا توجد بقايا.');
    } catch (e) { toast(errT(e)); } b.disabled = false;
  };
  A.fzip = async function (b) {
    var a = [], out = [], nm = {}; each(function (f, r) { if (!r.del) a.push([f, r]); }); if (!a.length) return toast('لا توجد ملفات.');
    if (!await X.ask('تنزيل كل الملفات', '<p>ملف مضغوط واحد فيه ' + a.length + ' ملفًا غير معمّى، مرتبة بحسب القضية. احفظه في مكان آمن.</p>', 'نزّلها')) return; b.disabled = true;
    try { for (var i = 0; i < a.length; i++) { b.textContent = 'يُجهّز ' + (i + 1) + ' من ' + a.length; var r = a[i][1], p = F.clean(X.lab(r['case']) || X.lab(r.client) || 'ملفات عامة').slice(0, 80) + '/' + F.clean(r.title).slice(0, 80) + ' - ' + a[i][0].n, k = nm[p] = (nm[p] || 0) + 1; out.push([k > 1 ? p.replace(/(\.\w+)?$/, ' (' + k + ')$1') : p, await F.load(o0(), a[i][0])]); } U.download('office-files-' + today() + '.zip', F.zip(out), 'application/zip'); X.log('export', 'files', '', a.length); }
    catch (e) { toast(errT(e)); } X.draw();
  };
  // للنسخة الاحتياطية: الأجزاء كما هي معمّاة
  async function raw(say) { var a = [], out = []; each(function (f) { a = a.concat(f.c); }); for (var i = 0; i < a.length; i++) { say(i + 1, a.length); var d = await X.fb.db.collection('offices').doc(X.S.oid).collection('blobs').doc(a[i][0]).get(); if (d.exists) out.push(['f/' + a[i][0], d.data().d.toUint8Array()]); } return out; }
  async function putRaw(z, fs, x) {
    for (var f of fs) for (var c of f.c) {
      var u = z['f/' + c[0]], ref = X.fb.db.collection('offices').doc(X.S.oid), b = ref.collection('blobs').doc(c[0]); if (!u || u.length !== c[1] || (await b.get()).exists) continue;
      var bt = X.fb.db.batch(); bt.set(b, { d: X.fb.F.Blob.fromUint8Array(u.slice()), s: u.length, x: x, sh: [], u: X.S.uid, at: X.fb.now() }); bt.set(ref.collection('usage').doc('files'), { b: X.fb.F.FieldValue.increment(u.length), l: c[0] }, { merge: true }); await bt.commit();
    }
  }
  async function wipe(oid) {
    var a = await F.list(o0({ oid: oid }), X.fb.auth.currentUser, X.fb.emu), r = X.fb.db.collection('offices').doc(oid); for (var i = 0; i < a.length; i += 200) { var bt = X.fb.db.batch(); a.slice(i, i + 200).forEach(function (x) { bt.delete(r.collection('blobs').doc(x.id)); }); await bt.commit(); } await r.collection('usage').doc('files').delete();
  }

  // ---- ما يُتاح للعميل من ملفات: مستند علّمه المكتب «يظهر للعميل»، وتُفتح أجزاؤه لبريده عند النشر وتُغلق عند السحب ----
  function pubs(c) { var o = []; X.of('doc', 'case', c.id).filter(function (d) { return d.pub; }).sort(X.by('date')).forEach(function (d) { (d.files || []).forEach(function (f) { o.push({ id: f.id, t: d.title, n: f.n, m: f.m, s: f.s, k: f.k, c: f.c }); }); }); return o; }
  function prev(sid) { var p = X.S.portal[sid]; try { return JSON.parse(p.snap).files || []; } catch (e) { return []; } }
  async function grant(s, now) {
    if (X.DEMO) return { after: function () {} }; var V = X.fb.F.FieldValue, was = {}, is = {}, old = prev(s.sid), here = {}; old.forEach(function (f) { was[f.id] = 1; }); now.forEach(function (f) { is[f.id] = 1; }); each(function (f) { here[f.id] = 1; });
    var add = now.filter(function (f) { return !was[f.id]; }), rm = old.filter(function (f) { return !is[f.id] && here[f.id]; }); if (add.length) await mark(add, { sh: V.arrayUnion(s.email) }); return { after: function () { return rm.length ? mark(rm, { sh: V.arrayRemove(s.email) }) : 0; } };
  }

  // ---- مراسلة العميل ----
  function unread(p) { return !!(p && p.cm && ms(p.cm) > ms(p.ord)); }
  function col(s) { return X.fb.db.collection('portal').doc(s.sid).collection('msgs'); }
  async function read(s, q) { var k = await D.aes(D.un64(s.key)), a = []; for (var d of q.docs) { var x = d.data({ serverTimestamps: 'estimate' }); try { a.push(Object.assign(await D.dec(k, x.d, 'portal/' + s.sid + '/m/' + d.id), { id: d.id, fr: x.fr, by: x.by, at: x.at })); } catch (e) {} } return a.sort(function (p, r) { return ms(p.at) - ms(r.at); }); }
  async function msgs(s) { return X.DEMO ? X.S.chat || [] : read(s, await col(s).get()); }
  function stamp(t) { return new Date(ms(t)).toLocaleString('ar-SA-u-ca-gregory-nu-latn', { dateStyle: 'medium', timeStyle: 'short' }); }
  A.chat = function (b) {
    var c = get(b.dataset.id), s = (c.shares || []).filter(function (x) { return x.sid === b.dataset.s; })[0], list = [], stop = function () {}, w = X.live() && X.isL(); if (!s) return;
    var d = dlg('مراسلة العميل: ' + (X.lab(c.client) || s.email), '<p class="em">' + esc(c.title) + ' · <span dir="ltr">' + esc(s.email) + '</span></p><div class="ch" data-l aria-live="polite"><p class="em">جارٍ التحميل…</p></div>' + (w ? '<form><textarea name="m" rows="3" maxlength="5000" required aria-label="ردّك على العميل" placeholder="اكتب ردّك. يصل إلى العميل مباشرة"></textarea><div class="ac"><p class="er" role="alert"></p><button class="b">أرسل</button><small class="em">لإرسال ملف: أضفه في مستندات القضية، وعلّم «يظهر للعميل»، ثم انشر.</small></div></form>' : '')), l = d.querySelector('[data-l]');
    function draw() {
      var kept = {}; each(function (f) { kept[f.id] = 1; });
      l.innerHTML = list.length ? list.map(function (m) { return '<div class="ms ' + (m.fr === 'c' ? 'c' : 'o') + '"><b>' + esc(m.fr === 'c' ? 'العميل' : X.who(m.by)) + '</b><p>' + esc(m.t) + '</p>' + (m.files || []).map(function (f, i) { return '<div class="mf">' + chip(f, 'data-m="' + m.id + '" data-n="' + i + '"') + (m.fr !== 'c' ? '' : kept[f.id] ? tag('محفوظ في المستندات', 'k') : w ? '<button type="button" class="b g s" data-kp="' + m.id + '" data-n="' + i + '">احفظه في المستندات</button>' : '') + '</div>'; }).join('') + '<small>' + esc(stamp(m.at)) + '</small></div>'; }).join('') : '<p class="em">لا رسائل بعد.</p>'; l.scrollTop = l.scrollHeight;
    }
    function seen() { var p = X.S.portal[s.sid]; if (!unread(p)) return; if (X.DEMO) { p.ord = new Date(); X.draw(); } else if (w) X.fb.db.collection('portal').doc(s.sid).update({ ord: X.fb.now() }).catch(function () {}); }
    if (X.DEMO) { list = X.S.chat; draw(); seen(); } else { stop = col(s).onSnapshot(async function (q) { list = await read(s, q); draw(); seen(); }, function () { l.innerHTML = '<p class="em">تعذر تحميل الرسائل.</p>'; }); X.S.subs.push(stop); }
    d.addEventListener('close', function () { stop(); });
    l.onclick = async function (e) {
      var k = e.target.closest('[data-m],[data-kp]'); if (!k) return; var m = list.filter(function (x) { return x.id === (k.dataset.m || k.dataset.kp); })[0], f = m.files[+k.dataset.n]; if (k.dataset.m) return open(f, k);
      k.disabled = true; var r = { title: f.n.replace(/\.\w+$/, ''), client: c.client, 'case': c.id, kind: '', date: U.iso(new Date(ms(m.at))), dir: 'i', files: [Object.assign({}, f, { by: X.S.uid, at: today() })] };
      try { if (!X.DEMO) await mark([f], { x: X.restricted('doc', r), ad: true }); await X.save('doc', null, r); toast('حُفظ في مستندات القضية'); setTimeout(draw, 300); } catch (x) { k.disabled = false; toast(errT(x)); }
    };
    if (w) X.onForm(d, async function (f) {
      var t = f.m.value.trim(), id = D.id(); if (!t) return 'اكتب رسالتك.'; if (X.DEMO) { list.push({ id: id, fr: 'o', by: X.S.uid, t: t, at: new Date() }); f.m.value = ''; return void draw(); }
      if (!navigator.onLine) return 'لا يوجد اتصال بالإنترنت.'; var bt = X.fb.db.batch(); bt.set(col(s).doc(id), { d: await D.enc(await D.aes(D.un64(s.key)), { t: t }, 'portal/' + s.sid + '/m/' + id), fr: 'o', by: X.S.uid, at: X.fb.now() }); bt.update(X.fb.db.collection('portal').doc(s.sid), { nt: X.fb.now(), by: X.S.uid, ord: X.fb.now() }); await bt.commit(); f.m.value = '';
    });
  };
  function inbox() { var o = []; X.all('case').forEach(function (c) { (c.shares || []).forEach(function (s) { if (unread(X.S.portal[s.sid])) o.push({ c: c, s: s }); }); }); return o; }
  function inboxH() { var a = X.isL() ? inbox() : []; return a.length ? X.sec('رسائل من العملاء', UL(a, function (x) { return '<li><button type="button" class="l" data-a="chat"' + idA(x.c.id) + ' data-s="' + x.s.sid + '">' + esc(X.lab(x.c.client) || x.s.email) + '</button> ' + tag('رسالة جديدة', 'r') + '<small>' + esc(x.c.title) + '</small></li>'; })) : ''; }
  // قبل إيقاف البوابة: تُحفظ المراسلة نصًا في سجل القضية، ثم تُحذف وما لم يُحفظ من ملفات العميل
  async function archive(c, s) {
    var a = await msgs(s), kept = {}, i, un = []; each(function (f) { kept[f.id] = 1; }); a.forEach(function (m) { (m.files || []).forEach(function (f) { if (m.fr === 'c' && !kept[f.id]) un.push(f); }); });
    if (a.length) await X.save('event', null, { kind: 'act', title: 'مراسلة العميل عبر البوابة (' + s.email + ')', 'case': c.id, date: today(), who: X.S.uid, done: true, res: a.map(function (m) { return stamp(m.at) + '، ' + (m.fr === 'c' ? 'العميل' : X.who(m.by)) + ': ' + (m.t || '') + (m.files || []).map(function (f) { return ' [' + f.n + ']'; }).join(''); }).join('\n').slice(-50000) });
    await toss(un); if (X.DEMO) return; var old = prev(s.sid), here = {}; each(function (f) { here[f.id] = 1; }); old = old.filter(function (f) { return here[f.id]; }); if (old.length) await mark(old, { sh: X.fb.F.FieldValue.arrayRemove(s.email) });
    for (i = 0; i < a.length; i += 200) { var bt = X.fb.db.batch(); a.slice(i, i + 200).forEach(function (m) { bt.delete(col(s).doc(m.id)); }); await bt.commit(); }
  }
  return { chips: chips, mount: mount, space: space, watch: watch, resync: resync, toss: toss, raw: raw, putRaw: putRaw, wipe: wipe, pubs: pubs, grant: grant, unread: unread, inbox: inbox, inboxH: inboxH, archive: archive };
};
