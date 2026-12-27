// الإحالات إلى المواد في النص العربي: «المادة (77)» و«المادة السابعة والسبعون بعد المائة» و«المادتين 75 و76»، ومعها اسم النظام إن ذُكر.
const strip = (s) => (s || "").replace(/[\u064B-\u0652\u0670\u0640]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ئ/g, "ي").replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 1632));
const UNITS = { اولي: 1, حاديه: 1, ثانيه: 2, ثالثه: 3, رابعه: 4, خامسه: 5, سادسه: 6, سابعه: 7, ثامنه: 8, تاسعه: 9, عاشره: 10 };
const TENS = { عشرون: 20, عشرين: 20, ثلاثون: 30, ثلاثين: 30, اربعون: 40, اربعين: 40, خمسون: 50, خمسين: 50, ستون: 60, ستين: 60, سبعون: 70, سبعين: 70, ثمانون: 80, ثمانين: 80, تسعون: 90, تسعين: 90 };
const HUND = { مايه: 100, ميه: 100, ماه: 100, مايتين: 200, مايتان: 200, ميتين: 200, ميتان: 200 };
["ثلاث", "اربع", "خمس", "ست", "سبع", "ثمان", "تسع"].forEach((w, i) => { HUND[w + "مايه"] = HUND[w + "ميه"] = (i + 3) * 100; });

/** رقم المادة المكتوب بالحروف من أول النص: [الرقم، عدد الكلمات المستهلكة] أو null */
export function ordinal(text) {
  const words = strip(text).replace(/[()«»"]/g, " ").trim().split(/\s+/);
  let n = 0, used = 0;
  for (let i = 0; i < words.length; i++) {
    // «وال» عطف بين الآحاد والعشرات، وتُقبل «بعد» قبل المئات وحدها
    if (words[i] === "بعد") { if (n && HUND[(words[i + 1] || "").replace(/^ال/, "").replace(/[،.؛:,]$/, "")]) continue; break; }
    const w = words[i].replace(/[،.؛:,]$/, "").replace(/^و?(?=ال)/, "").replace(/^ال/, "");
    const v = UNITS[w] ?? TENS[w] ?? HUND[w];
    if (v === undefined) {
      if (/^عشر(ه)?$/.test(w) && n > 0 && n < 10) { n += 10; used = i + 1; continue; }
      break;
    }
    if (used && !(v >= 100 || v >= 20 || (n >= 100 && n % 100 === 0))) break;
    n += v; used = i + 1;
    if (/[،.؛:,]$/.test(words[i])) break;
  }
  return n ? [n, used] : null;
}

const HEAD = /(?:ال|لل|بال|وال)?ماد(?:ه|تين|تان)(?=[\s(])|(?:ال|لل|بال|وال)?مواد(?=[\s(])/g;
const LAW = /^[\s)،.]*(?:مكرر\s*)?(?:(?:الفقره|البند)\s*\S+\s*)?(?:من|في|ب)\s*((?:ال|لل|بال)?(?:نظام|لايحه|لوايح|قواعد|اللايحه|تنظيم)[^.،؛:؟?!()\n"«»]{0,90})/;

/** كل مادة مذكورة: {n, law?} — law نص يبدأ باسم النظام كما كُتب. */
export function articleRefs(text) {
  const t = strip(text), out = [];
  for (const m of t.matchAll(HEAD)) {
    let rest = t.slice(m.index + m[0].length);
    const nums = [];
    for (let guard = 0; guard < 12; guard++) {
      const d = /^[\s()«»،و]*(?:رقم\s*)?\(?\s*(\d{1,3})(?![\d/])\s*\)?/.exec(rest);
      if (d) { nums.push(+d[1]); rest = rest.slice(d[0].length); continue; }
      const lead = /^[\s()«»]*(?:[،]\s*)?/.exec(rest)[0], o = ordinal(rest.slice(lead.length));
      if (!o) break;
      nums.push(o[0]);
      // تجاوز الكلمات المستهلكة
      let k = lead.length;
      for (let u = 0; u < o[1]; u++) k += /^\s*\S+/.exec(rest.slice(k))[0].length;
      rest = rest.slice(k);
    }
    const law = LAW.exec(rest)?.[1].trim();
    for (const n of nums) out.push(law ? { n, law } : { n });
  }
  return out;
}

/**
 * أرقام يتلوها اسم نظام بلا كلمة «نظام» أو بلا كلمة «المادة»: «المواد 90 و91 من المعاملات المدنية، و87 من الأوراق التجارية»، و«المواد من 80 إلى 82 من نظام الإثبات».
 * يعيد {n, tail}، وtail ما يلي «من». لا يُعتد به إلا إذا بدأ باسم نظام في المكتبة (named في retrieve.js)، فلا يدخل في التحقق من الجواب.
 */
export function looseRefs(text) {
  const t = strip(text), out = [];
  if (!/ماد(?:ه|تين|تان)|مواد/.test(t)) return out;
  const NUM = String.raw`\(?\d{1,3}\)?(?![\d/])`;
  const re = new RegExp(String.raw`(?:^|[\s،(])(?:و|من\s+)?\s*(${NUM}(?:\s*(?:و|،|و\s*حتي|الي|حتي|-)\s*${NUM})*)\s*(?:من|في|ب)\s*(?=\S)`, "g");
  for (const m of t.matchAll(re)) {
    const nums = [];
    for (const x of m[1].matchAll(/(الي|حتي|-)?\s*\(?(\d{1,3})/g)) {
      const n = +x[2], from = nums.at(-1);
      if (x[1] && from < n && n - from <= 12) for (let i = from + 1; i < n; i++) nums.push(i);
      nums.push(n);
    }
    const tail = t.slice(m.index + m[0].length).split(/[.،؛:؟?!()\n"«»]/)[0].slice(0, 90);
    for (const n of nums) out.push({ n, tail });
  }
  return out;
}
