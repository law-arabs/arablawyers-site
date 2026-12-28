// البحث بالمعنى داخل أسباب الأحكام، للمساعد وحده. الشرح: docs/SEARCH.md («أسباب الأحكام»)
// GET /r?q=نص&k=24 ← أقرب الأحكام بأقرب مقطع من أسبابها: [{u رابطه، t عنوانه، s بيانه، p مسار نصه، a موضع المقطع، n طوله، sc}]
// POST /embed ← متجهات النصوص لـtools/semantic.py (برمز EMBED_KEY وحده)
// لا يحفظ نص البحث ولا يسجله، ولو مؤقتًا.
import { core, distinct, norm, topk } from "../lib.js";
import { MODEL, embed, load, rows } from "../index.js";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/embed" && request.method === "POST") return embed(request, env);
    if (url.pathname !== "/r" || request.method !== "GET") return Response.json({ error: "غير موجود" }, { status: 404 });
    const q = norm(url.searchParams.get("q")).slice(0, 600), k = Math.min(40, +url.searchParams.get("k") || 24);
    if (q.length < 3) return Response.json([]);
    try {
      const [idx, e] = await Promise.all([load(env), env.AI.run(MODEL, { text: [q] })]);
      const qv = core(e.data[0], idx.mu, idx.P, idx.meta.dim), size = idx.V[0].length / idx.meta.dim;
      const best = idx.V.flatMap((V, n) => topk(qv, V, new Uint8Array(V.length / idx.meta.dim), idx.meta.dim, [k * 4])[0].map(([i, s]) => [n * size + i, s])).sort((a, b) => b[1] - a[1]).slice(0, k * 4);
      const got = await rows(env, idx, best.map((x) => x[0]));
      return Response.json(distinct(got.map((r, i) => r && { u: r[0], t: r[1], s: r[2], p: r[3], a: r[4], n: r[5], sc: Math.round(best[i][1] * 1000) / 1000 }), k), { headers: { "Cache-Control": "no-store" } });
    } catch (err) {
      console.error("r", err?.name || "error"); // نوع الخطأ وحده، لا نص البحث
      return Response.json({ error: "تعذر البحث الآن" }, { status: 503 });
    }
  },
};
