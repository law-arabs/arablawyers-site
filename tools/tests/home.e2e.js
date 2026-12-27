// يفحص الصفحة الرئيسية في متصفح حقيقي على مقاسي الجوال والحاسب: المسارات الثلاثة، وتغييرها، وزر الرجوع، ولوحة المفاتيح، وعملها بلا JavaScript،
// والاتجاه وعدم خروج شيء عن الشاشة، وسلامة الروابط الداخلية، وفحص axe إن وُجد، ويحفظ صورها في shots/.
// يلزم _site مبنيًا وحزمة playwright: node tools/tests/home.e2e.js    وعلى الموقع نفسه: BASE=https://arablawyers.xyz node tools/tests/home.e2e.js
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const SITE = path.join(__dirname, '../../_site'), OUT = path.join(__dirname, '../../shots'), PORT = 8125, LIVE = process.env.BASE, U = LIVE || 'http://localhost:' + PORT;
const T = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.webmanifest': 'application/manifest+json' };
const file = (u) => { let f = path.join(SITE, decodeURIComponent(u.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html'; else if (!path.extname(f)) f = fs.existsSync(f + '.html') ? f + '.html' : f + '/index.html'; return f.startsWith(SITE) && fs.existsSync(f) ? f : null; };
const srv = http.createServer((q, r) => { const f = file(q.url); if (!f) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
let axe = ''; try { axe = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8'); } catch (e) { /* اختياري */ }
const P = ['lawyers', 'clients', 'research'];
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); if (!LIVE) await new Promise((r) => srv.listen(PORT, r));
  const br = await chromium.launch(process.env.CHANNEL ? { channel: process.env.CHANNEL } : {}), bad = [], ok = (c, m) => { if (!c) bad.push(m); };
  for (const [nm, width, height] of [['m', 390, 844], ['s', 360, 700], ['t', 820, 1100], ['d', 1280, 800], ['w', 1680, 950]]) {
    const o = { viewport: { width, height }, isMobile: width < 700, hasTouch: width < 700, locale: 'ar-SA', timezoneId: 'Asia/Riyadh', bypassCSP: true, reducedMotion: 'reduce' };
    const cx = await br.newContext(o), p = await cx.newPage(); p.setDefaultTimeout(10000);
    if (!LIVE) await p.route((u) => u.hostname !== 'localhost', (r) => r.abort());
    p.on('pageerror', (e) => bad.push(nm + ': ' + e.message));
    const seen = () => p.evaluate(() => [...document.querySelectorAll('.pk-w')].filter((e) => e.offsetHeight).map((e) => e.id).join());
    const fit = async (k) => {
      const r = await p.evaluate(() => { const w = document.documentElement.clientWidth, out = []; document.querySelectorAll('main h1,main h2,main h3,main p,main a,main li,main button,main input').forEach((e) => { const b = e.getBoundingClientRect(); if (b.width && !e.closest('.sld,.pk-sw,.pk-shot') && (b.left < -2 || b.right > w + 2)) out.push(e.tagName + ':' + e.textContent.slice(0, 30)); else if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'visible' && getComputedStyle(e).display !== 'inline' && !e.closest('.sld,.nws,.pk-sw,.pk-l,.pk-jump')) out.push('ضاق ' + e.tagName + ':' + e.textContent.slice(0, 30)); }); return { sw: document.documentElement.scrollWidth, w, dir: getComputedStyle(document.documentElement).direction, out: out.slice(0, 6) }; });
      ok(r.sw <= r.w + 1 && !r.out.length && r.dir === 'rtl', `${nm} ${k}: ${JSON.stringify(r)}`);
    };
    const shot = async (k, full) => { await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300); if (full) { await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 500) { scrollTo({ top: y, behavior: 'instant' }); await new Promise((r) => setTimeout(r, 40)); } scrollTo({ top: 0, behavior: 'instant' }); }); await p.waitForTimeout(400); } await p.screenshot({ path: `${OUT}/home-${nm}-${k}.png`, fullPage: !!full }); };
    const a11y = async (k) => { if (!axe) return; await p.evaluate(axe); const v = await p.evaluate(() => axe.run('main', { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa'] }).then((r) => r.violations.map((x) => x.id + ' ' + x.nodes.slice(0, 3).map((n) => n.target + ' ' + (n.any[0] ? n.any[0].message.slice(0, 140) : '')).join(' | ')))); v.forEach((x) => bad.push(`${nm} ${k} axe: ${x}`)); };
    await p.goto(U + '/', { waitUntil: 'load' });
    ok(await seen() === '', nm + ': ظهر مسار قبل الاختيار'); ok(await p.locator('.pk-d').count() === 2, nm + ': البابان'); await fit('الواجهة'); await shot('0'); await shot('0-full', 1); await a11y('الواجهة');
    for (const k of P) {
      await p.locator(`.pk a[data-path=${k}]`).click(); ok(await seen() === k, `${nm}: لم يفتح ${k}`);
      ok(await p.evaluate(() => document.activeElement.id) === k + '-t', `${nm}: التركيز بعد ${k}`); ok(p.url().endsWith('#' + k), `${nm}: العنوان ${k}`);
      await fit(k); await shot(k); await p.evaluate(() => document.querySelectorAll('details').forEach((e) => { e.open = true; })); await fit(k + ' مفتوحًا'); await shot(k + '-full', 1); await a11y(k);
      if (k === 'clients') ok(await p.locator('#clients .pk-cta a[href="/request?s=opinion"]').isVisible(), `${nm}: زر الاستشارة`);
      if (k !== 'research') { ok(await p.locator(`#${k} .pk-of .pk-go`).isVisible(), `${nm}: زر الاشتراك أو التجربة في ${k}`); ok(await p.locator(`#${k} .pk-p`).count() === (k === 'lawyers' ? 4 : 2), `${nm}: المدتان في ${k}`); }
      await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    }
    await p.locator('#research .pk-sw a[data-path=clients]').click(); ok(await seen() === 'clients', nm + ': التبديل من شريط المسارات');
    await p.goBack(); await p.waitForTimeout(200); ok(await seen() === 'research', nm + ': زر الرجوع');
    await p.goto(U + '/', { waitUntil: 'load' }); ok(await seen() === 'research', nm + ': حفظ الاختيار'); ok(await p.evaluate(() => scrollY) < 5, nm + ': تبدأ من أعلى الصفحة عند العودة');
    await p.locator('.pk-d[data-path=lawyers]').focus(); await p.keyboard.press('Enter'); ok(await seen() === 'lawyers', nm + ': لوحة المفاتيح');
    await p.locator('#lawyers [data-tour]').click(); const v = p.locator('dialog.tour video'); await v.waitFor(); ok(await v.evaluate((e) => new Promise((r) => { if (e.readyState) r(true); e.onloadedmetadata = () => r(true); e.onerror = () => r(false); setTimeout(() => r(false), 8000); })), nm + ': الفيديو لا يعمل'); await p.waitForTimeout(400);
    const bx = await p.locator('dialog.tour').boundingBox(); ok(bx.y >= 0 && bx.y + bx.height <= height + 1 && bx.x >= 0 && bx.x + bx.width <= width + 1, `${nm}: نافذة الفيديو ${JSON.stringify(bx)}`); await shot('tour'); await p.keyboard.press('Escape'); await p.waitForTimeout(150); ok(await p.locator('dialog.tour').count() === 0, nm + ': إغلاق الفيديو');
    if (nm === 'm' && !LIVE) { const L = await p.evaluate(() => [...new Set([...document.querySelectorAll('main a[href^="/"]')].map((a) => a.getAttribute('href')))]); L.filter((u) => !file(u)).forEach((u) => bad.push('رابط لا صفحة له: ' + u)); }
    await cx.close();
    const c2 = await br.newContext({ ...o, javaScriptEnabled: false }), q = await c2.newPage(); if (!LIVE) await q.route((u) => u.hostname !== 'localhost', (r) => r.abort());
    await q.goto(U + '/'); for (const k of P) ok(await q.locator('#' + k).isVisible(), `${nm}: ${k} بلا JavaScript`); await c2.close();
  }
  console.log(bad.length ? '✗\n' + bad.join('\n') : 'نجحت الصفحة الرئيسية على المقاسات الخمسة'); await br.close(); srv.close(); process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error('✗', e.message.slice(0, 1500)); process.exit(1); });
