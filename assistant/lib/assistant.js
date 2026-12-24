// مسار الطلب: فحص الحجب ← خطة بحث ← استرجاع ← جواب ← تحقق (مع إعادة واحدة) ← حذف ما لم يثبت ← درجة السند.
import "../../static/redact.js";
import { ANSWER, PLAN, PLAN_SYSTEM, TASKS, TOOLS, sourceBlock, status } from "./prompts.js";
import { plainOk, problems, strength } from "./verify.js";

export const LIMITS = { question: 2000, text: 120000, facts: 30000 };
const PUBLIC = new Set(["ask", "summary", "compare"]);
const PRO = new Set(["contract", "reply", "claim", "draft"]);
/** كلفة كل خدمة من حصة المستخدم اليومية */
export const UNITS = { ask: 1, summary: 2, compare: 4, contract: 5, reply: 5, claim: 4, draft: 5 };

// مخاطبة السائل بحكم في حالته: مشورة لا تصدر إلا عن محامٍ مرخص
const ADVICE = /(?:^|[\s،.(])(?:و|ف)?(?:يحق لك|من حقك|لك الحق|لك أن|يجب عليك|عليك أن|أنصحك|ننصحك|أوصيك|نوصيك|ستكسب|ستربح|تستحق أنت|ارفع دعوى|بادر إلى|موقفك قوي|موقفك ضعيف)(?=$|[\s،.:)])/;

export class BadRequest extends Error {}

export function validate(input) {
  const task = input?.task;
  if (!PUBLIC.has(task) && !PRO.has(task)) throw new BadRequest("خدمة غير معروفة");
  const clean = { task, detail: input.detail === true };
  for (const [k, max] of [["question", LIMITS.question], ["text", LIMITS.text], ["facts", LIMITS.facts], ["side", 200], ["kind", 200]]) {
    const v = input[k];
    if (v === undefined || v === null || v === "") continue;
    if (typeof v !== "string") throw new BadRequest("حقل غير صالح");
    if (v.length > max) throw new BadRequest(`النص أطول من الحد المسموح (${max} حرف)`);
    const left = globalThis.Redact.leaks(v);
    if (left.length) throw new BadRequest(`بقي في النص بيان دال على شخص (${left.join("، ")}). احجبه ثم أعد الإرسال`);
    clean[k] = v.trim();
  }
  if (input.ref && typeof input.ref === "object") {
    if (typeof input.ref.law === "string" && input.ref.law.length < 300) clean.ref = { law: input.ref.law };
    else if (typeof input.ref.order === "string" && input.ref.order.length < 60) clean.ref = { order: input.ref.order };
  }
  const need = { ask: clean.question, summary: clean.ref || clean.text, compare: clean.ref?.law && clean.text, contract: clean.text, reply: clean.text || clean.facts, claim: clean.facts, draft: clean.facts }[task];
  if (!need) throw new BadRequest("بيانات الطلب ناقصة");
  if (task === "ask" && clean.question.length < 6) throw new BadRequest("اكتب السؤال كاملًا");
  return clean;
}
export const isPro = (task) => PRO.has(task);

/** يقسم نصًا مرفوعًا إلى مقاطع بحدود الأسطر حتى يُسند إلى موضع بعينه. */
export function split(text, label, size = 1200, prefix = "P", kind = "contract") {
  const out = [];
  let cur = "";
  const push = () => { if (cur.trim()) out.push({ id: `${prefix}${out.length + 1}`, kind, title: `${label}، المقطع ${out.length + 1}`, text: cur.trim(), url: "" }); cur = ""; };
  for (let line of text.split(/\n+/)) {
    // بند جديد يبدأ مقطعًا جديدًا متى طال السابق
    if (cur.length > 200 && /^\s*(?:(?:ال)?(?:بند|ماد[ةه])\s|(?:أولا|ثانيا|ثالثا|رابعا|خامسا|سادسا|سابعا|ثامنا|تاسعا|عاشرا)|\d+\s*[-.)–])/.test(line.replace(/[\u064B-\u0652]/g, ""))) push();
    while (line.length > size) { const at = line.lastIndexOf(" ", size) > size / 2 ? line.lastIndexOf(" ", size) : size; cur += line.slice(0, at); push(); line = line.slice(at); }
    if (cur.length + line.length > size) push();
    cur += line + "\n";
  }
  push();
  return out;
}

async function plan(llm, req) {
  const about = [req.question, req.kind, req.facts, req.text].filter(Boolean).join("\n").slice(0, 6000);
  try {
    const r = await llm.json({ role: "plan", system: PLAN_SYSTEM, user: `<نص>\n${about}\n</نص>`, schema: PLAN, maxTokens: 4000, effort: "low" });
    return { terms: (r.terms || []).slice(0, 12), laws: (r.laws || []).slice(0, 5) };
  } catch { return { terms: [], laws: [] }; } // البحث بألفاظ السائل يبقى متاحًا
}

/** progress(مرحلة) لإظهار ما يجري. llm.json يعيد كائنًا مطابقًا للشكل أو يرمي خطأ. */
export async function run(req, { library, llm, progress = () => {} }) {
  const T = TASKS[req.task];
  progress("search");
  let own = [], sources = [], docTitle = "";
  if (req.text) own = split(req.text, { compare: "النص المرفوع", contract: "العقد", reply: "مذكرة الخصم", summary: "الوثيقة" }[req.task] || "النص المرفوع");
  if (req.facts) own.push(...split(req.facts, "الوقائع", 700, "P", "text").map((x, i) => ({ ...x, id: `P${own.length + i + 1}` })));
  if (req.ref) {
    const d = await library.document(req.ref);
    if (!d) throw new BadRequest("الوثيقة غير موجودة في المكتبة");
    docTitle = d.title;
    sources = fit(d.items, req.task === "compare" ? 160000 : 200000);
  }
  let search = null;
  if (!["summary", "compare"].includes(req.task)) {
    search = { question: [req.question, req.kind].filter(Boolean).join(" ") || (req.facts || req.text || "").slice(0, 400), ...(await plan(llm, req)) };
    sources = await library.retrieve(search, req.task === "ask" ? {} : { laws: 14, judgments: 4, others: 2 });
  }
  const given = [req.question, req.facts, req.text, req.kind, req.side].filter(Boolean).join("\n");
  let all = [...own, ...sources];
  if (!all.length) return empty(req);

  progress("write");
  let out = await write(llm, T, req, all, docTitle);
  // النموذج يرى أن السند موجود ولم يُسترجع: جولة بحث ثانية واحدة
  if (search && out.search_again?.length && out.status !== "answered") {
    progress("search");
    const more = await library.retrieve({ question: out.search_again.join(" "), terms: search.terms, laws: search.laws }, { laws: 8, judgments: 3, others: 2 });
    const have = new Set(sources.map((s) => s.url));
    const add = more.filter((s) => !have.has(s.url)).map((s, i) => ({ ...s, id: `S${sources.length + i + 1}` }));
    if (add.length) { sources = [...sources, ...add]; all = [...own, ...sources]; progress("write"); out = await write(llm, T, req, all, docTitle); }
  }

  progress("verify");
  let checked = check(out, all, given, req.task);
  if (checked.rejected.length) {
    const again = await write(llm, T, req, all, docTitle, checked.rejected);
    const second = check(again, all, given, req.task);
    // تُعتمد الجولة الأسلم: الأقل رفضًا، ثم الأكثر فقرات ثابتة
    if (second.kept && (second.rejected.length < checked.rejected.length || second.kept > checked.kept)) { checked = second; out = again; }
  }
  return present(req, out, checked, all, given);
}

function fit(items, max) {
  let n = 0;
  const out = [];
  for (const x of items) { n += x.text.length; if (n > max) break; out.push(x); }
  return out;
}

function write(llm, T, req, all, docTitle, rejected) {
  const parts = [`<مصادر>\n${sourceBlock(all)}\n</مصادر>`, `تاريخ اليوم: ${new Date(Date.now() + 108e5).toISOString().slice(0, 10)}`];
  if (docTitle) parts.push(`الوثيقة: ${docTitle}`);
  parts.push(`المهمة: ${(req.text && T.doc) || T.how}`);
  // اسم الشخص الواحد يأخذ بديلًا لكل صيغة كُتب بها، فلا يُبنى على اختلاف البدائل شيء
  if (req.text || req.facts) parts.push("تنبيه: البدائل بين المعقوفين من أداة الحجب لا من الوثيقة. الشخص الواحد قد يأخذ أكثر من بديل لأن اسمه كُتب بصيغتين، و[محجوب] قد يكون كلمة عادية. فلا تعدّ اختلافها أو وجودها نقصًا ولا تعارضًا في الوثيقة، ولا تعلق عليها في الجواب ولا في gaps.");
  if (req.task === "ask") parts.push(`المطلوب: ${req.detail ? "مفصل" : "موجز"}`);
  if (req.kind) parts.push(`النوع: ${req.kind}`);
  if (req.side) parts.push(`الطرف الممثَّل: ${req.side}`);
  if (req.question) parts.push(`<سؤال>\n${req.question}\n</سؤال>`);
  if (rejected?.length) parts.push(`كتبتَ جوابًا سابقًا ورفض برنامج التحقق منه هذه الفقرات. أعد الجواب كاملًا مع تصحيحها أو تركها:\n${rejected.slice(0, 12).map((r) => `- "${r.text.slice(0, 200)}": ${r.why.join("؛ ")}`).join("\n")}`);
  return llm.json({ role: "answer", system: T.system, user: parts.join("\n\n"), schema: ANSWER, maxTokens: T.tokens, effort: "medium" });
}

function check(out, all, given, task) {
  const byId = new Map(all.map((s) => [s.id, s])), rejected = [];
  let kept = 0;
  const sections = (out.sections || []).map((sec) => ({
    ...sec,
    heading: plainOk(sec.heading || "", given) ? sec.heading || "" : "",
    paragraphs: (sec.paragraphs || []).filter((p) => {
      const why = problems(p, byId, given);
      if (!isPro(task) && ADVICE.test(p.text)) why.push("مخاطبة للسائل بحكم في حالته، والمطلوب بيان الحكم العام");
      // المادة الملغاة لا تُسند إليها فقرة إلا إن بيّنت إلغاءها
      if (p.cites?.some((c) => byId.get(c.src)?.validity?.state === "repealed") && !/ملغ|أُ?لغي|إلغاء/.test(p.text)) why.push("استناد إلى مادة ملغاة دون بيان إلغائها");
      if (why.length) { rejected.push({ text: p.text, why }); return false; }
      kept++;
      return true;
    }),
  })).filter((sec) => sec.paragraphs.length);
  return { sections, rejected, kept };
}

const NONE = "لم أجد في مكتبة الموقع نصًا يكفي للجواب عن هذا السؤال، ولا أخمّن حكمًا بلا سند.";
function empty(req, gaps = []) {
  return { task: req.task, status: "no_support", message: NONE, personal: false, title: "", sections: [], gaps, sources: [], tools: [], dropped: 0 };
}

function present(req, out, checked, all, given) {
  const gaps = (out.gaps || []).filter((g) => plainOk(g, given)).slice(0, 12);
  if (out.status === "out_of_scope" && !checked.kept) return { ...empty(req, gaps), status: "out_of_scope", message: "هذا الطلب خارج ما يجيب عنه المساعد، وهو الأنظمة السعودية المنشورة في الموقع.", personal: !!out.personal };
  if (!checked.kept) return { ...empty(req, gaps), personal: !!out.personal, dropped: checked.rejected.length };
  const byId = new Map(all.map((s) => [s.id, s])), order = [];
  const num = (id) => { let i = order.indexOf(id); if (i < 0) { order.push(id); i = order.length - 1; } return i + 1; };
  const sections = checked.sections.map((sec) => ({
    heading: sec.heading, kind: sec.kind,
    paragraphs: sec.paragraphs.map((p) => {
      const used = [...new Set(p.cites.map((c) => c.src))].map((id) => byId.get(id));
      return { text: p.text, ...(p.tag !== "none" && { tag: p.tag }), strength: strength(used), cites: p.cites.map((c) => ({ n: num(c.src), quote: c.quote })) };
    }),
  }));
  const sources = order.map((id, i) => {
    const s = byId.get(id);
    return { n: i + 1, kind: s.kind, title: s.title, ...(s.sub && { sub: s.sub }), url: s.url, status: s.past ? "حكم سابق لأنظمة صدرت بعده، وأرقام المواد فيه بحسب وقته" : status(s.validity), state: s.validity?.state || "", ...(s.validity?.source && { origin: s.validity.source }), ...(s.validity?.checked && { checked: s.validity.checked }) };
  });
  return {
    task: req.task,
    status: checked.rejected.length || out.status !== "answered" ? "partial" : "answered",
    personal: !!out.personal, title: plainOk(out.title || "", given) ? out.title || "" : "", sections, gaps, sources,
    tools: [...new Set(out.tools || [])].filter((t) => TOOLS[t]).slice(0, 2).map((t) => ({ url: TOOLS[t][0], title: TOOLS[t][1] })),
    draft: isPro(req.task), dropped: checked.rejected.length,
  };
}
