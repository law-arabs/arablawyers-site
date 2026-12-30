// يركّب صفحات الأحكام /hukm/<المفتاح> ونصوص بحثها /ds/p/j/<المفتاح>.txt من أجزاء _site/hk/ (يبنيها tools/hukm.py).
// وصفحات أحكام ديوان المظالم /bog/<المفتاح> في bog.js.
// وبقية نصوص البحث /ds/p/<قسم>/<اسم>.txt من أجزاء _site/pk/ (tools/pack.py).
// ما عدا ذلك ملفات ثابتة تُقدَّم دون هذا العامل (run_worker_first في wrangler.jsonc).
import { BSLOTS, bogText, othersHtml, renderBog } from "./bog.js";
const SLOTS = 4000, PSLOTS = 1000; // PSLOTS يطابق SLOTS في tools/pack.py
export const slot = (k, n = SLOTS) => { let h = 0; for (let i = 0; i < k.length; i++) h = (Math.imul(h, 31) + k.charCodeAt(i)) >>> 0; return h % n; };
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const MON = ["محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"];
const hd = (h) => { const p = (h || "").split("-"); return p.length === 3 && MON[+p[1] - 1] ? `${+p[2]} ${MON[+p[1] - 1]} ${p[0]}هـ` : h || ""; };

/** فقرات للقراءة: الأسطر كما هي، والطويل منها يُقسم عند نهاية جملة. لا يتغير فيها حرف. */
export function paras(t) {
  const out = [];
  for (let l of t.split("\n")) {
    while (l.length > 900) {
      const w = l.slice(350, 900), i = Math.max(w.lastIndexOf(". "), w.lastIndexOf("؛ "), w.lastIndexOf(".و"));
      const j = i < 0 ? w.lastIndexOf("، ") : i;
      if (j < 0) break;
      out.push(l.slice(0, 351 + j)); l = l.slice(351 + j);
    }
    if (l.trim()) out.push(l);
  }
  return out;
}
const html = (t) => paras(t).map((p) => `<p>${esc(p.trim())}</p>`).join("");
const name = (r) => ((r.o || "").includes("العليا") ? "قرار " : "حكم ") + (r.o || "محكمة غير مسماة في المصدر") + (r.y && !(r.o || "").includes(r.y) ? ` ب${r.y}` : "");
const HEAD = { h: "مقدمة الحكم", f: "الوقائع", s: "الأسباب", j: "المنطوق" };
export const searchText = (r) => { const s = r.s.filter((x) => "sj".includes(x[0])); return [...(s.length ? s : r.s), ...(r.a ? r.a.s : [])].map((x) => x[1]).join("\n"); };

export function render(tpl, k, r, laws) {
  const nm = name(r), num = r.n ? `رقم ${r.n}` : "", title = nm + (r.p ? ` في ${r.p}` : ""), ap = r.a;
  const f = r.f || (ap ? ["q", "صدر فيه حكم استئناف، فراجع منطوقه", ""] : null);
  const row = (a, b) => (b ? `<tr><th>${a}</th><td>${b}</td></tr>` : "");
  const apn = ap ? [ap.o && esc(ap.o + (ap.y && !ap.o.includes(ap.y) ? ` ب${ap.y}` : "")), ap.n && `رقم ${esc(ap.n)}`, ap.d && `وتاريخ ${hd(ap.d)}`].filter(Boolean).join(" ") : "";
  const sec = (s, id) => (s.length === 1 && s[0][0] === "h" ? html(s[0][1]) : s.map(([x, t], i) => (x === "h" && i === 0 ? html(t) : `<h3 id="${id}${x}">${HEAD[x]}</h3>${html(t)}`)).join(""));
  const cites = r.c.map(([l, n, how, part, ex, party]) => `<li class="pc"><div class="prh"><a href="${laws[l][1]}#a${n}"><b>المادة (${n}) من ${esc(laws[l][0])}</b></a>${part === "a" ? ' <span class="prt">في حكم الاستئناف</span>' : ""}${how === "r" ? ` <span class="pv">${laws[l][0].includes("لائحة") ? "بإحالة إلى اللائحة أو نظامها المذكور قبلها" : "بإحالة «النظام ذاته»"}</span>` : ""}${party ? ' <span class="pv">في سياق كلام أحد الخصوم</span>' : ""} · <a href="/hukm/?law=${l}&amp;art=${n}">أحكام أخرى طبقتها</a></div><blockquote>«${esc(ex)}»</blockquote></li>`).join("");
  const sim = r.z.map(([k2, t, n, d, p]) => `<li><a href="/hukm/${k2}">${esc(t + (p ? ` في ${p}` : ""))}</a><span class="om">${esc([n && `رقم ${n}`, hd(d)].filter(Boolean).join(" · "))}</span></li>`).join("");
  const pub = "المنشور في البوابة القانونية لوزارة العدل", dt = (x) => (x ? ` وتاريخ ${hd(x)}` : "");
  const cite = `${nm}${num ? ` ${num}` : ""}${dt(r.d)}، ${pub}`, apc = ap ? `حكم الاستئناف${ap.n ? ` رقم ${ap.n}` : ""}${dt(ap.d)} في ${cite}` : "";
  const has = new Set(r.s.map((x) => x[0])), jump = [["f", "الوقائع"], ["s", "الأسباب"], ["j", "المنطوق"]].filter(([x]) => has.has(x)).map(([x, t]) => `<a class="chip" href="#${x}">${t}</a>`).join("") + (ap ? '<a class="chip" href="#istinaf">حكم الاستئناف</a>' : "") + (cites ? '<a class="chip" href="#mawad">المواد المطبقة</a>' : "");
  const chg = !!f && ["x", "c", "p"].includes(f[0]);
  const fate = !f ? "" : `<div class="hkf ${f[0] === "-" ? "u" : f[0]}" role="note"><p><b>${esc(f[1])}</b>${ap ? `${apn ? `: ${apn}` : ""}. <a href="#istinaf">اقرأ حكم الاستئناف</a>` : "، إذ لم يرد معه في البوابة القانونية حكم استئناف. ولا يعني ذلك أنه لم يُستأنف."}</p>${f[3] ? `<p class="hkw"><b>وقضت محكمة الاستئناف:</b> "${esc(f[3])}"</p>` : ""}${f[2] ? `<p class="hkw"><b>ومما جاء في أسبابها:</b> "${esc(f[2])}"</p>` : chg ? `<p class="hkw">لم نجد في أسبابها فقرة تبيّن سبب التغيير بيقين، فاقرأها في <a href="#istinaf">نص حكم الاستئناف</a>.</p>` : ""}${ap ? `<p class="hkn">${chg ? "لا تحتج بالحكم الابتدائي قبل قراءة حكم الاستئناف. " : ""}حالة الحكم قراءة آلية لمنطوق الاستئناف المنشور، والعبرة بنصه.</p>` : ""}</div>`;
  const body = `${fate}<table class="otab">${row("المحكمة", esc(r.o + (r.y && r.o && !r.o.includes(r.y) ? ` ب${r.y}` : "")))}${row("رقم الحكم", esc(r.n))}${row("تاريخه", hd(r.d))}${row("موضوع النزاع", esc(r.p))}${row("نتيجة الدعوى", esc(r.r))}${row("حكم الاستئناف", apn)}${row("نتيجة الاستئناف", ap ? esc(ap.r || "لم تُقرأ آليًا، فراجع منطوقه أدناه") : "")}</table>
<div class="chips hk-act" data-cite="${esc(cite)}" data-apcite="${esc(apc)}">${jump}<button type="button" class="chip" data-a="cite">نسخ المرجع للمذكرة</button><button type="button" class="chip" data-a="print">طباعة</button></div>
<h2 id="nass">نص الحكم</h2><div class="obody hkm">${sec(r.s, "")}</div>
${ap ? `<h2 id="istinaf">نص حكم الاستئناف</h2><div class="obody hkm" data-ap="1">${sec(ap.s, "a")}</div>` : ""}
${cites ? `<h2 id="mawad">المواد النظامية التي استند إليها الحكم</h2><ul class="plist">${cites}</ul>` : ""}
${r.w?.length ? `<h2 id="ukhra">أنظمة ووثائق أخرى ذكرها الحكم</h2><ul class="plist">${othersHtml(r.w, esc)}</ul>` : ""}
${sim ? `<h2>أحكام تشترك معه في المواد المطبقة</h2><ol class="olist">${sim}</ol>` : ""}`;
  const mt = [r.p && `<span class="dm-k">${esc(r.p)}</span>`, r.n && `<span>رقم ${esc(r.n)}</span>`, r.d && `<span>${hd(r.d)}</span>`, r.r && !r.r.startsWith("منطوق") && `<span>${esc(r.r)}</span>`].filter(Boolean).join("");
  const V = {
    HKKEY: k, HKNUM: esc(num || "حكم"), HKTITLE: esc(title), HKPT: esc([title, num].filter(Boolean).join(" ")), HKMETA: mt, HKBODY: body,
    HKLEAD: esc([`النص الكامل ل${nm}`, num, r.d && `وتاريخ ${hd(r.d)}`].filter(Boolean).join(" ")) + ".",
    HKDESC: esc([`النص الكامل ل${nm}`, num, r.d && `وتاريخ ${hd(r.d)}`, r.p && `في ${r.p}`].filter(Boolean).join(" ") + (ap ? "، ومعه حكم الاستئناف" : "") + (r.c.length ? "، والمواد النظامية التي استند إليها." : ".")),
    HKSRC: `https://laws.moj.gov.sa/ar/JudicialDecisionsList/1/${encodeURIComponent(r.id)}`,
  };
  return tpl.replace(/HK(?:KEY|NUM|TITLE|PT|META|BODY|LEAD|DESC|SRC)/g, (m) => V[m]);
}

const asset = (env, url, p) => env.ASSETS.fetch(new Request(new URL(p, url)));
async function find(env, url, k, dir = "hk", n = SLOTS, ok = /^[a-z0-9-]{4,24}$/) {
  if (!ok.test(k)) return null;
  const f = await asset(env, url, `/${dir}/${slot(k, n)}.json.gz`);
  if (!f.ok) return null;
  const j = await new Response(f.body.pipeThrough(new DecompressionStream("gzip"))).json();
  return Object.hasOwn(j, k) ? j[k] : null;
}

const plain = (s) => new Response(s, { headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "public, max-age=3600", "x-content-type-options": "nosniff", "x-robots-tag": "noindex" } });

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method !== "GET" && req.method !== "HEAD") return env.ASSETS.fetch(req);
    const t = url.pathname.match(/^\/ds\/p\/([jb])\/([a-z0-9-]+)\.txt$/);
    if (t) {
      const b = t[1] === "b", r = await (b ? find(env, url, t[2], "bk", BSLOTS) : find(env, url, t[2]));
      if (r) return plain(b ? bogText(r) : searchText(r));
    }
    const q = url.pathname.match(/^\/ds\/p\/([\w-]+\/[\w.-]+)\.txt$/);
    if (q) {
      const s = await find(env, url, q[1], "pk", PSLOTS, /^[\w./-]+$/);
      return typeof s === "string" ? plain(s) : env.ASSETS.fetch(req);
    }
    const g = url.pathname.match(/^\/bog\/([0-9a-f]{10})(\/|\.html)?$/), m = g || url.pathname.match(/^\/hukm\/([a-z0-9-]+)(\/|\.html)?$/);
    if (!m) return env.ASSETS.fetch(req);
    const r = await (g ? find(env, url, m[1], "bk", BSLOTS) : find(env, url, m[1]));
    if (!r) return env.ASSETS.fetch(req); // صفحة 404 أو ملف القسم الثابت
    if (m[2]) return Response.redirect(`${url.origin}/${g ? "bog" : "hukm"}/${m[1]}${url.search}`, 301);
    const h = new Headers({ "content-type": "text/html; charset=utf-8", "cache-control": "public, max-age=0, must-revalidate", "x-content-type-options": "nosniff", "x-frame-options": "SAMEORIGIN", "referrer-policy": "strict-origin-when-cross-origin" });
    if (url.hostname.endsWith(".workers.dev")) h.set("x-robots-tag", "noindex");
    if (g) return new Response(renderBog(await (await asset(env, url, "/bk/t.txt")).text(), m[1], r, esc, html), { headers: h });
    const [tpl, laws] = await Promise.all([asset(env, url, "/hk/t.txt"), asset(env, url, "/hk/l.json")]);
    return new Response(render(await tpl.text(), m[1], r, await laws.json()), { headers: h });
  },
};
