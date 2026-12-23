// اختبار برنامج المكتب وصفحة العميل في متصفح حقيقي على محاكي Firebase (لا يمس بيانات الموقع).
// يلزم: بناء الموقع (_site)، والمحاكي على 8080 و9099 بمشروع demo-al وبقواعد firestore.rules، وحزمة playwright.
//   node tools/tests/office.e2e.js
const http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright');
const SITE = path.join(__dirname, '../../_site'), PORT = 8123, URL0 = 'http://localhost:' + PORT, AUTH = 'http://127.0.0.1:9099', P = 'demo-al';
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json', '.png': 'image/png' };
const EMU = JSON.stringify({ apiKey: 'fake', projectId: P, authDomain: 'localhost', emu: true }).replace(/"/g, '&#34;');
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]), f = path.join(SITE, p); if (!path.extname(f)) f += '.html'; if (p === '/sw.js') { r.writeHead(404); return r.end(); }
  if (!f.startsWith(SITE) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f); if (/\/(office|client)\.html$/.test(f)) b = b.toString().replace(/(<meta name="al-fb" content=")[^"]*/, '$1' + EMU).replace("connect-src 'self'", "connect-src 'self' http://127.0.0.1:8080 http://127.0.0.1:9099");
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream' }); r.end(b);
});
const J = (u, m, b, h) => fetch(u, { method: m, headers: { 'content-type': 'application/json', authorization: 'Bearer owner', ...h }, body: b && JSON.stringify(b) }).then((r) => r.json());
const DOC = `http://127.0.0.1:8080/v1/projects/${P}/databases/(default)/documents`;
async function user(email) { const u = await J(`${AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=fake`, 'POST', { email, password: 'test-only-1', returnSecureToken: true }, { authorization: '' }); await J(`${AUTH}/identitytoolkit.googleapis.com/v1/projects/${P}/accounts:update`, 'POST', { localId: u.localId, emailVerified: true }); return u.localId; }
const day = (n) => { const d = new Date(Date.now() + n * 864e5); return d.toLocaleDateString('en-CA'); };
let n = 0; const ok = (t) => { n++; console.log('✓', t); };

(async () => {
  await fetch(`http://127.0.0.1:8080/emulator/v1/projects/${P}/databases/(default)/documents`, { method: 'DELETE' }); await fetch(`${AUTH}/emulator/v1/projects/${P}/accounts`, { method: 'DELETE', headers: { authorization: 'Bearer owner' } });
  await new Promise((r) => srv.listen(PORT, r));
  const br = await chromium.launch(), bad = [];
  const open = async (email, url = '/office', opt) => {
    const cx = await br.newContext({ acceptDownloads: true, ...opt }), p = await cx.newPage(); p.setDefaultTimeout(15000);
    p.on('console', (m) => { if (m.type() === 'error' && !/404/.test(m.text())) bad.push(email + ': ' + m.text().slice(0, 300)); }); p.on('pageerror', (e) => bad.push(email + ': ' + e.message)); p.on('dialog', (d) => d.accept());
    await p.goto(URL0 + url); if (email) { await p.waitForSelector('text=/تسجيل الدخول|الدخول أو إنشاء حساب/'); await p.evaluate((e) => firebase.auth().signInWithEmailAndPassword(e, 'test-only-1'), email); } return p;
  };
  const go = (p, v) => p.click(`.sd [data-v="${v}"]`), dlg = (p) => p.locator('dialog').last(), saved = (p) => p.waitForSelector('.ts:has-text("حُفظ")');
  const fill = async (p, o) => { for (const [k, v] of Object.entries(o)) { const l = dlg(p).locator(`[name="${k}"]`); (await l.evaluate((e) => e.tagName)) === 'SELECT' ? await l.selectOption(v) : typeof v === 'boolean' ? await l.setChecked(v) : await l.fill(v); } };
  const submit = async (p) => { await dlg(p).locator('form button.b:not([type=button])').click(); };
  const uA = await user('a@example.com'); await user('t@example.com'); await user('f@example.com'); await user('c@example.com'); await user('z@example.com');

  const a = await open('a@example.com'); await a.waitForSelector('text=أنشئ مكتبك');
  await a.fill('[name=n]', 'مكتب الاختبار'); await a.fill('[name=m]', 'المدير'); await a.fill('[name=p]', 'قصيرة'); await a.fill('[name=q]', 'قصيرة'); await a.check('[name=t]');
  await a.fill('[name=p]', 'سماء جبل كتاب نهر'); await a.fill('[name=q]', 'سماء جبل كتاب نهر'); await a.click('button.b:has-text("أنشئ المكتب")');
  const code = await a.locator('dialog .cd').textContent(); assert(/^([A-Z2-9]{4}-){7}[A-Z2-9]{4}$/.test(code)); await a.check('dialog [data-s]'); await a.click('dialog [data-ok]'); await a.waitForSelector('.sd .nm:has-text("مكتب الاختبار")'); ok('إنشاء المكتب ورمز الاسترداد');

  await a.click('main [data-t=client]'); await fill(a, { name: 'عميل <img src=x onerror=alert(1)>', phone: '0500000001', email: 'c@example.com' }); await submit(a); await a.waitForSelector('main h1:has-text("عميل <img")'); assert.equal(await a.locator('main img').count(), 0); ok('إضافة عميل، والنص يُعرض دون تنفيذ');
  await a.click('main [data-a=new][data-t=case]'); await fill(a, { title: 'قضية ظاهرة', no: '123', court: 'المحكمة التجارية' }); await dlg(a).locator('[data-k=opp] [data-c=n]').fill('شركة الخصم الكبرى'); await submit(a); await a.waitForSelector('main h1:has-text("قضية ظاهرة")');
  await a.locator('section:has(h2:has-text("الجلسات والمواعيد")) [data-a=new]').click(); await fill(a, { date: day(3), time: '10:30', res: 'سر داخلي', pub: 'نظر المذكرات' }); await submit(a); await a.waitForSelector('main >> text=سر داخلي'); ok('قضية وجلسة');
  await go(a, 'cases'); await a.click('main [data-a=new]'); await fill(a, { title: 'قضية مقيدة', x: true }); await dlg(a).locator('[name=client]').selectOption({ index: 1 }); await submit(a); await a.waitForSelector('main h1:has-text("قضية مقيدة")');
  await a.locator('section:has(h2:has-text("المهام")) [data-a=new]').click(); await fill(a, { title: 'مهمة مقيدة' }); await submit(a); await a.waitForSelector('main >> text=مهمة مقيدة');
  await go(a, 'clients'); await a.click('main [data-a=new]'); await fill(a, { name: 'شركة الخصم الكبرى' }); await submit(a); await a.waitForSelector('dialog:has-text("احتمال تعارض مصالح")'); await dlg(a).locator('[data-n]').click(); await dlg(a).locator('[data-x]').click(); ok('تنبيه تعارض المصالح');
  await go(a, 'fin'); await a.click('main [data-a=new][data-t=fee]'); await fill(a, { title: 'أتعاب', total: '١٠٠٠٠' }); await dlg(a).locator('[name=client]').selectOption({ index: 1 }); await dlg(a).locator('[data-c=d]').fill(day(-5)); await dlg(a).locator('[data-c=a]').fill('4000'); await submit(a); await a.waitForSelector('dialog .er:has-text("لا يساوي")');
  await dlg(a).locator('[data-add]').click(); await dlg(a).locator('[data-c=d]').nth(1).fill(day(30)); await dlg(a).locator('[data-c=a]').nth(1).fill('6,000'); await submit(a); await a.waitForSelector('main >> text=متأخر 4,000 ريال');
  await a.click('main [data-t=pay]'); await fill(a, { a: '4500' }); await submit(a); await a.waitForSelector('main >> text=الباقي 5,500 ريال'); ok('اتفاق أتعاب بدفعات، وقبض، والباقي 5,500');

  const raw = JSON.stringify(await J(`${DOC}/offices/${uA}/recs?pageSize=100`, 'GET')) + JSON.stringify(await J(`${DOC}/offices/${uA}/fin`, 'GET')) + JSON.stringify(await J(`${DOC}/offices/${uA}`, 'GET')); assert(!/قضية|عميل|أتعاب|الاختبار|0500000001|4500/.test(raw)); assert(!/"rd":\{"stringValue":"2/.test(raw)); ok('لا نص مقروء ولا تاريخ في قاعدة البيانات');

  const invite = async (email, role) => { await go(a, 'set'); await a.click('main [data-a=invite]'); await fill(a, { e: email, r: role }); await submit(a); await a.waitForSelector('dialog:has-text("رابط الدعوة")'); const u = await dlg(a).locator('.cd').textContent(); await dlg(a).locator('[data-x]').click(); return u.replace(URL0, ''); };
  const join = async (email, link, name) => { const p = await open(email, link); await p.waitForSelector('text=انضم إلى المكتب'); assert(!p.url().includes('join')); await p.fill('[name=m]', name); await p.fill('[name=p]', 'عبارة العضو الطويلة'); await p.fill('[name=q]', 'عبارة العضو الطويلة'); await p.click('button.b:has-text("انضم")'); await p.waitForSelector('.sd .nm:has-text("مكتب الاختبار")'); return p; };
  const l1 = await invite('t@example.com', 'trainee'), z = await open('z@example.com', l1); await z.waitForSelector('text=انضم إلى المكتب'); await z.fill('[name=m]', 'ز'); await z.fill('[name=p]', 'عبارة العضو الطويلة'); await z.fill('[name=q]', 'عبارة العضو الطويلة'); await z.click('button.b:has-text("انضم")'); await z.waitForSelector('text=الدعوة لا تصلح'); ok('الدعوة لا تعمل ببريد آخر');
  const t = await join('t@example.com', l1, 'المتدرب'); assert.equal(await t.locator('.sd [data-v=fin]').count(), 0); await go(t, 'cases'); await t.waitForSelector('main >> text=قضية ظاهرة'); assert.equal(await t.locator('main >> text=قضية مقيدة').count(), 0); await go(t, 'tasks'); assert.equal(await t.locator('main >> text=مهمة مقيدة').count(), 0); ok('المتدرب لا يرى المقيّد ولا الحسابات');
  await go(t, 'drafts'); await t.click('main [data-a=new]'); await fill(t, { title: 'مذكرة المتدرب', text: 'نص المذكرة' }); await submit(t); await t.click('main >> text=مذكرة المتدرب'); assert.equal(await t.locator('dialog [data-d=ok]').count(), 0); await t.click('dialog [data-d=review]'); await t.waitForSelector('main .tg:has-text("بانتظار الاعتماد")');
  await go(a, 'dash'); await a.waitForSelector('main >> text=مسودات تنتظر اعتمادك'); await a.click('main >> text=مذكرة المتدرب'); await a.click('dialog [data-d=ok]'); await t.waitForSelector('main .tg:has-text("اعتمدها المدير")'); await t.click('main >> text=مذكرة المتدرب'); assert.equal(await t.locator('dialog [data-d=edit]').count(), 0); await dlg(t).locator('[data-x]').click(); ok('مسودة المتدرب يعتمدها المدير وتُقفل');
  const f = await join('f@example.com', await invite('f@example.com', 'finance'), 'المحاسب'); await go(f, 'fin'); await f.waitForSelector('main >> text=الباقي 5,500 ريال'); await go(f, 'cases'); assert.equal(await f.locator('main [data-a=new]').count(), 0); ok('المحاسب: الحسابات، والقضايا للقراءة');

  await go(a, 'cases'); await a.click('main >> text=قضية ظاهرة'); await a.click('main [data-a=share]'); await submit(a); await a.waitForSelector('dialog:has-text("رابط العميل")'); const cl = (await dlg(a).locator('.cd').textContent()).replace(URL0, ''); await dlg(a).locator('[data-x]').click();
  const c = await open('c@example.com', cl); await c.waitForSelector('h2:has-text("قضية ظاهرة")'); assert(!c.url().includes('.', 20)); const ct = await c.locator('#app').textContent(); assert(ct.includes('نظر المذكرات') && !ct.includes('سر داخلي')); await c.check('[data-ok]'); await c.waitForSelector('text=فُعّلت الرسائل'); ok('العميل يرى المنشور وحده ويوافق على الرسائل');
  const zc = await open('z@example.com', cl); await zc.waitForSelector('text=لا يمكن فتح هذا الملخص'); ok('رابط العميل لا يُفتح ببريد آخر');
  await a.waitForSelector('main >> text=يستقبل رسائل البريد'); await a.click('main [data-a=publish]'); await fill(a, { m: 'نحتاج أصل العقد' }); await submit(a); await a.waitForSelector('.ts:has-text("نُشر للعميل")'); await c.reload(); await c.waitForSelector('text=نحتاج أصل العقد'); ok('رسالة جديدة تصل إلى صفحة العميل');

  await go(a, 'set'); await a.check('[name=rem]'); await a.fill('[name=pub]', 'مكتب ظاهر'); await a.click('form[data-form=office] button'); await saved(a); const r2 = JSON.stringify(await J(`${DOC}/offices/${uA}/recs?pageSize=100`, 'GET')); assert(r2.includes(day(3))); ok('تفعيل التذكير يكتب تاريخ الموعد وحده');
  const dl = async (p, act) => { const [d] = await Promise.all([p.waitForEvent('download'), act()]); return d.path(); };
  const bk = await dl(a, () => a.click('main [data-a=backup]')); assert(!/قضية/.test(fs.readFileSync(bk, 'utf8')));
  await go(a, 'cases'); await a.click('main >> text=قضية مقيدة'); await a.click('main .hd [data-a=trash]'); await dlg(a).locator('[data-y]').click(); await go(a, 'set'); await a.locator('main li:has-text("قضية مقيدة") [data-a=purge]').click(); await dlg(a).locator('[data-y]').click(); await a.waitForFunction(() => !document.querySelector('main').textContent.includes('قضية مقيدة'));
  let [fc] = await Promise.all([a.waitForEvent('filechooser'), a.click('main [data-a=restore]')]); await fc.setFiles({ name: 'b.json', mimeType: 'application/json', buffer: fs.readFileSync(bk) }); await fill(a, { p: code }); await submit(a); await a.waitForSelector('.ts:has-text("استُعيد 1 سجل")'); await go(a, 'cases'); await a.waitForSelector('main tr:has-text("قضية مقيدة"):has-text("مقيّدة")'); ok('نسخة معمّاة، وحذف نهائي، واستعادة برمز الاسترداد مع بقاء التقييد');
  await go(a, 'set'); [fc] = await Promise.all([a.waitForEvent('filechooser'), a.click('main [data-a=imp][data-t=case]')]); await fc.setFiles({ name: 'c.csv', mimeType: 'text/csv', buffer: Buffer.from('عنوان القضية;العميل;رقم القضية;تاريخ القيد;الخصوم\nقضية مستوردة;عميل مستورد;777;1/2/2026;خصم أ؛ خصم ب\nمكررة;عميل مستورد;123;;\n') }); await a.waitForSelector('dialog:has-text("سيُضاف 1")'); await dlg(a).locator('[data-y]').click(); await a.waitForSelector('.ts:has-text("استُورد 2")'); await go(a, 'cases'); await a.click('main >> text=قضية مستوردة'); await a.waitForSelector('main >> text=1 فبراير 2026'); ok('استيراد CSV مع إنشاء العميل وتخطي المكرر');
  await go(a, 'set'); await a.click('main [data-a=log]'); await a.waitForSelector('dialog >> text=حذف نهائيًا'); await dlg(a).locator('[data-x]').click(); ok('سجل العمليات');

  await a.locator('main li:has(b:text-is("المتدرب")) [data-a=kick]').click(); await dlg(a).locator('[data-y]').click(); await t.waitForSelector('h1:has-text("أنشئ مكتبك")'); ok('العضو المُزال يخرج فورًا');
  await J(`${DOC}/offices/${uA}?updateMask.fieldPaths=until`, 'PATCH', { fields: { until: { timestampValue: new Date(Date.now() - 1000).toISOString() } } }); await a.waitForSelector('text=انتهت التجربة'); await go(a, 'cases'); assert.equal(await a.locator('main [data-a=new]').count(), 0); await dl(a, async () => { await go(a, 'set'); await a.click('main [data-a=json]'); await dlg(a).locator('[data-y]').click(); }); ok('بعد انتهاء المدة: قراءة وتصدير دون إضافة');
  await a.click('.sd [data-a=lock]'); await a.waitForSelector('text=افتح المكتب'); await a.fill('[name=p]', 'خطأ خطأ خطأ'); await a.click('form button.b'); await a.waitForSelector('text=عبارة السر غير صحيحة'); await a.click('[data-f]'); await a.fill('[name=c]', code.toLowerCase()); await a.fill('[name=p]', 'عبارة جديدة طويلة'); await a.fill('[name=q]', 'عبارة جديدة طويلة'); await a.click('form button.b'); await a.waitForSelector('.sd'); ok('القفل واستعادة الدخول بالرمز');
  await go(a, 'set'); await a.click('main [data-a=wipe]'); assert(await dlg(a).locator('[data-y]').isDisabled()); await dlg(a).locator('[data-t]').fill('مكتب الاختبار'); await dlg(a).locator('[data-y]').click(); await a.waitForSelector('text=أُغلق المكتب'); const left = await J(`${DOC}/offices/${uA}/recs`, 'GET'), lp = await J(`${DOC}/portal`, 'GET'), ll = await J(`${DOC}/offices/${uA}/log`, 'GET'); assert(!left.documents && !lp.documents && !ll.documents); ok('إغلاق المكتب يحذف كل شيء');
  if (bad.length) console.log('أخطاء المتصفح:\n' + bad.join('\n')); console.log(`نجح ${n}`); await br.close(); srv.close(); process.exit(bad.length ? 1 : 0);
})().catch(async (e) => { console.error('✗', e.message.slice(0, 1500)); process.exit(1); });
