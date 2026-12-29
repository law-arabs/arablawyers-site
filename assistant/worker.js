// المساعد الذكي لموقع دليل الحقوق — عامل Cloudflare. الشرح: docs/ASSISTANT.md
// لا يحفظ السؤال ولا الجواب، ولا يكتب محتواهما في السجلات.
import AUTH from "../content/auth.json";
import CFG from "../content/assistant.json";
import ENGLISH from "../content/laws-en.json";
import { BadRequest, UNITS, isPro, run, validate } from "./lib/assistant.js";
import { sha256, verifyUser } from "./lib/auth.js";
import { claude, cost, outOfCredit } from "./lib/llm.js";
import { officeOf, seat } from "./lib/office.js";
import { Library } from "./lib/retrieve.js";
import { cycle, subOf, toReview } from "./lib/subs.js";
import { translate } from "./lib/translate.js";
export { Quota } from "./lib/quota.js";

const SITE = "https://arablawyers.xyz";
const ORIGINS = new Set([SITE, "https://www.arablawyers.xyz", "https://arablawyers-site.arablawyers-com.workers.dev"]);
const MAX_BODY = 700000;
const PAUSED = "المساعد متوقف مؤقتًا. البحث في الأنظمة والأحكام متاح في الموقع";

const file = (type) => async (path) => {
  const r = await fetch(SITE + path, { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!r.ok) { await r.body?.cancel(); return type === "json" ? null : ""; }
  return r[type]();
};
// البحث بالمعنى من عامله (search/) بربط داخلي، لا عبر الشبكة. وإن تعذر بقي البحث باللفظ
let SEARCH = null;
const near = async (q, l, d) => {
  const r = SEARCH && (await SEARCH.fetch(`https://search/q?n=1&l=${l}&d=${d}&q=${encodeURIComponent(q)}`));
  if (r && !r.ok) await r.body?.cancel();
  return r?.ok ? r.json() : null;
};
let REASONS = null; // أسباب الأحكام من عامل search/reasons
const reasons = async (q, k) => {
  const r = await REASONS.fetch(`https://reasons/r?k=${k}&q=${encodeURIComponent(q)}`);
  if (!r.ok) await r.body?.cancel();
  return r.ok ? r.json() : null;
};
const library = new Library(file("json"), file("text"), SITE, near);

const plainResult = (status, message) => ({ status, message, personal: false, title: "", sections: [], gaps: [], sources: [], tools: [], dropped: 0 });
const DENIED = plainResult("needs_plan", "هذا طلب كتابة مستند، وهو للمشتركين. يمكنك الآن أن تسأل عن حكم المسألة ومواده، أو أن تطلب إعداد المستند من مكتبنا.");
const REVIEW = plainResult("review", "أُعدّت المسودة وأُحيلت إلى محامٍ في المكتب ليراجعها. تصلك في «مستنداتي» بعد اعتمادها.");

function cors(origin) {
  return { "Access-Control-Allow-Origin": ORIGINS.has(origin) ? origin : SITE, Vary: "Origin", "Access-Control-Allow-Headers": "authorization, content-type", "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Max-Age": "86400", "Cache-Control": "no-store" };
}
const fail = (h, code, error, extra) => Response.json({ error, ...extra }, { status: code, headers: h });

export default {
  async fetch(request, env, ctx) {
    const origin = request.headers.get("Origin") || "", h = cors(origin);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    const path = new URL(request.url).pathname;
    if (request.method !== "POST" || (path !== "/v1/run" && path !== "/v1/me")) return fail(h, 404, "غير موجود");
    if (!ORIGINS.has(origin)) return fail(h, 403, "الطلب من غير الموقع");
    // semantic: مغلق حتى يشمله تقويم الأثر
    SEARCH = (CFG.semantic && env.SEARCH) || null; REASONS = (CFG.semantic && env.REASONS) || null;
    library.reasons = REASONS ? reasons : null;
    if (!env.ANTHROPIC_API_KEY) return fail(h, 503, "المساعد غير مفعّل بعد");

    const user = await verifyUser(request.headers.get("Authorization"), AUTH.firebase.projectId);
    if (!user) return fail(h, 401, "سجّل الدخول بحساب بريده موثق");
    const staff = AUTH.owners.includes(user.hash) || CFG.pro.includes(user.hash);
    const office = !staff && CFG.offices ? await officeOf(user.uid, request.headers.get("Authorization"), AUTH.firebase.projectId) : null;
    // الاشتراك الشهري والسنوي: كل من في مقاعده يسأل من حصة واحدة
    // ومن له مقعد وباقة مستقلة يسأل من الأكبر حصة
    const [place, own] = !staff && !office && CFG.subs ? await Promise.all([officeOf(user.uid, request.headers.get("Authorization"), AUTH.firebase.projectId, fetch, seat(CFG.limits.planUsd)), subOf(user.uid, request.headers.get("Authorization"), AUTH.firebase.projectId)]) : [null, null];
    const sub = own && !(place && place.cap >= (own.cap || CFG.limits.subUsd)) ? own : null, seated = sub ? null : place;
    // subs = "ask": الأسئلة وحدها للمشترك، وتبقى المستندات مغلقة
    const docs = CFG.subs === true, pro = staff || !!office || (docs && !!sub?.lawyer), month = library.today().slice(0, 7), who = await sha256(user.uid);
    // رصيد المكتب أو المشترك وحده، وما ينفقه محسوب أيضًا في سقف الموقع
    const cap = office?.cap || seated?.cap || sub?.cap || CFG.limits.subUsd, team = office || seated, purse = team ? env.QUOTA.get(env.QUOTA.idFromName("o:" + team.id)) : sub ? env.QUOTA.get(env.QUOTA.idFromName("s:" + who)) : null;
    // حصة الاشتراك تتجدد بشهوره هو، وحصة صياغة المكتب وسقف الموقع بالشهر الميلادي
    const plan = seated || sub, turn = plan ? cycle(plan.end) : null, term = turn?.key || month;
    if (path === "/v1/me") return Response.json({ pro, sub: !!sub && docs, member: !!sub || !!seated || pro, review: !!sub && docs && !pro, ...(plan && { used: Math.min(100, Math.round((100 * (await purse.spend(term))) / cap)), renews: turn.renews }), trainee: !!office?.trainee, office: !!office, ...(office && { used: Math.min(100, Math.round((100 * (await purse.spend(month))) / office.cap)) }) }, { headers: h });
    if (CFG.members && !pro && !sub && !seated) return fail(h, 403, "المساعد النظامي للمشتركين. البحث في الأنظمة والأحكام متاح للجميع");
    if (!CFG.live && !pro) return fail(h, 403, "المساعد غير متاح للعموم بعد");

    let req;
    try {
      const raw = await request.text();
      if (raw.length > MAX_BODY) return fail(h, 413, "الملف أكبر من الحد المسموح");
      req = validate(JSON.parse(raw));
    } catch (e) { return fail(h, 400, e instanceof BadRequest ? e.message : "طلب غير صالح"); }
    // التحليل والصياغة لحالة بعينها: للمحامي المرخص وحده
    if (isPro(req.task) && !pro && !(sub && docs)) return fail(h, 403, "الصياغة ومراجعة العقود للمشتركين");

    // english: ترجمة الجواب، مغلقة للعموم حتى تُقاس
    if (req.task === "translate" && !pro && !CFG.english) return fail(h, 403, "الترجمة غير متاحة للعموم بعد");

    // وثائق العموم: يفتحها upload، ولها حد طول تتيسر معه مراجعة النص قبل إرساله
    if (!pro && req.text && !CFG.upload) return fail(h, 403, "تحليل الوثائق المرفوعة غير متاح للعموم بعد");
    if (!pro && req.text?.length > CFG.limits.text) return fail(h, 413, `الوثيقة أطول من الحد المتاح (${CFG.limits.text} حرف)`);

    const day = library.today(), limit = pro ? CFG.limits.pro : sub || seated ? CFG.limits.sub : CFG.limits.user;
    let units = UNITS[req.task], shared = office ? 0 : units; // shared: ما حُجز من حصة الموقع
    const mine = env.QUOTA.get(env.QUOTA.idFromName("u:" + who)), site = env.QUOTA.get(env.QUOTA.idFromName("site"));
    if ((await site.spend(month)) >= CFG.limits.usd) return fail(h, 503, PAUSED);
    if (purse && (await purse.spend(term)) >= cap) return fail(h, 429, `${team ? "بلغ اشتراك مكتبك حصته" : "بلغت حصة باقتك"} من المساعد. تتجدد ${turn ? "في " + turn.renews.split("-").reverse().map(Number).join("/") : "أول الشهر القادم"}، ${team ? "ولمدير المكتب طلب زيادتها" : "ولك طلب باقة أكبر"}`);
    let q = await mine.take(day, units, limit);
    if (!q.ok) return fail(h, 429, "بلغت حد اليوم. يتجدد بعد منتصف الليل بتوقيت الرياض", { left: q.left });
    if (!office && !(await site.take(day, units, CFG.limits.site)).ok) { await mine.give(day, units); return fail(h, 429, "بلغ الموقع سقف اليوم. حاول غدًا"); }

    // سطر لكل مرحلة ثم النتيجة، حتى لا يبدو الانتظار توقفًا
    const { readable, writable } = new TransformStream(), w = writable.getWriter(), enc = new TextEncoder();
    const send = (x) => w.write(enc.encode(JSON.stringify(x) + "\n")).catch(() => {});
    // الكتابة قد تطول دقائق بلا مرحلة جديدة، والاتصال الصامت يُقطع: سطر فارغ كل عشر ثوان يتخطاه المتصفح
    const beat = setInterval(() => { w.write(enc.encode("\n")).catch(() => {}); }, 10000);
    let spent = 0;
    const llm = claude({ apiKey: env.ANTHROPIC_API_KEY, models: CFG.models, onUsage: (u) => { spent += cost(u); } });
    // الطلب المفتوح: تُعرف خدمته بعد قراءته، فتُفحص الصلاحية ويُحجز ما بقي من وحداتها
    const gate = async (task) => {
      if (isPro(task) && !pro && !(sub && docs)) return { ...DENIED, task };
      const more = UNITS[task] - units;
      if (more <= 0) return null;
      const t = await mine.take(day, more, limit);
      if (!t.ok) throw new BadRequest("بلغت حد اليوم من المستندات. يتجدد بعد منتصف الليل بتوقيت الرياض");
      units += more; q = t;
      if (!office && !(await site.take(day, more, CFG.limits.site)).ok) throw new BadRequest("بلغ الموقع سقف اليوم. حاول غدًا");
      if (!office) shared += more;
      return null;
    };
    ctx.waitUntil((async () => {
      try {
        if (req.task === "translate") return void (await send({ result: { task: "translate", items: await translate(llm, req.parts, ENGLISH.laws), left: q.left } }));
        let result = await run(req, { library, llm, progress: (stage, found) => send({ stage, ...(found && { found }) }), part: (p) => send({ part: p }), gate, deep: pro || !!CFG.deep, study: pro || !!(sub && docs) });
        // ما أُعد لحالة بعينها لا يصل إلى غير المحامي قبل أن يراجعه محامٍ (docs/ASSISTANT.md)
        if (result.draft && !pro) {
          const id = await toReview({ uid: user.uid, header: request.headers.get("Authorization"), project: AUTH.firebase.projectId, ask: [req.question, req.facts].filter(Boolean).join("\n"), result });
          result = { ...REVIEW, task: result.task, kind: result.kind, id };
        }
        send({ result: { ...result, left: q.left } });
      } catch (e) {
        await Promise.all([mine.give(day, units), shared && site.give(day, shared)]);
        console.error("run", req.task, e?.kind || e?.status || e?.name); // نوع الخطأ وحده
        send({ error: e instanceof BadRequest ? e.message : outOfCredit(e) ? PAUSED : e?.kind === "refusal" ? "تعذر الجواب عن هذا الطلب" : "تعذر إتمام الطلب الآن. حاول بعد قليل" });
      } finally { clearInterval(beat); if (spent) await Promise.all([site.spend(month, spent), purse?.spend(term, spent)]); await w.close().catch(() => {}); }
    })());
    return new Response(readable, { headers: { ...h, "Content-Type": "application/x-ndjson; charset=utf-8" } });
  },
};
