// جودة البحث في الأحكام على الفهرس الحقيقي: node tools/tests/search.quality.js <مجلد من search_site.py>
const fs = require("fs"), vm = require("vm"), path = require("path");
const root = process.argv[2], T = JSON.parse(fs.readFileSync(path.join(root, "j.json"), "utf8"));
let bytes = 0;
global.window = {};
global.fetch = async (u) => {
  const m = u.match(/^\/ds\/p\/j\/(.+)\.txt$/);
  if (m) return { ok: m[1] in T, text: async () => T[m[1]] || "" };
  const p = path.join(root, u);
  if (!fs.existsSync(p)) return { ok: false, json: async () => ({}), text: async () => "" };
  const b = fs.readFileSync(p); bytes += b.length;
  return { ok: true, json: async () => JSON.parse(b), text: async () => b.toString() };
};
vm.runInThisContext(fs.readFileSync(path.join(__dirname, "../../static/dsearch.js"), "utf8"));
(async () => {
  const DS = window.DocSearch, { cases } = JSON.parse(fs.readFileSync(path.join(__dirname, "search-cases.json"), "utf8"));
  let bad = 0;
  const check = (ok, msg) => { if (!ok) bad++; console.log((ok ? "✓ " : "✗ ") + msg); };
  for (const c of cases) {
    bytes = 0;
    const t = Date.now(), R = await DS.search(c.q), ms = Date.now() - t, rows = await DS.rows(R.ids.slice(0, 5));
    const got = rows.map((x) => x.url.split("/").pop().split("-")[0]);
    check(!c.any || c.any.some((k) => got.includes(k)), `${c.q}: ${got.join(" ")} (${R.near ?? "قديم"} متقارب، ${ms} م.ث، ${(bytes / 1048576).toFixed(1)} م.ب)`);
    if (c.near) check(R.near >= c.near, `  عدد المتقارب ${R.near} ≥ ${c.near}`);
    check(rows.every((x) => /<mark>/.test(DS.row(x, R.ts, R))), "  كل نتيجة فيها كلمات مظللة");
  }
  // لا تُعد الشرطة صيغة للشرط، ولا الجزائية صيغة للجزائي
  const N = await DS.near("الشرط الجزائي"), ks = N.keys.map((k) => Object.keys(k));
  check(!ks[0].includes("شرطه") && !ks[1].includes("جزاييه"), "الشرط الجزائي لا يطابق الشرطة ولا الجزائية");
  // الرقم والاستبعاد والعبارة بين علامتي تنصيص على طريقتها السابقة
  const n = await DS.search("4830447879"); check((await DS.rows(n.ids.slice(0, 1)))[0].url.endsWith("4830447879"), "البحث بالرقم");
  const q = await DS.search('"مصادقة الرصيد"'); check(q.ids.length > 0 && q.near == null, `العبارة الحرفية: ${q.ids.length}`);
  const x = await DS.search("مقاولة -تحكيم"); check(x.ids.length > 0 && x.neg, "الاستبعاد");
  const f = await DS.far("إثبات الدين برسائل الواتساب"); check(f.near == null, `المتفرقة: ${f.ids.length}`);
  const w = await DS.search("الواتس"); check(w.near > 300, `كلمة واحدة: ${w.near}`);
  console.log(bad ? `فشل ${bad}` : "نجحت كلها"); process.exit(bad ? 1 : 0);
})();
