// يسجّل فيديو الشرح الصامت من الشاشات نفسها ببيانات افتراضية: node tools/video/tour.js offices|clients
// يلزم _site مبنيًا، وحزمة playwright، وffmpeg. النصوص من content/tours.json، والناتج static/video/<الاسم>-(w|m).mp4 وصورتاه.
// w: عرضي 1600×900 للحاسب، وm: طولي 720×1280 للجوال.
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process'), { chromium } = require('playwright');
const ROOT = path.join(__dirname, '../..'), SITE = path.join(ROOT, '_site'), OUT = path.join(ROOT, 'static/video'), PORT = 8127, U = 'http://localhost:' + PORT, NAME = process.argv[2], T = JSON.parse(fs.readFileSync(path.join(ROOT, 'content/tours.json'), 'utf8'))[NAME];
const TY = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8', '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png' };
const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);
const stage = (m) => `<!DOCTYPE html><html lang="ar" dir="rtl"><meta charset="utf-8"><style>
@font-face{font-family:K;src:url(/static/fonts/noto-kufi-arabic-arabic-wght-normal.woff2);font-weight:400 800}
@font-face{font-family:P;src:url(/static/fonts/ibm-plex-sans-arabic-arabic-400-normal.woff2)}
@font-face{font-family:P;src:url(/static/fonts/ibm-plex-sans-arabic-latin-400-normal.woff2);unicode-range:U+0000-00FF}
*{box-sizing:border-box}body{margin:0;width:${m ? 360 : 1280}px;height:${m ? 640 : 720}px;overflow:hidden;background:linear-gradient(180deg,#0F2F69,#061737);font-family:P;color:#fff;position:relative}
#f{position:absolute;overflow:hidden;background:#F4F6FB;${m ? 'left:0;top:142px;width:360px;height:498px;border-top:3px solid #E3B94F' : 'left:40px;top:28px;width:1200px;height:566px;border-radius:12px;box-shadow:0 0 0 2px #E3B94F,0 24px 60px rgba(0,0,0,.45)'}}
#f iframe{border:0;width:100%;height:100%;display:block}
#c{position:absolute;display:grid;place-items:center;text-align:center;text-wrap:balance;${m ? 'left:16px;right:16px;top:30px;height:106px;font-size:20px;line-height:1.65' : 'left:60px;right:60px;top:602px;height:110px;font-size:30px;line-height:1.5'};font-weight:400}
#n{position:absolute;color:#F1D27C;${m ? 'top:9px;left:0;right:0;text-align:center;font-size:12.5px' : 'display:none'}}
#k{position:absolute;inset:0;display:grid;place-content:center;text-align:center;background:radial-gradient(700px 420px at 50% 40%,#17417F,transparent 75%),linear-gradient(180deg,#0A2350,#061737);padding:0 ${m ? 24 : 120}px;z-index:9}
#k img{width:${m ? 92 : 120}px;margin:0 auto ${m ? 18 : 22}px;display:block}#k b{font-family:K;font-weight:700;font-size:${m ? 25 : 46}px;line-height:1.6;color:#F1D27C;text-wrap:balance}#k span{font-size:${m ? 17.5 : 25}px;line-height:1.75;margin-top:8px;text-wrap:balance}
#p{position:absolute;width:34px;height:34px;margin:-17px;border-radius:50%;background:rgba(244,182,49,.45);border:3px solid #F4B631;box-shadow:0 2px 12px rgba(0,0,0,.35);z-index:5;opacity:0}
#h{position:absolute;border:3px solid #F4B631;border-radius:12px;box-shadow:0 0 0 5px rgba(244,182,49,.25);z-index:4;opacity:0}
</style><body><div id="n">الطلحي للمحاماة</div><div id="c"></div><div id="f"><iframe name="app"></iframe></div><div id="h"></div><div id="p"></div><div id="k"><img src="/static/img/emblem.svg" alt=""><b></b><span></span></div>`;
const srv = http.createServer((q, r) => {
  const u = q.url.split('?')[0]; if (u === '/_stage') { r.writeHead(200, { 'content-type': TY['.html'] }); return r.end(stage(/m=1/.test(q.url))); }
  let f = path.join(SITE, u); if (u.endsWith('/')) f += 'index.html'; else if (!path.extname(f)) f += '.html'; if (!f.startsWith(SITE) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  let b = fs.readFileSync(f); if (f.endsWith('.html')) b = b.toString().replace(/<script>if\(self!==top\).*?<\/script>/, ''); // منع التأطير يُرفع هنا وحده، لأن المشهد يعرض الصفحة داخل إطار
  r.writeHead(200, { 'content-type': TY[path.extname(f)] || 'application/octet-stream' }); r.end(b);
});
(async () => {
  fs.mkdirSync(OUT, { recursive: true }); await new Promise((r) => srv.listen(PORT, r)); const br = await chromium.launch({ channel: process.env.CHANNEL || undefined });
  for (const m of [false, true]) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tour-')), list = []; let n = 0, tot = 0;
    const cx = await br.newContext({ viewport: m ? { width: 360, height: 640 } : { width: 1280, height: 720 }, deviceScaleFactor: m ? 2 : 1.25, locale: 'ar-SA', timezoneId: 'Asia/Riyadh', reducedMotion: 'reduce', serviceWorkers: 'block' }), p = await cx.newPage(); p.setDefaultTimeout(9000);
    await p.route((u) => u.hostname !== 'localhost', (r) => r.abort()); p.on('pageerror', (e) => console.log('!', e.message));
    await p.goto(U + '/_stage' + (m ? '?m=1' : '')); await p.evaluate(() => document.fonts.ready);
    const shot = async (d) => { const f = `${dir}/${String(n++).padStart(5, '0')}.png`; await p.screenshot({ path: f }); list.push([f, d]); tot += d; };
    const st = (id, o) => p.evaluate(([i, s]) => Object.assign(document.getElementById(i).style, s), [id, o]);
    const E = (k) => k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2, tween = async (sec, fn) => { const N = Math.round(sec * 20); for (let i = 1; i <= N; i++) { await fn(E(i / N)); await shot(1 / 20); } };
    const app = () => p.frame({ name: 'app' }), L = (s) => app().locator(s).first();
    const box = async (s) => { const b = await L(s).boundingBox(); if (!b) throw Error('لا يظهر: ' + s); return b; }, area = m ? { x: 0, y: 142, width: 360, height: 498 } : { x: 40, y: 28, width: 1200, height: 566 };
    const card = async (b, s, d) => { await p.evaluate(([x, y]) => { const k = document.getElementById('k'); k.querySelector('b').textContent = x; k.querySelector('span').textContent = y; }, [b, s]); await st('k', { visibility: 'visible' }); await tween(.4, (k) => st('k', { opacity: k })); await shot(d); };
    const reveal = () => tween(.4, (k) => st('k', { opacity: 1 - k, visibility: k === 1 ? 'hidden' : 'visible' }));
    const open = async (u, w) => { await p.evaluate((x) => { document.querySelector('iframe').src = x; }, u); await p.waitForTimeout(500); await L(w).waitFor(); await app().evaluate(() => document.fonts.ready); await p.waitForTimeout(900); };
    const say = async (k, d) => { const x = T.c[k]; if (!x) throw Error('نص ناقص: ' + k); await p.evaluate((t) => { document.getElementById('c').textContent = t; }, x); await tween(.25, (q) => st('c', { opacity: q })); await shot(d); };
    let at = { x: area.x + area.width / 2, y: area.y + area.height / 2 };
    const move = async (s) => { await L(s).evaluate((e) => e.scrollIntoView({ block: 'nearest', behavior: 'instant' })); const b = await box(s), to = { x: b.x + b.width / 2, y: b.y + b.height / 2 }, fr = at; await tween(.55, (k) => st('p', { opacity: 1, left: fr.x + (to.x - fr.x) * k + 'px', top: fr.y + (to.y - fr.y) * k + 'px' })); at = to; await shot(.2); };
    const tap = async (s, w) => { await move(s); await tween(.2, (k) => st('p', { transform: `scale(${1 - .3 * Math.sin(Math.PI * k)})` })); await L(s).evaluate((e) => e.click()); if (w) await L(w).waitFor(); await p.waitForTimeout(350); await st('p', { opacity: 0 }); };
    const ring = async (s, d) => { const b = await box(s), y0 = Math.max(b.y - 5, area.y + 4), y1 = Math.min(b.y + b.height + 5, area.y + area.height - 4), x0 = Math.max(b.x - 5, area.x + 4), x1 = Math.min(b.x + b.width + 5, area.x + area.width - 4); await st('h', { left: x0 + 'px', top: y0 + 'px', width: x1 - x0 + 'px', height: y1 - y0 + 'px' }); await tween(.25, (k) => st('h', { opacity: k })); await shot(d); await st('h', { opacity: 0 }); };
    const roll = async (s, sec, pad = 70) => { const r = await app().evaluate(([q, o]) => { const e = document.querySelector(q); return { a: scrollY, b: Math.max(0, Math.min(e.getBoundingClientRect().top + scrollY - o, document.documentElement.scrollHeight - innerHeight)) }; }, [s, pad]); await tween(sec, (k) => app().evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), r.a + (r.b - r.a) * k)); };
    const nav = async (v) => { await app().evaluate((x) => { const b = document.querySelector(`.sd [data-v="${x}"]`); b && b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'instant' }); }, v); await (await L(`.sd [data-v="${v}"]`).isVisible() ? tap(`.sd [data-v="${v}"]`) : L(`.sd [data-v="${v}"]`).evaluate((e) => e.click())); await app().evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await p.waitForTimeout(250); };
    const shut = () => app().evaluate(() => document.querySelectorAll('dialog[open]').forEach((d) => d.close()));

    await p.evaluate(([x, y]) => { const k = document.getElementById('k'); k.querySelector('b').textContent = x; k.querySelector('span').textContent = y; }, [T.title, T.sub]); await p.waitForTimeout(300); await p.screenshot({ path: `${dir}/poster.png` }); await shot(2.8);
    if (NAME === 'offices') {
      await open('/office?demo=1', 'main h1'); await app().addStyleTag({ content: 'main .nt{display:none!important}' }); await st('c', { opacity: 0 }); await reveal();
      await say('dash', 1.6); await ring('main section.c:has-text("المواعيد القادمة")', 2.4);
      await nav('cases'); await say('cases', 3);
      await tap('main .l:has-text("مطالبة بثمن بضاعة")'); await app().evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await say('case', 1.6); await roll('main section:nth-of-type(3)', 1.2); await shot(1.8);
      await nav('cases'); await tap('main .l:has-text("مستحقات نهاية خدمة")'); await app().evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await say('deadline', .6); await tap('main .hd [data-a=deadline]', 'dialog [data-out] a'); await shot(1.2); await L('dialog [data-out]').evaluate((e) => e.scrollIntoView({ block: 'nearest', behavior: 'instant' })); await ring('dialog [data-out]', 3); await shut();
      await say('outcome', .5); await tap('main [data-a=outcome]', 'dialog [name=o]'); await shot(3.6); await shut();
      await nav('drafts'); await say('drafts', 3.4); await nav('fin'); await say('fin', 3.4);
      await open('/client?demo=1', 'h2'); await say('client', 3.6);
      await open('/#lawyers', '#lawyers .pk-cs'); await app().addStyleTag({ content: '.tick,header.top{display:none!important}' }); await app().evaluate(() => { const y = document.querySelector('#lawyers .pk-cs').getBoundingClientRect().top + scrollY - 24; scrollTo({ top: y, behavior: 'instant' }); }); await p.waitForTimeout(300); await say('lib', 3.8);
    } else {
      await open('/', '.pk-d'); await app().addStyleTag({ content: '.tick,header.top{display:none!important}.pk{padding-top:22px!important}' }); await app().evaluate(() => scrollTo({ top: 0, behavior: 'instant' })); await st('c', { opacity: 0 }); await reveal();
      await say('door', 1.4); if (m) await roll('.pk-d[data-path=clients]', .6, 60); await tap('.pk-d[data-path=clients]', '#clients .pk-cs'); await app().evaluate(() => scrollTo({ top: document.querySelector('#clients .pk-sw').getBoundingClientRect().top + scrollY - 8, behavior: 'instant' })); await p.waitForTimeout(700);
      if (m) await roll('#clients .pk-cs', .8, 14); await say('cards', 1.2); await ring('#clients .pk-cs li:nth-child(2)', 2.4); if (m) await roll('#clients .pk-cs', .3, 14); await say('rep', .5); await ring('#clients .pk-cs li:nth-child(1)', 2.8);
      await roll('#clients .pk-st', 1.3, m ? 40 : 250); await say('steps', .6); await ring('#clients .pk-st li:nth-child(2)', 3); await say('fee', .6); await ring('#clients .pk-st li:nth-child(3)', 3);
      await roll('#clients .pk-of', 1.2, 18); await say('plan', .8); await ring('#clients .pk-gv', 3.2);
      await open('/office?demo=1', 'main h1'); await app().addStyleTag({ content: 'main .nt{display:none!important}' }); await say('app', 3.8);
    }
    await card(T.end, T.endsub, 4.6);
    const k = `${NAME}-${m ? 'm' : 'w'}`; fs.writeFileSync(`${dir}/l.txt`, list.map(([f, d]) => `file '${f}'\nduration ${d.toFixed(3)}`).join('\n') + `\nfile '${list[list.length - 1][0]}'\n`);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', `${dir}/l.txt`, '-vf', 'fps=20,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryslow', '-tune', 'stillimage', '-crf', '25', '-movflags', '+faststart', '-an', `${OUT}/${k}.mp4`]);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${dir}/poster.png`, '-vf', m ? 'scale=540:-1' : 'scale=1280:-1', '-q:v', '4', `${OUT}/${k}.jpg`]);
    console.log(k, tot.toFixed(1) + 's', list.length + ' إطارًا', (fs.statSync(`${OUT}/${k}.mp4`).size / 1e6).toFixed(2) + 'MB'); await cx.close();
  }
  await br.close(); srv.close();
})().catch((e) => { console.error('✗', e.message.slice(0, 1200)); process.exit(1); });
