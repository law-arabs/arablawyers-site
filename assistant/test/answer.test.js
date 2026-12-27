// جواب السؤال: المواد المسماة بلا كلمة «نظام»، وفصل المسائل، والعرض أثناء الكتابة، وتصحيح المردود وحده، وإكمال الناقص وحده.
import test from "node:test";
import assert from "node:assert/strict";
import { run, validate } from "../lib/assistant.js";
import { paragraphs } from "../lib/partial.js";
import { since, sourceBlock } from "../lib/prompts.js";
import { looseRefs } from "../lib/refs.js";
import { GAP, ruling } from "../lib/retrieve.js";
import { library } from "./lib.js";

const A77 = "المادة (77) من نظام العمل", QUOTE = "أجر خمسة عشر يوماً عن كل سنة من سنوات خدمة العامل";
const idOf = (user, title) => new RegExp(`رمز="(S\\d+)"[^>]*العنوان="${title.replace(/[()]/g, "\\$&")}`).exec(user)?.[1];
const par = (text, src, quote = QUOTE) => ({ text, tag: "none", cites: [{ src, quote }] });
const out = (list, more = {}) => ({ status: "answered", personal: false, title: "", sections: [{ heading: "", kind: "main", paragraphs: list }], gaps: [], search_again: [], tools: [], next: [], ...more });
const Q = { task: "ask", question: "ما التعويض عن إنهاء عقد العمل لسبب غير مشروع؟" };
/** نموذج يكتب جوابه مجزأ كما يصل من الواجهة. answers: جواب كل استدعاء بترتيبه. */
function model(...answers) {
  const calls = [];
  return { calls, async json(r) {
    if (r.role === "plan") return { terms: ["التعويض عن إنهاء العقد"], laws: ["نظام العمل"], issues: [] };
    const a = answers[calls.push(r) - 1](r.user);
    if (r.onText) for (const x of JSON.stringify(a).match(/[\s\S]{1,7}/g)) r.onText(x);
    return a;
  } };
}

test("المواد المسماة بلا كلمة نظام ومعطوفة ونطاقًا", () => {
  const got = (q) => looseRefs(q).map((x) => [x.n, x.tail.split(" ").slice(0, 2).join(" ")]);
  assert.deepEqual(got("ما أثر المواد 90 و91 من المعاملات المدنية و87 من الأوراق التجارية؟"), [[90, "المعاملات المدنيه"], [91, "المعاملات المدنيه"], [87, "الاوراق التجاريه"]]);
  assert.deepEqual(got("المواد من 80 إلى 82 من نظام الإثبات").map((x) => x[0]), [80, 81, 82]);
  assert.deepEqual(looseRefs("دفعت 90 من الأجرة"), []); // لا ذكر لمادة
});
test("المادة المسماة باسم نظامها المجرد تُجلب بعينها، وما ليس نظامًا لا يُجلب", async () => {
  assert.deepEqual((await library.named("ما أثر المادة 77 من العمل؟")).map((x) => x.title), [A77]);
  assert.deepEqual(await library.named("ما أثر المادة 5 من العقد؟"), []);
});
test("الفقرات تُستخرج من JSON غير مكتمل، ولو احتوت أقواسًا وعلامات تنصيص", () => {
  const got = [], read = paragraphs((x) => got.push([x.section, x.heading, x.paragraph.text]));
  const s = JSON.stringify(out([par('قال "كذا" {و} ]', "S1"), par("ثانية", "S1")]).sections.concat({ heading: "الشروط", kind: "main", paragraphs: [par("ثالثة", "S1")] }));
  for (const c of `{"status":"answered","sections":${s.slice(0, -3)}`) read(c);
  assert.deepEqual(got, [[0, "", 'قال "كذا" {و} ]'], [0, "", "ثانية"], [1, "الشروط", "ثالثة"]]);
});
test("لا تُعرض أثناء الكتابة إلا فقرة اجتازت الفحص، وأرقام مصادرها هي أرقام النتيجة", async () => {
  const parts = [], llm = model((u) => out([par("فقرة باقتباس مختلق.", idOf(u, A77), "عبارة لا وجود لها في النص أبدًا"), par(`يستحق المتضرر تعويضًا بحسب ${A77}.`, idOf(u, A77))]), () => out([]));
  const r = await run(validate(Q), { library, llm, part: (p) => parts.push(p) });
  assert.deepEqual(parts.map((p) => p.start || p.paragraph.text), [true, `يستحق المتضرر تعويضًا بحسب ${A77}.`]);
  assert.equal(parts[1].sources[0].title, A77);
  assert.deepEqual(r.sections[0].paragraphs[0], parts[1].paragraph);
  assert.equal(r.dropped, 1);
});
test("المردود يُصحح وحده في موضعه، ولا يُعاد الجواب", async () => {
  const llm = model((u) => out([par("الأولى المردودة.", idOf(u, A77), "عبارة لا وجود لها في النص أبدًا"), par("الثانية ثابتة.", idOf(u, A77))]), (u) => out([par("الأولى بعد التصحيح.", idOf(u, A77))]));
  const r = await run(validate(Q), { library, llm });
  assert.deepEqual(r.sections[0].paragraphs.map((p) => p.text), ["الأولى بعد التصحيح.", "الثانية ثابتة."]);
  assert.equal(r.status, "answered"); assert.equal(llm.calls.length, 2);
  assert.equal(llm.calls[1].user.match(/<مصدر /g).length, 1); // مصادر المردود وحدها
});
test("البحث الثاني يضيف الناقص، ويبقى ما ثبت", async () => {
  const llm = model((u) => out([par("الثابتة.", idOf(u, A77))], { status: "partial", gaps: ["لم يرد حكم الشفعة"], search_again: ["سقوط الشفعة"] }), (u) => {
    const [, id, , body] = /رمز="(S\d+)"([^>]*)>\n([\s\S]*?)\n<\/مصدر>/.exec(u);
    return { ...out([par("الناقص.", id, body.split(/\s+/).slice(0, 6).join(" "))]), sections: [{ heading: "الشفعة", kind: "main", paragraphs: [par("الناقص.", id, body.split(/\s+/).slice(0, 6).join(" "))] }] };
  });
  const r = await run(validate(Q), { library, llm });
  assert.match(llm.calls[1].user, /<جواب_سابق>/);
  assert.deepEqual(r.sections.map((s) => s.paragraphs[0].text), ["الثابتة.", "الناقص."]);
  assert.equal(r.status, "answered");
});
test("الأسئلة التالية تظهر في السؤال، ويُحذف منها ما فيه رقم مادة", async () => {
  const llm = model((u) => out([par("جواب.", idOf(u, A77))], { next: ["ما مدة رفع الدعوى العمالية؟", "ما حكم المادة 80 من نظام العمل؟"] }));
  assert.deepEqual((await run(validate(Q), { library, llm })).next, ["ما مدة رفع الدعوى العمالية؟"]);
});
test("مقتطف الحكم يضم موضع المسألة من التسبيب مع أوله ومنطوقه", () => {
  const t = "موضوع الدعوى مطالبة مالية. " + "كلام الخصوم في الجلسات. ".repeat(150) + "والسند لأمر حرر ضمانا فلا يستحق المستفيد قيمته. " + "كلام آخر في الأسباب. ".repeat(250) + "لذلك كله حكمت الدائرة بعدم الاستحقاق.";
  const x = ruling(t, 3500, ["سند", "ضمان", "ضمانا", "مستفيد"]);
  assert.ok(x.length <= 3600 && x.startsWith("موضوع الدعوى") && x.includes("حرر ضمانا") && x.includes("حكمت الدائرة") && x.split(GAP).length === 3);
});
test("سنة بدء العمل بالنظام النافذ تصل إلى النموذج، والنظام القادم يبقى بيانه في السريان", () => {
  assert.equal(since({ effect: { on: "2023-12-17", inForce: true } }), "1445هـ");
  assert.equal(since({ effect: { on: "2999-01-01", inForce: false } }), "");
  assert.match(sourceBlock([{ id: "S1", kind: "article", title: "م", text: "ن", validity: { effect: { on: "2023-12-17", inForce: true } } }]), /بدأ_العمل_بالنظام="1445هـ"/);
});
