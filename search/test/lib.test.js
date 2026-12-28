import test from "node:test";
import assert from "node:assert/strict";
import { distinct, concepts, core, norm, topk } from "../lib.js";
import TERMS from "./terms.json" with { type: "json" };
import MAP from "../../content/search-concepts.json" with { type: "json" };

test("norm يحذف التشكيل وعلامات التنصيص", () => {
  assert.equal(norm(' «الفَصْلُ  التعسفي» '), "الفصل التعسفي");
});

test("topk يعيد الأقرب لكل نوع", () => {
  const dim = 4, V = new Int8Array([127, 0, 0, 0, 0, 127, 0, 0, 90, 90, 0, 0, 0, 0, 127, 0]), K = new Uint8Array([0, 0, 1, 1]);
  const q = new Float32Array([1, 0, 0, 0]);
  const [L, D] = topk(q, V, K, dim, [1, 2]);
  assert.deepEqual(L.map((x) => x[0]), [0]);
  assert.deepEqual(D.map((x) => x[0]), [2, 3]);
  assert.ok(Math.abs(L[0][1] - 1) < 1e-6);
});

test("core يسقط المتجه على المكوّنات ويطبعه", () => {
  const mu = new Float32Array(1024), P = new Float32Array(1024 * 2);
  P[0] = 1; P[1 * 2 + 1] = 1;
  const v = new Float32Array(1024); v[0] = 3; v[1] = 4;
  const o = core(v, mu, P, 2);
  assert.ok(Math.abs(o[0] - 0.6) < 1e-6 && Math.abs(o[1] - 0.8) < 1e-6);
});

test("القاموس يضيف العبارة النظامية للمصطلح", () => {
  const e = concepts(MAP.map);
  assert.match(e("الفصل التعسفي"), /لسبب غير مشروع.*الفصل التعسفي$/);
  assert.match(e("الفصل التعسفي"), /^نظام العمل، المادة 77: /);
  assert.match(e("مكافاة نهاية الخدمة للعامل"), /^مكافأة نهاية الخدمة المستحقة/);
  assert.equal(e("نزع الملكية"), "نزع الملكية");
});

test("مفتاح = يطابق الكلمة كاملة وحدها", () => {
  const e = concepts([["=الدية|مقدار الدية", "عبارة"]]);
  assert.equal(e("ما هي الدية"), "عبارة. ما هي الدية");
  assert.equal(e("تخيير الطفل بين والديه"), "تخيير الطفل بين والديه");
});

test("قائمة الاختبار: كل مصطلح له مدخل يحيل إلى مادته", () => {
  const e = concepts(MAP.map), old = new Set(MAP.map.filter(([, t]) => !/، المادة \d+: /.test(t)).map(([, t]) => t));
  for (const { q, law, art, dict } of TERMS.terms) {
    const x = e(q);
    assert.equal(x !== q, dict, q);
    if (!dict || [...old].some((t) => x.startsWith(t))) continue;
    assert.ok(art.some((a) => x.includes(`${law}، المادة ${a}: `)), `${q} ← ${x.slice(0, 60)}`);
  }
});

test("لا يتكرر مفتاح في مدخلين", () => {
  const seen = new Set();
  for (const k of MAP.map.flatMap(([k]) => k.split("|"))) { const f = k.replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي"); assert.ok(!seen.has(f), k); seen.add(f); }
});

test("الحكم الواحد يظهر بأقرب مقاطعه وحده", () => {
  assert.deepEqual(distinct([{ u: "a", a: 5 }, null, { u: "a", a: 1 }, { u: "b", a: 0 }, { u: "c", a: 0 }], 2), [{ u: "a", a: 5 }, { u: "b", a: 0 }]);
});
