// دردشة خدمة العملاء بلا متصفح: دوال الفهم، وحداثة النموذج، ودقته على أسئلة لم يتدرب عليها. node tools/tests/support.test.js
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '../..'), S = require('../../static/support-core.js'), T = require('../support_train.js');
const file = JSON.parse(fs.readFileSync(path.join(R, 'static/support-model.json'), 'utf8')), D = JSON.parse(fs.readFileSync(path.join(R, 'content/support.json'), 'utf8')), M = S.load(file);
const U = (q) => S.understand(M, q);

test('النموذج مدرَّب على آخر نسخة من الأسئلة', () => { assert.equal(file.src, T.src(), 'شغّل: node tools/support_train.js'); assert.deepEqual(file.labels, D.entries.map((e) => e.id).concat(['LEGAL', 'LAWYER', 'NONE'])); });
test('عنوان كل جواب يفتح جوابه', () => { const bad = D.entries.filter((e) => U(e.t).id !== e.id).map((e) => e.id); assert.ok(bad.length <= 2, bad.join()); });
test('التحية والشكر والخطر', () => {
  for (const q of ['السلام عليكم', 'مرحبا', 'هلا', 'صباح الخير', 'hello']) assert.equal(U(q).type, 'hello', q);
  for (const q of ['شكرا', 'يعطيك العافية', 'تمام', 'thanks']) assert.equal(U(q).type, 'thanks', q);
  for (const q of ['زوجي يضربني وش اسوي', 'ابغى انتحر', 'هددني بالقتل وانا خايف', 'I want to kill myself']) assert.equal(U(q).type, 'danger', q);
  for (const q of ['عندي سؤال', 'ممكن استفسار']) assert.equal(U(q).type, 'hello', q);
  for (const q of ['عندي مشكلة', 'معاي مشكله', 'في خلل بالموقع']) assert.equal(U(q).type, 'tech', q);
  assert.equal(U('').type, 'none'); assert.equal(U('؟؟؟').type, 'none');
  assert.notEqual(U('السلام عليكم كم سعر الاستشارة').type, 'hello');
});
test('الحجب قبل النقل إلى نموذج الطلب', () => {
  const h = S.hide('رقمي 0555123456 و٠٥٥٥١٢٣٤٥٦ وبريدي a.b@c.com وحسابي SA03 8000 0000 6080 1016 7519 والمبلغ 25000 ريال');
  assert.ok(!/0555|٠٥٥٥|@c|8000|7519/.test(h), h); assert.match(h, /25000/);
});
test('الدقة على أسئلة القياس بنموذج لم يرها', () => {
  const m = S.load(T.fit(T.rows)); let good = 0, wrong = 0, law = 0, n = 0;
  for (const t of T.CHECK) {
    const r = S.understand(m, t.q), k = t.ids.map((i) => S.KIND[i]);
    if (k[0] === 'legal') { n++; if (r.type === 'answer') law++; }
    if (k.includes(r.type) || (r.type === 'answer' && t.ids.includes(r.id)) || (r.type === 'pick' && (k[0] || r.ids.some((i) => t.ids.includes(i))))) good++; else if (r.type !== 'none') wrong++;
  }
  const N = T.CHECK.length; console.log(`صحيح أو ضمن الاختيارات ${(good / N * 100).toFixed(1)}%، خطأ ${(wrong / N * 100).toFixed(1)}%، سؤال نظامي أُجيب عنه خطأً ${law}/${n}`);
  assert.ok(good / N >= .86 && wrong / N <= .07 && law <= 3, `${good}/${wrong}/${law} من ${N}`);
});
