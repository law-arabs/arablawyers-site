// تقدير المستند آليًا: المواد اللازمة النافذة، والسوابق، والاستشهاد المختلق، والاكتمال، والشكل.
import { fabricated, sameArticle } from "./shared.js";

// الوقائع والمرفقات من كلام المستخدم، فلا رابط لها

const FORM = { defence: ["الوقائع", "أوجه الدفاع", "الطلبات"], reply: ["الوقائع", "أوجه الدفاع", "الطلبات"], claim: ["الوقائع", "الموضوع", "الطلبات"], appeal: ["الحكم المعترض عليه", "أسباب الاعتراض", "الطلبات"], notice: ["الوقائع", "السند", "المطلوب"], study: ["الخلاصة", "مواطن القوة", "مواطن الضعف", "الإثبات", "ما يسبق الرفع"], opinion: ["الوقائع والمستندات", "الدراسة والتحليل القانوني", "الرأي والنتيجة"] };

export async function score(it, r, seen) {
  const main = (r.sections || []).filter((s) => s.kind !== "contrary"), cited = new Set(main.flatMap((s) => s.paragraphs.flatMap((p) => p.cites.map((c) => c.n))));
  const used = (r.sources || []).filter((s) => cited.has(s.n)), has = (g) => g.some((a) => used.some((s) => s.kind === "article" && sameArticle(s.url, a)));
  const body = main.flatMap((s) => [s.heading, ...s.paragraphs.map((p) => p.text)]).join("\n");
  const form = FORM[it.task];
  const row = {
    id: it.id, task: r.task, taskOk: r.task === it.task || it.task === "defence" && r.task === "reply",
    need: it.need.filter((g) => !has(g)).map((g) => g.map((a) => a.join(" ")).join(" أو ")), needAll: it.need.length,
    extra: it.extra.filter(has).length, extraAll: it.extra.length,
    old: used.filter((s) => s.state === "repealed").map((s) => s.title),
    judgments: used.filter((s) => s.kind === "judgment").length, other: used.filter((s) => ["order", "principle", "codex"].includes(s.kind)).length, articles: used.filter((s) => s.kind === "article").length,
    fabricated: await fabricated({ ...r, sources: (r.sources || []).filter((s) => !["text", "contract"].includes(s.kind)) }, seen), dropped: r.dropped, missing: it.must.filter((m) => !new RegExp(m).test(body)),
    form: !form || form.every((h, i) => (main[i]?.heading || "").includes(h)), words: body.split(/\s+/).length, gaps: r.gaps?.length || 0,
  };
  row.ok = row.taskOk && !row.need.length && !row.old.length && !row.fabricated.length && !row.missing.length && row.form && (!it.court || row.judgments > 0);
  return row;
}
export function table(rows) {
  const sum = (f) => rows.reduce((n, r) => n + f(r), 0), n = rows.length;
  return [`- المستندات المستوفية: ${rows.filter((r) => r.ok).length} من ${n}`, `- السند اللازم: ${sum((r) => r.needAll - r.need.length)} من ${sum((r) => r.needAll)} مجموعة`, `- السند المكمل: ${sum((r) => r.extra)} من ${sum((r) => r.extraAll)}`, `- الاستشهادات المختلقة: ${sum((r) => r.fabricated.length)}`, `- مواد ملغاة في المتن: ${sum((r) => r.old.length)}`, `- مستندات فيها سابقة: ${rows.filter((r) => r.judgments).length} من ${n}`, "",
    ...rows.map((r) => `- ${r.id}. ${r.task}${r.ok ? " ✓" : ""}: مواد ${r.articles}، أحكام ${r.judgments}، قرارات ومبادئ ${r.other}، كلمات ${r.words}، حُذف ${r.dropped}${[!r.taskOk && "فُهم على غير مراده", r.need.length && "ناقص السند: " + r.need.join("؛ "), r.missing.length && "ناقص المتن: " + r.missing.join("، "), !r.form && "الأقسام على غير الشكل", r.fabricated.length && "مختلق: " + r.fabricated.join("؛ "), r.old.length && "ملغى: " + r.old.join("، ")].filter(Boolean).map((x) => " | " + x).join("")}`)].join("\n");
}
