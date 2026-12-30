// يركّب صفحات أحكام ديوان المظالم /bog/<المفتاح> ونصوص بحثها /ds/p/b/<المفتاح>.txt من أجزاء _site/bk/ (يبنيها tools/bog_full.py).
export const BSLOTS = 600;
const HEAD = { b: "ملخص الحكم", l: "مستند الحكم", p: "أحكام مرتبطة أوردها الملف", f: "الوقائع", s: "الأسباب", j: "منطوق الحكم", n: "نص الحكم" };
/** ما يُطابق في البحث: كل الأقسام عدا الوقائع، كما في search_text في tools/bog_full.py */
export const bogText = (r) => [r.i.t, ...r.t, ...r.s.filter((x) => x[0] !== "f").flatMap((x) => x[1])].join("\n");

/** «أنظمة أخرى ذكرها الحكم»: ما لم يُربط بمادة في المكتبة. يطابق others_html في tools/rulaws.py */
export const othersHtml = (rows, esc) => (rows || []).map(([n, u, w, a, m, v]) => `<li>${a ? `المادة (${u ? a.split("، ").map((x) => `<a href="${u}#a${x}">${x}</a>`).join("، ") : esc(a)}) من ` : ""}${u ? `<a href="${u}">${esc(n)}</a>` : esc(n)}${w ? ` <small>(${esc(w)})</small>` : ""}${v ? `<br><small>${w ? "نص سابق" : u ? "النص القائم وقت الحكم بحسب تاريخه" : "لم يتبين من الحكم أي نسخة طبّق"}، والأحدث في المكتبة: <a href="${v}">${esc(m)}</a>. وقد يختلف ترقيم المواد بينهما.</small>` : ""}</li>`).join("");

export function renderBog(tpl, k, r, esc, html) {
  const i = r.i, row = (a, b) => (b ? `<tr><th>${a}</th><td>${b}</td></tr>` : "");
  const no = (r.m.find((x) => x[0].includes("القضية") || x[0].includes("الدعوى")) || ["", ""])[1], dt = (r.m.find((x) => x[0] === "تاريخ الجلسة") || ["", ""])[1];
  const ap = r.m.some((x) => x[0].includes("التدقيق")) ? "حكم هيئة التدقيق" : "حكم الاستئناف";
  const cnt = {}, id = (x) => (cnt[x] = (cnt[x] || 0) + 1) > 1 ? x + cnt[x] : x;
  const secs = r.s.map(([x, ps]) => [id(x), x === "a" ? ap : HEAD[x], ps]);
  const body = secs.map(([d, h, ps]) => `<h3 id="${d}">${h}</h3>${html(ps.join("\n"))}`).join("");
  const jump = secs.filter(([d]) => d.length === 1).map(([d, h]) => `<a class="chip" href="#${d}">${h}</a>`).join("") + (r.c.length || r.o?.length ? '<a class="chip" href="#mawad">المواد النظامية</a>' : "");
  const num = no ? `القضية رقم ${no}` : "", cite = ["حكم ديوان المظالم" + (num ? ` في ${num}` : ""), dt && `جلسة ${dt}`, `المنشور في ${i.c}، المدونات القضائية لديوان المظالم`].filter(Boolean).join("، ");
  const laws = r.c.map(([t, u, n]) => `<li><a href="${u}#a${n}">المادة (${n}) من ${esc(t)}</a></li>`).join("") + othersHtml(r.o, esc);
  const q = r.q || [0, 0];
  const nt = [r.x && "حُجب من النص ما بقي فيه من أسماء أفراد أو أرقام هوياتهم، وموضعه (...)", q[0] && "الآيات مثبتة بنص المصحف", q[1] && "آية تعذرت قراءتها أُشير إلى موضعها، فتُقرأ في الملف الرسمي"].filter(Boolean).join("، و");
  const V = {
    BGKEY: k, BGNUM: esc(num || "حكم"), BGTITLE: esc(i.t), BGPT: esc(`${i.t.length > 95 ? i.t.slice(0, 95).replace(/\s\S*$/, "") + "…" : i.t} - ديوان المظالم`),
    BGLEAD: esc(`نص حكم ديوان المظالم${num ? ` في ${num}` : ""}${dt ? `، جلسة ${dt}` : ""}، كما نشره الديوان في مدوناته القضائية.`),
    BGMETA: [i.b && `<span class="dm-k">${esc(i.b)}</span>`, i.s && `<span>${esc(i.s)}</span>`, `<span>${esc(i.c)}</span>`].filter(Boolean).join(""),
    BGBODY: `<table class="otab">${r.m.map(([a, b]) => row(esc(a), esc(b))).join("")}${row("المجموعة", `<a href="${i.g}">${esc(i.c + (i.v ? `، المجلد ${i.v}` : ""))}</a>`)}${row("الباب", esc(i.s))}</table>
<div class="chips hk-act" data-cite="${esc(cite)}" data-apcite="${esc(cite)}">${jump}<button type="button" class="chip" data-a="cite">نسخ المرجع للمذكرة</button><button type="button" class="chip" data-a="print">طباعة</button><a class="chip" href="${esc(i.p)}" rel="noopener" target="_blank">الملف الرسمي PDF</a></div>
<div class="obody hkm">${body}</div>${laws ? `<h2 id="mawad">الأنظمة والمواد المذكورة في الحكم</h2><ul class="plist">${laws}</ul><p class="note">الربط آلي من نص الحكم. ولا يُربط رقم المادة إلا بالنظام الذي ثبت أن الحكم ذكره بعينه، وما كان نصًا سابقًا يُسمى بأداته. <a href="/citing/">الأحكام بحسب النظام والمادة ←</a></p>` : ""}${nt ? `<p class="note">${nt}.</p>` : ""}`,
    BGDESC: esc(`النص الكامل لحكم ديوان المظالم${num ? ` في ${num}` : ""}${dt ? `، جلسة ${dt}` : ""}: ${i.t}`.slice(0, 300)), BGSRC: esc(i.p), BGGRP: i.g,
  };
  return tpl.replace(/BG(?:KEY|NUM|TITLE|PT|META|BODY|LEAD|DESC|SRC|GRP)/g, (m) => V[m]);
}
