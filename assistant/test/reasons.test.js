// أقرب الأحكام إلى المسألة: ما وُجد باللفظ وما وافق المعنى من أسباب الأحكام، بتقدير النموذج (Library.best).
import test from "node:test";
import assert from "node:assert/strict";
import { Library, ruling } from "../lib/retrieve.js";

const SITE = "https://arablawyers.xyz", FAR = "وحيث إن الدائرة ترى تخفيض الشرط الجزائي لمبالغته في تقدير الضرر.";
const long = "الوقائع: تعاقد الطرفان على التوريد. ".repeat(300) + FAR + " وبعد ذلك مضت الدائرة في نظر الدعوى. ".repeat(200);
const at = long.indexOf(FAR);
const texts = { "/ds/p/a.txt": long, "/ds/p/b.txt": "حكم في دعوى أجرة لا صلة له بالمسألة.", "/ds/p/c.txt": "حكم سوق مالية." };
const near = [{ u: "/hukm/a", t: "حكم أ", s: "", p: "/ds/p/a.txt", a: at, n: FAR.length, sc: 0.8 }, { u: "/crsd/c", t: "حكم ج", s: "", p: "/ds/p/c.txt", a: 0, n: 10, sc: 0.7 }, { u: "/hukm/b", t: "حكم ب", s: "", p: "/ds/p/b.txt", a: 0, n: 30, sc: 0.6 }];
const lib = (reasons = async () => near) => new Library(async () => null, async (p) => texts[p] ?? "", SITE, null, reasons);
const have = [{ kind: "judgment", title: "حكم د", url: SITE + "/hukm/d", text: "ذكر الشرط الجزائي عرضًا." }];
const issue = { t: "هل تخفض المحكمة الشرط الجزائي المبالغ فيه؟", terms: ["تخفيض الشرط الجزائي"] };

test("يُقدَّم الحكم الأوثق صلة، ويُسقط ما لا يفصل في المسألة، ويصل موضعه إلى النموذج", async () => {
  let seen;
  const r = await lib().best(issue, have, async (t, parts) => { seen = parts; return parts.map((p) => (p.includes(FAR) ? 3 : 1)); }, 5);
  assert.deepEqual(r.map((s) => s.url), [SITE + "/hukm/a"]);
  assert.ok(r[0].text.includes(FAR)); assert.ok(r[0].text.length < 3700); assert.equal(r[0].truncated, true);
  assert.equal(seen.length, 3); // أحكام الأوراق المالية لا تُعرض إلا في مسائلها
});
test("تعذر البحث أو التقدير يُبقي الترتيب السابق", async () => {
  const ok = async (t, p) => p.map(() => 3);
  assert.equal(await lib(async () => { throw new Error("x"); }).best(issue, have, ok, 5), null);
  assert.equal(await lib(async () => null).best(issue, have, ok, 5), null);
  assert.equal(await lib().best(issue, have, async () => { throw new Error("x"); }, 5), null);
});
test("إن لم يفصل حكم منها في المسألة فلا حكم", async () => {
  assert.deepEqual(await lib().best(issue, have, async (t, p) => p.map(() => 1), 5), []);
});
test("الموضع المعروف أولى مما تدل عليه الألفاظ", () => assert.ok(ruling(long, 3500, ["ورد"], { a: at, n: FAR.length }).includes(FAR)));
