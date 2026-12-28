// قياس ترجمة الأجوبة بالنموذج الفعلي على مشاريع الأجوبة المعتمدة في eval/questions.json. له كلفة، وBUDGET سقفها بالدولار.
// يفشل إن بقيت فقرة لم تسلم أرقامها. والترجمات كاملة في سجل التشغيل ليقرأها محامٍ يعرف اللغتين.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { claude, cost } from "../lib/llm.js";
import { translate } from "../lib/translate.js";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), "utf8"));
const CFG = read("../../content/assistant.json"), LAWS = read("../../content/laws-en.json").laws, only = (process.env.ONLY || "3,6,9,20,25").split(/[^0-9]+/).map(Number).filter(Boolean);
const items = read("./questions.json").items.filter((x) => only.includes(x.id) && x.draft), BUDGET = Number(process.env.BUDGET || 0.5);
let spent = 0;
const llm = claude({ apiKey: process.env.ANTHROPIC_API_KEY, models: CFG.models, onUsage: (u) => { spent += cost(u); } }), rows = [];
for (const it of items) {
  if (spent + 0.1 > BUDGET) break;
  const parts = [it.q, ...it.draft.split(/\n+/)].filter((t) => t.trim()), en = await translate(llm, parts, LAWS);
  rows.push({ id: it.id, parts, en, lost: en.filter((x) => x === null).length });
}
const md = `# قياس الترجمة\n\n- الأجوبة: ${rows.length} من ${items.length}\n- الفقرات: ${rows.reduce((n, r) => n + r.parts.length, 0)}، لم يسلم منها ${rows.reduce((n, r) => n + r.lost, 0)}\n- الكلفة: ${spent.toFixed(3)} دولار\n\n${rows.map((r) => r.parts.map((p, i) => `${r.id}. ${p}\n   ${r.en[i] ?? "لم تسلم"}`).join("\n")).join("\n\n")}\n`;
mkdirSync(new URL("./out", import.meta.url), { recursive: true });
writeFileSync(new URL("./out/summary.md", import.meta.url), md);
console.log(md);
if (rows.length < items.length || rows.some((r) => r.lost)) process.exit(1);
