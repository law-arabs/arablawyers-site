/* تدريب مصنّف أسئلة دردشة خدمة العملاء: node tools/support_train.js
   يقرأ content/support-train.txt (معرّف الجواب ثم Tab ثم سؤال) وألفاظ content/support.json، ويكتب static/support-model.json.
   انحدار لوجستي متعدد الأصناف على جذوع الكلمات ومقاطع الحروف، بلا مكتبات. يعمل النموذج في متصفح الزائر، فلا يخرج السؤال ولا كلفة له. */
'use strict';
const fs = require('fs'), path = require('path'), S = require('../static/support-core.js');
const root = path.join(__dirname, '..'), D = JSON.parse(fs.readFileSync(path.join(root, 'content/support.json'), 'utf8'));
const rows = fs.readFileSync(path.join(root, 'content/support-train.txt'), 'utf8').split('\n').filter(Boolean).map((l) => l.split('\t'));
const CHECK = JSON.parse(fs.readFileSync(path.join(root, 'content/support-check.json'), 'utf8')); // أسئلة قياس مستقلة: تُضاف إلى التدريب عند إنتاج الملف، ويقيس الاختبار بنموذج لم يرها
D.entries.forEach((e) => [e.t, ...(e.k || [])].forEach((k) => rows.push([e.id, k])));
const labels = D.entries.map((e) => e.id).concat(['LEGAL', 'LAWYER', 'NONE']), L = labels.length;
const bad = rows.filter((r) => r.length !== 2 || !labels.includes(r[0])); if (bad.length) { console.error('أسطر غير صالحة', bad.slice(0, 5)); process.exit(1); }
const B = S.BUCKETS;
function train(data, epochs, l2, lr0) {
  const W = new Float32Array(B * L), G = new Float32Array(B * L).fill(1e-6), b = new Float32Array(L), n = new Float32Array(L);
  data.forEach((d) => n[d.y]++); const cw = Array.from(n, (c) => Math.pow(data.length / L / Math.max(c, 1), .5));
  let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  const z = new Float64Array(L);
  for (let ep = 0; ep < epochs; ep++) {
    for (let i = data.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [data[i], data[j]] = [data[j], data[i]]; }
    for (const d of data) {
      z.set(b); for (const [f, v] of d.x) for (let k = 0, o = f * L; k < L; k++) z[k] += W[o + k] * v;
      let m = -1e9, s = 0; for (let k = 0; k < L; k++) if (z[k] > m) m = z[k];
      for (let k = 0; k < L; k++) s += z[k] = Math.exp(z[k] - m);
      for (let k = 0; k < L; k++) {
        const g = (z[k] / s - (k === d.y ? .95 : .05 / (L - 1))) * cw[d.y]; if (Math.abs(g) < 1e-4) continue;
        b[k] -= .02 * g;
        for (const [f, v] of d.x) { const o = f * L + k, gg = g * v + l2 * W[o]; G[o] += gg * gg; W[o] -= lr0 * gg / Math.sqrt(G[o]); }
      }
    }
  }
  return { W, b };
}
/* أوزان من 4 بت: مدى يغطي 99.5% من القيم، وما زاد عليه يُقصّ. */
const pack = ({ W, b }) => {
  const k = Float32Array.from(W, Math.abs).sort()[Math.floor(W.length * (process.env.Q || .995))] / 7, q = Buffer.alloc(Math.ceil(W.length / 2));
  for (let i = 0; i < W.length; i++) q[i >> 1] |= (Math.max(-7, Math.min(7, Math.round(W[i] / k))) + 8) << (i % 2 ? 0 : 4);
  return { v: 1, labels, scale: +k.toPrecision(5), bias: Array.from(b, (x) => +x.toFixed(4)), w: q.toString('base64') };
};
const make = (rs) => rs.map(([y, t]) => ({ y: labels.indexOf(y), x: S.features(t) })).filter((d) => d.x.length);
module.exports = { rows, labels, train, pack, make };
/* بصمة مواد التدريب: يرفض الاختبار نموذجًا لم يُعد تدريبه بعد تعديلها */
module.exports.src = () => { const h = require('crypto').createHash('md5'); ['content/support-train.txt', 'content/support-check.json', 'static/support-core.js'].forEach((f) => h.update(fs.readFileSync(path.join(root, f)))); h.update(JSON.stringify(D.entries.map((e) => [e.id, e.t, e.k]))); return h.digest('hex').slice(0, 10); };
module.exports.CHECK = CHECK; module.exports.fit = (rs) => pack(train(make(rs), 25, 1e-4, .15));
if (require.main === module) {
  CHECK.forEach((t) => rows.push([t.ids[0], t.q]));
  const m = { ...module.exports.fit(rows), src: module.exports.src() }; fs.writeFileSync(path.join(root, 'static/support-model.json'), JSON.stringify(m));
  console.log(`${rows.length} مثالًا، ${L} صنفًا، ${Math.round(fs.statSync(path.join(root, 'static/support-model.json')).size / 1024)} ك.ب`);
}
