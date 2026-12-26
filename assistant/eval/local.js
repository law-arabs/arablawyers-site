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
// نتائج البحث بالمعنى من ملف محفوظ (SEMANTIC=مسار)، لأن متجهاته لا تُحسب محليًا
const near = process.env.SEMANTIC && JSON.parse(await readFile(process.env.SEMANTIC, "utf8"));
export const localLibrary = new Library(
  (p) => { if (!cache.has(p)) cache.set(p, readFile(base + p, "utf8").then(JSON.parse, () => null)); return cache.get(p); },
  text, SITE, near && (async (q, l, d) => near[q] && { l: near[q].l.slice(0, l), d: near[q].d.slice(0, d) }));
