// المساعد القانوني لموقع الطلحي للمحاماة — عامل Cloudflare (غير منشور بعد).
// يسترجع المواد من فهرس البحث العام في الموقع (/ls/)، ثم يطلب من Claude جوابًا مسندًا
// إلى تلك المواد وحدها، ويرفض الجواب حين لا يجد سندًا. لا يحفظ السؤال.
// التشغيل يحتاج: حساب Cloudflare، ومفتاح واجهة Claude في السر ANTHROPIC_API_KEY.
import Anthropic from "@anthropic-ai/sdk";

const SITE = "https://arablawyers.xyz";
const TOP_K = 8;

// التطبيع والتجذيع مطابقان لـ tools/lawsearch.py و static/lsearch.js
const TASHKEEL = /[\u064B-\u0652\u0670\u0640]/g;
const PREFIXES = ["وبال", "وكال", "فبال", "فال", "وال", "بال", "كال", "لل", "ال"];
const STOP = new Set("في من على الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم".split(" "));
function norm(s) {
  s = (s || "").replace(TASHKEEL, "").toLowerCase().replace(/[أإآٱ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").replace(/ؤ/g, "و").replace(/ئ/g, "ي");
  return s.replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)));
}
function stem(w) { for (const p of PREFIXES) if (w.startsWith(p) && w.length - p.length >= 2) return w.slice(p.length); return w; }
function tokens(s) {
  const out = [];
  for (let w of norm(s).split(/[^0-9a-zء-ي]+/)) {
    if (w.length < 2 || STOP.has(w)) continue;
    w = stem(w);
    if (w.length >= 2 && !STOP.has(w)) out.push(w);
  }
  return out;
}
const key = (w) => [...w.slice(0, 2)].map((c) => c.charCodeAt(0).toString(16).padStart(4, "0")).join("-");
function decode(s) { let prev = 0; return s.split(",").map((x) => (prev += parseInt(x, 36))); }

async function getJSON(path, ctx) {
  const r = await fetch(SITE + path, { cf: { cacheTtl: 3600 } });
  if (!r.ok) return null;
  return r.json();
}

// استرجاع: يجمع درجة كل مادة بعدد كلمات السؤال الواردة فيها، مع ترجيح الكلمة النادرة.
async function retrieve(question) {
  const meta = await getJSON("/ls/meta.json");
  const words = [...new Set(tokens(question))].slice(0, 12);
  const score = new Map();
  for (const w of words) {
    const shard = await getJSON(`/ls/i/${key(w)}.json`);
    if (!shard || !shard[w]) continue;
    const ids = decode(shard[w]);
    const idf = Math.log(1 + meta.n / ids.length);
    for (const id of ids) score.set(id, (score.get(id) || 0) + idf);
  }
  const top = [...score.entries()].sort((a, b) => b[1] - a[1]).slice(0, TOP_K);
  const out = [];
  for (const [gid] of top) {
    const li = meta.laws.findIndex((L) => gid >= L[3] && gid < L[3] + L[4]);
    if (li < 0) continue;
    const [slug, title] = meta.laws[li];
    const texts = await getJSON(`/ls/t/${li}.json`);
    const [label, , body] = texts[gid - meta.laws[li][3]];
    out.push({ law: title, article: label, text: body.slice(0, 4000), url: `${SITE}/saudi-laws/${encodeURIComponent(slug)}#${meta.a[gid]}` });
  }
  return out;
}

const SYSTEM = `أنت المساعد القانوني لموقع "الطلحي للمحاماة". تجيب عن أسئلة الأنظمة السعودية بالعربية الفصحى المبسطة.
القواعد:
1. اعتمد فقط على المواد المرفقة في رسالة المستخدم داخل <مواد>. لا تذكر مادة أو نظامًا أو حكمًا غير مرفق.
2. أسند كل جملة حكمية إلى مصدرها بالصيغة: (المادة X من نظام Y) مع رابطها المرفق.
3. إن لم تكفِ المواد المرفقة للجواب فقل ذلك صراحة، واقترح تحويل السؤال إلى استشارة لدى المحامي، ولا تخمّن.
4. إن ذكر السائل تاريخ واقعة فنبّه إلى أن العبرة بالنص النافذ وقتها، وأن المواد المرفقة هي النص الحالي في الموقع.
5. اختم بأن الجواب معلومة قانونية عامة لا تُغني عن استشارة.
6. لا تطلب من السائل بيانات شخصية، ولا تعلّق على قضية منظورة بعينها.`;

export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("POST only", { status: 405 });
    const { question } = await request.json().catch(() => ({}));
    if (!question || question.length > 2000) return Response.json({ error: "سؤال غير صالح" }, { status: 400 });
    const sources = await retrieve(question);
    if (!sources.length) return Response.json({ answer: "لم أجد في مكتبة الأنظمة مادة تتصل بسؤالك. يمكنك تحويله إلى استشارة لدى المحامي.", sources: [] });
    const docs = sources.map((s, i) => `<مادة رقم="${i + 1}" النظام="${s.law}" المادة="${s.article}" الرابط="${s.url}">\n${s.text}\n</مادة>`).join("\n");
    const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY });
    const msg = await client.messages.create({
      model: env.MODEL || "claude-sonnet-5-5", // الموازنة المعتمدة في 17 ديسمبر بُنيت على Sonnet وHaiku
      max_tokens: 4000,
      output_config: { effort: "medium" },
      system: [{ type: "text", text: SYSTEM, cache_control: { type: "ephemeral" } }],
      messages: [{ role: "user", content: `<مواد>\n${docs}\n</مواد>\n\nالسؤال: ${question}` }],
    });
    if (msg.stop_reason === "refusal") return Response.json({ answer: "تعذّر الجواب عن هذا السؤال. يمكنك تحويله إلى استشارة لدى المحامي.", sources });
    const answer = msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
    return Response.json({ answer, sources });
  },
};
