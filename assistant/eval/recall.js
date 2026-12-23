// قياس الاسترجاع: هل تصل المادة المرجعية إلى النموذج؟ يعمل دون مفتاح بألفاظ السؤال وحدها، فهو الحد الأدنى.
import { localLibrary } from "./local.js";
import { SET, sameArticle } from "./shared.js";
const items = SET.items.filter((x) => x.expect === "answer");
let hit = 0;
for (const it of items) {
  const got = (await localLibrary.retrieve({ question: it.q, terms: [], laws: [] })).filter((s) => s.kind === "article");
  const at = got.findIndex((s) => sameArticle(s.url, it.articles[0]));
  if (at >= 0) hit++; else console.log(`لم تُسترجع: ${it.id}. ${it.q}  (${it.articles[0].join(" ")})`);
}
console.log(`الاسترجاع اللفظي: ${hit} من ${items.length}`);
