// فحص firestore.rules على المحاكي المحلي:
//   npm i firebase@10 firebase-tools@13 @firebase/rules-unit-testing@3
//   npx firebase emulators:exec --only firestore --project demo-al "node tools/tests/rules.test.js"
const fs = require('fs'), path = require('path');
const { initializeTestEnvironment, assertSucceeds: ok, assertFails: no } = require('@firebase/rules-unit-testing');
const fb = require('firebase/compat/app').default || require('firebase/compat/app'); require('firebase/compat/firestore');
(async () => {
  const env = await initializeTestEnvironment({ projectId: 'demo-al', firestore: { rules: fs.readFileSync(process.env.RULES || path.join(__dirname, '../../firestore.rules'), 'utf8'), host: '127.0.0.1', port: 8080 } });
  const at = fb.firestore.FieldValue.serverTimestamp();
  const ctx = (uid, email, v = true) => env.authenticatedContext(uid, { email, email_verified: v }).firestore();
  const A = ctx('a', 'a@x.com'), B = ctx('b', 'B@x.com'), C = ctx('c', 'c@x.com'), U = ctx('u', 'b@x.com', false), Z = env.unauthenticatedContext().firestore();
  let n = 0; const t = async (name, p) => { try { await p; n++; } catch (e) { console.error('فشل:', name, e.message); process.exitCode = 1; } };
  const item = { law: 'l', title: 't', aid: 'a1', label: 'x', note: '', at }, me = A.collection('users').doc('a');
  await t('بطاقة', ok(me.set({ name: 'A', email: 'a@x.com', alerts: true, last: at })));
  await t('حقل غريب', no(me.set({ hack: 1 }, { merge: true })));
  await t('مادة قديمة', ok(me.collection('items').doc('1').set(item)));
  await t('مادة كاملة', ok(me.collection('items').doc('1').set({ folders: ['f'], hl: '[]', url: '/x', kind: 'order' }, { merge: true })));
  await t('تظليل ضخم', no(me.collection('items').doc('2').set({ ...item, hl: 'x'.repeat(30001) })));
  await t('مادة لغيره', no(B.collection('users').doc('a').collection('items').doc('3').set(item)));
  await t('قراءة لغيره', no(B.collection('users').doc('a').collection('items').get()));
  for (const [c, good, bad] of [
    ['folders', { name: 'قضية', note: '', at }, { name: '' }],
    ['follows', { kind: 'law', key: 'x', title: 'y', fp: 'z', at }, { kind: 'zz', key: 'x' }],
    ['deadlines', { folder: 'f', title: 'اعتراض', date: '2026-12-30', basis: 'b', done: false, at }, { title: 'x', date: 'غدًا' }],
    ['drafts', { folder: 'f', kind: 'tpl', key: 'resignation', title: 'x', data: '{}', at }, { kind: 'exe', title: 'x' }]]) {
    await t(c + ' صحيح', ok(me.collection(c).doc('1').set(good)));
    await t(c + ' فاسد', no(me.collection(c).doc('2').set(bad)));
    await t(c + ' لغيره', no(B.collection('users').doc('a').collection(c).get()));
    await t(c + ' زائر', no(Z.collection('users').doc('a').collection(c).get()));
    await t(c + ' قراءة', ok(me.collection(c).get()));
  }
  const S = { uid: 'a', by: 'A', name: 'ملف', members: ['b@x.com'], at };
  await t('مشترك', ok(A.collection('shared').doc('s').set(S)));
  await t('مشترك باسم غيره', no(B.collection('shared').doc('s2').set(S)));
  await t('العضو يقرأ', ok(B.collection('shared').doc('s').get()));
  await t('استعلام العضو', ok(B.collection('shared').where('members', 'array-contains', 'b@x.com').get()));
  await t('استعلام المالك', ok(A.collection('shared').where('uid', '==', 'a').get()));
  await t('استعلام الكل', no(B.collection('shared').get()));
  await t('غير العضو', no(C.collection('shared').doc('s').get()));
  await t('بريد غير موثق', no(U.collection('shared').doc('s').get()));
  const si = { ...item, uid: 'b', by: 'B' };
  await t('العضو يضيف', ok(B.collection('shared').doc('s').collection('items').doc('1').set(si)));
  await t('العضو ينتحل', no(B.collection('shared').doc('s').collection('items').doc('2').set({ ...si, uid: 'a' })));
  await t('المالك يعدل', ok(A.collection('shared').doc('s').collection('items').doc('1').update({ note: 'ن' })));
  await t('غير العضو يضيف', no(C.collection('shared').doc('s').collection('items').doc('3').set({ ...si, uid: 'c' })));
  await t('غير العضو يقرأ المواد', no(C.collection('shared').doc('s').collection('items').get()));
  await t('مادة المالك', ok(A.collection('shared').doc('s').collection('items').doc('4').set({ ...si, uid: 'a' })));
  await t('العضو يحذف مادة غيره', no(B.collection('shared').doc('s').collection('items').doc('4').delete()));
  await t('العضو يضيف عضوًا', no(B.collection('shared').doc('s').update({ members: ['b@x.com', 'c@x.com'] })));
  await t('العضو يغير الاسم', no(B.collection('shared').doc('s').update({ name: 'x' })));
  await t('العضو يحذف الملف', no(B.collection('shared').doc('s').delete()));
  await t('العضو يخرج', ok(B.collection('shared').doc('s').update({ members: [] })));
  await t('بعد الخروج', no(B.collection('shared').doc('s').collection('items').get()));
  await t('المالك يحذف', ok(A.collection('shared').doc('s').delete()));
  await t('طلب خدمة', ok(A.collection('requests').doc('r').set({ uid: 'a', svc: 'x', subject: 's', details: 'د'.repeat(30), phone: '0500000000', status: 'new', at })));
  // اشتراك المساعد ومراجعة مسوداته
  const R = { uid: 'a', status: 'new', kind: 'مذكرة', ask: 's', draft: '{}', at: new Date() }, sub = { until: new Date(Date.now() + 864e5), lawyer: false, ai: 8 };
  await t('اشتراك لنفسه', no(A.collection('subs').doc('a').set(sub)));
  await t('مراجعة بلا اشتراك', no(A.collection('reviews').doc('r1').set(R)));
  await env.withSecurityRulesDisabled(c => c.firestore().collection('subs').doc('a').set(sub));
  await t('قراءة اشتراكه', ok(A.collection('subs').doc('a').get()));
  await t('اشتراك غيره', no(B.collection('subs').doc('a').get()));
  await t('مراجعة المشترك', ok(A.collection('reviews').doc('r1').set(R)));
  await t('مراجعة باسم غيره', no(A.collection('reviews').doc('r2').set({ ...R, uid: 'b' })));
  await t('مراجعة معتمدة من صاحبها', no(A.collection('reviews').doc('r3').set({ ...R, status: 'approved' })));
  await t('قراءة قبل الاعتماد', no(A.collection('reviews').doc('r1').get()));
  await t('اعتماد من صاحبها', no(A.collection('reviews').doc('r1').update({ status: 'approved' })));
  await env.withSecurityRulesDisabled(c => c.firestore().collection('reviews').doc('r1').update({ status: 'approved', final: '[]' }));
  await t('قراءة بعد الاعتماد', ok(A.collection('reviews').where('uid', '==', 'a').where('status', '==', 'approved').get()));
  await t('قراءة غيره', no(B.collection('reviews').doc('r1').get()));
  await env.cleanup(); console.log('نجح', n);
})();
