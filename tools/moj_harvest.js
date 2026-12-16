// جمع الأحكام المنشورة من البوابة القانونية لوزارة العدل (laws.moj.gov.sa) — كبسولات قانونية
// يُشغَّل من صفحة https://laws.moj.gov.sa/ar/JudicialDecisionsList/0 في متصفح المالك (واجهة البوابة العامة نفسها، بلا رمز دخول).
// الاستخدام: __harvest('المعاملات المدنية', 0, null, 4, 'نظام المعاملات المدنية', 721)
//   (عبارة البحث، نوع المحكمة 0=الكل، معرّف المحكمة أو null، عدد صفحات القائمة (50 حكمًا للصفحة)، اسم النظام كما يرد في الأحكام، أعلى رقم مادة)
// ثم __dump(0,40) و get_page_text، و __dump(40,90)... (كل جزء < 45 ألف حرف)، ويُمرَّر الملف إلى: tools/precedents.py import
// القاعدة: لا يُؤخذ الاستناد إلا من «أسباب الحكم» (بعد آخر «الأسباب/فبناء على ما تقدم/قفل باب المرافعة» قبل المنطوق)،
// أو من نص حكم الاستئناف؛ ولا يُقبل «النظام ذاته» إلا إذا كان آخر نظام سمّته المحكمة قبله هو النظام المطلوب.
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
  window.__cites = function (txt, law, maxN) {
    const out = {}; const re = /(?:الماد[ةه]|المواد)\s*(?:رقم\s*)?([^.؛:\n]{1,70}?)\s*من\s*(النظام (?:ذاته|نفسه|المذكور|ذات[هه])|نظام (?:ذاته|نفسه)|(?:ال)?نظام [^\s،,.؛:()]+(?: [^\s،,.؛:()]+){0,3})/g;
    let last = '', a;
    while ((a = re.exec(txt))) { const grp = a[1]; let tgt = a[2].replace(/^النظام /, 'نظام '); let how = 'x';
      if (/^نظام (ذاته|نفسه|المذكور|ذات)/.test(tgt)) { if (!last) continue; tgt = last; how = 'r' } else last = tgt;
      if (!tgt.startsWith(law) || /\sمن\s|اللائح/.test(' ' + grp + ' ')) continue;
      let nums = [...N(grp).replace(/(\d+)\s*\/\s*\d+/g, '$1').matchAll(/[0-9]+/g)].map(x => +x[0]);
      if (!nums.length) { const o = window.__ord(grp); if (o) nums = [o]; else continue }
      const ex = txt.slice(Math.max(0, a.index - 140), a.index + a[0].length + 200).replace(/\s+/g, ' ').trim();
      for (const n of nums) if (n >= 1 && n <= maxN && !out[n]) out[n] = { h: how, ex: ex.slice(0, 340) } }
    return out;
  };
  const det = async id => (await (await fetch(API + 'get-details?id=' + encodeURIComponent(id) + '&lang=ar&IdentityNumber=', { headers: H })).json()).model;
  window.__harvest = async function (term, courtTypes, courtId, pages, law, maxN) {
    window.__H = window.__H || {}; window.__hlog = []; window.__hdone = false;
    for (let p = 1; p <= pages; p++) {
      let m; try { m = (await (await fetch(API + 'judgements-list', { method: 'POST', headers: Object.assign({ 'Content-Type': 'application/json' }, H),
        body: JSON.stringify({ pageNumber: p, pageSize: 50, judgmentNo: '', decisionNo: '', cityId: null, viewType: 'grid', courtTypes, courtId, term, dateFrom: '', dateTo: '', sortingBy: 2, identityNumber: '' }) })).json()).model } catch (e) { window.__hlog.push('L' + p); continue }
      for (const j of m.judgementsCollection) { if (window.__H[j.id]) continue; let d;
        try { d = await det(j.id); await new Promise(r => setTimeout(r, 300)) } catch (e) { window.__hlog.push('D'); continue } if (!d) continue;
        const f = window.__cites(reason(d.judgmentTextofRulling, false), law, maxN), ap = d.hasAppeal ? window.__cites(reason(d.appealTextofRulling, true), law, maxN) : {};
        const arts = {}; for (const [n, v] of Object.entries(f)) arts[n] = Object.assign({ k: 'f' }, v); for (const [n, v] of Object.entries(ap)) if (!arts[n]) arts[n] = Object.assign({ k: 'a' }, v);
        const t = d.judgmentTextofRulling || '', lo = t.lastIndexOf('حكمت الدائرة'), ta = d.appealTextofRulling || '', la = Math.max(ta.lastIndexOf('حكمت الدائرة'), ta.lastIndexOf('قررت الدائرة'));
        window.__H[j.id] = { id: j.id, no: d.judgmentNumber, hd: d.judgmentHijriiDate, court: d.judgmentCourtName, city: d.judgmentCityName,
          ap: d.hasAppeal ? { no: d.appealNumber, hd: d.appealHijriiDate, court: d.appealCourtName, city: d.appealCityName, op: la >= 0 ? ta.slice(la, la + 260) : '' } : null,
          op: lo >= 0 ? t.slice(lo, lo + 260) : '', arts } }
      window.__hlog.push('p' + p) }
    window.__hdone = true;
  };
  window.__dump = function (a, b) {
    const W = Object.values(window.__H).filter(h => Object.keys(h.arts).length);
    let pre = document.getElementById('dump'); if (!pre) { const m = document.querySelector('main'); m.innerHTML = ''; pre = document.createElement('pre'); pre.id = 'dump'; m.appendChild(pre) }
    pre.textContent = '@@BEGIN@@' + JSON.stringify(W.slice(a, b)) + '@@END@@'; return [W.length, pre.textContent.length];
  };
})();
