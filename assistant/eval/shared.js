// ما يشترك فيه قياس الاسترجاع وقياس الأجوبة، والفحص المستقل للاستشهادات.
import { readFileSync } from "node:fs";
import { localLibrary, SITE } from "./local.js";
import { articleRefs } from "../lib/refs.js";
import { norm } from "../lib/retrieve.js";

export const SET = JSON.parse(readFileSync(new URL(process.env.SET === "compound" ? "./compound.json" : "./questions.json", import.meta.url), "utf8"));
export const urlOf = ([law, n]) => `${SITE}/saudi-laws/${encodeURIComponent(law)}#a${n}`;
export const sameArticle = (url, ref) => decodeURIComponent(url || "").replace(/_و(?:(?:لائحته|لوائحه)(?:_التنفيذية)?|أدلته_الإجرائية)(?=#)/, "") === decodeURIComponent(urlOf(ref)); // نسخة النظام مع لائحته نصها واحد
const flat = (s) => norm(s).replace(/[^0-9a-zء-ي]+/g, " ").trim();

/**
 * seen: ما استُرجع بروابطه، وتُؤخذ منه نصوص الأحكام والقرارات وحدها (نص المادة يُقرأ من ملف النظام).
 * يعيد فحص الجواب النهائي من المكتبة مباشرة، دون الاعتماد على ما قبله verify.js:
 * كل مصدر موجود، وكل اقتباس وارد في نص المادة، وكل مادة مذكورة في المتن لها مصدر برقمها.
 * ما يعيده هو الاستشهادات المختلقة، ووجود واحد منها يوقف الإطلاق.
 */
export async function fabricated(r, seen = new Map()) {
  const bad = [], text = new Map(), raw = new Map();
  for (const s of r.sources) {
    const m = /\/saudi-laws\/([^#]+)#(.+)$/.exec(s.url || "");
    if (!m) {
      const x = seen.get(s.url);
      if (s.kind === "absent") continue;
      if (!x || !/^https:\/\/(?:arablawyers\.xyz|[a-z.]+\.gov\.sa)\//.test(s.url || "")) bad.push(`مصدر بلا رابط رسمي: ${s.title}`);
      else { text.set(s.n, flat(x.title + " " + x.text)); raw.set(s.n, x.text); }
      continue;
    }
    const d = await localLibrary.document({ law: decodeURIComponent(m[1]) });
    const x = d?.items.find((i) => i.url === s.url);
    if (!x) bad.push(`مادة غير موجودة: ${s.title}`); else { text.set(s.n, flat(x.text)); raw.set(s.n, x.text); }
  }
  for (const sec of r.sections) for (const p of sec.paragraphs) {
    for (const c of p.cites) if (text.has(c.n) && !text.get(c.n).includes(flat(c.quote))) bad.push(`اقتباس غير وارد في المادة: "${c.quote.slice(0, 80)}"`);
    const cited = p.cites.map((c) => r.sources.find((s) => s.n === c.n)).filter(Boolean);
    // أرقام المواد المأذونة: ما استُشهد به، وما أحال إليه نصه، وما سأل عنه السائل فأُجيب بعدم وجوده
    const known = new Set(cited.flatMap((s) => [...articleRefs(s.title), ...articleRefs(text.get(s.n) || ""), ...articleRefs(s.kind === "article" ? "" : p.cites.filter((c) => c.n === s.n).map((c) => c.quote).join(" "))]).map((x) => x.n));
    for (const { n } of articleRefs(p.text)) if (!known.has(n)) bad.push(`مادة مذكورة بلا مصدر: ${n}`);
  }
  return bad;
}
