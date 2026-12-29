// ذاكرة العامل 128 م.ب: طلب المستند لا يحتفظ بأجزاء الفهرس ولا يقرأ ملفات كثيرة معًا
import test from "node:test";
import assert from "node:assert/strict";
import { gate } from "../lib/retrieve.js";
import { library } from "./lib.js";

test("البوابة لا تتجاوز حدها، ولا يوقفها خطأ", async () => {
  const run = gate(2);
  let now = 0, most = 0;
  const job = (n) => run(async () => {
    most = Math.max(most, ++now);
    await new Promise((ok) => setTimeout(ok, 1));
    now--;
    if (n === 1) throw new Error("x");
    return n;
  });
  const got = await Promise.allSettled([0, 1, 2, 3, 4].map(job));
  assert.equal(most, 2);
  assert.deepEqual(got.map((r) => r.value ?? "خطأ"), [0, "خطأ", 2, 3, 4]);
});

test("الكلمة المكررة في مسائل المستند تُقرأ من الفهرس مرة، والنتيجة نفسها", async () => {
  const seen = new Map(), spy = Object.create(library);
  spy.get = (p) => { seen.set(p, (seen.get(p) || 0) + 1); return library.get(p); };
  const s = spy.session(), plan = { question: "سقوط الشفعة" }, max = { laws: 3, judgments: 0, others: 0 };
  const first = await s.retrieve(plan, max), size = new Map(seen), again = await s.retrieve(plan, max);
  assert.ok(first.length);
  assert.deepEqual(again, first);
  assert.deepEqual(await library.retrieve(plan, max), first);
  for (const [p, n] of seen) if (/\/i\//.test(p)) assert.equal(n, size.get(p));
});
