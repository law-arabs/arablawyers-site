// جودة البحث في الأحكام على الفهرس الحقيقي: node tools/tests/search.quality.js <مجلد من search_site.py>
const fs = require("fs"), vm = require("vm"), path = require("path");
const root = process.argv[2], T = JSON.parse(fs.readFileSync(path.join(root, "j.json"), "utf8"));
let bytes = 0;
global.window = {};
global.fetch = async (u) => {
  const m = u.match(/^\/ds\/p\/[jb]\/(.+)\.txt$/);
  if (m) return { ok: m[1] in T, text: async () => T[m[1]] || "" };
  const p = path.join(root, u);
  if (!fs.existsSync(p)) return { ok: false, json: async () => ({}), text: async () => "" };
  const b = fs.readFileSync(p); bytes += b.length;
  return { ok: true, json: async () => JSON.parse(b), text: async () => b.toString() };
};
vm.runInThisContext(fs.readFileSync(path.join(__dirname, "../../static/dsearch.js"), "utf8"));
(async () => {
  const DS = window.DocSearch, { cases, apart, same, fixed } = JSON.parse(fs.readFileSync(path.join(__dirname, "search-cases.json"), "utf8"));
  let bad = 0;
  const LOW = /^(نموذج|دليل|اشتراطات|نشرة|إرشادات)( |$)/;
  const check = (ok, msg) => { if (!ok) bad++; console.log((ok ? "✓ " : "✗ ") + msg); };
  for (const c of cases) {
    bytes = 0;
    const t = Date.now(), R = await DS.search(c.q), ms = Date.now() - t, rows = await DS.rows(R.ids.slice(0, 5));
    const got = rows.map((x) => x.url.split("/").pop().split("-")[0]);
    check(!c.any || c.any.some((k) => got.includes(k)), `${c.q}: ${got.join(" ")} (${R.near ?? "قديم"} متقارب، ${ms} م.ث، ${(bytes / 1048576).toFixed(1)} م.ب)`);
    if (c.near) check(R.near >= c.near, `  عدد المتقارب ${R.near} ≥ ${c.near}`);
    if (c.judged) check(rows.slice(0, c.judged).every((x) => !LOW.test(x.sub) && !/^(ال)?(نموذج|نماذج|دليل)/.test(x.title)), "  الأحكام قبل النماذج والأدلة");
    check(rows.every((x) => /<mark>/.test(DS.row(x, R.ts, R))), "  كل نتيجة فيها كلمات مظللة");
  }
  // كلمات من أصل واحد ومعناها مختلف لا تجتمع (التحكيم والمحكمة، المدين والمدينة)، وأخرى يجب أن تبقى مجتمعة
  const keys = async (w) => Object.keys((await DS.near(w)).keys[0]);
  for (const [w, ...no] of apart) { const k = await keys(w), hit = no.filter((x) => k.includes(x)); check(k.length && !hit.length, `${w} لا يطابق ${no.join("، ")}${hit.length ? " (طابق " + hit.join("، ") + ")" : ""}`); }
  for (const [w, ...yes] of same) { const k = await keys(w), out = yes.filter((x) => !k.includes(x)); check(!out.length, `${w} يطابق ${yes.join("، ")}${out.length ? " (فات " + out.join("، ") + ")" : ""}`); }
  // "بناء على" و"الأمر الذي" ونحوهما لا تُظلل، واللفظ بمعناه يُظلل
  for (const [w, no, yes] of fixed) {
    const N = await DS.near(w), marks = (t) => (DS.mark(t, N.keys).match(/<mark>/g) || []).length;
    check(marks(no) === 1 && marks(yes) === 2, `${w}: التركيب الثابت لا يُحسب`);
  }
  const fm = await DS.search("نموذج عقد توريد"); check((await DS.rows(fm.ids.slice(0, 5))).filter((x) => /نموذج/.test(x.title + x.sub)).length >= 3, "من طلب النموذج باسمه وجده أولًا");
  // الحكم المنشور في البوابة مرتين يُعرض مرة، وكلام الخصم يُوسم
  const tw = await DS.search("رد المبيع المعيب"), tr = (await DS.rows(tw.ids.slice(0, 20))).map((x) => [x, DS.row(x, tw.ts, tw)]);
  check(tr.filter(([x]) => /4430884163/.test(x.url)).length === 1 && tr.some(([, h]) => /منشور في البوابة أكثر من مرة/.test(h)), "الحكم المكرر يُعرض مرة واحدة");
  const pr = await DS.search("بطلان شرط التحكيم لعدم الكتابة"), pp = (await DS.rows(pr.ids.slice(0, 10))).map((x) => [x.title, DS.row(x, pr.ts, pr)]);
  check(!/كلام أحد الخصوم/.test(pp[0][1]) && pp.every(([t, h]) => !/3890/.test(t) || /كلام أحد الخصوم/.test(h)), "كلام الخصم موسوم ولا يتصدر");
  // الرقم والاستبعاد والعبارة بين علامتي تنصيص على طريقتها السابقة
  const n = await DS.search("4830447879"); check((await DS.rows(n.ids.slice(0, 1)))[0].url.endsWith("4830447879"), "البحث بالرقم");
  const q = await DS.search('"مصادقة الرصيد"'); check(q.ids.length > 0 && q.near == null, `العبارة الحرفية: ${q.ids.length}`);
  const x = await DS.search("مقاولة -تحكيم"); check(x.ids.length > 0 && x.neg, "الاستبعاد");
  const f = await DS.far("إثبات الدين برسائل الواتساب"); check(f.near == null, `المتفرقة: ${f.ids.length}`);
  const w = await DS.search("الواتس"); check(w.near > 300, `كلمة واحدة: ${w.near}`);
  console.log(bad ? `فشل ${bad}` : "نجحت كلها"); process.exit(bad ? 1 : 0);
})();
