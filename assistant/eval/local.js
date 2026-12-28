// قراءة الفهارس من بناء محلي (_site) بدل الشبكة، لاختبار الاسترجاع دون نشر ودون مفتاح.
import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { fileURLToPath } from "node:url";
import { searchText, slot } from "../../cloudflare/worker.js";
import { Library } from "../lib/retrieve.js";
export const SITE = "https://arablawyers.xyz";
const base = fileURLToPath(new URL("../../_site", import.meta.url));
const cache = new Map();
const text = async (p) => {
  const k = /^\/ds\/p\/j\/([a-z0-9-]+)\.txt$/.exec(p)?.[1];
  if (k) { const r = await readFile(`${base}/hk/${slot(k)}.json.gz`).then((b) => JSON.parse(gunzipSync(b))[k], () => null); if (r) return searchText(r); }
  return readFile(base + p, "utf8").catch(() => "");
};
const json = (p) => { if (!cache.has(p)) cache.set(p, readFile(base + p, "utf8").then(JSON.parse, () => null)); return cache.get(p); };
// البحث بالمعنى: من ملف محفوظ (SEMANTIC=مسار)، أو من عامل البحث المنشور (SEMANTIC=رابطه)، لأن متجهاته لا تُحسب محليًا.
// العامل المنشور قبل هذا الإصدار لا يعيد رقم الوثيقة (i)، فيُستخرج من رابطها في البناء نفسه
// القياس على ما يُنشر: لا بحث بالمعنى ما دام semantic مغلقًا في الإعداد. وTRY=1 يقيسه قبل فتحه
const on = !!process.env.TRY || JSON.parse(await readFile(new URL("../../content/assistant.json", import.meta.url), "utf8")).semantic;
const S = (on && process.env.SEMANTIC) || "", fixed = S && !/^https:/.test(S) && JSON.parse(await readFile(S, "utf8"));
let index = null;
const byUrl = () => (index ||= (async () => {
  const m = await json("/ds/meta.json"), at = new Map();
  for (let c = 0; m && c * m.chunk < m.n; c++) (JSON.parse(await readFile(`${base}/ds/r/${c}.json`, "utf8"))).forEach((r, j) => at.set(r[4], c * m.chunk + j));
  return at;
})());
/** طلب من عامل منشور، بثلاث محاولات */
async function ask(url) {
  asked.near++;
  for (let n = 0; n < 3; n++) {
    const r = await fetch(url, { signal: AbortSignal.timeout(20000) }).catch(() => null);
    if (r?.ok) return r.json();
    await new Promise((ok) => setTimeout(ok, 800 * (n + 1)));
  }
  asked.failed++;
  return null;
}
export const asked = { near: 0, failed: 0 };
const live = async (q, l, d) => {
  const x = await ask(`${S}/q?n=1&l=${l}&d=${d}&q=${encodeURIComponent(q)}`), at = x && (await byUrl());
  return x && { l: x.l, d: x.d.map((v) => ({ ...v, i: v.i ?? at.get(v.u) })) };
};
const R = (on && process.env.REASONS) || "", deep = (q, k) => ask(`${R}/r?k=${k}&q=${encodeURIComponent(q)}`);
export const localLibrary = new Library(json, text, SITE, fixed ? async (q, l, d) => fixed[q] && { l: fixed[q].l.slice(0, l), d: fixed[q].d.slice(0, d) } : S ? live : null, R ? deep : null);
/** قبل إنفاق شيء: إن طُلب عامل البحث ولم يجب بنتائج معروفة في البناء، توقف القياس. */
export async function ready() {
  if (!S || fixed) return;
  const r = await live("هل يحق لصاحب العمل فصلي بلا إنذار", 6, 6);
  console.log(`البحث بالمعنى: ${r?.l?.length ?? 0} مادة و${r?.d?.filter((x) => x.i != null).length ?? 0} وثيقة`);
  if (R && !(await deep("تخفيض الشرط الجزائي", 5))?.length) throw new Error("عامل أسباب الأحكام لا يجيب");
  if (!r?.l?.length || !r.d.some((x) => x.i != null)) throw new Error("عامل البحث بالمعنى لا يجيب");
}
/** المكتبة لطلب واحد، وseen يجمع ما استُرجع فيه بروابطه لإعادة فحص اقتباسه. */
export function watched(seen, log = () => {}) {
  const note = (l) => { for (const s of l) { const old = seen.get(s.url); seen.set(s.url, old && old.text !== s.text ? { ...s, text: old.text + "\n" + s.text } : s); } /* للحكم الواحد مقتطف في كل مسألة */ return l; };
  return { session() { const L = localLibrary.session(); return Object.assign(L, { retrieve: async (...a) => { const l = note(await localLibrary.retrieve.apply(L, a)); log(a[0], l); return l; }, issues: async (...a) => note(await localLibrary.issues.apply(L, a)), applied: async (...a) => note(await localLibrary.applied.apply(L, a)), best: async (...a) => { const l = await localLibrary.best.apply(L, a); return l && note(l); }, suggested: async (...a) => { const l = note(await localLibrary.suggested.apply(L, a)); console.log("مواد مرشحة:", a[0].join("، "), "| ضُم:", l.map((s) => s.title).join("، ")); return l; } }); } };
}
