/* ملفات برنامج المكتب وصفحة العميل: تُعمّى في المتصفح بمفتاح لكل ملف، وتُقسم أجزاء تُحفظ في offices/{oid}/blobs، والمفتاح داخل السجل المعمّى وحده.
   وصف الملف: {id, n الاسم, m النوع, s الحجم, k المفتاح, c: [[معرّف الجزء, حجمه]…]}. والتعمية مرتبطة بالملف لا بالمكتب، فتبقى صالحة عند استعادة النسخة.
   كل جزء يُكتب أو يُحذف مع مجموع المساحة (usage/files) في عملية واحدة، وترفض القواعد غير ذلك. */
(function () {
  'use strict';
  var U = window.DU, D = window.DW, sub = crypto.subtle, te = new TextEncoder(), PART = 900000, MAX = 10 * 1048576, PEND = 'of_up';
  var EXT = { pdf: 'application/pdf', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', gif: 'image/gif' }; // ما يُعرض داخل الصفحة، وغيره يُنزَّل فقط
  var OK = /\.(pdf|png|jpe?g|webp|gif|heic|tiff?|docx?|xlsx?|pptx?|txt|csv|rtf|odt|zip|mp3|m4a|ogg|opus|wav|mp4|mov|eml|msg)$/i;
  function kind(n) { return EXT[String(n).split('.').pop().toLowerCase()] || ''; }
  function clean(n) { return String(n || 'ملف').replace(/[\u0000-\u001f\u007f\u200e\u200f\u202a-\u202e\u2066-\u2069\/\\:*?"<>|]/g, ' ').replace(/\s+/g, ' ').trim().slice(-150) || 'ملف'; }
  function size(b) { return b < 1048576 ? Math.max(1, Math.round(b / 1024)) + ' كيلوبايت' : (Math.round(b / 104857.6) / 10) + ' ميغابايت'; }
  function aad(f, i, n) { return te.encode('file/' + f + '/' + i + '/' + n); }
  function key(k) { return sub.importKey('raw', D.un64(k), 'AES-GCM', false, ['encrypt', 'decrypt']); }
  function err(t) { var e = new Error(t); e.say = t; return e; }

  // أجزاء كُتبت ولم يُحفظ سجلها، أو سجل حُذف ولم تُحذف أجزاؤه: تُستكمل عند الفتح التالي
  function pend(f) { var a = []; try { a = JSON.parse(localStorage.getItem(PEND)) || []; } catch (e) {} a = f(a); if (a.length) localStorage.setItem(PEND, JSON.stringify(a)); else localStorage.removeItem(PEND); return a; }
  function hold(oid, c, t) { pend(function (a) { return a.concat(c.map(function (x) { return [oid, x[0], x[1], t]; })); }); }
  function free(c) { var o = {}; c.forEach(function (x) { o[x[0]] = 1; }); pend(function (a) { return a.filter(function (x) { return !o[x[1]]; }); }); }

  // الصور الكبيرة تُصغَّر عند الطلب إلى 2200 نقطة، فتكفي للقراءة والطباعة وتوفر المساحة
  async function read(file, shrink) {
    var n = clean(file.name); if (!OK.test(n)) throw err('نوع الملف غير مقبول: ' + n);
    if (shrink && /^image\/(png|jpeg|webp)$/.test(kind(n)) && file.size > 900000) try {
      var im = await createImageBitmap(file, { imageOrientation: 'from-image' }), r = Math.min(1, 2200 / Math.max(im.width, im.height)), c = document.createElement('canvas'); c.width = Math.round(im.width * r); c.height = Math.round(im.height * r);
      var g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(im, 0, 0, c.width, c.height); var b = await new Promise(function (ok) { c.toBlob(ok, 'image/jpeg', 0.82); });
      if (b && b.size < file.size) { file = b; n = n.replace(/\.\w+$/, '') + '.jpg'; }
    } catch (e) {}
    if (!file.size) throw err('الملف فارغ: ' + n); if (file.size > MAX) throw err('الملف أكبر من ' + size(MAX) + ': ' + n);
    return { n: n, m: kind(n), u: new Uint8Array(await file.arrayBuffer()) };
  }
  // o: {db, now, F, oid, uid, x مقيّد, sid بوابة العميل، demo، on(نسبة)}
  async function put(o, r) {
    var fk = D.b64(D.rnd(32)), f = { id: D.id(), n: r.n, m: r.m, s: r.u.length, k: fk, c: [] }, n = Math.ceil(r.u.length / PART), k;
    if (o.demo) { o.demo[f.id] = r.u; return f; } if (!navigator.onLine) throw err('لا يوجد اتصال بالإنترنت.'); k = await key(fk);
    try {
      for (var i = 0; i < n; i++) {
        var iv = D.rnd(12), c = new Uint8Array(await sub.encrypt({ name: 'AES-GCM', iv: iv, additionalData: aad(f.id, i, n) }, k, r.u.subarray(i * PART, (i + 1) * PART))), d = new Uint8Array(12 + c.length), id = D.id(), bt = o.db.batch(), of = o.db.collection('offices').doc(o.oid); d.set(iv); d.set(c, 12);
        hold(o.oid, [[id, d.length]], Date.now());
        bt.set(of.collection('blobs').doc(id), Object.assign({ d: o.F.Blob.fromUint8Array(d), s: d.length, x: !!o.x || !!o.sid, sh: [], u: o.uid, at: o.now() }, o.sid ? { sid: o.sid } : {}));
        bt.set(of.collection('usage').doc('files'), { b: o.F.FieldValue.increment(d.length), l: id }, { merge: true });
        if (o.sid) bt.update(o.db.collection('portal').doc(o.sid), { cb: o.F.FieldValue.increment(d.length), seen: o.now() });
        f.c.push([id, d.length]); await bt.commit(); if (o.on) o.on((i + 1) / n);
      }
    } catch (e) { drop(o, f).catch(function () {}); throw e.code === 'permission-denied' ? err(o.sid ? 'ما قدرنا نرفع الملف. يمكن اكتملت المساحة، فتواصل مع مكتبك.' : 'لم يُرفع الملف: امتلأت مساحة ملفات المكتب، أو لا تسمح صلاحيتك.') : e; }
    return f;
  }
  async function load(o, f) {
    if (o.demo) return o.demo[f.id] || o.demo.make(f); var k = await key(f.k), out = new Uint8Array(f.s), p = 0;
    for (var i = 0; i < f.c.length; i++) {
      var s; try { s = await o.db.collection('offices').doc(o.oid).collection('blobs').doc(f.c[i][0]).get(); } catch (e) { throw e.code === 'unavailable' ? err('الملف غير محفوظ على هذا الجهاز. افتحه وأنت متصل بالإنترنت.') : e; } if (!s.exists) throw err('الملف غير موجود في مساحة المكتب.');
      var d = s.data().d.toUint8Array(), u; try { u = new Uint8Array(await sub.decrypt({ name: 'AES-GCM', iv: d.subarray(0, 12), additionalData: aad(f.id, i, f.c.length) }, k, d.subarray(12))); } catch (e) { throw err('تعذر فتح الملف: محتواه تغيّر.'); }
      out.set(u, p); p += u.length;
    }
    return out;
  }
  async function del1(o, id, s) {
    var bt = o.db.batch(), of = o.db.collection('offices').doc(o.oid); bt.delete(of.collection('blobs').doc(id)); bt.set(of.collection('usage').doc('files'), { b: o.F.FieldValue.increment(-s), l: id }, { merge: true }); await bt.commit(); free([[id]]);
  }
  async function drop(o, f) { if (o.demo) { delete o.demo[f.id]; return; } free(f.c); hold(o.oid, f.c, 0); for (var c of f.c) await del1(o, c[0], c[1]); }
  // يحذف ما بقي معلقًا من جلسة سابقة في هذا المتصفح، إلا ما له سجل
  async function sweep(o, used) {
    var a = pend(function (x) { return x; }).filter(function (x) { return x[0] === o.oid && Date.now() - x[3] > 18e5; });
    for (var x of a) if (used[x[1]]) free([[x[1]]]); else try { await del1(o, x[1], x[2]); } catch (e) { if (e.code === 'permission-denied') free([[x[1]]]); }
  }
  // معرّفات الأجزاء وأحجامها دون تنزيل محتواها (واجهة REST بقناع الحقول، وبصلاحية المستخدم نفسه)
  async function list(o, user, emu) {
    var out = [], t = '', b = (emu ? 'http://127.0.0.1:8080' : 'https://firestore.googleapis.com') + '/v1/projects/' + o.pid + '/databases/(default)/documents/offices/' + o.oid + '/blobs?pageSize=300&mask.fieldPaths=s&mask.fieldPaths=sid&mask.fieldPaths=at', h = { authorization: 'Bearer ' + await user.getIdToken() };
    do { var r = await fetch(b + (t ? '&pageToken=' + encodeURIComponent(t) : ''), { headers: h }), j; if (!r.ok) throw err('تعذرت قراءة قائمة الملفات.'); j = await r.json(); (j.documents || []).forEach(function (d) { var f = d.fields || {}; out.push({ id: d.name.split('/').pop(), s: +(f.s || {}).integerValue || 0, sid: (f.sid || {}).stringValue || '', at: Date.parse((f.at || {}).timestampValue || 0) || 0 }); }); t = j.nextPageToken || ''; } while (t);
    return out;
  }

  // ---- العرض ----
  function save(f, u) { U.download(clean(f.n), u, 'application/octet-stream'); }
  // PDF والصور داخل الصفحة، وغيرها يُنزَّل. النوع من قائمة ثابتة، فلا يُنفَّذ ملف مرفوع
  function show(f, u) {
    var m = kind(f.n); if (!m) return save(f, u);
    var a = URL.createObjectURL(new Blob([u], { type: m })), d = document.createElement('dialog'); d.className = 'fv'; d.setAttribute('aria-label', f.n);
    d.innerHTML = '<div class="dh"><h2>' + U.esc(f.n) + '</h2><span class="fvb"><button type="button" class="b s" data-dl>نزّله</button><button type="button" aria-label="إغلاق" data-x>×</button></span></div>' + (m === EXT.pdf ? '<iframe title="' + U.esc(f.n) + '" src="' + a + '"></iframe>' : '<div class="im"><img alt="' + U.esc(f.n) + '" src="' + a + '"></div>');
    document.body.appendChild(d); d.addEventListener('close', function () { URL.revokeObjectURL(a); d.remove(); }); d.querySelector('[data-x]').onclick = function () { d.close(); }; d.querySelector('[data-dl]').onclick = function () { save(f, u); }; d.showModal();
  }

  // ---- ZIP دون ضغط: للنسخة الاحتياطية بملفاتها، ولتنزيل الملفات مجتمعة ----
  var T;
  function crc(b) { if (!T) { T = new Uint32Array(256); for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; } } var r = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) r = T[(r ^ b[i]) & 255] ^ (r >>> 8); return (r ^ 0xFFFFFFFF) >>> 0; }
  function zip(files) {
    var out = [], cd = [], off = 0, cs = 0;
    files.forEach(function (f) {
      var nm = te.encode(f[0]), b = f[1], c = crc(b), h = new DataView(new ArrayBuffer(30)), e = new DataView(new ArrayBuffer(46));
      function put16(v, o, a) { a.forEach(function (x, i) { v.setUint16(o + i * 2, x, true); }); } function put32(v, o, a) { a.forEach(function (x, i) { v.setUint32(o + i * 4, x, true); }); }
      put32(h, 0, [0x04034b50]); put16(h, 4, [20, 0x800, 0, 0, 33]); put32(h, 14, [c, b.length, b.length]); put16(h, 26, [nm.length, 0]);
      put32(e, 0, [0x02014b50]); put16(e, 4, [20, 20, 0x800, 0, 0, 33]); put32(e, 16, [c, b.length, b.length]); put16(e, 28, [nm.length]); put32(e, 42, [off]);
      out.push(h.buffer, nm, b); cd.push(e.buffer, nm); off += 30 + nm.length + b.length; cs += 46 + nm.length;
    });
    var z = new DataView(new ArrayBuffer(22)); z.setUint32(0, 0x06054b50, true); z.setUint16(8, files.length, true); z.setUint16(10, files.length, true); z.setUint32(12, cs, true); z.setUint32(16, off, true);
    return new Blob(out.concat(cd, [z.buffer]), { type: 'application/zip' });
  }
  // يقرأ ما كتبته zip وحده (دون ضغط)، مع التحقق من سلامة كل ملف
  function unzip(buf) {
    var v = new DataView(buf), u = new Uint8Array(buf), e = buf.byteLength - 22, o = {}, td = new TextDecoder(); while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--; if (e < 0) throw err('zip');
    for (var i = 0, n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true); i < n; i++) {
      var s = v.getUint32(p + 24, true), nl = v.getUint16(p + 28, true), at = v.getUint32(p + 42, true), st = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), b = u.subarray(st, st + s); if (v.getUint16(p + 10, true) || crc(b) !== v.getUint32(p + 16, true)) throw err('zip');
      o[td.decode(u.subarray(p + 46, p + 46 + nl))] = b; p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
    }
    return o;
  }
  window.DF = { MAX: MAX, read: read, put: put, load: load, drop: drop, del1: del1, free: free, sweep: sweep, list: list, show: show, save: save, size: size, clean: clean, kind: kind, zip: zip, unzip: unzip, accept: '.pdf,.png,.jpg,.jpeg,.webp,.gif,.heic,.tif,.tiff,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.rtf,.odt,.zip,.mp3,.m4a,.ogg,.opus,.wav,.mp4,.mov,.eml,.msg' };
})();
