// التحقق من رمز دخول Firebase دون حزمة إضافية: التوقيع بمفاتيح Google العامة، ثم الجهة والمدة والبريد الموثق.
const JWK = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";
let keys = null, until = 0;

const bytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const json = (s) => JSON.parse(new TextDecoder().decode(bytes(s)));
export async function sha256(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

async function google(fetcher) {
  if (keys && Date.now() < until) return keys;
  const r = await fetcher(JWK);
  if (!r.ok) throw new Error("jwk");
  const age = +(/max-age=(\d+)/.exec(r.headers.get("cache-control") || "")?.[1] || 3600);
  keys = (await r.json()).keys; until = Date.now() + Math.min(age, 21600) * 1000;
  return keys;
}

/** يعيد {uid, hash} لمستخدم ببريد موثق، أو null. hash بصمة البريد كما في content/auth.json. */
export async function verifyUser(header, project, fetcher = fetch) {
  try {
    const m = /^Bearer ([\w-]+)\.([\w-]+)\.([\w-]+)$/.exec(header || "");
    if (!m) return null;
    const head = json(m[1]), p = json(m[2]), now = Date.now() / 1000;
    if (head.alg !== "RS256" || p.aud !== project || p.iss !== `https://securetoken.google.com/${project}`) return null;
    if (!p.sub || p.exp <= now || p.iat > now + 60 || p.auth_time > now + 60 || !p.email || p.email_verified !== true) return null;
    const jwk = (await google(fetcher)).find((k) => k.kid === head.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey("jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, bytes(m[3]), new TextEncoder().encode(`${m[1]}.${m[2]}`));
    return ok ? { uid: p.sub, hash: await sha256(p.email.trim().toLowerCase()) } : null;
  } catch { return null; }
}
