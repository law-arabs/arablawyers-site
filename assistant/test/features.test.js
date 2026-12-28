// دراسة القضية، والبحث التفصيلي، والترجمة إلى الإنجليزية.
import test from "node:test";
import assert from "node:assert/strict";
import { BadRequest, isPro, run, validate } from "../lib/assistant.js";
import { DEEP_SYSTEM } from "../lib/prompts.js";
import { translate, wrong } from "../lib/translate.js";
import { library } from "./lib.js";

const A77 = "المادة (77) من نظام العمل", QUOTE = "أجر خمسة عشر يوماً عن كل سنة من سنوات خدمة العامل";
const idOf = (user, title) => new RegExp(`رمز="(S\\d+)"[^>]*العنوان="${title.replace(/[()]/g, "\\$&")}`).exec(user)?.[1];
function mock({ plan = {}, issues = [], write }) {
  const calls = [];
  return { calls, async json(r) {
    calls.push(r);
    if (r.role === "plan") return { task: "ask", kind: "", side: "", question: "", terms: ["إنهاء العقد لسبب غير مشروع"], laws: ["نظام العمل"], articles: [], issues: [], ...plan };
    if (r.schema.properties.issues) return { issues };
    return { status: "answered", personal: false, title: "", gaps: [], search_again: [], tools: [], next: [], ...write(r.user) };
  } };
}
const par = (u, tag = "none") => ({ tag, text: `للمتضرر من الإنهاء غير المشروع تعويض بحسب ${A77}.`, cites: [{ src: idOf(u, A77), quote: QUOTE }] });
const ISSUE = { t: "التعويض عن إنهاء العقد لسبب غير مشروع", terms: ["التعويض عن إنهاء العقد"], laws: ["نظام العمل"], articles: ["المادة 77 من نظام العمل"] };

test("دراسة القضية: للمحامي وحده، بأقسامها ودرجة خطر كل دفع", async () => {
  assert.equal(isPro("study"), true);
  const llm = mock({ plan: { task: "study", side: "المدعي" }, issues: [ISSUE], write: (u) => ({ sections: [{ heading: "ثالثًا: مواطن الضعف وما سيحتج به الخصم", kind: "main", paragraphs: [par(u, "high")] }] }) });
  const stopped = await run(validate({ task: "auto", question: "ادرس لي هذه القضية قبل رفعها: فصلتني الشركة بلا سبب" }), { library, llm, gate: async (t) => ({ status: "needs_plan", task: t }) });
  assert.equal(stopped.task, "study"); assert.equal(stopped.sections, undefined);
  const r = await run(validate({ task: "auto", question: "ادرس لي هذه القضية قبل رفعها: فصلتني الشركة بلا سبب" }), { library, llm });
  assert.equal(r.draft, true); assert.equal(r.sections[0].paragraphs[0].tag, "high");
  // من لا تُتاح له: من روى واقعته يُجاب جوابًا عامًا ولا يُرد
  const pub = await run(validate({ task: "auto", question: "فصلتني الشركة، ما التعويض عن إنهاء العقد لسبب غير مشروع؟" }), { library, llm: mock({ plan: { task: "study" }, write: (u) => ({ sections: [{ heading: "", kind: "main", paragraphs: [par(u)] }] }) }), study: false, gate: async (t) => (isPro(t) ? { status: "needs_plan" } : null) });
  assert.equal(pub.task, "ask"); assert.equal(pub.status, "answered");
});
test("البحث التفصيلي: يقسم السؤال إلى مسائله، ولا يعمل إلا مع deep وdetail معًا", async () => {
  const go = async (detail, deep) => { const llm = mock({ issues: [ISSUE, { ...ISSUE, t: "ميعاد دعوى العامل بعد انتهاء العلاقة", articles: [] }], write: (u) => ({ sections: [{ heading: "", kind: "main", paragraphs: [par(u)] }] }) });
    const r = await run(validate({ task: "ask", detail, question: "ما التعويض عن إنهاء العقد لسبب غير مشروع؟" }), { library, llm, deep }); assert.equal(r.status, "answered"); return llm.calls.filter((c) => c.system === DEEP_SYSTEM).length; };
  assert.deepEqual([await go(true, true), await go(true, false), await go(false, true)], [1, 0, 0]);
});
test("الترجمة: تُرد الفقرة إن تغيّر فيها رقم أو بديل، ولا يُحسب جزء رقم المادة رقمًا", () => {
  assert.deepEqual(wrong("مدة الاعتراض ثلاثون يومًا بحسب المادة السابعة والثمانين بعد المائة.", "The objection period is 30 days under Article 187."), []);
  assert.match(wrong("مدة الاعتراض ثلاثون يومًا.", "The objection period is thirty days.")[0], /missing numbers: 30/);
  assert.match(wrong("مدة الاعتراض ثلاثون يومًا.", "The objection period is 30 days, not 45.")[0], /not in the Arabic: 45/);
  assert.match(wrong("أنكر [اسم 1] الدين.", "The defendant denied the debt.")[0], /placeholder/);
  assert.deepEqual(wrong("المبلغ 240,000 ريال في [حكم 1].", "The amount is SAR 240,000 in [حكم 1]."), []);
});
test("الترجمة: يُعاد ما رُد وحده مرة واحدة، وما لم يسلم يبقى بلا ترجمة، وأسماء الأنظمة من الترجمة الرسمية", async () => {
  const calls = [], llm = { async json(r) { calls.push(r.user); return { items: calls.length === 1 ? [{ n: 1, en: "Compensation" }, { n: 2, en: "Within 20 days." }, { n: 3, en: "" }, { n: 9, en: "x" }] : [{ n: 1, en: "لا" }, { n: 2, en: "Within 30 days." }] }; } };
  const en = await translate(llm, ["التعويض", "خلال ثلاثين يومًا من نظام العمل.", "مدة 60 يومًا."], [{ ar: "نظام العمل", en: "Labor Law" }, { ar: "نظام الإفلاس", en: "Bankruptcy Law" }]);
  assert.deepEqual(en, ["Compensation", "Within 30 days.", null]); assert.equal(calls.length, 2);
  assert.match(calls[0], /نظام العمل = Labor Law/); assert.doesNotMatch(calls[0], /Bankruptcy/); assert.doesNotMatch(calls[1], /<item n="1">/); assert.match(calls[1], /missing numbers: 30/);
});
test("الترجمة: لا يُقبل نص فيه بيان دال على شخص ولا ما زاد على الحد", () => {
  assert.throws(() => validate({ task: "translate", parts: ["رقم الهوية 1012345678"] }), BadRequest);
  assert.throws(() => validate({ task: "translate", parts: [] }), BadRequest);
  assert.throws(() => validate({ task: "translate", parts: Array(12).fill("ن".repeat(3900)) }), BadRequest);
  assert.deepEqual(validate({ task: "translate", parts: [" نص "], question: "س" }), { task: "translate", parts: ["نص"] });
});
