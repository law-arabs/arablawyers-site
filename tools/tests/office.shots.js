// يفتح التجربة الافتراضية (?demo=1) وصفحة العميل ودليل الاستعمال على مقاسي الجوال والحاسب، ويفحص الاتجاه وعدم خروج شيء عن الشاشة وخلو المتصفح من الأخطاء، ويحفظ صورها في shots/.
// يلزم _site وحزمة playwright، ولا يلزم المحاكي: node tools/tests/office.shots.js
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const SITE = path.join(__dirname, '../../_site'), OUT = path.join(__dirname, '../../shots'), PORT = 8124, T = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.json': 'application/json', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => { let f = path.join(SITE, decodeURIComponent(q.url.split('?')[0])); if (!path.extname(f)) f += '.html'; if (!f.startsWith(SITE) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); await new Promise((r) => srv.listen(PORT, r)); const br = await chromium.launch(), bad = []; let n = 0;
  for (const [nm, width, height] of [['m', 390, 844], ['d', 1280, 800]]) {
    const cx = await br.newContext({ viewport: { width, height }, isMobile: nm === 'm', hasTouch: nm === 'm', deviceScaleFactor: nm === 'm' ? 2 : 1, locale: 'ar-SA', timezoneId: 'Asia/Riyadh' }), p = await cx.newPage(); p.setDefaultTimeout(8000); let at = '';
    p.on('pageerror', (e) => bad.push(nm + ' ' + at + ': ' + e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/404|ERR_|Failed to load/.test(m.text())) bad.push(nm + ' ' + at + ': ' + m.text().slice(0, 200)); });
    const shot = async (k, full) => {
      at = k; n++; await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(250);
      const o = await p.evaluate(() => { const w = document.documentElement.clientWidth, dg = [...document.querySelectorAll('dialog[open]')].pop(), root = dg || document.querySelector('main') || document.body, out = [], lim = dg ? dg.getBoundingClientRect() : { left: 0, right: w }; root.querySelectorAll('button,input,select,textarea,h1,h2,h3,p,a').forEach((e) => { const r = e.getBoundingClientRect(); if (r.width && !e.closest('.tw,.cal') && (r.left < lim.left - 2 || r.right > lim.right + 2)) out.push(e.tagName + ':' + (e.textContent || e.name || '').slice(0, 30)); }); return { sw: document.documentElement.scrollWidth, dw: dg ? dg.scrollWidth - dg.clientWidth : 0, w, dir: getComputedStyle(document.documentElement).direction, out: out.slice(0, 5) }; });
      if (o.sw > o.w + 1 || o.dw > 1 || o.out.length || o.dir !== 'rtl') bad.push(`${nm} ${k}: خروج عن الشاشة ${JSON.stringify(o)}`); await p.screenshot({ path: `${OUT}/${nm}-${k}.png`, fullPage: !!full });
    };
    const U = 'http://localhost:' + PORT, close = () => p.evaluate(() => [...document.querySelectorAll('dialog')].forEach((d) => d.close()));
    await p.goto(U + '/office?demo=1'); await p.waitForSelector('main h1'); await shot('dash'); await shot('dash-full', 1);
    for (const v of ['cases', 'clients', 'cal', 'tasks', 'drafts', 'docs', 'time', 'fin', 'tpl', 'conf', 'rep', 'set']) { await p.click(`.sd [data-v="${v}"]`); await shot(v, 1); }
    const dlgs = async (k, sel, wait) => { await p.click(sel); await p.waitForSelector(wait || 'dialog[open]'); await shot(k); await close(); };
    await p.click('.sd [data-v=cases]'); await p.click('main .l:has-text("مستحقات نهاية خدمة")'); await dlgs('outcome', 'main [data-a=outcome]'); await dlgs('deadline', 'main .hd [data-a=deadline]', 'dialog [data-out] a'); await dlgs('procs', 'main [data-a=procs]'); await dlgs('lib', 'main [data-a=lib]', 'dialog [data-t]');
    await p.click('main .hd [data-a=edit]'); await shot('edit-case'); await close(); await p.click('.sd [data-v=cases]'); await p.click('main .l:has-text("مطالبة بثمن بضاعة")'); await shot('case'); await shot('case-full', 1); await dlgs('timeline', 'main [data-a=tl]', 'dialog .tl'); await p.click('.sd [data-v=cases]'); await p.click('main .l:has-text("تنفيذ حكم")'); await shot('exec', 1);
    await p.click('.sd [data-v=fin]'); await dlgs('claim', 'main [data-a=claim]'); await p.click('.sd [data-v=time]'); await dlgs('bill', 'main [data-a=bill]'); await p.click('.sd [data-v=clients]'); await dlgs('poas', 'main [data-a=poas]');
    await p.click('.sd [data-v=set]'); await p.click('main [data-a=imp][data-t=case]'); await p.click('dialog summary'); await p.fill('dialog [data-p]', 'موضوع الدعوى\tاسم الموكل\tرقم الدعوى\tالمحكمة\nقضية افتراضية\tعميل افتراضي\t12\tالمحكمة العامة'); await p.click('dialog [data-g]'); await p.waitForSelector('dialog [data-m]'); await shot('import'); await close();
    await p.click('.sd [data-a=find]'); await p.fill('dialog [data-s]', 'بضاعة'); await shot('find'); await close(); await p.goto(U + '/office'); await p.waitForSelector('.stp'); await shot('start'); await p.goto(U + '/client?demo=1'); await p.waitForSelector('h2'); await shot('client');
    await cx.close();
  }
  console.log(bad.length ? '✗\n' + bad.join('\n') : `نجحت ${n} شاشة على المقاسين`); await br.close(); srv.close(); process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error('✗', e.message.slice(0, 1500)); process.exit(1); });
