// عامل دردشة خدمة العملاء: يجيب عما لا جواب جاهزًا له من معلومات الموقع وحدها. الشرح: docs/SUPPORT.md
// لا يحفظ السؤال ولا الجواب ولا عنوان الشبكة، ولا يكتب محتواها في السجلات. رصيده وسقفه مستقلان عن المساعد النظامي.
import { DurableObject } from "cloudflare:workers";
import CFG from "../content/support.json";
import { claude, cost } from "../assistant/lib/llm.js";
import { MAX, SCHEMA, check, personal, system, take } from "./answer.js";

const SITE = "https://arablawyers.xyz", ORIGINS = new Set([SITE, "https://www.arablawyers.xyz"]);
const HOLD = 0.004; // يُحجز قبل السؤال ثم يُسوّى بالكلفة الفعلية
const SORRY = "لم أجد في معلومات الموقع جوابًا عن هذا. تواصل مع المحامي، أو أرسل بلاغًا يصل إلى إدارة الموقع.";
const FULL = { month: "الإجابة الموسعة متوقفة مؤقتًا. اختر من المواضيع الجاهزة أو تواصل معنا.", site: "الإجابة الموسعة متوقفة اليوم. اختر من المواضيع الجاهزة أو تواصل معنا.", visitor: "بلغت حد اليوم من الأسئلة الموسعة. المواضيع الجاهزة متاحة لك دون حد." };

export class Meter extends DurableObject {
  async take(o) {
    const row = (await this.ctx.storage.get("r")) || {};
    row.salt = row.day === o.day && row.salt ? row.salt : crypto.randomUUID(); // ملح يتغير كل يوم، فلا يُعرف الزائر من رمزه
    const h = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(row.salt + o.ip)));
    const r = take(row, { ...o, who: Array.from(h.slice(0, 9), (b) => b.toString(16).padStart(2, "0")).join("") });
    r.row.salt = row.salt;
    await this.ctx.storage.put("r", r.row);
    await this.ctx.storage.setAlarm(Date.now() + 86400000);
    return { ok: r.ok, why: r.why };
  }
  async settle(month, diff) {
    const row = await this.ctx.storage.get("r");
    if (row?.month === month) { row.usd = Math.max(0, row.usd + diff); await this.ctx.storage.put("r", row); }
  }
  /** بعد يوم من آخر سؤال تُمحى رموز الزوار ويبقى إنفاق الشهر. */
  async alarm() { const r = await this.ctx.storage.get("r"); if (r) await this.ctx.storage.put("r", { month: r.month, usd: r.usd }); }
}

const cors = (o) => ({ "Access-Control-Allow-Origin": ORIGINS.has(o) ? o : SITE, Vary: "Origin", "Access-Control-Allow-Headers": "content-type", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Max-Age": "86400", "Cache-Control": "no-store" });

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "", h = cors(origin), say = (code, x) => Response.json(x, { status: code, headers: h });
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    if (request.method !== "POST" || new URL(request.url).pathname !== "/v1/ask") return say(404, { error: "غير موجود" });
    if (!ORIGINS.has(origin)) return say(403, { error: "الطلب من غير الموقع" });
    if (!CFG.ai.live || !env.ANTHROPIC_API_KEY) return say(503, { error: FULL.month });
    let q = "";
    try { const raw = await request.text(); if (raw.length > 6000) throw 0; q = String(JSON.parse(raw).q || "").trim().slice(0, MAX); } catch { return say(400, { error: "طلب غير صالح" }); }
    if (q.length < 2) return say(400, { error: "اكتب سؤالك أولًا" });
    if (personal(q)) return say(422, { error: "في السؤال رقم أو بريد. احذفه ثم أعد السؤال." });
    const now = new Date(Date.now() + 10800000).toISOString(), day = now.slice(0, 10), month = now.slice(0, 7), meter = env.METER.get(env.METER.idFromName("site"));
    const t = await meter.take({ day, month, ip: request.headers.get("CF-Connecting-IP") || "", hold: HOLD, visitor: CFG.ai.visitor, site: CFG.ai.site, usd: CFG.ai.usd });
    if (!t.ok) return say(429, { error: FULL[t.why] });
    let spent = 0;
    try {
      const f = await fetch(SITE + "/data/support.json", { cf: { cacheTtl: 3600, cacheEverything: true } });
      if (!f.ok) throw new Error("data");
      const d = await f.json(), llm = claude({ apiKey: env.ANTHROPIC_API_KEY, models: { chat: CFG.ai.model }, onUsage: (u) => { spent += cost(u); } });
      const r = check(await llm.json({ role: "chat", system: system(d), user: `<visitor_question>\n${q.replace(/[<>]/g, " ")}\n</visitor_question>`, schema: SCHEMA, maxTokens: 1500, effort: "low" }), d);
      return say(200, r || { error: SORRY });
    } catch { return say(200, { error: SORRY }); } finally { await meter.settle(month, spent - HOLD); }
  },
};
