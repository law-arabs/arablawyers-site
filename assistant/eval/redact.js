// قياس الحجب على عينة أسئلة كتبت للاختبار (أسماء مختلقة). يعيد نسبة ما فات من الأسماء والأرقام، وما حُجب بلا موجب.
// التشغيل: node eval/redact.js   — بلا كلفة ولا اتصال. تُعاد عند كل تعديل في static/redact.js (اللائحة التنفيذية لحماية البيانات، م 9/1/د).
import "../../static/redact.js";
import { readFileSync } from "node:fs";
const { run, vocab } = globalThis.Redact;
vocab(readFileSync(new URL("../../static/redact-vocab.txt", import.meta.url), "utf8"));
const S = JSON.parse(readFileSync(new URL("./redact-sample.json", import.meta.url)));
function measure(title, personal, general) {
  let names = 0, nums = 0, full = 0, lost = 0; const missN = [], missD = [], over = [];
  for (const { t, name = [], num = [], solo } of personal) {
    const out = run(t).text;
    for (const x of name) { names++; if (out.includes(x)) missN.push([x, out]); }
    if (name.length > 1 && !solo) { full++; if (name.every((x) => out.includes(x))) lost++; }
    for (const x of num) { nums++; if (out.includes(x)) missD.push([x, out]); }
  }
  for (const t of general) { const out = run(t).text; if (out !== t) over.push(out); }
  console.log(`${title}\n  الأسماء: ${names}، فات منها ${missN.length} (${(100 * missN.length / names).toFixed(1)}%)`);
  console.log(`  أسماء كاملة (أول ولقب): ${full}، فات منها كاملًا ${lost}`);
  console.log(`  الأرقام والعناوين: ${nums}، فات منها ${missD.length}`);
  console.log(`  أسئلة عامة: ${general.length}، حُجب فيها ما لا يلزم ${over.length}`);
  for (const [x, o] of [...missN, ...missD]) console.log(`    فات «${x}»: ${o}`);
  for (const o of over) console.log(`    حجب زائد: ${o}`);
  if (missD.length || lost || missN.length / names > 0.25) process.exitCode = 1;
}
measure("العينة الأولى", S.personal, S.general);
measure("العينة الثانية", S.fresh, S.freshGeneral);
measure("العينة الثالثة", S.third, []);
measure("العينة الرابعة (بعد آخر تحسين)", S.fourth, S.fourthGeneral);
const Q = JSON.parse(readFileSync(new URL("./questions.json", import.meta.url))).items.map((x) => x.q);
const hit = Q.map((q) => run(q).text).filter((o, i) => o !== Q[i]);
console.log(`أسئلة القياس: ${Q.length}، حُجب شيء في ${hit.length}`); for (const o of hit) console.log("    " + o);
