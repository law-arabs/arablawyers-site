// قياس المستندات بالنموذج الفعلي على eval/drafts.json: يمر الأمر بالحجب ثم بالخانة الواحدة كما يكتبه المشترك. له كلفة، ووسمه assistant-eval-drafts.
// يفشل عند استشهاد مختلق واحد. ONLY="1,4" لبعضها، وBUDGET سقف الإنفاق بالدولار.
import { gzipSync } from "node:zlib";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { localLibrary } from "./local.js";
import { score, table } from "./score.js";
import { run, validate } from "../lib/assistant.js";
import { claude, cost, outOfCredit } from "../lib/llm.js";

const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const CFG = JSON.parse(read("../../content/assistant.json")), only = (process.env.ONLY || "").split(/[^0-9]+/).map(Number).filter(Boolean);
const queue = JSON.parse(read("./drafts.json")).items.filter((x) => !only.length || only.includes(x.id)), BUDGET = Number(process.env.BUDGET || 5);
globalThis.Redact.vocab(read("../../static/redact-vocab.txt"));
const rows = [];
let spent = 0, stopped = "";
await Promise.all(Array.from({ length: 4 }, async () => {
  while (queue.length && !stopped) {
    if (spent > BUDGET) { stopped = `بلغ القياس سقف ${BUDGET} دولار`; break; }
    const it = queue.shift(), t = Date.now(), seen = new Map();
    let usd = 0, row;
    const llm = claude({ apiKey: process.env.ANTHROPIC_API_KEY, models: CFG.models, onUsage: (u) => { usd += cost(u); } });
    const library = { session() { const L = localLibrary.session(); return Object.assign(L, { retrieve: async (...a) => note(await localLibrary.retrieve.apply(L, a)), issues: async (...a) => note(await localLibrary.issues.apply(L, a)) }); } };
    const note = (l) => { for (const s of l) seen.set(s.url, s); return l; };
    try { const r = await run(validate({ task: "auto", question: globalThis.Redact.run(it.ask, {}).text }), { library, llm }); row = { ...(await score(it, r, seen)), result: r }; } catch (e) {
      row = { id: it.id, task: String(e?.kind || e?.status || e?.message), need: [], needAll: it.need.length, extra: 0, extraAll: it.extra.length, old: [], fabricated: [], missing: [], judgments: 0, articles: 0, other: 0, words: 0, dropped: 0, ok: false };
      if (outOfCredit(e)) stopped = "المفتاح مرفوض أو نفد الرصيد";
    }
    spent += usd; rows.push({ ...row, usd: +usd.toFixed(3), seconds: Math.round((Date.now() - t) / 1000) });
  }
}));
rows.sort((a, b) => a.id - b.id);
const md = `# قياس المستندات\n\n${table(rows)}\n- الكلفة: ${spent.toFixed(2)} دولار (${(spent / Math.max(1, rows.length)).toFixed(3)} للمستند)\n- الزمن الأوسط: ${rows.map((r) => r.seconds).sort((a, b) => a - b)[rows.length >> 1] ?? 0} ث\n${stopped ? `- توقف: ${stopped}\n` : ""}`;
mkdirSync(new URL("./out", import.meta.url), { recursive: true });
writeFileSync(new URL("./out/results.json", import.meta.url), JSON.stringify({ spent, stopped, rows }, null, 1));
writeFileSync(new URL("./out/summary.md", import.meta.url), md);
console.log(md);
if (process.env.CI) console.log("RESULTS " + gzipSync(JSON.stringify(rows)).toString("base64"));
if (stopped || !rows.length || rows.some((r) => r.fabricated.length)) process.exit(1);
