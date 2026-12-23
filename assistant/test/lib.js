// مكتبة صغيرة في الذاكرة بشكل الفهارس نفسها، حتى تعمل الاختبارات دون بناء الموقع.
import { Library, tokens } from "../lib/retrieve.js";

const LAWS = [
  ["نظام_العمل", "نظام العمل", "نظام", [
    ["75", "إذا كان العقد غير محدد المدة وكان الأجر يدفع شهريًّا، جاز لأي من طرفيه إنهاؤه بناءً على سبب مشروع بإشعار قبل (ستين) يوماً."],
    ["77", "نص قديم: للطرف المتضرر تعويض تقدره هيئة تسوية الخلافات."],
    ["222", "لا تقبل دعوى العامل بعد مضي اثني عشر شهرًا من انتهاء علاقة العمل."]]],
  ["نظام_التجارة_الإلكترونية", "نظام التجارة الإلكترونية", "نظام", [["13", "للمستهلك فسخ العقد خلال الأيام السبعة التالية لتاريخ تسلمه المنتج."]]],
  ["نظام_حماية_المستهلك", "نظام حماية المستهلك", "نظام", [["76", "يلغي النظام نظام التجارة الإلكترونية. ويعمل به بعد (مائة وثمانين) يومًا من نشره."]]],
];
const files = {};
const shards = { ls: {}, ds: {} };
const key = (w) => [...w.slice(0, 2)].map((c) => c.charCodeAt(0).toString(16).padStart(4, "0")).join("-");
const post = (b, w, i) => { const s = (shards[b][key(w)] ||= {}); (s[w] ||= []).push(i); };
let g = 0;
const meta = { laws: [], a: [] };
LAWS.forEach(([slug, title, kind, arts], li) => {
  meta.laws.push([slug, title, kind, g, arts.length]);
  files[`/ls/t/${li}.json`] = arts.map(([n, t]) => [n, "", t]);
  for (const [n, t] of arts) { meta.a.push("a" + n); for (const w of new Set(tokens(title + " " + t))) post("ls", w, g); g++; }
});
files["/ls/meta.json"] = { ...meta, n: g };
files["/ls/c/meta.json"] = [{ chk: "2026-12-16", src: "هيئة الخبراء بمجلس الوزراء", c: 1 }, { chk: "2026-12-16", by: [[2, "76"]] }, { chk: "2026-12-16", eff: ["76", "يعمل به بعد (مائة وثمانين) يومًا من نشره"], on: "2999-01-01" }];
files["/ls/c/0.json"] = { 1: ["merged", "يستحق الطرف المتضرر من إنهاء العقد لسبب غير مشروع أجر خمسة عشر يوماً عن كل سنة من سنوات خدمة العامل، ويجب ألا يقل التعويض عن أجر العامل لمدة شهرين.", "عُدلت هذه المادة بالمرسوم الملكي رقم (م/46)"], 2: ["repealed", "", "أُلغي الباب الرابع عشر بالمرسوم الملكي رقم (م/1)"] };
const DOCS = [["حكم رقم 4630366954", "المحكمة العمالية – الرياض", "ألزمت المحكمة صاحب العمل بتعويض العامل عن إنهاء العقد لسبب غير مشروع بأجر شهرين."]];
files["/ds/meta.json"] = { n: DOCS.length, chunk: 200 };
files["/ds/r/0.json"] = DOCS.map((d, i) => [0, d[0], d[1], d[2], `/judgments/${i}`, "", "", ""]);
DOCS.forEach((d, i) => { for (const w of new Set(tokens(d.join(" ")))) post("ds", w, i); });
for (const b of ["ls", "ds"]) for (const k in shards[b]) {
  files[`/${b}/i/${k}.json`] = Object.fromEntries(Object.entries(shards[b][k]).map(([w, ids]) => { let p = 0; return [w, ids.map((i) => { const d = i - p; p = i; return d.toString(36); }).join(",")]; }));
}
export const library = new Library(async (p) => files[p] ?? null, async () => "", "https://arablawyers.xyz");
