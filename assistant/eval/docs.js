// قياس تحليل الوثائق المرفوعة بالنموذج الفعلي على eval/docs.json (وثائق مختلقة). وسم assistant-eval-docs على طلب الدمج.
// يفشل إذا ورد اقتباس ليس في الوثيقة، أو نقص بيان مؤثر (مبلغ، مدة، ميعاد)، أو سقط نصف الفقرات في التحقق.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { localLibrary } from "./local.js";
import { run, validate } from "../lib/assistant.js";
import { claude, cost } from "../lib/llm.js";
import { norm } from "../lib/retrieve.js";

const read = (p) => readFileSync(new URL(p, import.meta.url), "utf8");
const CFG = JSON.parse(read("../../content/assistant.json")), DOCS = JSON.parse(read("./docs.json")).items;
globalThis.Redact.vocab(read("../../static/redact-vocab.txt"));
const flat = (s) => norm(s).replace(/[^0-9a-zء-ي]+/g, " ").trim();
const jobs = DOCS.flatMap((d) => [{ d, task: "summary", must: d.must }, { d, task: "summary", question: d.q, must: d.qmust }]).concat({ d: DOCS[0], task: "contract", side: "المستأجر", must: ["ثلاثة أشهر|3 أشهر"] });

const rows = await Promise.all(jobs.map(async ({ d, task, question, side, must }) => {
  let usd = 0;
  const row = { id: `${d.id}/${task}${question ? "/سؤال" : ""}` }, t = Date.now();
  try {
    const text = globalThis.Redact.run(d.text).text; // كما يخرج من المتصفح
    const llm = claude({ apiKey: process.env.ANTHROPIC_API_KEY, models: CFG.models, onUsage: (u) => { usd += cost(u); } });
    const r = await run(validate({ task, text, question, side }), { library: localLibrary, llm });
    const paras = r.sections.flatMap((s) => s.paragraphs), said = [r.title, ...r.sections.map((s) => s.heading), ...paras.map((p) => p.text), ...r.gaps].join("\n");
    const own = new Set(r.sources.filter((s) => s.kind === "contract").map((s) => s.n));
    row.bad = paras.flatMap((p) => p.cites).filter((c) => own.has(c.n) && !flat(text).includes(flat(c.quote))).map((c) => c.quote);
    row.missing = must.filter((m) => !new RegExp(m).test(said));
    row.noise = (said.replace(/\[[^\]]*\]/g, "").match(/[^\n]*(?:محجوب|حُجب|بديل(?:ين|ان)? )[^\n]*/g) || []).length; // تعليق على الحجب نفسه
    row.dropped = r.dropped; row.paragraphs = paras.length; row.result = r;
    row.ok = !row.bad.length && !row.missing.length && paras.length > r.dropped;
  } catch (e) { row.ok = false; row.error = e?.kind || e?.status || e?.message; }
  return { ...row, usd: +usd.toFixed(4), seconds: Math.round((Date.now() - t) / 1000) };
}));
const show = (r) => [`\n## ${r.ok ? "سليم" : "فيه نقص"}: ${r.id} (${r.usd} دولار، ${r.seconds} ث)`, r.error || `فقرات ${r.paragraphs}، حُذف ${r.dropped}، تعليق على الحجب ${r.noise}${r.missing.length ? "، ناقص: " + r.missing.join("، ") : ""}${r.bad.length ? "، اقتباس غير وارد: " + r.bad.join(" | ") : ""}`,
  ...(r.result ? [r.result.title, ...r.result.sections.flatMap((s) => [`### ${s.heading}`, ...s.paragraphs.map((p) => `- ${p.text}`)]), "### ما سكتت عنه", ...r.result.gaps.map((g) => "- " + g)] : [])].join("\n");
const md = `# قياس تحليل الوثائق\n\nالسليم ${rows.filter((r) => r.ok).length} من ${rows.length}، والكلفة ${rows.reduce((n, r) => n + r.usd, 0).toFixed(2)} دولار\n` + rows.map(show).join("\n") + "\n";
mkdirSync(new URL("./out", import.meta.url), { recursive: true });
writeFileSync(new URL("./out/summary.md", import.meta.url), md);
console.log(md);
if (rows.some((r) => !r.ok)) process.exitCode = 1;
