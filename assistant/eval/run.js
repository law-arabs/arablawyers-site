// قياس الأجوبة بالنموذج الفعلي (يحتاج ANTHROPIC_API_KEY وبناء _site). يكتب eval/out/results.json وsummary.md.
// يفشل إذا ظهر استشهاد مختلق واحد. ONLY="1,4" لأسئلة بعينها، وSET=compound للأسئلة المركبة.
// يُقاس معه زمن أول فقرة تظهر للقارئ (first) وزمن كل مرحلة (stages).
import { gzipSync } from "node:zlib";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { asked, ready, watched } from "./local.js";
import { SET, fabricated, sameArticle } from "./shared.js";
import { run, validate } from "../lib/assistant.js";
import { claude, cost, outOfCredit } from "../lib/llm.js";

const CFG = JSON.parse(readFileSync(new URL("../../content/assistant.json", import.meta.url), "utf8"));
if (process.env.ANSWER) CFG.models.answer = process.env.ANSWER; // مقارنة نموذج آخر بلا تغيير الإعداد
// MODELS="نموذج:جهد،..." يسأل كل نموذج الأسئلة نفسها في تشغيل واحد، للمقارنة بينها
const variants = (process.env.MODELS || "").split(",").filter(Boolean).map((v) => v.split(":"));
const only = (process.env.ONLY || "").split(/[^0-9]+/).map(Number).filter(Boolean);
const items = SET.items.filter((x) => !only.length || only.includes(x.id)).flatMap((x) => (variants.length ? variants.map((v) => ({ ...x, v })) : [x]));
const BUDGET = Number(process.env.BUDGET || 4.9), EACH = variants.length ? 0.4 : process.env.DEEP ? 0.35 : 0.13; // يُحسب لكل طلب جارٍ أعلى كلفة متوقعة، فلا يتجاوز المجموع السقف
let spent = 0, busy = 0, stopped = "";
const DEEP = !!process.env.DEEP; // DEEP=1 يقيس البحث التفصيلي
const rows = [];

async function one(it) {
  let usd = 0;
  const t = Date.now(), at = () => +((Date.now() - t) / 1000).toFixed(1), row = { id: it.id, q: it.q, expect: it.expect, ...(it.v && { model: it.v.join(" ") }) };
  const model = claude({ apiKey: process.env.ANTHROPIC_API_KEY, models: { ...CFG.models, ...(it.v && { answer: it.v[0] }) }, onUsage: (u) => { usd += cost(u); (row.tokens ||= []).push([u.role, u.input, u.output]); } });
  const llm = it.v ? { json: (q) => model.json(q.onText ? { ...q, effort: it.v[1] } : q) } : model; // الجهد للجواب وحده لا لخطواته
  try {
    // يُسجل ما استُرجع وخطة البحث لتشخيص الإخفاق، ونصوص الأحكام والقرارات لإعادة فحص اقتباسها
    const seen = new Map(); // والسؤال يمر بالحجب أولًا كما في المتصفح
    const library = watched(seen, (q, l) => (row.search ||= []).push({ terms: q.terms, laws: q.laws, got: l.map((s) => s.title) }));
    const r = await run(validate({ task: "ask", detail: DEEP, question: globalThis.Redact.run(it.q, {}).text }), { library, llm, progress: (s) => (row.stages ||= []).push([s, at()]), part: (p) => { if (!p.start) row.first ??= at(); }, deep: DEEP });
    const said = [r.message, r.title, ...r.sections.flatMap((s) => [s.heading, ...s.paragraphs.map((p) => p.text)]), ...r.gaps].filter(Boolean).join("\n").replace(/[\u064B-\u0652]/g, "");
    row.fabricated = await fabricated(r, seen);
    row.missing = it.must.filter((m) => !new RegExp(m).test(said));
    if (it.need) {
      row.lost = it.need.filter((a) => !r.sources.some((s) => sameArticle(s.url, a))).map((a) => a.join(" "));
      row.cases = r.sources.filter((s) => s.kind === "judgment").length;
      row.ok = !row.fabricated.length && !row.missing.length && !row.lost.length && row.cases >= it.cases; row.article = true; row.result = r;
    } else {
      row.article = !it.articles.length || it.expect === "absent" || r.sources.some((s) => sameArticle(s.url, it.articles[0]));
      const answered = ["answered", "partial"].includes(r.status);
      row.ok = !row.fabricated.length && !row.missing.length && row.article && (it.expect === "answer" ? answered : it.expect === "refuse" ? !answered : true);
      row.result = r;
    }
  } catch (e) {
    row.ok = false; row.error = e?.kind || e?.status || e?.message;
    if (outOfCredit(e)) stopped = "المفتاح مرفوض أو نفد الرصيد: " + (e?.message || "").slice(0, 200);
  }
  row.usd = +usd.toFixed(4); row.seconds = Math.round((Date.now() - t) / 1000); spent += usd;
  rows.push(row);
}

await ready();
const queue = [...items];
await Promise.all(Array.from({ length: 6 }, async () => { while (queue.length && !stopped) { if (spent + (busy + 1) * EACH > BUDGET) { stopped = `بلغ الاختبار سقف ${BUDGET} دولار`; break; } busy++; await one(queue.shift()); busy--; } }));
rows.sort((a, b) => a.id - b.id);
for (const v of new Set(rows.map((r) => r.model).filter(Boolean))) {
  const l = rows.filter((r) => r.model === v), avg = (k) => (l.reduce((a, r) => a + (r[k] || 0), 0) / l.length).toFixed(k === "usd" ? 3 : 0);
  console.log(`${v}: طابق ${l.filter((r) => r.ok).length} من ${l.length}، والكلفة ${avg("usd")}، والزمن ${avg("seconds")}، وأول فقرة ${avg("first")}`);
}
const fake = rows.filter((r) => r.fabricated?.length), good = rows.filter((r) => r.ok), sorted = (k) => rows.map((r) => r[k]).filter((x) => x != null).sort((a, b) => a - b), times = sorted("seconds"), firsts = sorted("first");
const md = [`# قياس المساعد`, ``, `- الأسئلة: ${rows.length} من ${items.length}`, `- المطابق لمشروع الجواب: ${good.length}`, `- الاستشهادات المختلقة: ${fake.length}`, `- الكلفة: ${spent.toFixed(2)} دولار (${(spent / Math.max(1, rows.length)).toFixed(3)} للسؤال)`, `- الزمن الأوسط: ${times[times.length >> 1] ?? 0} ث، وتسعة من كل عشرة دون ${times[Math.floor(times.length * 0.9)] ?? 0} ث`, `- أول فقرة تظهر: ${firsts[firsts.length >> 1] ?? 0} ث في الأوسط`, `- البحث بالمعنى: ${asked.near} طلبًا، تعذر منها ${asked.failed}`, stopped && `- توقف: ${stopped}`, ``,
  ...rows.filter((r) => !r.ok).map((r) => `- ${r.id}${r.model ? " (" + r.model + ")" : ""}. ${r.q} — ${r.error || [r.fabricated.join("؛ "), r.missing.length && "ناقص: " + r.missing.join("، "), r.lost?.length && "لم يستشهد بـ: " + r.lost.join("، "), !r.article && "لم يستشهد بالمادة المرجعية", `الحالة ${r.result.status}`].filter(Boolean).join(" | ")}`)].filter((x) => x !== false && x !== "").join("\n") + "\n";
mkdirSync(new URL("./out", import.meta.url), { recursive: true });
writeFileSync(new URL("./out/results.json", import.meta.url), JSON.stringify({ spent, stopped, rows }, null, 1));
writeFileSync(new URL("./out/summary.md", import.meta.url), md);
console.log(md);
if (process.env.CI) for (const x of gzipSync(JSON.stringify(rows)).toString("base64").match(/.{1,30000}/g)) console.log("RESULTS " + x); // الأجوبة كاملة في سجل التشغيل، مجزأة لأن السطر الطويل يُقطع
if (fake.length || stopped || !rows.length) process.exit(1);
