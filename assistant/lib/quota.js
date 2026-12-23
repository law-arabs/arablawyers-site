// عداد الاستخدام اليومي (Durable Object). يحفظ أعدادًا لليوم الجاري وحده، بلا سؤال ولا اسم ولا بريد.
import { DurableObject } from "cloudflare:workers";

export class Quota extends DurableObject {
  /** يحجز units إن بقيت ضمن limit، ويعيد {ok, left}. */
  async take(day, units, limit) {
    const row = (await this.ctx.storage.get("d")) || {};
    const used = row.day === day ? row.used : 0;
    if (used + units > limit) return { ok: false, left: Math.max(0, limit - used) };
    await this.ctx.storage.put("d", { day, used: used + units });
    return { ok: true, left: limit - used - units };
  }
  /** يرد ما حُجز لطلب لم يكتمل. */
  async give(day, units) {
    const row = await this.ctx.storage.get("d");
    if (row?.day === day) await this.ctx.storage.put("d", { day, used: Math.max(0, row.used - units) });
  }
  /** ما أُنفق في الشهر بالدولار. add يضاف إليه إن وُجد. */
  async spend(month, add = 0) {
    const row = (await this.ctx.storage.get("m")) || {};
    const usd = (row.month === month ? row.usd : 0) + add;
    if (add) await this.ctx.storage.put("m", { month, usd });
    return usd;
  }
}
