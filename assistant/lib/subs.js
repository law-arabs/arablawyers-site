// اشتراك الأفراد: وثيقة subs/{uid} في Firestore، تُقرأ برمز المستخدم نفسه، ولا يكتبها إلا مالك الموقع (firestore.rules).
// until مدة الاشتراك، وlawyer محامٍ تحقق المالك من ترخيصه، وai حده الشهري بالدولار.
import { value } from "./office.js";

const FS = (project) => `https://firestore.googleapis.com/v1/projects/${project}/databases/(default)/documents`;

export function active(d, now = Date.now()) {
  const end = typeof d?.until === "string" ? Date.parse(d.until.length === 10 ? d.until + "T23:59:59+03:00" : d.until) : Number(d?.until);
  return end >= now ? { lawyer: d.lawyer === true, cap: d.ai > 0 ? Number(d.ai) : 0, end } : null;
}

/** نهاية الشهر الجاري من شهور الاشتراك، محسوبة من يوم انتهائه لا من أول الشهر الميلادي.
    فمن اشترك في منتصف الشهر لا يأخذ حصتين. تعيد {key, renews}: اسم المدة، ويوم تجدد الحصة. */
export function cycle(until, now = Date.now()) {
  const DAY = 864e5, day = (ms) => new Date(ms + 3 * 36e5).toISOString().slice(0, 10); // بتوقيت الرياض
  const last = day(until), today = day(now), [y, m, d] = last.split("-").map(Number);
  for (let i = 0, key = last; ; i++) {
    const t = new Date(Date.UTC(y, m - 1 - i - 1, 1)), len = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() + 1, 0)).getUTCDate();
    const prev = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), Math.min(d, len))).toISOString().slice(0, 10);
    if (prev < today || i > 600) return { key, renews: new Date(Date.parse(key) + DAY).toISOString().slice(0, 10) };
    key = prev;
  }
}

/** اشتراك المستخدم الساري أو null. وتعذّر القراءة يعني عدم الاشتراك. */
export async function subOf(uid, header, project, fetcher = fetch) {
  try {
    const r = await fetcher(`${FS(project)}/subs/${uid}`, { headers: { Authorization: header } });
    return r.ok ? active(value({ mapValue: { fields: (await r.json()).fields } })) : null;
  } catch { return null; }
}

/** يودع المسودة لمراجعة محامي المكتب. لا يقرؤها صاحبها قبل اعتمادها (قواعد reviews). يعيد رقمها أو يرمي خطأ. */
export async function toReview({ uid, header, project, ask, result }, fetcher = fetch) {
  const s = (v) => ({ stringValue: v }), id = crypto.randomUUID().replace(/-/g, "").slice(0, 20);
  const r = await fetcher(`${FS(project)}/reviews?documentId=${id}`, {
    method: "POST", headers: { Authorization: header, "Content-Type": "application/json" },
    body: JSON.stringify({ fields: { uid: s(uid), status: s("new"), kind: s((result.kind || result.title || "").slice(0, 200)), ask: s(ask.slice(0, 30000)), draft: s(JSON.stringify(result)), at: { timestampValue: new Date().toISOString() } } }),
  });
  await r.body?.cancel();
  if (!r.ok) throw new Error("review " + r.status);
  return id;
}
