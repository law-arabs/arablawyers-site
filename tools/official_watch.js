// رصد الجديد في مواقع الجهات الرسمية التي لا تُفتح إلا من متصفح المالك. يُلصق كاملًا في javascript_tool على الصفحة:
//   https://ncar.gov.sa/rules-regulations            المركز الوطني للوثائق والمحفوظات (أحدث 200 وثيقة بتاريخ الإصدار)
//   https://laws.boe.gov.sa/BoeLaws/Laws/Folders/1    هيئة الخبراء (كل الوثائق العربية)
//   https://laws.moj.gov.sa/ar/documentation?type=2   البوابة القانونية: الأنظمة العدلية، والتقرير الشهري للمستجدات
//   https://www.moj.gov.sa/ar/MediaCenter/News/Pages/default.aspx   أخبار وزارة العدل
//   https://www.scj.gov.sa/                           المجلس الأعلى للقضاء (التعاميم والقواعد والأخبار)
// يقارن بما حُفظ في localStorage لذلك الموقع ويعيد الجديد فقط {first,total,fresh}. لا يُثبَّت الجديد إلا بعد كتابة التقرير:
//   localStorage.__ow = localStorage.__ow_p
// first=true يعني أن المتصفح بلا أساس محفوظ: لا يُعد كل شيء جديدًا، بل يُقارن بآخر تقرير في ops/official/.
await (async () => {
  const sl = ms => new Promise(r => setTimeout(r, ms)), T = s => (s || '').replace(/\s+/g, ' ').trim(), h = location.hostname;
  const wait = async f => { for (let i = 0; i < 20; i++) { const x = f(); if (x.length) return x; await sl(500) } return [] };
  let items = [], total = null; // items: [مفتاح ثابت، سطر العرض]
  if (h === 'ncar.gov.sa') {
    const r = await (await fetch('/api/index.php/api/documents/list/1/200/approveDate/DESC')).json(); total = r.dataLength; window.__owIds = {};
    items = r.data.map(d => { const k = [T(d.title_ar), d.number, d.approve_date].join('|'); window.__owIds[k] = d.id;
      return [k, [d.Approves?.[0]?.name_ar, d.number, d.approve_date, d.is_valid, T(d.title_ar)].join(' | ')] });
  } else if (h === 'laws.boe.gov.sa') {
    const doc = new DOMParser().parseFromString(await (await fetch('/BoeLaws/Laws/Folders/1')).text(), 'text/html'), m = {};
    doc.querySelectorAll('a[href*="LawDetails/"]').forEach(a => { const g = a.getAttribute('href').match(/LawDetails\/([0-9a-f-]{36})/); if (g && T(a.textContent)) m[g[1]] = T(a.textContent) });
    items = Object.entries(m).map(([g, t]) => [g, g + ' | ' + t]);
  } else if (h === 'laws.moj.gov.sa') {
    const r = await (await fetch('https://laws-gateway.moj.gov.sa/apis/legislations/v1/statute/section-search', { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({ pageNumber: 1, pageSize: 200, term: '', LegalStatue: null, classificationId: null, sortingBy: 7, statuteIssueDateFrom: null, statuteIssueDateTo: null, statuteName: '', statutePublishDateFrom: null, statutePublishDateTo: null, statuteType: null, type: 1, identityNumber: '' }) })).json();
    items = (r.model.collection || []).map(d => [d.serial, 'تشريع | ' + T(d.statuteName) + ' | ' + d.serial]);
    const rows = await wait(() => [...document.querySelectorAll('table tr')].filter(x => x.querySelector('td')));
    items.push(...rows.map(x => { const c = [...x.querySelectorAll('td')].map(y => T(y.textContent)); return ['تقرير ' + c[0], 'التقرير الشهري | ' + c[0] + ' | ' + c[1]] }));
  } else if (h === 'www.moj.gov.sa') {
    const m = {}; (await wait(() => [...document.querySelectorAll('a[href*="itemId"]')])).forEach(a => { const n = +a.href.match(/itemId=(\d+)/)?.[1], t = T(a.textContent); if (n && t.length > (m[n] || '').length) m[n] = t });
    items = Object.entries(m).map(([n, t]) => ['n' + n, 'خبر ' + n + ' | ' + t.slice(0, 160)]);
  } else if (h === 'www.scj.gov.sa') {
    if (!(await wait(() => [...document.querySelectorAll('a[href*="newsdetails"]')])).length) return { host: h, error: 'لم تُحمّل الأخبار؛ أعد التشغيل ولا تُثبّت الأساس' };
    document.querySelectorAll('a[href*="ViewFile"]').forEach(a => items.push([a.getAttribute('href'), 'ملف | ' + ({ 1: 'القواعد واللوائح', 2: 'التعاميم', 3: 'مبادئ قضائية', 4: 'مدونات قضائية', 5: 'تشكيل المحاكم' }[a.closest('.tab-pane')?.id.match(/\d/)?.[0]] || '') + ' | ' + T(a.closest('.hover-card')?.querySelector('.title')?.textContent)]));
    document.querySelectorAll('a[href*="newsdetails"]').forEach(a => { if (T(a.textContent)) items.push([a.getAttribute('href'), 'خبر | ' + T(a.textContent) + ' | ' + a.getAttribute('href')]) });
  } else return 'موقع غير معروف: ' + h;
  if (!items.length) return { host: h, error: 'لم تُقرأ أي عناصر؛ لا تُثبّت الأساس' };
  const old = JSON.parse(localStorage.__ow || 'null'), seen = new Set(old ? old.k : []);
  const fresh = items.filter(([k]) => !seen.has(k));
  localStorage.__ow_p = JSON.stringify({ k: [...new Set([...items.map(x => x[0]), ...seen])].slice(0, 1500), total, at: new Date().toISOString() });
  return { host: h, first: !old, since: old && old.at, count: items.length, total, totalBefore: old && old.total,
    fresh: old ? fresh.map(x => x[1]).slice(0, 60) : items.slice(0, 5).map(x => x[1]), freshCount: fresh.length };
})()
