// البحث بالمعنى لموقع الطلحي للمحاماة — عامل Cloudflare. الشرح: docs/SEARCH.md («البحث بالمعنى»)
// GET  /q?q=نص&l=8&d=6  (وn=1 بلا ذاكرة مؤقتة) ← أقرب المواد والوثائق في المعنى (لا يحفظ نص البحث ولا يسجله)
// POST /embed            ← متجهات النصوص لـtools/semantic.py (برمز EMBED_KEY وحده)
import CONCEPTS from "../content/search-concepts.json";
import { concepts, core, norm, topk } from "./lib.js";

const EXPAND = concepts(CONCEPTS.map);

const MODEL = "@cf/baai/bge-m3";
const ORIGINS = new Set(["https://arablawyers.xyz", "https://www.arablawyers.xyz", "https://arablawyers-site.arablawyers-com.workers.dev"]);
let IDX = null; // يبقى في ذاكرة العامل بين الطلبات

async function load(env) {
  if (IDX) return IDX;
  const get = async (p) => {
    const r = await env.ASSETS.fetch(new Request("https://assets.local/" + p));
    if (!r.ok) throw new Error("asset " + p);
    return r;
  };
  const m = await (await get("meta.json")).json();
  const [parts, p, k] = await Promise.all([Promise.all((m.parts || ["v.bin"]).map(async (f) => new Int8Array(await (await get(f)).arrayBuffer()))), get("p.bin").then((r) => r.arrayBuffer()), get("k.bin").then((r) => r.arrayBuffer())]);
  const v = new Int8Array(parts.reduce((a, x) => a + x.length, 0));
  parts.reduce((o, x) => (v.set(x, o), o + x.length), 0);
  const P = new Float32Array(p);
  if (!m.n || v.length !== m.n * m.dim) throw new Error("index");
  IDX = { meta: m, V: v, mu: P.subarray(0, 1024), P: P.subarray(1024), K: new Uint8Array(k), chunks: new Map() };
  return IDX;
}

async function rows(env, idx, ids) {
  const need = [...new Set(ids.map((i) => Math.floor(i / idx.meta.chunk)))].filter((c) => !idx.chunks.has(c));
  await Promise.all(need.map(async (c) => idx.chunks.set(c, await (await env.ASSETS.fetch(new Request(`https://assets.local/r/${c}.json`))).json())));
  if (idx.chunks.size > 200) idx.chunks.clear();
  return ids.map((i) => idx.chunks.get(Math.floor(i / idx.meta.chunk))?.[i % idx.meta.chunk]);
}

const cors = (origin) => ({ "Access-Control-Allow-Origin": ORIGINS.has(origin) ? origin : "https://arablawyers.xyz", Vary: "Origin", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "authorization, content-type" });

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url), origin = request.headers.get("Origin") || "", h = cors(origin);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: h });

    if (url.pathname === "/embed" && request.method === "POST") {
      if (!env.EMBED_KEY || request.headers.get("Authorization") !== "Bearer " + env.EMBED_KEY) return new Response("forbidden", { status: 403 });
      const { texts } = await request.json();
      if (!Array.isArray(texts) || !texts.length || texts.length > 100) return new Response("bad", { status: 400 });
      const r = await env.AI.run(MODEL, { text: texts });
      return Response.json({ v: r.data });
    }

    if (url.pathname !== "/q" || request.method !== "GET") return Response.json({ error: "غير موجود" }, { status: 404, headers: h });
    const q = norm(url.searchParams.get("q") || "").slice(0, 300);
    const nl = Math.min(30, +url.searchParams.get("l") || 8), nd = Math.min(30, +url.searchParams.get("d") || 6);
    if (q.length < 3) return Response.json({ l: [], d: [] }, { headers: { ...h, "Cache-Control": "public, max-age=86400" } });

    // النتيجة نفسها للبحث نفسه: تُحفظ في ذاكرة الشبكة يومًا ببصمة النص لا بنصه، وبلا معرّف للسائل
    const mark = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(q)))].map((b) => b.toString(16).padStart(2, "0")).join("");
    const key = new Request(`https://cache.local/q/${mark}/${nl}/${nd}/${env.VERSION || ""}`);
    const keep = !url.searchParams.has("n"); // أسئلة المساعد لا تُحفظ ولو مؤقتًا
    const hit = keep && (await caches.default.match(key));
    if (hit) { const r = new Response(hit.body, hit); Object.entries(h).forEach(([a, b]) => r.headers.set(a, b)); return r; }

    try {
      const [idx, e] = await Promise.all([load(env), env.AI.run(MODEL, { text: [EXPAND(q)] })]);
      const qv = core(e.data[0], idx.mu, idx.P, idx.meta.dim);
      const [L, D] = topk(qv, idx.V, idx.K, idx.meta.dim, [nl * 2, nd * 2]);
      const [rl, rd] = await Promise.all([rows(env, idx, L.map((x) => x[0])), rows(env, idx, D.map((x) => x[0]))]);
      // المادة نفسها في نسختين (النظام، والنظام ولائحته) والحكم المكرر: يُعرض أولهما وحده
      const out = (R, S, n) => { const seen = new Set(); return R.map((r, i) => r && { t: r[1], a: r[2], u: r[3], s: r[4], x: r[5], st: r[6], ...(Number.isInteger(r[7]) && { i: r[7] }), sc: Math.round(S[i][1] * 1000) / 1000 }).filter((x) => { const k = x && (x.a ? x.t.replace(/ و(لائحته|لوائحه)( التنفيذية)?$/, "") + "|" + x.a : x.s); return x && !seen.has(k) && seen.add(k); }).slice(0, n); };
      const res = Response.json({ l: out(rl, L, nl), d: out(rd, D, nd) }, { headers: { ...h, "Cache-Control": "public, max-age=86400" } });
      if (keep) ctx.waitUntil(caches.default.put(key, res.clone()));
      return res;
    } catch (err) {
      console.error("q", err?.name || "error"); // نوع الخطأ وحده، لا نص البحث
      return Response.json({ error: "تعذر البحث بالمعنى الآن" }, { status: 503, headers: h });
    }
  },
};
