// مسار الطلب: فحص الحجب ← خطة بحث ← استرجاع ← جواب ← تحقق (مع إعادة واحدة) ← حذف ما لم يثبت ← درجة السند.
import "../../static/redact.js";
import { articleRefs } from "./refs.js";
import { ANSWER, DEEP_SYSTEM, GRADE, GRADE_SYSTEM, ISSUES, ISSUES_SYSTEM, PLAN, PLAN_SYSTEM, ROUTE, ROUTE_SYSTEM, TASKS, TOOLS, sourceBlock, status } from "./prompts.js";
import { paragraphs } from "./partial.js";
import { sums } from "./sums.js";
import { plainOk, problems, strength } from "./verify.js";

export const LIMITS = { question: 2000, text: 120000, facts: 30000, prev: 60000 };
// auto: يكتب المستخدم طلبه في خانة واحدة، ويحدد النموذج الخدمة (route)
const PUBLIC = new Set(["auto", "ask", "summary", "compare", "translate"]);
const PRO = new Set(["contract", "defence", "reply", "claim", "appeal", "notice", "opinion", "study", "draft", "revise"]);
/** كلفة كل خدمة من حصة المستخدم اليومية */
export const UNITS = { auto: 1, ask: 1, summary: 2, compare: 4, contract: 5, defence: 5, reply: 5, claim: 5, appeal: 5, notice: 3, opinion: 5, study: 5, draft: 5, revise: 4, translate: 1 };

// مخاطبة السائل بحكم في حالته: مشورة لا تصدر إلا عن محامٍ مرخص
const ADVICE = /(?:^|[\s،.(])(?:و|ف)?(?:يحق لك|من حقك|لك الحق|لك أن|يجب عليك|عليك أن|أنصحك|ننصحك|أوصيك|نوصيك|ستكسب|ستربح|تستحق أنت|ارفع دعوى|بادر إلى|موقفك قوي|موقفك ضعيف)(?=$|[\s،.:)])/;

export class BadRequest extends Error {}

function str(v, max) {
  if (v === undefined || v === null || v === "") return "";
  if (typeof v !== "string") throw new BadRequest("حقل غير صالح");
  if (v.length > max) throw new BadRequest(`النص أطول من الحد المسموح (${max} حرف)`);
  const left = globalThis.Redact.leaks(v);
  if (left.length) throw new BadRequest(`بقي في النص بيان دال على شخص (${left.join("، ")}). احجبه ثم أعد الإرسال`);
  return v.trim();
}

export function validate(input) {
  const task = input?.task;
  if (!PUBLIC.has(task) && !PRO.has(task)) throw new BadRequest("خدمة غير معروفة");
  const clean = { task, detail: input.detail === true };
  for (const [k, max] of [["question", LIMITS.question], ["text", LIMITS.text], ["facts", LIMITS.facts], ["prev", LIMITS.prev], ["side", 200], ["kind", 200]]) {
    // الأمر بمستند يحمل وقائعه معه، فحده أطول من حد السؤال
    const v = str(input[k], k === "question" && (task === "auto" || PRO.has(task)) ? LIMITS.facts : max);
    if (v) clean[k] = v;
  }
  // ما سبق في المحادثة: يُفهم به السؤال التالي، ولا يُسند إليه حكم
  if (input.history !== undefined) {
    if (!Array.isArray(input.history) || input.history.length > 6) throw new BadRequest("حقل غير صالح");
    clean.history = input.history.map((h) => ({ q: str(h?.q, LIMITS.facts), a: str(h?.a, 8000) })).filter((h) => h.q);
  }
  // مصادر الجواب السابق: روابط وأرقام من الموقع، لا نصوص. يجلب الخادم نصوصها بنفسه
  if (Array.isArray(input.refs)) clean.refs = input.refs.slice(0, 40).filter((x) => typeof x?.u === "string" && x.u.length < 600).map((x) => ({ u: x.u, ...(Number.isInteger(x.i) && x.i >= 0 && { i: x.i }) }));
  if (input.ref && typeof input.ref === "object") {
    if (typeof input.ref.law === "string" && input.ref.law.length < 300) clean.ref = { law: input.ref.law };
    else if (typeof input.ref.order === "string" && input.ref.order.length < 60) clean.ref = { order: input.ref.order };
  }
  // الترجمة: فقرات جواب سابق كما خرجت من العامل
  if (task === "translate") {
    if (!Array.isArray(input.parts) || !input.parts.length || input.parts.length > 80) throw new BadRequest("حقل غير صالح");
    const parts = input.parts.map((p) => str(p, 4000));
    if (parts.some((p) => !p) || parts.join("").length > 40000) throw new BadRequest("النص أطول من حد الترجمة");
    return { task, parts };
  }
  // المستند يُكتب من الأمر نفسه إن لم تُفرد وقائعه
  if (PRO.has(task) && !clean.facts && !["contract", "revise"].includes(task) && clean.question) { clean.facts = clean.question; delete clean.question; }
  const need = { auto: clean.question, defence: clean.facts, appeal: clean.facts || clean.text, notice: clean.facts, opinion: clean.facts || clean.text, study: clean.facts || clean.text, revise: clean.question && clean.prev, ask: clean.question, summary: clean.ref || clean.text, compare: clean.ref?.law && clean.text, contract: clean.text, reply: clean.text || clean.facts, claim: clean.facts, draft: clean.facts }[task];
  if (!need) throw new BadRequest("بيانات الطلب ناقصة");
  if (["ask", "auto"].includes(task) && clean.question.length < 6 && !clean.history?.length) throw new BadRequest("اكتب السؤال كاملًا");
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
    return { terms: (r.terms || []).slice(0, 12), laws: (r.laws || []).slice(0, 5), articles: r.articles || [], issues: r.issues || [] };
  } catch { return { terms: [], laws: [] }; } // البحث بألفاظ السائل يبقى متاحًا
}

/** يقدّر نموذج الجواب صلة كل حكم بالمسألة من موضعه في الأسباب (Library.best). ونموذج الخطة أرخص لكنه يُبقي كثيرًا مما لا يفصل فيها (eval/rulings.js) */
const grader = (llm) => async (issue, parts) => {
  const r = await llm.json({ role: "answer", system: GRADE_SYSTEM, user: `<مسألة>\n${issue.slice(0, 1200)}\n</مسألة>\n${parts.map((p, i) => `<حكم رقم="${i + 1}">\n${p.slice(0, 1100)}\n</حكم>`).join("\n")}`, schema: GRADE, maxTokens: 6000, effort: "low" });
  const out = parts.map(() => 0);
  for (const { n, g } of r.grades || []) if (n >= 1 && n <= out.length) out[n - 1] = g;
  return out;
};

/** أكثر المواد ذكرًا بأرقامها وأنظمتها في الأحكام، وما كثر ذكره في أحكام مختلفة أولى. و«من النظام» بلا اسم: نظام المسألة إن كان واحدًا */
const quoted = (sources, laws = []) => {
  const name = (l) => (/^(?:ال|لل|بال)نظام(?:\s|$)/.test(l) ? (laws.length === 1 ? laws[0].replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي") : "") : l.split(/\s+(?:نصت|نص|التي|الذي|المتضمنه|والتي|هو|علي|حيث|فان|وحيث|الصادر)(?=\s|$)/)[0].split(/\s+/).slice(0, 6).join(" "));
  const n = new Map();
  for (const s of sources) if (s.kind === "judgment" && !s.past) for (const k of new Set(articleRefs(s.text).filter((r) => r.law && name(r.law)).map((r) => `المادة (${r.n}) من ${name(r.law)}`))) n.set(k, (n.get(k) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]).map(([k]) => k);
};

/** من كل مسألة أولها ثم ثانيها، فلا تستأثر الأولى بالحد */
const turns = (lists) => Array.from({ length: Math.max(0, ...lists.map((l) => l.length)) }, (_, n) => lists.map((l) => l[n]).filter(Boolean)).flat();

const past = (req) => (req.history?.length ? `<محادثة_سابقة>\n${req.history.map((h) => `المستخدم: ${h.q.slice(0, 1500)}\nالمساعد: ${h.a.slice(0, 2500)}`).join("\n")}\n</محادثة_سابقة>` : "");
// إن تعذر النموذج: أمر الكتابة ظاهر من فعله، وما سواه سؤال
const VERB = /(?:^|\s)(?:ا?كتب|أكتب|اكتبي|أعد|اعد|أعدّ|جهز|جهّز|صغ|صُغ|حرر|حرّر|سوي?|سوّ|ابغى|أبغى|ابي|أبي|أريد|اريد)\s+(?:لي\s+|لنا\s+)?(?:ال)?(مذكر|لائح|صحيف|دعوى|إنذار|انذار|خطاب|عقد|اتفاقي|رأي|راي|اعتراض|استئناف)/;
const NOUN = { مذكر: "defence", لائح: "claim", صحيف: "claim", دعوى: "claim", إنذار: "notice", انذار: "notice", خطاب: "notice", عقد: "draft", اتفاقي: "draft", رأي: "opinion", راي: "opinion", اعتراض: "appeal", استئناف: "appeal" };
export function guess(req) {
  const m = VERB.exec(req.question || "");
  if (/لائحة\s+(?:اعتراض|استئناف)/.test(req.question || "") && m) return "appeal";
  return m ? NOUN[m[1]] : req.text ? "summary" : "ask";
}

/** يفهم الطلب المكتوب في خانة واحدة، ويعيده طلبًا بخدمة معينة وخطة بحثه. */
export async function route(llm, req, study = true) {
  let r = null;
  const user = [past(req), req.prev && "<حال>في المحادثة مسودة سابقة</حال>", req.text && `<مرفق>\n${req.text.slice(0, 3000)}\n</مرفق>`, `<طلب>\n${req.question.slice(0, 8000)}\n</طلب>`].filter(Boolean).join("\n\n");
  try { r = await llm.json({ role: "plan", system: ROUTE_SYSTEM, user, schema: ROUTE, maxTokens: 6000, effort: "low" }); } catch { /* يبقى التقدير باللفظ */ }
  let task = r?.task || guess(req);
  if (!TASKS[task]) task = "ask";
  if (task === "revise" && !req.prev) task = guess(req);
  if (["contract", "summary"].includes(task) && !req.text) task = task === "contract" ? "draft" : "ask";
  if (task === "reply" && !req.text) task = "defence";
  // من لا تُتاح له دراسة القضية يُجاب جوابًا عامًا كما كان، ولا يُرد سؤاله لأنه روى واقعته
  if (task === "study" && !study) task = "ask";
  // صياغة السؤال مستقلًا لا تحمل رقمًا لم يقله السائل: تُستعمل في البحث وحده، ويبقى لفظه هو المعروض للنموذج
  const out = { ...req, task, kind: req.kind || (r?.kind || "").trim().slice(0, 200), side: req.side || (r?.side || "").trim().slice(0, 200), plan: { question: (r?.question || req.question).slice(0, 600), terms: (r?.terms || []).slice(0, 12), laws: (r?.laws || []).slice(0, 5), articles: r?.articles || [], issues: r?.issues || [] } };
  if (PRO.has(task) && !["contract", "revise"].includes(task)) { out.facts = req.question; delete out.question; }
  return out;
}

/** مسائل المستند من النموذج الأقوى: جودة الأسانيد تتوقف على حسن تقسيمها. */
async function issues(llm, req, system = ISSUES_SYSTEM) {
  const about = [req.kind && `المستند: ${req.kind}`, req.side && `لمصلحة: ${req.side}`, req.question && `الطلب: ${req.question}`, req.facts && `<وقائع>\n${req.facts.slice(0, 20000)}\n</وقائع>`, req.text && `<مرفق>\n${req.text.slice(0, 40000)}\n</مرفق>`, req.prev && `<مسودة>\n${req.prev.slice(0, 20000)}\n</مسودة>`].filter(Boolean).join("\n");
  try { return ((await llm.json({ role: "answer", system, user: about, schema: ISSUES, maxTokens: 8000, effort: "low" })).issues || []).slice(0, 6); } catch { return []; }
}

/**
 * progress(مرحلة، ما وُجد) لإظهار ما يجري. llm.json يعيد كائنًا مطابقًا للشكل أو يرمي خطأ.
 * part({start} أو {section, heading, kind, paragraph}) يستقبل فقرات جواب السؤال فور ثبوت كل منها، والنتيجة الكاملة بعدها هي المعتمدة.
 * gate(خدمة) يُستدعى بعد معرفة الخدمة في الطلب المفتوح: يعيد null للإذن، أو نتيجة تُعرض مكانها (بلا صلاحية أو حصة).
 */
export async function run(req, { library: base, llm, progress = () => {}, part, gate = async () => null, deep = false, study = true }) {
  const library = base.session ? base.session() : base;
  if (req.task === "auto") {
    progress("understand");
    req = await route(llm, req, study);
    const stop = await gate(req.task, req);
    if (stop) return stop;
  }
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
    if (!req.plan) progress("understand");
    search = req.plan || { question: [req.question, req.kind].filter(Boolean).join(" ") || (req.facts || req.text || "").slice(0, 400), ...(await plan(llm, req)) };
    progress("search");
    // السؤال بلفظ صاحبه يُبحث مع صياغته الفصيحة، فقد يسمي مادة أو نظامًا
    if (req.task === "ask") {
      const q = { ...search, question: [...new Set([search.question, req.question])].join(" ").slice(0, 2400), near: [search.question, req.question] }, wide = deep && req.detail;
      // البحث التفصيلي: يخطط له النموذج الأقوى، وتُضم مواد كل مسألة كالمستند. وإن تعذر بقيت خطة السؤال
      const planned = wide ? await issues(llm, { question: search.question + "\n" + req.question }, DEEP_SYSTEM) : [];
      const parts = (planned.length ? planned : search.issues || []).filter((x) => x?.t).slice(0, planned.length ? 6 : 5);
      if (planned.length) search = { ...search, issues: planned, articles: [...new Set([...turns(planned.map((x) => x.articles || [])), ...(search.articles || [])])] };
      // السؤال الذي يجمع مسائل يُبحث مسألةً مسألة، وإلا غلبت ألفاظ إحداها على سائرها
      sources = parts.length > 1 ? await library.issues(parts, q, { laws: 5, others: 1, max: wide ? 34 : req.detail ? 26 : 18, cases: req.detail ? 10 : 8, grade: grader(llm) })
        : await library.retrieve(q, req.detail ? { laws: 12, judgments: 6, others: 5 } : {});
      if (parts.length < 2 && library.applied) {
        // أحكام طبّقت أقرب المواد إلى السؤال: صلتها أوثق مما وافق ألفاظه وحدها
        const have = new Set(sources.map((s) => s.url)), more = await library.applied(sources.filter((s) => s.kind === "article").slice(0, 3), { t: search.question, terms: search.terms }, 2);
        sources = [...sources, ...more.filter((s) => !have.has(s.url))].map((s, i) => ({ ...s, id: `S${i + 1}` }));
        const best = library.reasons && (await library.best({ t: search.question, terms: search.terms }, sources.filter((s) => s.kind === "judgment"), grader(llm), req.detail ? 8 : 6));
        if (best) sources = [...sources.filter((s) => s.kind !== "judgment"), ...best].map((s, i) => ({ ...s, id: `S${i + 1}` }));
      }
      // مواد رشحتها الخطة ولم يبلغها البحث: تُضم إن وُجدت في المكتبة ووافق نصها السؤال
      if (search.articles?.length && library.suggested) sources = [...sources, ...(await (wide ? library.suggested(search.articles, { ...q, issues: search.issues }, sources, 8, 16) : library.suggested(search.articles, q, sources)))].map((s, i) => ({ ...s, id: `S${i + 1}` }));
      // والمواد التي طبقتها الأحكام المختارة تُضم بنصها النافذ، فلا تُنقل المادة من حكم
      if (library.reasons) sources = [...sources, ...(await library.suggested(quoted(sources, search.laws), q, sources, 6, 12))].map((s, i) => ({ ...s, id: `S${i + 1}` }));
    }
    else {
      const list = await issues(llm, req);
      sources = list.length ? await library.issues(list, search, { grade: grader(llm) }) : await library.retrieve(search, { laws: 14, judgments: 4, others: 2 });
      // ما رشحه النموذج لكل مسألة ولم يبلغه البحث: لا يُقبل إلا الموجود النافذ الذي يوافق نصه المسائل
      const named = turns(list.map((x) => x.articles || [])).concat(search.articles || []);
      if (named.length && library.suggested) sources = [...sources, ...(await library.suggested([...new Set(named)], { ...search, issues: list }, sources, 8, 16))].map((s, i) => ({ ...s, id: `S${i + 1}` }));
    }
  }
  // المحادثة المتصلة: أسانيد ما سبق تبقى متاحة لما يليه
  if (search && req.refs?.length && library.cited) {
    const old = (await library.cited(req.task === "ask" ? req.refs.slice(0, 8) : req.refs)).filter(Boolean), have = new Set(old.map((s) => s.url));
    sources = [...old, ...sources.filter((s) => !have.has(s.url))].slice(0, 60).map((s, i) => ({ ...s, id: `S${i + 1}` }));
  }
  const given = [req.question, req.facts, req.text, req.prev, ...(req.plan ? [] : [req.kind, req.side]), ...(req.history || []).map((h) => h.q)].filter(Boolean).join("\n");
  let all = [...own, ...sources];
  if (!all.length) return empty(req);

  const quick = req.task === "ask"; // السؤال: تُعرض كل فقرة فور ثبوتها، ولا يُعاد الجواب كله لأجل بعضه
  // ما وُجد يُعرض بروابطه قبل الكتابة، فيبدأ القارئ به
  progress("write", quick ? sources.filter((s) => s.kind !== "absent").map((s) => ({ kind: s.kind, title: s.title, url: s.url })) : undefined);
  const live = quick && part ? stream(all, given, req.task, part) : undefined;
  let out = await write(llm, T, req, all, docTitle, { onText: live });
  // النموذج يرى أن السند موجود ولم يُسترجع: جولة بحث ثانية واحدة
  if (search && out.search_again?.length && out.status !== "answered") {
    progress("search");
    const more = await library.retrieve({ question: out.search_again.join(" "), terms: quick ? [] : search.terms, laws: search.laws }, { laws: 8, judgments: 3, others: 2 });
    const have = new Set(sources.map((s) => s.url));
    const add = more.filter((s) => !have.has(s.url)).map((s, i) => ({ ...s, id: `S${sources.length + i + 1}` }));
    if (add.length) {
      sources = [...sources, ...add]; all = [...own, ...sources];
      progress("write");
      const done = quick && check(out, all, given, req.task).kept;
      if (!done) out = await write(llm, T, req, all, docTitle, { onText: quick && part ? stream(all, given, req.task, part) : undefined });
      else {
        // ما ثبت باقٍ، ويُكتب الناقص وحده من المصادر الجديدة
        const extra = await write(llm, T, req, add, docTitle, { add: out }).catch(() => null);
        if (extra?.sections?.some((s) => s.paragraphs?.length)) out = { ...out, status: extra.status === "answered" ? "answered" : out.status, sections: [...out.sections, ...extra.sections], gaps: extra.gaps || [] };
      }
    }
  }

  progress("verify");
  let checked = check(out, all, given, req.task);
  if (checked.rejected.length) {
    // والمستند كذلك إن قلّ المردود منه: إعادته كلها تضاعف مدته
    const few = checked.rejected.length <= Math.max(1, checked.kept / 5);
    const again = checked.kept && (quick || few) ? await repair(llm, T, req, all, docTitle, out, checked.rejected) : await write(llm, T, req, all, docTitle, { rejected: checked.rejected });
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

/** قارئ النص أثناء كتابته: لا يمرر إلا فقرة اجتازت الفحص نفسه الذي يجتازه الجواب الكامل. */
function stream(all, given, task, part) {
  const byId = new Map(all.map((s) => [s.id, s])), N = numbering(all), read = paragraphs((x) => {
    if (faults(x.paragraph, byId, given, task).length) return;
    part({ section: x.section, heading: plainOk(x.heading, given) ? x.heading : "", kind: x.kind, paragraph: N.par(x.paragraph), sources: N.sources() });
  });
  part({ start: true });
  return (d) => { if (d === null) part({ start: true }); read(d); };
}

/** rejected: إعادة الجواب كله. fix: إعادة الفقرات المردودة وحدها. add: إكمال جواب سابق بما نقصه. */
function write(llm, T, req, all, docTitle, { rejected, fix, add, onText } = {}) {
  const parts = [`<مصادر>\n${sourceBlock(all)}\n</مصادر>`, `تاريخ اليوم: ${new Date(Date.now() + 108e5).toISOString().slice(0, 10)}`];
  if (docTitle) parts.push(`الوثيقة: ${docTitle}`);
  parts.push(`المهمة: ${(req.text && T.doc) || T.how}`);
  // اسم الشخص الواحد يأخذ بديلًا لكل صيغة كُتب بها، فلا يُبنى على اختلاف البدائل شيء
  if (req.text || req.facts) parts.push("تنبيه: البدائل بين المعقوفين من أداة الحجب لا من الوثيقة. الشخص الواحد قد يأخذ أكثر من بديل لأن اسمه كُتب بصيغتين، و[محجوب] قد يكون كلمة عادية. فلا تعدّ اختلافها أو وجودها نقصًا ولا تعارضًا في الوثيقة، ولا تعلق عليها في الجواب ولا في gaps.");
  if (req.task === "ask") parts.push(`المطلوب: ${req.detail ? "مفصل" : "موجز"}`);
  if (req.history?.length) parts.push(`${past(req)}\nالمحادثة السابقة لفهم المراد وحده. لا تُسند إليها حكمًا، ولا تكرر ما فيها.`);
  if (req.prev) parts.push(`<مسودة>\n${req.prev}\n</مسودة>`);
  if (req.kind) parts.push(`النوع: ${req.kind}`);
  if (req.side) parts.push(`الطرف الممثَّل: ${req.side}`);
  if (req.question) parts.push(`<سؤال>\n${req.question}\n</سؤال>`);
  if (rejected?.length) parts.push(`كتبتَ جوابًا سابقًا ورفض برنامج التحقق منه هذه الفقرات. أعد الجواب كاملًا مع تصحيحها أو تركها:\n${rejected.slice(0, 12).map((r) => `- "${r.text.slice(0, 200)}": ${r.why.join("؛ ")}`).join("\n")}`);
  if (fix) parts.push(`كتبتَ جوابًا ورفض برنامج التحقق منه الفقرات الآتية. أعد كتابتها وحدها مصححة، بترتيبها وعددها، في قسم واحد. وما لا يصح له سند في المصادر أعلاه فاكتب مكانه ما يسنده منها في المسألة نفسها. واجعل gaps وsearch_again وnext فارغة:\n${fix.map((r, i) => `${i + 1}) "${r.text}": ${r.why.join("؛ ")}`).join("\n")}`);
  if (add) parts.push(`<جواب_سابق>\n${add.sections.map((s) => [s.heading, ...s.paragraphs.map((p) => p.text)].filter(Boolean).join("\n")).join("\n")}\n</جواب_سابق>\nهذا الجواب ثابت وسيُعرض كما هو. والمصادر أعلاه نتيجة بحث ثان عما نقصه:\n${(add.gaps || []).map((g) => "- " + g).join("\n")}\nاكتب الأقسام التي تسد هذا النقص وحده بعناوينها، بلا تكرار لما سبق. وإن لم يكن في المصادر ما يسده فاترك sections فارغة. واجعل gaps ما بقي ناقصًا بعد ذلك، وstatus = answered إن اكتمل الجواب.`);
  return llm.json({ role: "answer", ...(onText && { onText }), system: T.system, user: parts.join("\n\n"), schema: ANSWER, maxTokens: T.tokens, effort: req.task === "ask" && !req.detail ? "low" : "medium" });
}

/** أسباب رد الفقرة، فارغة إذا سلمت */
function faults(p, byId, given, task) {
  const why = problems(p, byId, given);
  if (!isPro(task) && ADVICE.test(p.text)) why.push("مخاطبة للسائل بحكم في حالته، والمطلوب بيان الحكم العام");
  // المادة الملغاة لا تُسند إليها فقرة إلا إن بيّنت إلغاءها
  if (p.cites?.some((c) => byId.get(c.src)?.validity?.state === "repealed") && !/ملغ|أُ?لغي|إلغاء/.test(p.text)) why.push("استناد إلى مادة ملغاة دون بيان إلغائها");
  if (/[:：]\s*$/.test(p.text)) why.push("فقرة تنتهي بنقطتين دون ما بعدها، فأكملها أو أنهها بجملة تامة");
  return why;
}

function check(out, all, given, task) {
  const byId = new Map(all.map((s) => [s.id, s])), rejected = [];
  let kept = 0;
  if (isPro(task)) given += "\n" + sums((out.sections || []).flatMap((s) => (s.paragraphs || []).map((p) => p.text)), given).join(" ؛ ");
  const sections = (out.sections || []).map((sec, si) => ({
    ...sec,
    heading: plainOk(sec.heading || "", given) ? sec.heading || "" : "",
    paragraphs: (sec.paragraphs || []).filter((p, pi) => {
      const why = faults(p, byId, given, task);
      if (why.length) { rejected.push({ text: p.text, why, p, at: [si, pi] }); return false; }
      kept++;
      return true;
    }),
  })).filter((sec) => sec.paragraphs.length);
  return { sections, rejected, kept };
}

/** يعيد كتابة الفقرات المردودة وحدها من مصادرها، ثم يضعها مواضعها. ما لم يُصحح يبقى مردودًا. */
async function repair(llm, T, req, all, docTitle, out, rejected) {
  const ids = new Set(rejected.flatMap((r) => (r.p.cites || []).map((c) => c.src))), src = all.filter((s) => ids.has(s.id));
  const fix = await write(llm, T, req, src.length ? src : all, docTitle, { fix: rejected }).catch(() => null);
  const good = (fix?.sections || []).flatMap((s) => s.paragraphs || []);
  if (!good.length) return out;
  // في المستند ترتيب الدفوع جزء منه: إن اختلف العدد لم يُعرف مثيل كل فقرة
  if (isPro(req.task) && good.length !== rejected.length) return out;
  const sections = out.sections.map((s) => ({ ...s, paragraphs: [...s.paragraphs] }));
  // المردود يُستبدل بمثيله ترتيبًا، وما نقص يبقى كما كان فيُحذف في الفحص الأخير
  rejected.forEach((r, i) => { if (good[i]) sections[r.at[0]].paragraphs[r.at[1]] = good[i]; });
  return { ...out, sections };
}

/** يرقّم المصادر بترتيب ورودها. دالة واحدة لما يُعرض أثناء الكتابة ولما يُعرض بعدها، فلا يتغير شكل الفقرة. */
function numbering(all) {
  const byId = new Map(all.map((s) => [s.id, s])), order = [];
  const num = (id) => { let i = order.indexOf(id); if (i < 0) { order.push(id); i = order.length - 1; } return i + 1; };
  return {
    par: (p) => ({ text: p.text, ...(p.tag !== "none" && { tag: p.tag }), strength: strength([...new Set(p.cites.map((c) => c.src))].map((id) => byId.get(id))), cites: p.cites.map((c) => ({ n: num(c.src), quote: c.quote })) }),
    sources: () => order.map((id, i) => {
      const s = byId.get(id);
      return { n: i + 1, kind: s.kind, title: s.title, ...(s.sub && { sub: s.sub }), url: s.url, ...(Number.isInteger(s.i) && { i: s.i }), status: s.past ? "حكم سابق لأنظمة صدرت بعده، وأرقام المواد فيه بحسب وقته" : status(s.validity), state: s.validity?.state || "", ...(s.validity?.source && { origin: s.validity.source }), ...(s.validity?.checked && { checked: s.validity.checked }) };
    }),
  };
}

const NONE = "لم أجد في مكتبة الموقع نصًا يكفي للجواب عن هذا السؤال، ولا أخمّن حكمًا بلا سند.";
function empty(req, gaps = []) {
  return { task: req.task, status: "no_support", message: NONE, personal: false, title: "", sections: [], gaps, sources: [], tools: [], dropped: 0 };
}

function present(req, out, checked, all, given) {
  const gaps = (out.gaps || []).filter((g) => plainOk(g, given)).slice(0, 12);
  // المحامي يعرف أي دفع سقط من مسودته، فقد يكون ركنًا فيها
  if (isPro(req.task)) for (const r of checked.rejected) { const head = r.text.split(/[.:،]/)[0].slice(0, 90); gaps.push(`حُذفت فقرة لم تجتز مطابقة السند${plainOk(head, given) ? `، مطلعها: "${head}"` : ""}. راجع ترتيب ما بعدها، واستوفها بسندها إن لزمت.`); }
  if (out.status === "out_of_scope" && !checked.kept) return { ...empty(req, gaps), status: "out_of_scope", message: "هذا الطلب خارج ما يجيب عنه المساعد، وهو الأنظمة السعودية المنشورة في الموقع.", personal: !!out.personal };
  if (!checked.kept) return { ...empty(req, gaps), personal: !!out.personal, dropped: checked.rejected.length };
  const N = numbering(all);
  const sections = checked.sections.map((sec) => ({ heading: sec.heading, kind: sec.kind, paragraphs: sec.paragraphs.map(N.par) })), sources = N.sources();
  return {
    task: req.task,
    status: checked.rejected.length || out.status !== "answered" ? "partial" : "answered",
    personal: !!out.personal, title: plainOk(out.title || "", given) ? out.title || "" : "", sections, gaps, sources,
    tools: [...new Set(out.tools || [])].filter((t) => TOOLS[t]).slice(0, 2).map((t) => ({ url: TOOLS[t][0], title: TOOLS[t][1] })),
    ...(req.task === "ask" && out.next?.length && { next: out.next.filter((x) => plainOk(x, given) && !ADVICE.test(x) && x.length < 160).slice(0, 3) }),
    draft: isPro(req.task), ...(isPro(req.task) && { kind: plainOk(req.kind || "", given) ? req.kind || "" : "", side: req.side || "" }), dropped: checked.rejected.length,
  };
}
