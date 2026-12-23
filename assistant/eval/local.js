// قراءة الفهارس من بناء محلي (_site) بدل الشبكة، لاختبار الاسترجاع دون نشر ودون مفتاح.
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { Library } from "../lib/retrieve.js";
export const SITE = "https://arablawyers.xyz";
const base = fileURLToPath(new URL("../../_site", import.meta.url));
const cache = new Map();
export const localLibrary = new Library(
  (p) => { if (!cache.has(p)) cache.set(p, readFile(base + p, "utf8").then(JSON.parse, () => null)); return cache.get(p); },
  (p) => readFile(base + p, "utf8").catch(() => ""), SITE);
