import test from "node:test";
import assert from "node:assert/strict";
import { entitlement, officeOf, seat } from "../lib/office.js";

const now = Date.parse("2026-12-23T12:00:00Z");
const O = { id: "o1", uids: ["a", "l", "t", "s", "n"], roles: { a: "admin", l: "lawyer", t: "trainee", s: "staff", n: "lawyer" }, ver: ["a", "l"], sup: { t: "l" }, until: "2026-12-31", ai: 20 };
test("المحامي المتحقق من ترخيصه", () => assert.deepEqual(entitlement(O, "l", now), { id: "o1", cap: 20, trainee: false }));
test("المتدرب بمشرف متحقق من ترخيصه", () => assert.equal(entitlement(O, "t", now).trainee, true));
test("آخر يوم في الاشتراك محسوب", () => assert.ok(entitlement({ ...O, until: "2026-12-23" }, "l", now)));
for (const [name, o, u] of [
  ["محامٍ لم يُتحقق من ترخيصه", {}, "n"], ["إداري", {}, "s"], ["إداري وُضع خطأ في ver", { ver: ["s"] }, "s"], ["غير عضو", {}, "x"], ["عضو أُزيل وبقي دوره", { uids: ["a"] }, "l"],
  ["متدرب بلا مشرف", { sup: {} }, "t"], ["متدرب مشرفه غير متحقق منه", { sup: { t: "n" } }, "t"], ["متدرب مشرفه غادر المكتب", { uids: ["a", "t"] }, "t"],
  ["اشتراك منتهٍ", { until: "2026-12-22" }, "l"], ["بلا تاريخ انتهاء", { until: undefined }, "l"], ["مكتب طلب الإغلاق", { closing: now }, "l"], ["بلا رصيد", { ai: 0 }, "l"], ["بلا حقل الرصيد", { ai: undefined }, "l"],
]) test("مرفوض: " + name, () => assert.equal(entitlement({ ...O, ...o }, u, now), null));

const s = (x) => ({ stringValue: x }), arr = (x) => ({ arrayValue: { values: x.map(s) } });
const doc = { document: { name: "projects/p/databases/(default)/documents/offices/o9", fields: { uids: arr(["l"]), ver: arr(["l"]), roles: { mapValue: { fields: { l: s("lawyer") } } }, sup: { mapValue: {} }, until: { timestampValue: new Date(Date.now() + 864e5).toISOString() }, ai: { integerValue: "15" } } } };
test("قراءة الوثيقة برمز المستخدم", async () => {
  let sent;
  const e = await officeOf("l", "Bearer T", "p", async (u, o) => { sent = o; return new Response(JSON.stringify([doc])); });
  assert.deepEqual(e, { id: "o9", cap: 15, trainee: false });
  assert.equal(sent.headers.Authorization, "Bearer T");
});
test("تعذر القراءة أو خلوها يعني الرفض", async () => {
  assert.equal(await officeOf("l", "Bearer T", "p", async () => new Response("{}", { status: 403 })), null);
  assert.equal(await officeOf("l", "Bearer T", "p", async () => new Response(JSON.stringify([{ readTime: "x" }]))), null);
  assert.equal(await officeOf("l", "Bearer T", "p", async () => { throw new Error("x"); }), null);
});

test("مقاعد الاشتراك الساري تسأل من حصة واحدة، والتجربة والمنتهي والغريب لا حصة لهم", () => {
  const o = { id: "o1", uids: ["a", "b"], plan: "sub", until: Date.now() + 864e5 }, s = seat(15);
  assert.deepEqual(s(o, "b"), { id: "o1", cap: 15, end: o.until });
  assert.equal(s({ ...o, ai: 25 }, "a").cap, 25);
  for (const x of [{ ...o, plan: "trial" }, { ...o, until: Date.now() - 1 }, { ...o, closing: 1 }]) assert.equal(s(x, "a"), null);
  assert.equal(s(o, "z"), null);
});

test("شهر الحصة يُحسب من يوم انتهاء الاشتراك، فلا يأخذ المشترك حصتين في شهر", async () => {
  const { cycle } = await import("../lib/subs.js");
  const at = (s) => Date.parse(s + "T12:00:00+03:00"), end = (s) => Date.parse(s + "T23:59:59+03:00");
  assert.deepEqual(cycle(end("2027-01-14"), at("2026-12-15")), { key: "2027-01-14", renews: "2027-01-15" });
  assert.equal(cycle(end("2027-01-14"), at("2027-01-01")).key, "2027-01-14"); // عبور أول الشهر لا يجدد
  assert.equal(cycle(end("2027-02-14"), at("2027-01-01")).key, "2027-01-14"); // والتمديد لا يجدد الحصة الجارية
  assert.equal(cycle(end("2027-12-14"), at("2026-12-15")).key, "2027-01-14");
  assert.equal(cycle(end("2027-12-14"), at("2027-01-15")).key, "2027-02-14");
  assert.equal(cycle(end("2027-03-31"), at("2027-02-10")).key, "2027-02-28");
  assert.equal(cycle(end("2027-01-14"), end("2027-01-14")).key, "2027-01-14");
});
