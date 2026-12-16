// جمع الأحكام المنشورة من البوابة القانونية لوزارة العدل (laws.moj.gov.sa) — كبسولات قانونية
// المضيف يقطع الاتصال من بيئة التشغيل السحابية، فيُشغَّل هذا الملف في متصفح المالك على صفحة
// https://laws.moj.gov.sa/ar/JudicialDecisionsList/0 (واجهة البوابة العامة نفسها، بلا رمز دخول).
// 1) الصق الملف، ثم: __setSpec(<محتوى content/precedents/laws.json>)
// 2) __run([['المعاملات المدنية',49],['نظام الشركات',79],...], 3)   // [عبارة البحث، عدد صفحات القائمة (50 للصفحة)]، والتوازي
//    تابع التقدم بـ JSON.stringify(__st). الأحكام التي سبق جمعها (__seen) لا تُعاد.
// 3) __mk() يقسم الناتج أجزاءً < 45 ألف حرف، ثم لكل جزء: __show(k) + get_page_text (داخل browser_batch، حتى 8 أجزاء للدفعة).
// 4) python3 tools/precedents.py import-multi <ملفات الناتج>
// القاعدة: لا يُؤخذ الاستناد إلا من «أسباب الحكم» (بعد آخر «الأسباب/فبناء على ما تقدم/قفل باب المرافعة» قبل المنطوق)
// أو من نص حكم الاستئناف؛ ولا تُقبل «النظام ذاته» إلا إذا كان آخر نظام سمّته المحكمة قبلها هو المطلوب.
(function () {
  const API = 'https://laws-gateway.moj.gov.sa/apis/legislations/v1/Judgements/';
  const H = { 'Accept': 'application/json', 'languageCode': 'ar' };
  window.__ord = function (s) {
    s = s.replace(/[()\[\]«»"]/g, ' ').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي');
    const U = { 'الاول': 1, 'الاولي': 1, 'الحادي': 1, 'الحاديه': 1, 'الثاني': 2, 'الثانيه': 2, 'الثالث': 3, 'الثالثه': 3, 'الرابع': 4, 'الرابعه': 4, 'الخامس': 5, 'الخامسه': 5, 'السادس': 6, 'السادسه': 6, 'السابع': 7, 'السابعه': 7, 'الثامن': 8, 'الثامنه': 8, 'التاسع': 9, 'التاسعه': 9, 'العاشر': 10, 'العاشره': 10 };
    const T = { 'العشرون': 20, 'العشرين': 20, 'الثلاثون': 30, 'الثلاثين': 30, 'الاربعون': 40, 'الاربعين': 40, 'الخمسون': 50, 'الخمسين': 50, 'الستون': 60, 'الستين': 60, 'السبعون': 70, 'السبعين': 70, 'الثمانون': 80, 'الثمانين': 80, 'التسعون': 90, 'التسعين': 90 };
    const C = { 'المائه': 100, 'المئه': 100, 'مائه': 100, 'مئه': 100, 'المائتين': 200, 'المئتين': 200, 'الثلاثمائه': 300, 'الاربعمائه': 400, 'الخمسمائه': 500, 'الستمائه': 600, 'السبعمائه': 700, 'الثمانمائه': 800, 'التسعمائه': 900 };
    let v = 0, any = false;
    for (let w of s.split(/\s+/)) { if (!w) continue; if (w.startsWith('وال')) w = w.slice(1);
      if (U[w] != null) { v += U[w]; any = true } else if (T[w] != null) { v += T[w]; any = true } else if (w === 'عشر' || w === 'عشره') { v += 10; any = true } else if (C[w] != null) { v += C[w]; any = true } else if (w === 'بعد') { } else return null }
    return any ? v : null;
  };
  const N = s => s.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[۰-۹]/g, d => '۰۱۲۳۴۵۶۷۸۹'.indexOf(d));
  const reason = (s, isAp) => { if (!s) return ''; if (isAp) return s; const op = s.lastIndexOf('حكمت الدائرة'); let st = -1;
    for (const m of s.matchAll(/(الأسباب|الاسباب|فبناءً? على ما تقدم|قفل باب المرافعة|تسبيب)/g)) if (op < 0 || m.index < op) st = Math.max(st, m.index);
    return st >= 0 ? s.slice(st) : '' };
  window.__setSpec = function (cfg) { const s = {}; for (const [k, v] of Object.entries(cfg)) if (k !== '_') s[k] = { max: v.max, not: v.not || [] };
    window.__SPEC = s; window.__NAMES = Object.keys(s).sort((a, b) => b.length - a.length); return window.__NAMES.length };
  const which = tgt => { for (const n of window.__NAMES) if (tgt === n || tgt.startsWith(n + ' ')) { const r = tgt.slice(n.length).trim().split(/\s+/)[0]; return r && window.__SPEC[n].not.includes(r) ? null : n } return null };
  const cites = function (txt) {
    const out = {}; const re = /(?:الماد[ةه]|المواد)\s*(?:رقم\s*)?([^.؛:\n]{1,70}?)\s*من\s*(النظام (?:ذاته|نفسه|المذكور|ذات[هه])|نظام (?:ذاته|نفسه)|(?:ال)?نظام [^\s،,.؛:()]+(?: [^\s،,.؛:()]+){0,4})/g;
    let last = '', a;
    while ((a = re.exec(txt))) { const grp = a[1]; let tgt = a[2].replace(/^النظام /, 'نظام '); let how = 'x';
      if (/^نظام (ذاته|نفسه|المذكور|ذات)/.test(tgt)) { if (!last) continue; tgt = last; how = 'r' } else last = tgt;
      const law = which(tgt); if (!law || /\sمن\s|اللائح/.test(' ' + grp + ' ')) continue;
      let nums = [...N(grp).replace(/(\d+)\s*\/\s*\d+/g, '$1').matchAll(/[0-9]+/g)].map(x => +x[0]);
      if (!nums.length) { const o = window.__ord(grp); if (o) nums = [o]; else continue }
      const ex = txt.slice(Math.max(0, a.index - 110), a.index + a[0].length + 170).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
      for (const n of nums) { const k = law + '::' + n; if (n >= 1 && n <= window.__SPEC[law].max && !out[k]) out[k] = { h: how, ex: ex.slice(0, 300) } } }
    return out;
  };
  const det = async id => (await (await fetch(API + 'get-details?id=' + encodeURIComponent(id) + '&lang=ar&IdentityNumber=', { headers: H })).json()).model;
  const list = async (term, p) => (await (await fetch(API + 'judgements-list', { method: 'POST', headers: Object.assign({ 'Content-Type': 'application/json' }, H),
    body: JSON.stringify({ pageNumber: p, pageSize: 50, judgmentNo: '', decisionNo: '', cityId: null, viewType: 'grid', courtTypes: 0, courtId: null, term, dateFrom: '', dateTo: '', sortingBy: 2, identityNumber: '' }) })).json()).model;
  const sl = ms => new Promise(r => setTimeout(r, ms));
  window.__G = window.__G || {}; window.__seen = window.__seen || {}; window.__st = { lists: 0, det: 0, err: 0, with: 0, busy: false };
  const one = async function (id) {
    if (window.__seen[id]) return; window.__seen[id] = 1; let d;
    for (let t = 0; t < 3; t++) { try { d = await det(id); break } catch (e) { await sl(2000) } }
    window.__st.det++; if (!d) { window.__st.err++; return }
    const f = cites(reason(d.judgmentTextofRulling, false)), ap = d.hasAppeal ? cites(reason(d.appealTextofRulling, true)) : {};
    const arts = {}; for (const [k, v] of Object.entries(f)) arts[k] = Object.assign({ k: 'f' }, v); for (const [k, v] of Object.entries(ap)) if (!arts[k]) arts[k] = Object.assign({ k: 'a' }, v);
    if (!Object.keys(arts).length) return;
    const c = x => (x || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
    const t = d.judgmentTextofRulling || '', lo = t.lastIndexOf('حكمت الدائرة'), ta = d.appealTextofRulling || '', la = Math.max(ta.lastIndexOf('حكمت الدائرة'), ta.lastIndexOf('قررت الدائرة'));
    window.__G[id] = { id, no: d.judgmentNumber, hd: d.judgmentHijriiDate, court: d.judgmentCourtName, city: d.judgmentCityName,
      ap: d.hasAppeal ? { no: d.appealNumber, hd: d.appealHijriiDate, court: d.appealCourtName, city: d.appealCityName, op: la >= 0 ? c(ta.slice(la, la + 220)).slice(0, 170) : '' } : null,
      op: lo >= 0 ? c(t.slice(lo, lo + 220)).slice(0, 170) : '', arts };
    window.__st.with++;
  };
  window.__run = async function (jobs, conc) {
    window.__st.busy = true; window.__st.skipped = window.__st.skipped || [];
    for (const [term, pages, start] of jobs) for (let p = start || 1; p <= pages; p++) {
      let m = null; for (let t = 0; t < 5 && !m; t++) { try { m = await list(term, p) } catch (e) { await sl(5000 * (t + 1)) } }
      window.__st.lists++; if (!m) { window.__st.skipped.push(term + ' p' + p); continue }  // تعذر جلب الصفحة: تُسجَّل ويُكمل
      if (!m.judgementsCollection.length) break;
      const ids = m.judgementsCollection.map(j => j.id).filter(id => !window.__seen[id]);
      for (let i = 0; i < ids.length; i += conc) await Promise.all(ids.slice(i, i + conc).map(one));
      window.__st.cur = term + ' p' + p }
    window.__st.busy = false;
  };
  window.__mk = function () { const W = Object.values(window.__G).sort((a, b) => a.id < b.id ? -1 : 1); const ch = []; let cur = [], sz = 0;
    for (const w of W) { const s = JSON.stringify(w).length; if (sz + s > 44000 && cur.length) { ch.push(cur); cur = []; sz = 0 } cur.push(w); sz += s }
    if (cur.length) ch.push(cur); window.__chunks = ch; return ch.length };
  window.__show = function (k) { let pre = document.getElementById('dump');
    if (!pre) { const m = document.querySelector('main') || document.body; m.innerHTML = ''; pre = document.createElement('pre'); pre.id = 'dump'; m.appendChild(pre) }
    pre.textContent = '@@BEGIN@@' + JSON.stringify(window.__chunks[k] || []) + '@@END@@'; return k };
})();
