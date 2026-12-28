// قياس المستندات بالنموذج الفعلي على eval/drafts.json: يمر الأمر بالحجب ثم بالخانة الواحدة كما يكتبه المشترك. له كلفة، ووسمه assistant-eval-drafts.
// يفشل عند استشهاد مختلق واحد. ONLY="1,4" لبعضها، وBUDGET سقف الإنفاق بالدولار.
// SOURCES=1 (what=sources) يقف قبل الكتابة: يقيس وحده وصول المواد اللازمة إلى مصادر المستند، بعُشر الكلفة.
import { gzipSync } from "node:zlib";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { asked, ready, watched } from "./local.js";
import { score, table } from "./score.js";
import { run, validate } from "../lib/assistant.js";
import { claude, cost, outOfCredit } from "../lib/llm.js";
import { ANSWER } from "../lib/prompts.js";

const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const CFG = JSON.parse(read("../../content/assistant.json")), only = (process.env.ONLY || "").split(/[^0-9]+/).map(Number).filter(Boolean);
const queue = JSON.parse(read("./drafts.json")).items.filter((x) => !only.length || only.includes(x.id)).sort((a, b) => only.indexOf(a.id) - only.indexOf(b.id)), BUDGET = Number(process.env.BUDGET || 4), STOP = !!process.env.SOURCES, EACH = STOP ? 0.05 : 0.5, LANES = Math.min(4, Math.max(1, Math.floor(BUDGET / 2)));
// أعلى كلفة ممكنة لطلب واحد: مدخله بأقل من حرفين للوحدة، ومخرجه كاملًا. لا يُرسل طلب قد يتجاوز به المجموع السقف، ولو في وسط مستند
const most = (r) => ((r.system.length + r.user.length) / 1.8 * 2 + r.maxTokens * 10) / 1e6;
globalThis.Redact.vocab(read("../../static/redact-vocab.txt"));
const rows = [];
let spent = 0, held = 0, busy = 0, stopped = "";
await ready();
await Promise.all(Array.from({ length: LANES }, async () => {
  while (queue.length && !stopped) {
    if (spent + (busy + 1) * EACH > BUDGET) { stopped = `بلغ القياس سقف ${BUDGET} دولار`; break; }
    busy++;
    const it = queue.shift(), t = Date.now(), seen = new Map();
    let usd = 0, row;
    const llm = claude({ apiKey: process.env.ANTHROPIC_API_KEY, models: CFG.models, onUsage: (u) => { usd += cost(u); spent += cost(u); } }), send = llm.json;
    llm.json = async (r) => {
      if (STOP && r.schema === ANSWER) throw { titles: [...r.user.matchAll(/<مصدر [^>]*العنوان="([^"]+)"/g)].map((m) => m[1]) };
      const m = most(r);
      if (spent + held + m > BUDGET) { stopped = `بلغ القياس سقف ${BUDGET} دولار`; throw new Error("السقف"); }
      held += m;
      try { return await send(r); } finally { held -= m; }
    };
    const library = watched(seen);
    try { const r = await run(validate({ task: "auto", question: globalThis.Redact.run(it.ask, {}).text }), { library, llm }); row = { ...(await score(it, r, seen)), result: r, found: [...seen.values()].map((s) => s.title) }; } catch (e) {
      const at = (g) => g.some(([law, n]) => e?.titles?.some((x) => x.startsWith(`المادة (${n}) من ${law.replaceAll("_", " ")}`)));
      row = { id: it.id, task: e?.titles ? "المصادر" : String(e?.kind || e?.status || e?.message), need: it.need.filter((g) => !at(g)).map((g) => g.map((a) => a.join(" ")).join(" أو ")), needAll: it.need.length, extra: it.extra.filter(at).length, extraAll: it.extra.length, old: [], fabricated: [], missing: [], judgments: 0, articles: 0, other: 0, words: 0, dropped: 0, ok: false, ...(e?.titles && { found: e.titles, ok: it.need.every(at), form: true, taskOk: true }) };
      if (outOfCredit(e)) stopped = "المفتاح مرفوض أو نفد الرصيد";
    }
    busy--; rows.push({ ...row, usd: +usd.toFixed(3), seconds: Math.round((Date.now() - t) / 1000) });
  }
}));
rows.sort((a, b) => a.id - b.id);
const md = `# قياس المستندات\n\n${table(rows)}\n- الكلفة: ${spent.toFixed(2)} دولار (${(spent / Math.max(1, rows.length)).toFixed(3)} للمستند)\n- الزمن الأوسط: ${rows.map((r) => r.seconds).sort((a, b) => a - b)[rows.length >> 1] ?? 0} ث\n- البحث بالمعنى: ${asked.near} طلبًا، تعذر منها ${asked.failed}\n${stopped ? `- توقف: ${stopped}\n` : ""}`;
mkdirSync(new URL("./out", import.meta.url), { recursive: true });
writeFileSync(new URL("./out/results.json", import.meta.url), JSON.stringify({ spent, stopped, rows }, null, 1));
writeFileSync(new URL("./out/summary.md", import.meta.url), md);
console.log(md);
if (process.env.CI) console.log("RESULTS " + gzipSync(JSON.stringify(rows)).toString("base64"));
if (stopped || !rows.length || rows.some((r) => r.fabricated.length)) process.exit(1);
