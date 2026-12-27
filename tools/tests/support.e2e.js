// يفحص دردشة خدمة العملاء في متصفح حقيقي على مقاسي الجوال والحاسب: الأسئلة، والتواصل مع المحامي، والبلاغ، وفحص المتصفح، ونموذج الطلب بحساب وهمي،
// وأن سؤال الزائر لا يغادر متصفحه، وفحص axe إن وُجد، ويحفظ الصور في shots/.
// يلزم _site مبنيًا وحزمة playwright: node tools/tests/support.e2e.js    وعلى الموقع نفسه: BASE=https://arablawyers.xyz node tools/tests/support.e2e.js
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const SITE = path.join(__dirname, '../../_site'), OUT = path.join(__dirname, '../../shots'), PORT = 8127, LIVE = process.env.BASE, U = LIVE || 'http://localhost:' + PORT;
const T = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.webmanifest': 'application/manifest+json' };
const file = (u) => { let f = path.join(SITE, decodeURIComponent(u.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html'; else if (!path.extname(f)) f = fs.existsSync(f + '.html') ? f + '.html' : f + '/index.html'; return f.startsWith(SITE) && fs.existsSync(f) ? f : null; };
const srv = http.createServer((q, r) => { const f = file(q.url); if (!f) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
let axe = ''; try { axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8'); } catch (e) { /* اختياري */ }
// حساب وهمي بدل خدمة الدخول، يحتفظ بما يُرسل في window.SENT
const AUTH = `window.SENT=[];(function(){var u={uid:'u1',email:'t@example.com',displayName:'اختبار'};var q={where:function(){return q},limit:function(){return q},get:function(){return Promise.resolve({forEach:function(f){window.SENT.forEach(function(d,i){f({id:'r'+i,data:function(){return Object.assign({},d,{at:null})}})})}})},add:function(d){window.SENT.push(d);return Promise.resolve()}};
window.ALCTX={auth:{currentUser:u,onAuthStateChanged:function(f){f(u)}},db:{collection:function(){return q}},firebase:{firestore:{FieldValue:{serverTimestamp:function(){return 1}}}},login:function(){}};document.dispatchEvent(new Event('al-ready'))})()`;
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); if (!LIVE) await new Promise((r) => srv.listen(PORT, r));
  const br = await (process.env.LAUNCH ? require(process.env.LAUNCH)() : chromium.launch()), bad = [];
  await Promise.all([['m', 390, 844], ['s', 340, 640], ['d', 1366, 768]].map(async ([nm, width, height]) => {
    const ok = (c, m) => { if (!c) bad.push(nm + ': ' + m); }, mob = width < 700;
    const cx = await br.newContext({ viewport: { width, height }, isMobile: mob, hasTouch: mob, locale: 'ar-SA', timezoneId: 'Asia/Riyadh', bypassCSP: true, reducedMotion: 'reduce', serviceWorkers: 'block' });
    const p = await cx.newPage(), sent = []; p.setDefaultTimeout(12000);
    p.on('pageerror', (e) => bad.push(nm + ': ' + e.message));
    p.on('request', (r) => { if (r.method() === 'POST') sent.push(r.url() + ' ' + (r.postData() || '')); if (/زقزوق|%D8%B2%D9%82%D8%B2%D9%88%D9%82/i.test(r.url())) sent.push(r.url()); });
    if (!LIVE) { await p.route((u) => u.hostname !== 'localhost', (r) => r.abort()); await p.route('**/static/auth.js*', (r) => r.fulfill({ contentType: 'text/javascript', body: AUTH })); }
    const last = () => p.locator('.sc-list>.sc-m').last(), text = () => last().locator('.sc-b').innerText();
    const idle = () => p.waitForFunction(() => !document.querySelector('.sc-typing'));
    const ask = async (q) => { await p.fill('.sc textarea', q); await p.press('.sc textarea', 'Enter'); await p.waitForTimeout(60); await idle(); return text(); };
    const tap = async (s) => { await p.locator(s).last().click(); await p.waitForTimeout(60); await idle(); return text(); };
    const shot = (k) => p.screenshot({ path: `${OUT}/support-${nm}-${k}.png` });
    await p.goto(U + '/services', { waitUntil: 'load' });
    ok(await p.locator('.sc').count() === 0, 'النافذة حُمّلت قبل الضغط'); await shot('0');
    await p.locator('.sc-btn').click(); await p.locator('.sc').waitFor(); await shot('1');
    ok(await p.locator('.sc-tiles button').count() === 4, 'المواضيع الأربعة');
    ok(await p.evaluate(() => { const r = document.querySelector('.sc').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight + 1 && document.documentElement.scrollWidth <= innerWidth; }), 'النافذة خارج الشاشة');
    ok(await p.evaluate(() => document.querySelector('.sc-list').scrollTop) === 0, 'لا تبدأ من الترحيب');
    ok(/اختر مشكلتك/.test(await ask('عندي مشكلة')), 'مشكلة بلا تحديد');
    // السعر من services.json كما هو، لا مكتوبًا في الاختبار
    const price = await p.evaluate(() => fetch('/data/support.json').then((r) => r.json()).then((d) => d.cards.prices));
    ok((await ask('بكم الاستشارة المكتوبة')).includes(price[0][1]), 'سعر الاستشارة المكتوبة');
    ok((await ask('كم اسعاركم')).includes(price[2][1]), 'جدول الأسعار'); await shot('2');
    ok(/7055757129/.test(await ask('مين صاحب الموقع وهل هو مرخص')), 'من يدير الموقع');
    ok(/حكم نظامي/.test(await ask('فصلوني من الشغل بعد سنتين بدون سبب وش حقوقي يا زقزوق')), 'السؤال النظامي'); await shot('3');
    ok(/^\/assistant#q=/.test(await last().locator('a').first().getAttribute('href')), 'رابط المساعد');
    ok(/911/.test(await ask('زوجي يضربني وانا خايفة')), 'أرقام الطوارئ');
    ok(/ما لقيت|أقرب|تقصد/.test(await ask('ضصثقفغ')), 'ما لا جواب له');
    ok(/0533349886/.test(await ask('ابي اكلم المحامي')), 'التواصل مع المحامي'); await shot('4');
    await tap('[data-a="@check"], .sc-ways [data-a="@brief"]');
    const t = await ask('عندي عقد توريد تأخر شهرين وأريد إنذارًا، رقمي 0555123456');
    ok(/ما انرسل للحين/.test(t) && !/0555/.test(t), 'تجهيز الطلب وحجب الرقم');
    if (axe) { await p.evaluate(axe); (await p.evaluate(() => axe.run('.sc', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa', 'best-practice'] }).then((r) => r.violations.map((x) => x.id + ' ' + x.nodes.slice(0, 3).map((n) => n.target).join('|'))))).forEach((x) => bad.push(`${nm} axe: ${x}`)); }
    ok(!sent.some((x) => /زقزوق|توريد|0555/.test(x)), 'خرج السؤال من المتصفح: ' + sent.join().slice(0, 300));
    // الانتقال بين الصفحات يحفظ المحادثة
    await last().locator('a').first().click(); await p.waitForURL(/request/); await p.locator('.sc-btn').waitFor();
    if (!LIVE) {
      await p.locator('.req-f').waitFor(); ok(/توريد/.test(await p.inputValue('[name=details]')) && /من الدردشة/.test(await p.locator('.req-msg').innerText()), 'النص في نموذج الطلب');
      if (!mob) { await p.locator('.sc:not([hidden])').waitFor(); await p.locator('.sc-x').click(); }
      ok(await p.locator('.sc:not([hidden])').count() === 0, 'النافذة مفتوحة بعد الإغلاق');
      await p.locator('.sc-btn').click(); await p.locator('.sc').waitFor(); ok(await p.locator('.sc-list>.sc-m').count() > 8, 'المحادثة بعد الانتقال');
      await p.locator('.sc-h [data-a="@clear"]').click(); ok(await p.locator('.sc-list>.sc-m').count() === 0 && await p.evaluate(() => sessionStorage.getItem('al_sc')) === null, 'المسح');
      await tap('.sc-tiles [data-a="@tech"]'); const c = await tap('.sc-acts [data-a="@check"]'); ok(/سليمين/.test(c), 'الفحص: ' + c); await shot('5');
      await tap('.sc-acts [data-a="@report"]'); await ask('الحاسبة لا تعرض نتيجة عند الضغط على احسب'); await last().locator('a').first().click(); await p.waitForURL(/s=support/);
      await p.locator('.req-f').waitFor(); ok(await p.inputValue('[name=svc]') === 'support' && !(await p.locator('[name=parties]').isVisible()) && /الفحص:/.test(await p.inputValue('[name=details]')), 'نموذج البلاغ');
      if (!mob) await p.locator('.sc-x').click();
      await p.fill('[name=phone]', '٠٥٥٥١٢٣٤٥٦'); await p.check('[name=ok]'); await p.locator('.req-f button[type=submit]').click(); await p.locator('.req-mine li').waitFor();
      const d = await p.evaluate(() => window.SENT[0]); ok(d && d.svc === 'support' && d.phone === '0555123456' && /وصل بلاغك/.test(await p.locator('.req-msg').innerText()) && !(await p.locator('.rq-wd,.rq-ok').count()), 'إرسال البلاغ ' + JSON.stringify(d).slice(0, 200)); ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'صفحة الطلب أعرض من الشاشة'); await shot('6');
      // لوحة المفاتيح: يعود التركيز إلى الزر، ولا دردشة في برنامج المكتب ولا لوحة المالك
      await p.locator('.sc-btn').focus(); await p.keyboard.press('Enter'); await p.locator('.sc:not([hidden])').waitFor(); await p.keyboard.press('Escape'); ok(await p.evaluate(() => document.activeElement.className.indexOf('sc-btn') === 0), 'Esc والتركيز');
      for (const u of ['/office', '/client', '/owner']) { await p.goto(U + u, { waitUntil: 'load' }); ok(await p.locator('.sc-btn').count() === 0, 'الزر في ' + u); }
      await p.goto(U + '/contact', { waitUntil: 'load' }); await p.locator('main [data-support]').click(); await p.locator('.sc').waitFor();
    }
    await cx.close();
  }));
  await br.close(); srv.close(); console.log(bad.length ? 'فشل:\n' + bad.join('\n') : 'نجح فحص الدردشة'); process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
