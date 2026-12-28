// الطلب المكتوب في خانة واحدة: فهمه، وصلاحيته، ومسائل المستند، والتعديل على المسودة، واشتراك الأفراد.
import test from "node:test";
import assert from "node:assert/strict";
import { UNITS, guess, isPro, route, run, validate } from "../lib/assistant.js";
import { TASKS } from "../lib/prompts.js";
import { Library } from "../lib/retrieve.js";
import { active, subOf, toReview } from "../lib/subs.js";
import { library } from "./lib.js";

const idOf = (user, title) => new RegExp(`رمز="(S\\d+)"[^>]*العنوان="${title.replace(/[()]/g, "\\$&")}`).exec(user)?.[1];
const A77 = "المادة (77) من نظام العمل", QUOTE = "أجر خمسة عشر يوماً عن كل سنة من سنوات خدمة العامل";
const out = (sections, more = {}) => ({ status: "answered", personal: false, title: "", gaps: [], search_again: [], tools: [], sections, ...more });
const memo = (u) => out([
  { heading: "أولًا: الوقائع", kind: "main", paragraphs: [{ tag: "none", text: "أنهت المدعى عليها عقد المدعي بلا سبب.", cites: [{ src: "P1", quote: "فصلتني الشركة بدون سبب" }] }] },
  { heading: "ثانيًا: أوجه الدفاع", kind: "main", paragraphs: [{ tag: "none", text: `الدفع الأول: إنهاء العقد لسبب غير مشروع. نصت ${A77} على استحقاق "${QUOTE}".`, cites: [{ src: idOf(u, A77), quote: QUOTE }] }] },
]);
function mock({ plan = {}, issues = [{ t: "إنهاء العقد لسبب غير مشروع", terms: ["التعويض عن إنهاء العقد"], laws: ["نظام العمل"] }], answer = memo } = {}) {
  const calls = [];
  return { calls, async json(r) {
    if (r.role === "plan") { if (plan instanceof Error) throw plan; return { task: "ask", kind: "", side: "", question: "", terms: ["إنهاء العقد لسبب غير مشروع"], laws: ["نظام العمل"], ...plan }; }
    if (r.schema.properties.issues) return { issues };
    calls.push(r); return answer(r.user);
  } };
}
const ORDER = "أعد لي مذكرة دفاع، فصلتني الشركة بدون سبب وأطالب بالتعويض";

test("أمر الكتابة يُفهم ويُصاغ بأقسامه من الوقائع والسند", async () => {
  const llm = mock({ plan: { task: "defence", kind: "مذكرة دفاع", side: "المدعي" } });
  const r = await run(validate({ task: "auto", question: ORDER }), { library, llm });
  assert.equal(r.task, "defence"); assert.equal(r.draft, true); assert.equal(r.kind, "مذكرة دفاع");
  assert.deepEqual(r.sections.map((s) => s.heading), ["أولًا: الوقائع", "ثانيًا: أوجه الدفاع"]);
  assert.match(llm.calls[0].system, /مسودة عمل/);
  assert.equal(r.sources.find((s) => s.kind === "article").title, A77);
});
test("السؤال في الخانة نفسها يُجاب جوابًا عامًا، ويُبحث بصياغته الفصيحة", async () => {
  const llm = mock({ plan: { question: "ما التعويض عن إنهاء العقد لسبب غير مشروع؟" }, answer: (u) => out([{ heading: "", kind: "main", paragraphs: [{ tag: "none", text: `يستحق المتضرر تعويضًا بحسب ${A77}.`, cites: [{ src: idOf(u, A77), quote: QUOTE }] }] }]) });
  const r = await run(validate({ task: "auto", question: "طردوني من الشغل وش لي" }), { library, llm });
  assert.equal(r.status, "answered"); assert.ok(!r.draft); assert.match(llm.calls[0].user, /طردوني من الشغل/);
});
test("من لا صلاحية له يوقفه gate قبل الكتابة", async () => {
  const llm = mock({ plan: { task: "claim" } });
  const r = await run(validate({ task: "auto", question: ORDER }), { library, llm, gate: async (t) => (isPro(t) ? { status: "needs_plan" } : null) });
  assert.equal(r.status, "needs_plan"); assert.equal(llm.calls.length, 0);
});
test("التعديل يعمل على المسودة السابقة، ولا تعديل بلا مسودة", async () => {
  const llm = mock({ plan: { task: "revise" } });
  const r = await run(validate({ task: "auto", question: "اختصر الدفع الأول", prev: "أولًا: الوقائع\nفصلتني الشركة بدون سبب", history: [{ q: ORDER, a: "مسودة" }] }), { library, llm: { ...llm, json: (x) => (x.schema.properties.sections ? (llm.calls.push(x), out([{ heading: "ثانيًا: أوجه الدفاع", kind: "main", paragraphs: [{ tag: "none", text: "نص الدفع.", cites: [{ src: idOf(x.user, A77), quote: QUOTE }] }] }])) : llm.json(x)) } });
  assert.equal(r.task, "revise"); assert.equal(r.draft, true);
  assert.match(llm.calls[0].user, /<مسودة>/); assert.match(llm.calls[0].user, /<محادثة_سابقة>/);
  assert.equal((await route(mock({ plan: { task: "revise" } }), validate({ task: "auto", question: "اختصر الدفع الأول" }))).task, "ask");
});
test("خدمة تحتاج إلى مرفق لا تُختار بلا مرفق", async () => {
  const t = async (task, more) => (await route(mock({ plan: { task } }), validate({ task: "auto", question: "طلب ما في مسألة", ...more }))).task;
  assert.equal(await t("reply"), "defence"); assert.equal(await t("contract"), "draft"); assert.equal(await t("summary"), "ask");
  assert.equal(await t("reply", { text: "مذكرة الخصم" }), "reply");
});
test("إن تعذر النموذج فُهم الأمر من فعله", async () => {
  const g = (question, more) => guess({ question, ...more });
  assert.equal(g("اكتب لي مذكرة جوابية"), "defence"); assert.equal(g("أبغى إنذار للمستأجر"), "notice"); assert.equal(g("جهز لائحة اعتراضية على الحكم"), "appeal");
  assert.equal(g("وش عقوبة التستر"), "ask"); assert.equal(g("متى يسقط الحق في رفع دعوى"), "ask"); assert.equal(g("وش فيه", { text: "عقد" }), "summary");
  assert.equal((await route(mock({ plan: new Error("x") }), validate({ task: "auto", question: "صغ عقد إيجار" }))).task, "draft");
});
test("كل خدمة لها تعليمات ووحدات", () => { for (const t of Object.keys(UNITS)) if (!["auto", "translate"].includes(t)) assert.ok(TASKS[t]?.how, t); });
test("سؤال تابع قصير يُقبل في محادثة، ويُرفض وحده، وبيان الشخص يُرفض في ما سبق", () => {
  assert.ok(validate({ task: "auto", question: "ومتى؟", history: [{ q: "ما ميعاد الاستئناف؟", a: "" }] }));
  assert.throws(() => validate({ task: "auto", question: "ومتى؟" }));
  assert.throws(() => validate({ task: "auto", question: "سؤال آخر في المسألة", history: [{ q: "رقم هويته 1098765432", a: "" }] }));
});
test("البحث بالمعنى يضم المادة التي لا توافق اللفظ، بنصها الساري وبلا ملغى", async () => {
  const near = async () => ({ l: [{ u: "/saudi-laws/نظام_العمل#a77", st: "ساري" }, { u: "/saudi-laws/نظام_العمل#a222", st: "ساري" }], d: [{ u: "/judgments/0", i: 0 }, { u: "/judgments/9", i: 0 }] });
  const L = new Library(library.get, library.text, library.site, near), got = await L.retrieve({ question: "طردوني من الشغل" });
  assert.deepEqual(got.filter((s) => s.kind === "article").map((s) => s.article), ["77"]);
  assert.match(got[0].text, /أجر خمسة عشر/); assert.equal(got.filter((s) => s.kind === "judgment").length, 1);
});
test("تعذر البحث بالمعنى لا يوقف البحث باللفظ", async () => {
  const L = new Library(library.get, library.text, library.site, async () => { throw new Error("x"); });
  assert.ok((await L.retrieve({ question: "إنهاء العقد لسبب غير مشروع" })).length);
});
test("اشتراك الأفراد: السريان والمحامي والحد، والمراجعة تودع باسم صاحبها", async () => {
  const now = Date.parse("2027-01-10");
  assert.deepEqual(active({ until: "2027-02-01", lawyer: true, ai: 5 }, now), { lawyer: true, cap: 5, end: Date.parse("2027-02-01T23:59:59+03:00") });
  assert.deepEqual(active({ until: "2027-02-01" }, now), { lawyer: false, cap: 0, end: Date.parse("2027-02-01T23:59:59+03:00") });
  assert.equal(active({ until: "2027-01-01", lawyer: true }, now), null); assert.equal(active(null, now), null);
  assert.equal(await subOf("u", "Bearer x", "p", async () => new Response("{}", { status: 403 })), null);
  let sent;
  await toReview({ uid: "u1", header: "Bearer x", project: "p", ask: "طلب", result: { kind: "مذكرة", sections: [] } }, async (url, o) => { sent = [url, JSON.parse(o.body).fields]; return new Response("{}"); });
  assert.match(sent[0], /\/reviews\?documentId=\w{20}$/); assert.equal(sent[1].uid.stringValue, "u1"); assert.equal(sent[1].status.stringValue, "new");
  await assert.rejects(toReview({ uid: "u", header: "", project: "p", ask: "", result: {} }, async () => new Response("", { status: 403 })));
});

test("تعديل المسودة يستعيد مصادرها بروابطها من المكتبة لا من المتصفح", async () => {
  const llm = mock({ plan: { task: "revise" }, issues: [{ t: "الوقائع", terms: ["تقديم الوقائع"], laws: [] }] });
  const first = await run(validate({ task: "defence", question: ORDER }), { library, llm: mock() });
  const refs = first.sources.filter((s) => s.url).map((s) => ({ u: s.url, i: s.i, title: "نص دخيل" }));
  assert.ok(refs.length);
  const req = validate({ task: "auto", question: "اختصر الوقائع", prev: "أولًا: الوقائع\nأنهت المدعى عليها العقد. حكم رقم [رقم الحكم]", refs: [...refs, { u: "https://evil.example/x" }] });
  assert.deepEqual(req.refs[0], { u: refs[0].u });
  const r = await run(req, { library, llm });
  assert.equal(r.task, "revise");
  assert.ok(llm.calls[0].user.includes(A77));
  assert.ok(!llm.calls[0].user.includes("نص دخيل") && !llm.calls[0].user.includes("evil"));
});

test("المسودة: الفقرة المعلقة بنقطتين تُحذف، ويُسمى للمحامي ما حُذف", async () => {
  const llm = mock({ answer: (u) => { const a = memo(u), p = a.sections[1].paragraphs; p.push({ tag: "none", text: "الدفع الثاني: عدم الاستحقاق. وقررت المحكمة ما يأتي:", cites: p[0].cites }); return a; } });
  const r = await run(validate({ task: "defence", question: ORDER }), { library, llm });
  assert.equal(r.dropped, 1); assert.equal(r.status, "partial");
  assert.ok(r.gaps.some((g) => g.includes("الدفع الثاني")));
});
test("المستند: ما يرشحه النموذج لكل مسألة يُضم بنصه إن فات البحث، بالتناوب بين المسائل", async () => {
  const lib = Object.assign(Object.create(library), { session: null, issues: async () => library.retrieve({ question: "سقوط الشفعة" }, { laws: 1, judgments: 0, others: 0 }) }), asked = [];
  lib.suggested = async (names, ...a) => { asked.push(...names); return library.suggested(names, ...a); };
  const llm = mock({ plan: { task: "claim", kind: "صحيفة دعوى", side: "المدعي", articles: ["المادة 75 من نظام العمل"] }, issues: [
    { t: "تعويض العامل عن إنهاء العقد لسبب غير مشروع", terms: [], laws: [], articles: ["المادة 77 من نظام العمل", "المادة 999 من نظام العمل"] },
    { t: "إنهاء العقد غير محدد المدة بإشعار", terms: [], laws: [], articles: ["المادة 75 من نظام العمل"] }] });
  await run(validate({ task: "auto", question: ORDER }), { library: lib, llm });
  assert.deepEqual(asked, ["المادة 77 من نظام العمل", "المادة 75 من نظام العمل", "المادة 999 من نظام العمل"]);
  assert.ok(idOf(llm.calls[0].user, A77)); assert.doesNotMatch(llm.calls[0].user, /المادة \(999\)/);
});
