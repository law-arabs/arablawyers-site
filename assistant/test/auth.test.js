import test from "node:test";
import assert from "node:assert/strict";
import { sha256, verifyUser } from "../lib/auth.js";

const b64 = (x) => Buffer.from(typeof x === "string" ? x : JSON.stringify(x)).toString("base64url");
const alg = { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]) };
const pair = await crypto.subtle.generateKey(alg, true, ["sign", "verify"]);
const jwk = { ...(await crypto.subtle.exportKey("jwk", pair.publicKey)), kid: "k1" };
const google = async () => new Response(JSON.stringify({ keys: [jwk] }));
async function token(over = {}, head = {}) {
  const now = Math.floor(Date.now() / 1000);
  const m = b64({ alg: "RS256", kid: "k1", ...head }) + "." + b64({ aud: "p", iss: "https://securetoken.google.com/p", sub: "u1", iat: now, auth_time: now, exp: now + 600, email: "A@b.co", email_verified: true, ...over });
  return "Bearer " + m + "." + Buffer.from(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", pair.privateKey, new TextEncoder().encode(m))).toString("base64url");
}
test("رمز صحيح", async () => assert.deepEqual(await verifyUser(await token(), "p", google), { uid: "u1", hash: await sha256("a@b.co") }));
for (const [name, t] of [["منتهٍ", [{ exp: 1 }]], ["لمشروع آخر", [{ aud: "x" }]], ["بريد غير موثق", [{ email_verified: false }]], ["بلا توقيع", [{}, { alg: "none" }]], ["مفتاح مجهول", [{}, { kid: "zz" }]]])
  test("مرفوض: " + name, async () => assert.equal(await verifyUser(await token(...t), "p", google), null));
test("مرفوض: حمولة مبدلة", async () => {
  const [a, , c] = (await token()).split("."), [, b] = (await token({ email: "owner@x.y" })).split(".");
  assert.equal(await verifyUser([a, b, c].join("."), "p", google), null);
});
