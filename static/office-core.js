/* نواة برنامج إدارة المكتب: التعمية في المتصفح (AES-256-GCM)، ومفتاح المكتب، والاتصال بـFirestore.
   المبدأ: كل ما يكتبه المكتب يُعمّى في متصفحه بمفتاح لا يصل إلى المنصة. المفتاح نفسه يُحفظ مغلَّفًا بعبارة سر العضو (PBKDF2-SHA256)،
   أو برمز الاسترداد، أو برمز الدعوة. ولا يُحفظ المفتاح ولا عبارة السر في المتصفح. */
(function () {
  'use strict';
  var ITER = 600000, te = new TextEncoder(), td = new TextDecoder(), sub = crypto.subtle;
  function rnd(n) { return crypto.getRandomValues(new Uint8Array(n)); }
  function b64(u) { u = new Uint8Array(u); var s = ''; for (var i = 0; i < u.length; i += 8192) s += String.fromCharCode.apply(null, u.subarray(i, i + 8192)); return btoa(s); }
  function un64(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  var A32 = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  // رمز عشوائي مقروء: 32 حرفًا من 32 رمزًا = 160 بتًا
  function code() { return Array.prototype.map.call(rnd(32), function (x) { return A32[x & 31]; }).join('').replace(/(.{4})(?=.)/g, '$1-'); }
  function normCode(s) { return String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); }
  function id() { return b64(rnd(15)).replace(/\+/g, 'a').replace(/\//g, 'b'); }
  function aes(raw) { return sub.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']); }
  // aad يربط النص المعمّى بمكتبه وسجله، فلا يُنقل من سجل إلى آخر دون أن يُكتشف
  async function enc(key, obj, aad) { var iv = rnd(12), c = await sub.encrypt({ name: 'AES-GCM', iv: iv, additionalData: te.encode(aad) }, key, te.encode(JSON.stringify(obj))); return '1.' + b64(iv) + '.' + b64(c); }
  async function dec(key, s, aad) { var p = String(s).split('.'); if (p[0] !== '1' || p.length !== 3) throw new Error('fmt'); return JSON.parse(td.decode(await sub.decrypt({ name: 'AES-GCM', iv: un64(p[1]), additionalData: te.encode(aad) }, key, un64(p[2])))); }
  async function kek(secret, salt, it) { var k = await sub.importKey('raw', te.encode(String(secret).normalize('NFKC')), 'PBKDF2', false, ['deriveKey']); return sub.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: salt, iterations: it }, k, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']); }
  async function wrap(raw, secret, aad) { var s = rnd(16), k = await kek(secret, s, ITER); return JSON.stringify({ i: ITER, s: b64(s), c: await enc(k, b64(raw), aad) }); }
  async function unwrap(w, secret, aad) { var o = JSON.parse(w); if (!(o.i >= 100000 && o.i <= 5000000)) throw new Error('fmt'); return un64(await dec(await kek(secret, un64(o.s), o.i), o.c, aad)); }

  var fb = null;
  // keep: نسخة قراءة على الجهاز لمن فعّلها (of_off)، ويُحفظ فيها النص المعمّى كما يصل من الخادم
  function connect(keep) {
    if (fb) return fb;
    var m = document.querySelector('meta[name="al-fb"]'), cfg = JSON.parse(m.content);
    firebase.initializeApp(cfg); var auth = firebase.auth(), db = firebase.firestore();
    var emu = !!cfg.emu && /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
    if (emu) { auth.useEmulator('http://127.0.0.1:9099', { disableWarnings: true }); db.useEmulator('127.0.0.1', 8080); }
    if (keep) db.enablePersistence({ synchronizeTabs: true }).catch(function () {});
    return (fb = { pid: cfg.projectId, emu: emu, auth: auth, db: db, now: firebase.firestore.FieldValue.serverTimestamp, F: firebase.firestore });
  }
  window.DW = { rnd: rnd, b64: b64, un64: un64, code: code, normCode: normCode, id: id, aes: aes, enc: enc, dec: dec, wrap: wrap, unwrap: unwrap, connect: connect };
})();
