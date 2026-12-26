// نقل نصوص الأحكام كاملة من البوابة القانونية لوزارة العدل (laws.moj.gov.sa).
// يُشغَّل في متصفح المالك على https://laws.moj.gov.sa/ar/JudicialDecisionsList/0 لأن المضيف يقطع اتصال الحاوية.
// 1) الصق الملف. 2) __full(1, 1161, 3): صفحات القائمة (50 حكمًا، الأحدث أولًا) والتوازي؛ لا يُزاد على 3، ولا يُنقص الفاصل st.gap عن 250 ملّي ثانية:
//    البوابة تقطع الاتصال عند نحو 18 طلبًا في الثانية.
//    إخفاء التبويب يبطئ مؤقتات المتصفح أو يجمدها، فالمؤقت من Web Worker، ويُمسك قفل (navigator.locks) حتى لا تُجمَّد الصفحة.
//    التقدم: JSON.stringify(__fs). المجموع يُحفظ في IndexedDB (mojfull)، فلا يضيع بإغلاق الصفحة، ولا يُعاد جلب ما حُفظ.
// 3) النقل: await __dl('moj-ahkam-1.ndjson.gz') يجعل كل ما لم يُنقل ملفًا مضغوطًا ويضعه رابطًا ظاهرًا، ثم يُنقر عليه نقرة حقيقية (النقر البرمجي يتجاهله المتصفح).
//    يصل إلى مجلد التنزيلات، ويبقى باسم .tmp إن كان المتصفح يسأل عن موضع الحفظ، وهو كامل. وبعد استيراده: await __dok() يعلّم سجلاته منقولة.
//    البديل دون مجلد: __cut(n) ثم لكل جزء __put(k) + get_page_text داخل browser_batch (كل جزء < 58 ألف حرف)، ثم __ok().
// 4) python3 tools/moj_full.py import <ملفات الناتج>
(function () {
  const API = 'https://laws-gateway.moj.gov.sa/apis/legislations/v1/Judgements/', H = { Accept: 'application/json', languageCode: 'ar' };
  const wk = new Worker(URL.createObjectURL(new Blob(['onmessage=e=>setTimeout(()=>postMessage(e.data[0]),e.data[1])']))), wt = new Map(); let wi = 0;
  wk.onmessage = e => { const f = wt.get(e.data); wt.delete(e.data); f && f() };
  const sl = ms => new Promise(r => { wt.set(++wi, r); wk.postMessage([wi, ms]) });
  navigator.locks.request('mojfull', () => new Promise(() => {}));
  const db = new Promise((ok, no) => { const q = indexedDB.open('mojfull', 1); q.onupgradeneeded = () => { q.result.createObjectStore('r', { keyPath: 'id' }); q.result.createObjectStore('sent') }; q.onsuccess = () => ok(q.result); q.onerror = no });
  const op = async (s, m, f) => { const t = (await db).transaction(s, m), r = f(t.objectStore(s)); return new Promise((ok, no) => { t.oncomplete = () => ok(r && r.result); t.onerror = t.onabort = no }) };
  const text = h => { const d = new DOMParser().parseFromString((h || '').replace(/<br\s*\/?>|<\/(p|div|li|tr|h\d)>/gi, m => m + '\n'), 'text/html');
    return d.body.textContent.replace(/[ \u00a0\t\r]+/g, ' ').replace(/ ?\n[\n ]*/g, '\n').trim() };
  const st = window.__fs = { gap: 250, drop: 0, page: 0, got: 0, skip: 0, err: [], lists: [], busy: false, stop: false, total: 0 };
  const get = async (u, o) => { for (let t = 0; t < 4; t++) { try { await sl(st.gap); const r = await fetch(API + u, { ...o, signal: AbortSignal.timeout(30000) }); if (r.ok) return (await r.json()).model; if (r.status === 429 || r.status === 403) { st.block = r.status; await sl(60000) } } catch (e) { st.drop++ } await sl(10000 * (t + 1)) } return null };
  window.__full = async function (a, b, conc) {
    st.busy = true; const have = new Set(await op('r', 'readonly', s => s.getAllKeys()));
    for (const k of await op('sent', 'readonly', s => s.getAllKeys())) have.add(k);
    for (let p = a; p <= b && !st.stop; p++) {
      const m = await get('judgements-list', { method: 'POST', headers: { ...H, 'Content-Type': 'application/json' }, body: JSON.stringify({ pageNumber: p, pageSize: 50, judgmentNo: '', decisionNo: '', cityId: null, viewType: 'grid', courtTypes: 0, courtId: null, term: '', dateFrom: '', dateTo: '', sortingBy: 2, identityNumber: '' }) });
      if (!m) { st.lists.push(p); if (st.lists.length > 15) break; continue }
      st.total = m.totalCount; const ids = m.judgementsCollection.map(j => j.id).filter(i => !have.has(i) || !++st.skip);
      const one = async () => { for (let id; (id = ids.shift());) { have.add(id); const d = await get('get-details?id=' + encodeURIComponent(id) + '&lang=ar&IdentityNumber=', { headers: H });
        if (!d) { st.err.push(id); continue }
        const o = { id, no: d.judgmentNumber, hd: d.judgmentHijriiDate, court: d.judgmentCourtName, city: d.judgmentCityName, t: text(d.judgmentTextofRulling) };
        if (d.hasAppeal) o.ap = { no: d.appealNumber, hd: d.appealHijriiDate, court: d.appealCourtName, city: d.appealCityName, t: text(d.appealTextofRulling) };
        await op('r', 'readwrite', s => s.put(o)); st.got++ } };
      await Promise.all(Array.from({ length: conc || 3 }, one)); st.page = p }
    st.busy = false };
  window.__cut = async function (n) { const sent = new Set(await op('sent', 'readonly', s => s.getAllKeys())), ks = (await op('r', 'readonly', s => s.getAllKeys())).filter(k => !sent.has(k));
    const ch = []; let cur = '', ids = [], all = []; for (const k of ks) { const s = JSON.stringify(await op('r', 'readonly', o => o.get(k)));
      if (cur && cur.length + s.length > 57000) { ch.push(cur); all.push(ids); cur = ''; ids = []; if (ch.length >= n) break }
      if (s.length > 57000) { for (let i = 0, c = Math.ceil(s.length / 50000); i < c; i++) ch.push('@P' + k + '|' + i + '|' + c + '|' + s.slice(i * 50000, (i + 1) * 50000)), all.push([k]); continue }
      cur += (cur ? '\n' : '') + s; ids.push(k) }
    if (cur && ch.length < n) { ch.push(cur); all.push(ids) } window.__ch = ch; window.__ids = all; return ch.length + '/' + ks.length };
  window.__put = k => { let e = document.getElementById('dump'); if (!e) { document.body.innerHTML = '<main><pre id="dump"></pre></main>'; e = document.getElementById('dump') }
    e.textContent = '@@BEGIN@@' + (window.__ch[k] || '') + '@@END@@'; return k };
  window.__ok = async () => { const ids = window.__ids.flat(); await op('sent', 'readwrite', s => { ids.forEach(i => s.put(1, i)) }); await op('r', 'readwrite', s => { ids.forEach(i => s.delete(i)) }); return ids.length };
  window.__dl = async function (name) {
    const ks = await op('r', 'readonly', s => s.getAllKeys()), z = new CompressionStream('gzip'), w = z.writable.getWriter(), blob = new Response(z.readable).blob();
    for (const k of ks) await w.write(new TextEncoder().encode(JSON.stringify(await op('r', 'readonly', s => s.get(k))) + '\n'));
    await w.close(); const b = await blob; window.__dk = ks;
    document.body.innerHTML = '<a id="dd" style="position:fixed;left:200px;top:200px;padding:30px;font-size:40px;background:#ff0">' + name + '</a>';
    const a = document.getElementById('dd'); a.download = name; a.href = URL.createObjectURL(b); return [ks.length, b.size] };
  window.__dok = async () => { const ids = window.__dk; await op('sent', 'readwrite', s => { ids.forEach(i => s.put(1, i)) }); await op('r', 'readwrite', s => { ids.forEach(i => s.delete(i)) }); return ids.length };
})();
