// تحميل متجهات عامل من ملفاته الثابتة (tools/semantic.py pack)، وسجلات عرضها
const loaded = {}; // يبقى في ذاكرة العامل بين الطلبات

/** المتجهات أجزاءً كما هي (meta.parts)، فلا تتضاعف الذاكرة بضمها */
export function load(env) {
  return (loaded.idx ||= (async () => {
    const get = async (p) => {
      const r = await env.ASSETS.fetch(new Request("https://assets.local/" + p));
      if (!r.ok) throw new Error("asset " + p);
      return r;
    };
    const m = await (await get("meta.json")).json();
    const V = await Promise.all(m.parts.map(async (f) => new Int8Array(await (await get(f)).arrayBuffer())));
    const P = new Float32Array(await (await get("p.bin")).arrayBuffer());
    if (!m.n || V.reduce((a, x) => a + x.length, 0) !== m.n * m.dim) throw new Error("index");
    return { meta: m, V, mu: P.subarray(0, 1024), P: P.subarray(1024), chunks: new Map() };
  })().catch((e) => { loaded.idx = null; throw e; }));
}

export async function rows(env, idx, ids) {
  const at = (i) => Math.floor(i / idx.meta.chunk);
  if (idx.chunks.size > 100) idx.chunks.clear();
  await Promise.all([...new Set(ids.map(at))].filter((c) => !idx.chunks.has(c)).map(async (c) => idx.chunks.set(c, await (await env.ASSETS.fetch(new Request(`https://assets.local/r/${c}.json`))).json())));
  return ids.map((i) => idx.chunks.get(at(i))?.[i % idx.meta.chunk]);
}

export const MODEL = "@cf/baai/bge-m3";

/** POST /embed: متجهات النصوص لـtools/semantic.py، برمز التشغيل EMBED_KEY وحده. */
export async function embed(request, env) {
  if (!env.EMBED_KEY || request.headers.get("Authorization") !== "Bearer " + env.EMBED_KEY) return new Response("forbidden", { status: 403 });
  const { texts } = await request.json();
  if (!Array.isArray(texts) || !texts.length || texts.length > 100) return new Response("bad", { status: 400 });
  return Response.json({ v: (await env.AI.run(MODEL, { text: texts })).data });
}
