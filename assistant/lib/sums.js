// حساب المستندات: يكتب النموذج المعادلة كاملة، ويعيد الخادم حسابها. لا يُقبل ناتج إلا إن كانت كل أعداده
// من كلام المستخدم أو من ناتج معادلة ثبتت قبلها، وصح حسابه. وما لم يثبت يرده التحقق كأي رقم بلا مصدر (verify.js).
import { numbers } from "./verify.js";

const N = String.raw`\d[\d,٬]*(?:[.٫]\d+)?`, UNIT = String.raw`(?:\s*[%٪])?(?:\s*(?:ريالًا|ريالا|ريال|يومًا|يوما|يوم|أيام|شهرًا|شهر|أشهر))?(?:\s*سعودي)?`;
const EQ = new RegExp(`${N}${UNIT}(?:\\s*[×+−–*-]\\s*${N}${UNIT})+\\s*=\\s*${N}`, "g");
const PART = new RegExp(`(${N})\\s*([%٪])?|([×+−–*-])`, "g");
const latin = (t) => t.replace(/[٠-٩]/g, (d) => "٠١٢٣٤٥٦٧٨٩".indexOf(d));
const val = (x) => Number(x.replace(/[,٬]/g, "").replace("٫", "."));

/** نواتج المعادلات الصحيحة في نصوص المستند بترتيبها */
export function sums(texts, given) {
  const known = numbers(given), out = [];
  for (const text of texts) for (const [eq] of latin(text || "").matchAll(EQ)) {
    const cut = eq.lastIndexOf("="), result = val(eq.slice(cut + 1).trim()), terms = [[]];
    let sign = 1, ok = true;
    const signs = [1];
    for (const m of eq.slice(0, cut).matchAll(PART)) {
      if (m[3]) { if (m[3] === "×" || m[3] === "*") continue; sign = m[3] === "+" ? 1 : -1; terms.push([]); signs.push(sign); continue; }
      const n = val(m[1]);
      if (!known.has(n)) ok = false;
      terms.at(-1).push(m[2] ? n / 100 : n);
    }
    const total = terms.reduce((s, t, i) => s + signs[i] * t.reduce((a, b) => a * b, 1), 0);
    if (!ok || Math.abs(total - result) > 0.005) continue;
    known.add(result); out.push(result);
  }
  return out;
}
