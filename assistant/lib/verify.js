// التحقق الآلي من كل فقرة قبل عرضها. لا تُعرض فقرة إلا إذا:
//   1) استندت إلى مصدر استرجعه الخادم فعلًا، لا إلى مصدر سماه النموذج.
//   2) طابق اقتباسها نص ذلك المصدر حرفًا بحرف (بعد إسقاط التشكيل وعلامات الترقيم).
//   3) كان كل رقم مادة تذكره هو المصدر المسند إليه، أو وارد في نصه.
//   4) ورد كل رقم آخر فيها (مدة، مبلغ، نسبة، رقم حكم) في المصدر أو في كلام السائل.
import { articleRefs } from "./refs.js";
import { norm, tokens } from "./retrieve.js";
import { since, status } from "./prompts.js";

const flat = (s) => norm(s).replace(/[^0-9a-zء-ي]+/g, " ").trim();

const ONES = { واحد: 1, واحده: 1, احد: 1, احدي: 1, اثنان: 2, اثنين: 2, اثنتان: 2, اثنتين: 2, اثنا: 2, اثني: 2, اثنتا: 2, اثنتي: 2, ثلاث: 3, ثلاثه: 3, اربع: 4, اربعه: 4, خمس: 5, خمسه: 5, ست: 6, سته: 6, سبع: 7, سبعه: 7, ثمان: 8, ثماني: 8, ثمانيه: 8, تسع: 9, تسعه: 9, عشر: 10, عشره: 10 };
const TENS = { عشرون: 20, عشرين: 20, ثلاثون: 30, ثلاثين: 30, اربعون: 40, اربعين: 40, خمسون: 50, خمسين: 50, ستون: 60, ستين: 60, سبعون: 70, سبعين: 70, ثمانون: 80, ثمانين: 80, تسعون: 90, تسعين: 90 };
const HUNDREDS = { مايه: 100, ميه: 100, مايتان: 200, مايتين: 200, ميتان: 200, ميتين: 200, مايتا: 200, مايتي: 200, ميتا: 200, ميتي: 200 };
["ثلاث", "اربع", "خمس", "ست", "سبع", "ثمان", "تسع"].forEach((w, i) => { HUNDREDS[w + "مايه"] = HUNDREDS[w + "ميه"] = (i + 3) * 100; });
const SCALE = { الف: 1e3, الاف: 1e3, الفا: 1e3, مليون: 1e6, ملايين: 1e6, مليونا: 1e6 };
const DUAL = { الفان: 2e3, الفين: 2e3, مليونان: 2e6, مليونين: 2e6, شهران: 2, شهرين: 2, سنتان: 2, سنتين: 2, يومان: 2, يومين: 2, عامين: 2, عامان: 2, اسبوعان: 2, اسبوعين: 2, نصف: 0.5, ثلث: 1 / 3 };

/** أعداد النص، ما كُتب منها بالأرقام وما كُتب بالحروف. وتُسقط بدائل الأسماء مثل [اسم 3]. */
export function numbers(text) {
  const out = new Set();
  const t = norm((text || "").replace(/\[[^\[\]\d]{2,14}\d+\]/g, " ")).replace(/(\d)[,٬](?=\d{3}(?!\d))/g, "$1").replace(/(\d)٫(\d)/g, "$1.$2");
  for (const m of t.matchAll(/\d+(?:\.\d+)?/g)) out.add(Number(m[0]));
  let total = 0, cur = 0;
  const flush = () => { if (total + cur) out.add(total + cur); total = cur = 0; };
  for (const raw of t.split(/[^0-9ء-ي]+/)) {
    let w = raw;
    const val = (x) => ONES[x] ?? TENS[x] ?? HUNDREDS[x];
    if (val(w) === undefined && SCALE[w] === undefined) w = w.replace(/^و(?=.{2})/, "");
    if (val(w) === undefined && SCALE[w] === undefined) w = w.replace(/^(?:ال|بال|لل)(?=.{2})/, "").replace(/^ب(?=.{3})/, "");
    const v = val(w);
    if (v !== undefined) { if (cur && v >= 100 && cur < 10) cur *= v; else cur += v; }
    else if (SCALE[w]) { total += (cur || 1) * SCALE[w]; cur = 0; }
    else { flush(); if (DUAL[w]) out.add(DUAL[w]); }
  }
  flush();
  return out;
}

function sameLaw(mention, law) {
  const a = tokens(mention).filter((w) => w !== "نظام"), b = new Set(tokens(law));
  // «النظام» أو «اللائحة» وحدها: تعود إلى المصدر المسند إليه
  if (!a.length || !law) return true;
  const L = tokens(law).filter((w) => w !== "نظام");
  return L.length ? L.every((w) => a.includes(w)) || a.slice(0, 2).every((w) => b.has(w)) : true;
}

/** يعيد قائمة أسباب رفض الفقرة (فارغة إذا سلمت). given: كلام المستخدم، فأرقامه مأذون في ذكرها. */
export function problems(par, byId, given = "") {
  const bad = [], cites = par.cites || [];
  if (!cites.length) bad.push("فقرة بلا مصدر");
  const used = [];
  for (const c of cites) {
    const s = byId.get(c.src);
    if (!s) { bad.push(`المصدر ${c.src} غير موجود في المصادر المرفقة`); continue; }
    used.push(s);
    const q = flat(c.quote);
    if (q.split(" ").length < 3 && q.length < 12) bad.push(`اقتباس ${c.src} أقصر من أن يُتحقق منه`);
    else if (!flat(s.text).includes(q) && !flat(s.title).includes(q)) bad.push(`الاقتباس من ${c.src} لا يطابق نصه`);
  }
  if (/https?:|www\./.test(par.text)) bad.push("رابط داخل النص");
  if (/\bS\d+\b/.test(par.text)) bad.push("رمز مصدر داخل النص");
  const body = used.map((s) => s.title + " " + s.text).join(" ");
  const inside = used.flatMap((s) => articleRefs(s.text).map((r) => ({ ...r, from: s.law, past: s.past })));
  const said = articleRefs(given);
  for (const r of articleRefs(par.text)) {
    const ok = used.some((s) => s.kind === "article" && s.article?.split(" ")[0] === String(r.n) && (!r.law || sameLaw(r.law, s.law)))
      || inside.some((x) => x.n === r.n && (!x.past || /وقت (صدور )?الحكم|حينها|آنذاك|وقتها/.test(par.text)) && (!r.law || (x.law && !/^(ال|هذا ال)?(نظام|لايحه)$/.test(x.law.trim()) ? sameLaw(r.law, x.law) : sameLaw(r.law, x.from || ""))))
      || used.some((s) => s.kind === "absent" && s.title.includes(`(${r.n})`))
      || said.some((x) => x.n === r.n && (!r.law || !x.law || sameLaw(r.law, x.law))) && used.some((s) => s.kind === "absent" || s.kind === "contract" || s.kind === "text");
    if (!ok) bad.push(`المادة (${r.n})${r.law ? " من " + r.law : ""} ليست من مصادر الفقرة`);
  }
  const refNums = new Set(articleRefs(par.text).map((r) => r.n));
  // وتواريخ بدء العمل والإلغاء ترد في بيان السريان الذي يحسبه الخادم، لا في نص المادة
  const allowed = new Set([...numbers(body), ...numbers(given), ...used.flatMap((x) => [...numbers(status(x.validity)), ...numbers(since(x.validity))])]);
  for (const n of numbers(par.text)) {
    if (n <= 2 || refNums.has(n) || allowed.has(n)) continue;
    bad.push(`الرقم ${n} لم يرد في المصدر`);
  }
  return bad;
}

/** نص حر من النموذج خارج الفقرات (العناوين، النواقص): لا يحمل حكمًا، فلا مادة فيه ولا رابط ولا رقم غير وارد في كلام السائل. */
export function plainOk(text, given = "") {
  if (/https?:|www\.|\bS\d+\b/.test(text)) return false;
  const said = numbers(given);
  return !articleRefs(text).some((r) => !articleRefs(given).some((x) => x.n === r.n)) && [...numbers(text)].every((n) => n <= 2 || said.has(n));
}

/** درجة قوة السند، يحسبها الخادم من نوع المصدر وسريانه، ولا يقررها النموذج. */
export function strength(sources) {
  const arts = sources.filter((s) => s.kind === "article");
  const cases = sources.filter((s) => ["judgment", "principle", "codex"].includes(s.kind));
  const weak = arts.filter((s) => {
    const v = s.validity || {};
    return v.state === "repealed" || v.state === "unmerged" || v.law || v.missing || v.effect?.inForce === false || v.replacedBy?.some((b) => b.inForce !== false);
  });
  if (arts.length && weak.length === arts.length) return { level: "check", label: "نص يلزم التحقق من سريانه" };
  if (arts.length && cases.length) return { level: "high", label: "نص نظامي وتطبيق قضائي" };
  if (arts.length) return { level: "high", label: "نص نظامي" };
  if (cases.length) return { level: "medium", label: cases.length > 1 ? "تطبيقات قضائية" : "تطبيق قضائي واحد" };
  if (sources.some((s) => s.kind === "order")) return { level: "medium", label: "قرار أو تعميم" };
  return { level: "none", label: "" };
}
