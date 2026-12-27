// استدعاء Claude عبر حزمة Anthropic الرسمية، بمخرجات محكومة الشكل.
import Anthropic from "@anthropic-ai/sdk";

export class ModelError extends Error { constructor(kind) { super(kind); this.kind = kind; } }

// دولار لكل مليون وحدة: [مدخل، مخرج]. المدخل المقروء من الذاكرة المؤقتة يُحسب بسعر المدخل كاملًا احتياطًا
const PRICE = { "claude-haiku-5-5": [0.1, 0.5], "claude-sonnet-5-6": [2, 10], "claude-sonnet-5-5": [2, 10], "claude-sonnet-5": [2, 10] };
export const cost = (u) => { const p = PRICE[u.model] || [4, 20]; return (u.input * p[0] + u.output * p[1]) / 1e6; };
/** نفاد الرصيد أو توقف الفوترة: حالة يعالجها المالك لا الزائر */
export const outOfCredit = (e) => e?.status === 402 || e?.status === 401 || /credit balance|billing/i.test(e?.message || "");

/** models: {plan, answer}. onUsage يُستدعى بأعداد الوحدات وحدها، بلا محتوى. */
export function claude({ apiKey, models, onUsage = () => {} }) {
  const client = new Anthropic({ apiKey, maxRetries: 2, timeout: 240000 });
  async function once({ role, system, user, schema, maxTokens, effort, onText }) {
    const model = models[role];
    const req = {
      model, max_tokens: maxTokens,
      system: [{ type: "text", text: system, cache_control: { type: "ephemeral" } }],
      messages: [{ role: "user", content: user }],
      output_config: { effort, format: { type: "json_schema", schema } },
    };
    // Sonnet 5.5 وحده يقبل الجواب بلا تفكير سابق، فيظهر أول الجواب أسرع. يُستعمل للسؤال الموجز إن اختير هذا النموذج
    if (/sonnet-5-5/.test(model) && effort === "low") req.thinking = { type: "between_tools" };
    // عند امتناع مصنفات السلامة يعيد الخادم الطلب على نموذج بديل. وهذا غير متاح لنموذج Haiku
    const stream = /haiku/.test(model) ? client.messages.stream(req)
      : client.beta.messages.stream({ ...req, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" });
    if (onText) stream.on("text", (d) => onText(d));
    const msg = await stream.finalMessage();
    onUsage({ role, model: msg.model, input: msg.usage.input_tokens + (msg.usage.cache_creation_input_tokens || 0) + (msg.usage.cache_read_input_tokens || 0), output: msg.usage.output_tokens });
    if (msg.stop_reason !== "end_turn") throw new ModelError(msg.stop_reason);
    const text = msg.content.filter((b) => b.type === "text").at(-1)?.text;
    if (!text) throw new ModelError("empty");
    return JSON.parse(text);
  }
  return {
    async json(req) {
      try { return await once(req); } catch (e) {
        // شكل لم يكتمل: يُعاد الطلب مرة واحدة. وما سواه يُرفع كما هو
        if (e instanceof SyntaxError || e.kind === "schema_enforcement_failed" || e.kind === "empty") { req.onText?.(null); return once(req); }
        throw e;
      }
    },
  };
}
