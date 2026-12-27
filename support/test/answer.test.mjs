// node --test support/test/*.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { check, personal, source, system, take } from "../answer.js";

// بيانات الدردشة كما يبنيها الموقع
const d = JSON.parse(execFileSync("python3", ["-c", `
import sys, json; sys.path.insert(0, ".")
from tools import support as S
L = lambda f: json.load(open("content/" + f + ".json", encoding="utf-8"))
print(json.dumps(S.build(S.load(), L("services"), L("office"), L("assistant"), L("auth"), {"phone": "0500000000", "tel": "+966500000000", "company": "ش", "kind": "ك", "cr": "1", "city": "جدة", "lawyer": "م", "license": "ت"})))`], { cwd: new URL("../..", import.meta.url), encoding: "utf8", maxBuffer: 1e7 }));
const ok = (answer, more = {}) => check({ found: true, answer, ids: ["opinion"], lawyer: false, ...more }, d);

test("جواب من معلومات الموقع يمر بمصدره", () => {
  const [n] = d.cards.prices[2][1].match(/[\d,]+/), a = `كتابة العقد ${n.replace(/\d/g, (c) => "٠١٢٣٤٥٦٧٨٩"[c])} ريال.`; // الأسعار من services.json
  assert.deepEqual(ok(a, { ids: ["opinion", "opinion", "لا وجود له"] }), { a, ids: ["opinion"], lawyer: false });
  assert.ok(ok(`كتابة العقد ${n.replace(",", "")} ريال.`));
});
test("لا يمر رقم ليس في الموقع ولا رابط ولا جواب بلا مصدر ولا وعد بنتيجة", () => {
  for (const a of ["أتعابها 98765 ريالًا.", "راجع https://x.sa", "راجع arablawyers.com", "نضمن لك كسب القضية", "", "ن".repeat(701)]) assert.equal(ok(a), null, a);
  assert.equal(ok("نعم.", { ids: ["لا وجود له"] }), null);
  assert.equal(ok("نعم.", { found: false }), null);
  assert.equal(check(null, d), null);
});
test("رقم أو بريد في السؤال يمنع إرساله", () => {
  for (const q of ["جوالي 0555123456", "هويتي ١٠٢٣٤٥٦٧٨٩", "05 5512 3456", "me@x.com", "SA12 3456"]) assert.ok(personal(q), q);
  for (const q of ["كم سعر عقد من 15 صفحة؟", "المادة 77 من نظام العمل", "عام 2026"]) assert.ok(!personal(q), q);
});
test("التعليمات تحمل كل المداخل والأسعار", () => {
  const s = system(d); for (const id of Object.keys(d.e)) assert.ok(s.includes(`id="${id}"`), id);
  for (const r of d.cards.prices) assert.ok(s.includes(r[1]), r[1]);
});
test("الحصص: للزائر وللموقع وللشهر، ويزول أثر الزائر من يوم إلى يوم", () => {
  const o = { day: "2026-12-27", month: "2026-12", visitor: 2, site: 3, usd: 1, hold: .1 };
  let r = take({}, { ...o, who: "a" }); r = take(r.row, { ...o, who: "a" }); assert.ok(r.ok);
  r = take(r.row, { ...o, who: "a" }); assert.equal(r.why, "visitor");
  r = take(r.row, { ...o, who: "b" }); assert.ok(r.ok); r = take(r.row, { ...o, who: "c" }); assert.equal(r.why, "site");
  r = take(r.row, { ...o, day: "2026-12-28", who: "c" }); assert.ok(r.ok); assert.deepEqual(Object.keys(r.row.by), ["c"]); assert.ok(Math.abs(r.row.usd - .4) < 1e-9);
  r = take(r.row, { ...o, day: "2026-12-29", who: "c", usd: .45 }); assert.equal(r.why, "month");
  r = take(r.row, { ...o, day: "2027-01-01", month: "2027-01", who: "c" }); assert.ok(r.ok); assert.ok(Math.abs(r.row.usd - .1) < 1e-9);
});
