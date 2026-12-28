// حساب البحث بالمعنى، بلا اعتماد على Cloudflare (يُختبر في test/)

// تطبيع خفيف للبحث قبل حساب متجهه: التشكيل والتطويل والمسافات فقط، فالمعنى لا يتغير
export function norm(s) {
  return String(s || "").replace(/[\u064B-\u0652\u0640]/g, "").replace(/["«»“”]/g, " ").replace(/\s+/g, " ").trim();
}

// متجه السؤال (1024) بعد طرح المتوسط وإسقاطه على مكوّنات PCA نفسها التي ضُغطت بها النصوص
export function core(v, mu, P, dim) {
  const n = mu.length, out = new Float32Array(dim);
  let s = 0;
  for (let i = 0; i < n; i++) s += v[i] * v[i];
  s = Math.sqrt(s) || 1;
  for (let i = 0; i < n; i++) {
    const x = v[i] / s - mu[i];
    if (!x) continue;
    const row = i * dim;
    for (let j = 0; j < dim; j++) out[j] += x * P[row + j];
  }
  let m = 0;
  for (let j = 0; j < dim; j++) m += out[j] * out[j];
  m = Math.sqrt(m) || 1;
  for (let j = 0; j < dim; j++) out[j] /= m;
  return out;
}

// أعلى النتائج لكل نوع (0 مادة، 1 وثيقة): [[رقم، درجة]] مرتبة تنازليًا
export function topk(q, V, K, dim, ks) {
  const n = K.length, best = ks.map(() => []), floor = ks.map(() => -Infinity);
  for (let i = 0; i < n; i++) {
    const k = K[i];
    if (k >= ks.length || !ks[k]) continue;
    let s = 0;
    const o = i * dim;
    for (let j = 0; j < dim; j++) s += q[j] * V[o + j];
    s /= 127;
    if (s <= floor[k]) continue;
    const b = best[k];
    b.push([i, s]);
    if (b.length > ks[k] * 4) { b.sort((x, y) => y[1] - x[1]); b.length = ks[k]; floor[k] = b[b.length - 1][1]; }
  }
  return best.map((b, k) => b.sort((x, y) => y[1] - x[1]).slice(0, ks[k]));
}

// تطبيع المطابقة للقاموس: الهمزات والتاء المربوطة والألف المقصورة
const fold = (s) => norm(s).replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي");

// قاموس مصطلحات الممارسين (content/search-concepts.json): يضيف إلى البحث عبارته النظامية قبل حساب متجهه
// المفتاح يطابق أي موضع في البحث، وما بدأ بـ"=" يطابق الكلمة كاملة وحدها ("=الدية" لا تطابق "والديه")
export function concepts(map) {
  const list = map.flatMap(([keys, text]) => keys.split("|").map((k) => [k[0] === "=" ? ` ${fold(k.slice(1))} ` : fold(k), text])).sort((a, b) => b[0].length - a[0].length);
  return (q) => {
    let f = ` ${fold(q)} `;
    const add = [];
    for (const [k, t] of list) if (f.includes(k)) { if (!add.includes(t)) add.push(t); f = f.split(k).join(" "); }
    return add.length ? `${add.join("، ")}. ${q}` : q;
  };
}

/** الحكم الواحد بأقرب مقاطعه وحده، بترتيب القرب */
export function distinct(list, k) {
  const seen = new Set();
  return list.filter((x) => x && !seen.has(x.u) && seen.add(x.u)).slice(0, k);
}
