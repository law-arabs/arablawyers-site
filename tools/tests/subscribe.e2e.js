// اختبار بدء التجربة وطلب الاشتراك في متصفح حقيقي على محاكي Firebase وبقواعد firestore.rules (لا يمس بيانات الموقع).
// الحالات: حساب Google من جوال أندرويد، ومكتب قائم، وتجربة سبق استعمالها، وساعة جهاز غير مضبوطة، ورقم جوال بأرقام عربية.
//   node tools/tests/subscribe.e2e.js   (بعد tools/tests/office_site.py، والمحاكي على 8080 و9099 بمشروع demo-al)
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium, devices } = require('playwright');
const SITE = path.join(__dirname, '../../_site'), PORT = 8124, URL0 = 'http://localhost:' + PORT, P = 'demo-al', H = 36e5;
const DOC = `http://127.0.0.1:8080/v1/projects/${P}/databases/(default)/documents`, PASS = 'سماء جبل كتاب نهر';
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.json': 'application/json' };
const EMU = { apiKey: 'fake', projectId: P, authDomain: 'localhost', emu: true };
const REQ = `<!DOCTYPE html><html lang="ar" dir="rtl"><meta charset="utf-8"><div id="al-req"></div>${['app', 'auth', 'firestore'].map((x) => `<script src="/static/vendor/firebase/firebase-${x}-compat.js"></script>`).join('')}
<script>firebase.initializeApp(${JSON.stringify(EMU)});var a=firebase.auth(),b=firebase.firestore();a.useEmulator('http://127.0.0.1:9099',{disableWarnings:true});b.useEmulator('127.0.0.1',8080);
window.ALCTX={auth:a,db:b,firebase:firebase,login:function(){}};window.ALREQ={live:true,services:[],plans:[{id:'plan-monthly',t:'الاشتراك الشهري'}]};</script><script src="/static/request.js"></script></html>`;
const srv = http.createServer((q, r) => {
  const p = decodeURIComponent(q.url.split('?')[0]); if (p === '/request') { r.writeHead(200, { 'content-type': TYPES['.html'] }); return r.end(REQ); }
  let f = path.join(SITE, p); if (!path.extname(f)) f += '.html'; if (!f.startsWith(SITE) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f); if (p === '/office') b = b.toString().replace(/(<meta name="al-fb" content=")[^"]*/, '$1' + JSON.stringify(EMU).replace(/"/g, '&#34;')).replace("connect-src 'self'", "connect-src 'self' http://127.0.0.1:8080 http://127.0.0.1:9099");
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(b);
});
// قراءة وكتابة بحساب الخدمة في المحاكي، لتهيئة الحالات وفحص المحفوظ
const J = (u, m, b) => fetch(u, { method: m || 'GET', headers: { 'content-type': 'application/json', authorization: 'Bearer owner' }, body: b && JSON.stringify(b) }).then((r) => r.json());
const ts = (t) => ({ timestampValue: new Date(t).toISOString() });
let n = 0; const ok = (t) => { n++; console.log('✓', t); };

(async () => {
  await fetch(`http://127.0.0.1:8080/emulator/v1/projects/${P}/databases/(default)/documents`, { method: 'DELETE' });
  await new Promise((r) => srv.listen(PORT, r));
  const br = await chromium.launch(), bad = [];
  // حساب Google من جوال أندرويد، وoff فرق ساعة الجهاز بالمللي ثانية
  const open = async (id, url = '/office', off = 0) => {
    const cx = await br.newContext({ ...devices['Pixel 7'] }), p = await cx.newPage(); p.setDefaultTimeout(20000); p.on('pageerror', (e) => bad.push(id + ': ' + e.message));
    if (off) await cx.addInitScript((o) => { const D = Date; window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + o); } static now() { return D.now() + o; } }; }, off);
    await p.goto(URL0 + url); await p.waitForSelector('text=/تسجيل الدخول/');
    const uid = await p.evaluate((e) => firebase.auth().signInWithCredential(firebase.auth.GoogleAuthProvider.credential(JSON.stringify({ sub: e, email: e + '@example.com', email_verified: true, name: 'محامٍ' }))).then((r) => r.user.uid), id);
    return { p, uid };
  };
  const create = async (p) => {
    await p.waitForSelector('text=أنشئ مكتبك'); await p.fill('[name=n]', 'مكتب'); await p.fill('[name=m]', 'المدير'); await p.fill('[name=p]', PASS); await p.fill('[name=q]', PASS); await p.check('[name=t]'); await p.click('button.b:has-text("أنشئ المكتب")');
    await p.waitForSelector('dialog .cd'); await p.check('dialog [data-s]'); await p.click('dialog [data-ok]'); await p.waitForSelector('main h1');
  };
  const left = async (uid) => (new Date((await J(`${DOC}/offices/${uid}`)).fields.until.timestampValue) - Date.now()) / H;
  const usable = async (p) => { await p.waitForSelector('text=/تنتهي|التجربة/'); assert.equal(await p.locator('.nt.e:has-text("انتهت")').count(), 0); };

  const a = await open('new'); await create(a.p); await usable(a.p); let h = await left(a.uid); assert(h > 23.9 && h <= 24.05, h); assert((await J(`${DOC}/trials/${a.uid}`)).fields.at); ok('حساب Google جديد من أندرويد: تبدأ التجربة 24 ساعة');
  const a2 = await open('new'); assert.equal(a2.uid, a.uid); await a2.p.waitForSelector('h1:has-text("افتح المكتب")'); await a2.p.fill('[name=p]', PASS); await a2.p.click('button.b:has-text("افتح")'); await a2.p.waitForSelector('main h1'); await usable(a2.p); assert(Math.abs(await left(a.uid) - h) < 0.1); ok('حساب له مكتب: يُفتح بعبارة السر، ولا تتجدد التجربة');
  await J(`${DOC}/trials/${a.uid}`, 'DELETE'); await J(`${DOC}/offices/${a.uid}?updateMask.fieldPaths=until`, 'PATCH', { fields: { until: ts(Date.now() + 140 * H) } });
  const a3 = await open('new'); await a3.p.waitForSelector('h1:has-text("افتح المكتب")'); await a3.p.fill('[name=p]', PASS); await a3.p.click('button.b:has-text("افتح")'); await a3.p.waitForSelector('main h1'); await a3.p.waitForSelector('.nt:has-text("يبقى 6 أيام على انتهاء التجربة")'); await usable(a3.p); ok('مكتب أُنشئ قبل القواعد الجديدة: يعمل على مدته');

  const b = await open('again'); await b.p.waitForSelector('text=أنشئ مكتبك'); await J(`${DOC}/trials/${b.uid}`, 'PATCH', { fields: { at: ts(Date.now() - 72 * H) } });
  const said = b.p.waitForSelector('.ts:has-text("سبق استعمالها بهذا الحساب")'); await create(b.p); await said; await b.p.waitForSelector('.nt.e:has-text("انتهت التجربة")'); assert(await left(b.uid) <= 0); ok('تجربة سبق استعمالها: يُنشأ المكتب منتهيًا مع بيان السبب ورابط الاشتراك');

  for (const [t, o] of [['مقدمة 5 ساعات', 5], ['مؤخرة 5 ساعات', -5], ['مقدمة يومين', 48], ['مؤخرة يومين', -48]]) {
    const c = await open('clock' + o, '/office', o * H); await create(c.p); await usable(c.p); h = await left(c.uid); assert(h > 23.9 && h < 24.1, t + ': ' + h); ok('ساعة الجهاز ' + t + ': التجربة 24 ساعة كاملة');
  }

  for (const [t, v, want] of [['عربية', '٠٥٠٠٠٠٠٠٠١', '0500000001'], ['فارسية ومسافات', '۰۵۰ ۰۰۰ ۰۰۰۲', '0500000002'], ['دولية', '+٩٦٦ ٥٠٠٠٠٠٠٠٣', '+966500000003'], ['لاتينية', '0500000004', '0500000004']]) {
    const r = await open('req' + want.slice(-1), '/request?s=plan-monthly'); await r.p.waitForSelector('form.req-f'); const msg = r.p.locator('.req-msg');
    assert.equal(await r.p.inputValue('[name=svc]'), 'plan-monthly'); await r.p.fill('[name=phone]', '٠٥٠'); await r.p.check('[name=ok]'); await r.p.click('button[type=submit]'); assert(/رقم الجوال/.test(await msg.textContent()));
    await r.p.fill('[name=phone]', v); await r.p.uncheck('[name=ok]'); await r.p.click('button[type=submit]'); assert(/الإقرار/.test(await msg.textContent()));
    await r.p.check('[name=ok]'); await r.p.click('button[type=submit]'); await r.p.waitForSelector('.req-msg:has-text("وصل طلبك")');
    const all = (await J(`${DOC}/requests?pageSize=50`)).documents.map((d) => d.fields.phone.stringValue); assert(all.includes(want), all.join()); ok('طلب اشتراك بجوال بأرقام ' + t);
  }
  assert.deepEqual(bad, []); await br.close(); srv.close(); console.log('نجح ' + n);
})().catch((e) => { console.error(e); process.exit(1); });
