// صلاحية المكتب المشترك: تُقرأ وثيقته من Firestore برمز المستخدم نفسه، فتسري عليها قواعد Firestore.
// plan وuntil وver وai لا يكتبها إلا مالك الموقع (firestore.rules)، فلا يمنح المكتب نفسه صلاحية ولا رصيدًا.
export const value = (v) => {
  if (!v) return undefined;
  if ("mapValue" in v) return Object.fromEntries(Object.entries(v.mapValue.fields || {}).map(([k, x]) => [k, value(x)]));
  if ("arrayValue" in v) return (v.arrayValue.values || []).map(value);
  if ("integerValue" in v) return Number(v.integerValue);
  if ("timestampValue" in v) return Date.parse(v.timestampValue);
  return Object.values(v)[0];
};

const ends = (until) => typeof until === "string" ? Date.parse(until.length === 10 ? until + "T23:59:59+03:00" : until) : Number(until);

/** مقعد في اشتراك سارٍ (لا تجربة): يسأل المساعد من حصة الاشتراك المشتركة بين أعضائه. ai من المالك، وإلا فالحصة العامة. */
export const seat = (usd) => (office, uid, now = Date.now()) => {
  const { uids = [], plan, until, ai, closing } = office;
  return !closing && plan === "sub" && uids.includes(uid) && ends(until) >= now ? { id: office.id, cap: ai > 0 ? ai : usd, end: ends(until) } : null;
};

/** حق العضو في الصياغة: محامٍ تحقق المالك من ترخيصه، أو متدرب يشرف عليه محامٍ في المكتب تحقق المالك من ترخيصه. */
export function entitlement(office, uid, now = Date.now()) {
  const { roles = {}, ver = [], sup = {}, uids = [], until, ai, closing } = office;
  const lawyer = (u) => uids.includes(u) && ["admin", "lawyer"].includes(roles[u]) && ver.includes(u);
  if (closing || !uids.includes(uid) || !(ends(until) >= now) || !(ai > 0)) return null;
  if (lawyer(uid)) return { id: office.id, cap: ai, trainee: false };
  if (roles[uid] === "trainee" && lawyer(sup[uid])) return { id: office.id, cap: ai, trainee: true };
  return null;
}

/** أول مكتب يخوّل المستخدم، أو null. وتعذّر القراءة يعني عدم الصلاحية. */
export async function officeOf(uid, header, project, fetcher = fetch, pick = entitlement) {
  try {
    const r = await fetcher(`https://firestore.googleapis.com/v1/projects/${project}/databases/(default)/documents:runQuery`, {
      method: "POST", headers: { Authorization: header, "Content-Type": "application/json" },
      body: JSON.stringify({ structuredQuery: { from: [{ collectionId: "offices" }], where: { fieldFilter: { field: { fieldPath: "uids" }, op: "ARRAY_CONTAINS", value: { stringValue: uid } } }, limit: 5 } }),
    });
    if (!r.ok) return null;
    for (const { document: d } of await r.json()) {
      const e = d && pick({ ...value({ mapValue: { fields: d.fields } }), id: d.name.split("/").pop() }, uid);
      if (e) return e;
    }
  } catch { /* لا صلاحية */ }
  return null;
}
