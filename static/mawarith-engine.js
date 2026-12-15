/* محرك حساب المواريث — كبسولات قانونية.
   يطبق أحكام الباب السابع من نظام الأحوال الشخصية السعودي (المواد 197–245)، ومنها:
   الجد كالأب ويحجب الإخوة (م212)، والعمريتان (م213)، ولا تشريك في المشرّكة (م227)،
   والرد على غير الزوجين ثم ذوي الأرحام بالتنزيل ثم الرد على أحد الزوجين (م231، م234–235). */
(function (root) {
  'use strict';
  function gcd(a, b) { a = Math.abs(a); b = Math.abs(b); while (b) { var t = b; b = a % b; a = t; } return a || 1; }
  function lcm(a, b) { return a / gcd(a, b) * b; }
  function F(n, d) { if (d === undefined) d = 1; if (d < 0) { n = -n; d = -d; } var g = gcd(n, d); return { n: n / g, d: d / g }; }
  var Z = F(0), ONE = F(1);
  function add(a, b) { return F(a.n * b.d + b.n * a.d, a.d * b.d); }
  function sub(a, b) { return F(a.n * b.d - b.n * a.d, a.d * b.d); }
  function mul(a, b) { return F(a.n * b.n, a.d * b.d); }
  function div(a, b) { return F(a.n * b.d, a.d * b.n); }
  function cmp(a, b) { return a.n * b.d - b.n * a.d; }
  function isZ(a) { return a.n === 0; }
  function val(a) { return a.n / a.d; }

  var NAMES = {
    husband: ['الزوج', 'الزوج'], wife: ['الزوجة', 'الزوجات'], father: ['الأب', 'الأب'], mother: ['الأم', 'الأم'],
    grandfather: ['الجد (أبو الأب)', 'الجد'], gm_m: ['الجدة (أم الأم)', 'الجدة أم الأم'], gm_f: ['الجدة (أم الأب)', 'الجدة أم الأب'],
    gm_ff: ['الجدة (أم أبي الأب)', 'الجدة أم أبي الأب'],
    son: ['الابن', 'الأبناء'], daughter: ['البنت', 'البنات'], sson: ['ابن الابن', 'أبناء الابن'], sdau: ['بنت الابن', 'بنات الابن'],
    ssson: ['ابن ابن الابن', 'أبناء ابن الابن'], ssdau: ['بنت ابن الابن', 'بنات ابن الابن'],
    fb: ['الأخ الشقيق', 'الإخوة الأشقاء'], fs: ['الأخت الشقيقة', 'الأخوات الشقيقات'], pb: ['الأخ لأب', 'الإخوة لأب'], ps: ['الأخت لأب', 'الأخوات لأب'],
    mb: ['الأخ لأم', 'الإخوة لأم'], ms: ['الأخت لأم', 'الأخوات لأم'],
    fbs: ['ابن الأخ الشقيق', 'أبناء الأخ الشقيق'], pbs: ['ابن الأخ لأب', 'أبناء الأخ لأب'],
    fu: ['العم الشقيق', 'الأعمام الأشقاء'], pu: ['العم لأب', 'الأعمام لأب'], fus: ['ابن العم الشقيق', 'أبناء العم الشقيق'], pus: ['ابن العم لأب', 'أبناء العم لأب'],
    // ذوو الأرحام
    dchild: ['ولد البنت', 'أولاد البنات'], sdchild: ['ولد بنت الابن', 'أولاد بنات الابن'], khal: ['الخال أو الخالة', 'الأخوال والخالات'],
    mgf: ['الجد أبو الأم', 'الجد أبو الأم'], amma: ['العمة أو العم لأم', 'العمات والأعمام لأم'],
    fbd: ['بنت الأخ الشقيق', 'بنات الأخ الشقيق'], pbd: ['بنت الأخ لأب', 'بنات الأخ لأب'], fschild: ['ولد الأخت الشقيقة', 'أولاد الأخت الشقيقة'],
    pschild: ['ولد الأخت لأب', 'أولاد الأخت لأب'], mchild: ['ولد الأخ أو الأخت لأم', 'أولاد الإخوة لأم'], fud: ['بنت العم الشقيق', 'بنات العم الشقيق'],
    pud: ['بنت العم لأب', 'بنات العم لأب']
  };
  var FEMALE = { wife: 1, mother: 1, gm_m: 1, gm_f: 1, gm_ff: 1, daughter: 1, sdau: 1, ssdau: 1, fs: 1, ps: 1, ms: 1 };
  // التنزيل: كل صنف من ذوي الأرحام يُنزل منزلة من أدلى به (م235)
  var TANZIL = { dchild: 'daughter', sdchild: 'sdau', khal: 'mother', mgf: 'mother', amma: 'father', fbd: 'fb', pbd: 'pb',
    fschild: 'fs', pschild: 'ps', mchild: 'mb', fud: 'fu', pud: 'pu' };
  var ARHAM = Object.keys(TANZIL);
  function nm(k, c) { return NAMES[k][c > 1 ? 1 : 0]; }
  function frs(f) { var m = { '1/2': 'النصف', '1/4': 'الربع', '1/8': 'الثمن', '2/3': 'الثلثان', '1/3': 'الثلث', '1/6': 'السدس' }; return m[f.n + '/' + f.d] || (f.n + '/' + f.d); }

  /* يحسب أنصبة الورثة. h: كائن أعداد الورثة. يعيد {groups, blocked, flags, notes} */
  function solve(h0, opt) {
    opt = opt || {};
    var h = {}; Object.keys(NAMES).forEach(function (k) { h[k] = Math.max(0, parseInt(h0[k] || 0, 10) || 0); });
    if (h.husband > 1) h.husband = 1; if (h.wife > 4) h.wife = 4; ['father', 'mother', 'grandfather', 'gm_m', 'gm_f', 'gm_ff'].forEach(function (k) { if (h[k] > 1) h[k] = 1; });
    var G = [], B = [], flags = {}, notes = [];
    function grp(key, count, share, kind, why, art) { var g = { key: key, count: count, fard: share, kind: kind, why: why, art: art, asaba: kind !== 'fard' }; G.push(g); return g; }
    function block(key, why) { if (h[key] > 0) B.push({ key: key, count: h[key], why: why }); }

    // 1) الفروع (م215–216 و م225)
    var M = [h.son, h.sson, h.ssson], Fm = [h.daughter, h.sdau, h.ssdau], MK = ['son', 'sson', 'ssson'], FK = ['daughter', 'sdau', 'ssdau'];
    var taken = Z, needy = [], descAsaba = null, femaleDescHeir = false, maleDesc = false;
    for (var d = 0; d < 3; d++) {
      if (M[d] > 0) {
        descAsaba = { level: d, males: M[d], females: Fm[d], needy: needy.slice() };
        maleDesc = true; if (Fm[d] > 0 || needy.length) femaleDescHeir = true;
        for (var e = d + 1; e < 3; e++) { block(MK[e], 'محجوب بـ' + nm(MK[d], 1) + ' لأنه أقرب منه درجة (م228)'); block(FK[e], 'محجوبة بـ' + nm(MK[d], 1) + ' (م216)'); }
        break;
      }
      if (Fm[d] > 0) {
        if (isZ(taken)) { var s = Fm[d] === 1 ? F(1, 2) : F(2, 3); grp(FK[d], Fm[d], s, 'fard', (Fm[d] === 1 ? 'النصف لانفرادها' : 'الثلثان لتعددهن') + ' وعدم المعصِّب' + (d ? ' وعدم فرع وارث أعلى منها' : ''), d ? 216 : 215); taken = s; femaleDescHeir = true; }
        else if (cmp(taken, F(1, 2)) === 0) { grp(FK[d], Fm[d], F(1, 6), 'fard', 'السدس تكملة الثلثين مع ' + nm(FK[d - 1] || 'daughter', 1) + ' الوارثة للنصف', 216); taken = F(2, 3); femaleDescHeir = true; }
        else needy.push(FK[d]);
      }
    }
    if (descAsaba) {
      // بنات الأعلى المحتاجات يعصبهن ابن الابن الأنزل منهن (م216/3)
    } else needy.forEach(function (k) { block(k, 'محجوبة لاستكمال من فوقها الثلثين وعدم وجود معصِّب (م216)'); });
    var heirDesc = maleDesc || femaleDescHeir;

    // 2) الزوجان (م209–210)
    if (h.husband) grp('husband', 1, heirDesc ? F(1, 4) : F(1, 2), 'fard', heirDesc ? 'الربع لوجود الفرع الوارث' : 'النصف لعدم الفرع الوارث', 209);
    if (h.wife) grp('wife', h.wife, heirDesc ? F(1, 8) : F(1, 4), 'fard', (heirDesc ? 'الثمن لوجود الفرع الوارث' : 'الربع لعدم الفرع الوارث') + (h.wife > 1 ? '، يشتركن فيه' : ''), 210);

    // 3) الأب والجد (م211–212)
    var father = null, gf = null;
    if (h.father) {
      if (maleDesc) father = grp('father', 1, F(1, 6), 'fard', 'السدس فرضًا لوجود فرع وارث ذكر', 211);
      else if (heirDesc) father = grp('father', 1, F(1, 6), 'fard+asaba', 'السدس فرضًا والباقي تعصيبًا لوجود فرع وارث أنثى', 211);
      else father = grp('father', 1, Z, 'asaba', 'الباقي تعصيبًا لعدم الفرع الوارث', 211);
      block('grandfather', 'محجوب بالأب (م212)');
    } else if (h.grandfather) {
      if (maleDesc) gf = grp('grandfather', 1, F(1, 6), 'fard', 'السدس فرضًا كالأب لوجود فرع وارث ذكر', 212);
      else if (heirDesc) gf = grp('grandfather', 1, F(1, 6), 'fard+asaba', 'السدس فرضًا والباقي تعصيبًا كالأب', 212);
      else gf = grp('grandfather', 1, Z, 'asaba', 'الباقي تعصيبًا كالأب لعدم الفرع الوارث', 212);
    }
    var maleAsc = !!(h.father || h.grandfather);

    // 4) الإخوة لأم (م219–220)
    var nM = h.mb + h.ms;
    if (nM) {
      if (heirDesc || maleAsc) { var by = heirDesc ? 'الفرع الوارث' : (h.father ? 'الأب' : 'الجد'); block('mb', 'محجوب بـ' + by + ' (م219)'); block('ms', 'محجوبة بـ' + by + ' (م219)'); }
      else { var mg = grp(h.mb && h.ms ? 'mbms' : (h.mb ? 'mb' : 'ms'), nM, nM === 1 ? F(1, 6) : F(1, 3), 'fard', (nM === 1 ? 'السدس لانفراده' : 'الثلث بالتساوي بين الذكر والأنثى') + ' وعدم الفرع الوارث والأصل الوارث الذكر', nM === 1 ? 219 : 220); mg.split = { mb: h.mb, ms: h.ms }; mg.equal = true; }
    }

    // 5) الإخوة الأشقاء ولأب (م217–218، م225–226)
    var sibBlock = maleDesc ? 'الفرع الوارث الذكر' : (h.father ? 'الأب' : (h.grandfather ? 'الجد (م212: الجد يحجب الإخوة)' : null));
    var fullAsaba = null, patAsaba = null, fsFard = null, fsMaaGhayr = false, psMaaGhayr = false;
    if (sibBlock) {
      ['fb', 'pb'].forEach(function (k) { block(k, 'محجوب بـ' + sibBlock); }); ['fs', 'ps'].forEach(function (k) { block(k, 'محجوبة بـ' + sibBlock); });
    } else {
      if (h.fb) fullAsaba = { keys: ['fb', 'fs'], males: h.fb, females: h.fs, why: 'الباقي تعصيبًا' + (h.fs ? '، للذكر مثل حظ الأنثيين (عصبة بالغير)' : ''), art: h.fs ? 225 : 224 };
      else if (h.fs) {
        if (femaleDescHeir) { fsMaaGhayr = true; fullAsaba = { keys: ['fs'], males: 0, females: h.fs, why: 'الباقي تعصيبًا مع البنت أو بنت الابن (عصبة مع الغير)', art: 226 }; }
        else fsFard = grp('fs', h.fs, h.fs === 1 ? F(1, 2) : F(2, 3), 'fard', (h.fs === 1 ? 'النصف لانفرادها' : 'الثلثان لتعددهن') + ' وعدم الفرع الوارث والأصل الوارث الذكر والأخ الشقيق', 217);
      }
      var patBlock = h.fb ? 'الأخ الشقيق' : (fsMaaGhayr ? 'الأخت الشقيقة لأنها عصبة مع الغير (م226)' : null);
      if (patBlock) { block('pb', 'محجوب بـ' + patBlock); block('ps', 'محجوبة بـ' + patBlock); }
      else if (h.pb) patAsaba = { keys: ['pb', 'ps'], males: h.pb, females: h.ps, why: 'الباقي تعصيبًا' + (h.ps ? '، للذكر مثل حظ الأنثيين (عصبة بالغير)' : ''), art: h.ps ? 225 : 224 };
      else if (h.ps) {
        if (fsFard && h.fs === 1) grp('ps', h.ps, F(1, 6), 'fard', 'السدس تكملة الثلثين مع الأخت الشقيقة', 218);
        else if (fsFard && h.fs > 1) block('ps', 'محجوبة باستكمال الشقيقات الثلثين وعدم الأخ لأب (م218)');
        else if (femaleDescHeir) { psMaaGhayr = true; patAsaba = { keys: ['ps'], males: 0, females: h.ps, why: 'الباقي تعصيبًا مع البنت أو بنت الابن (عصبة مع الغير)', art: 218 }; }
        else grp('ps', h.ps, h.ps === 1 ? F(1, 2) : F(2, 3), 'fard', (h.ps === 1 ? 'النصف لانفرادها' : 'الثلثان لتعددهن') + ' لعدم الشقيقة والأخ لأب', 218);
      }
    }

    // 6) العصبة بالنفس مرتبة جهةً ثم درجةً ثم قوةً (م224، م228)
    var chain = [];
    if (descAsaba) chain.push({ keys: [MK[descAsaba.level], FK[descAsaba.level]].concat(descAsaba.needy), males: descAsaba.males, females: descAsaba.females + descAsaba.needy.reduce(function (s, k) { return s + h[k]; }, 0), why: 'الباقي تعصيبًا' + (descAsaba.females || descAsaba.needy.length ? '، للذكر مثل حظ الأنثيين' : ''), art: descAsaba.females || descAsaba.needy.length ? 225 : 224, label: nm(MK[descAsaba.level], 1) });
    if (father && father.asaba) chain.push({ ref: father, label: 'الأب' });
    if (gf && gf.asaba) chain.push({ ref: gf, label: 'الجد' });
    if (fullAsaba) { fullAsaba.label = fsMaaGhayr ? 'الأخت الشقيقة' : 'الأخ الشقيق'; chain.push(fullAsaba); }
    if (patAsaba) { patAsaba.label = psMaaGhayr ? 'الأخت لأب' : 'الأخ لأب'; chain.push(patAsaba); }
    ['fbs', 'pbs', 'fu', 'pu', 'fus', 'pus'].forEach(function (k) { if (h[k]) chain.push({ keys: [k], males: h[k], females: 0, why: 'الباقي تعصيبًا', art: 228, label: nm(k, 1) }); });
    var asabaTop = null;
    if (chain.length) {
      asabaTop = chain[0];
      chain.slice(1).forEach(function (c) {
        var keys = c.ref ? [] : c.keys;
        keys.forEach(function (k) { if (FEMALE[k]) block(k, 'محجوبة بـ' + asabaTop.label + ' (م228)'); else block(k, 'محجوب بـ' + asabaTop.label + ' (م228)'); });
        if (c.ref) { c.ref.kind = 'fard'; c.ref.asaba = false; } // الأب لا يكون إلا عاصبًا أعلى؛ احتياط
      });
      if (!asabaTop.ref) { var ag = grp(asabaTop.keys[0], asabaTop.males + asabaTop.females, Z, 'asaba', asabaTop.why, asabaTop.art); ag.mf = { keys: asabaTop.keys, males: asabaTop.males, females: asabaTop.females }; asabaTop.g = ag; }
      else asabaTop.g = asabaTop.ref;
    }
    // العصبة بالغير من الفروع: البنات صرن عصبة فلا فرض لهن
    // 7) الأم والجدات (م213–214)
    var sibCount = h.fb + h.fs + h.pb + h.ps + h.mb + h.ms;
    if (h.mother) {
      var others = G.filter(function (g) { return ['husband', 'wife', 'father'].indexOf(g.key) < 0; }).length;
      if (heirDesc || sibCount >= 2) grp('mother', 1, F(1, 6), 'fard', heirDesc ? 'السدس لوجود الفرع الوارث' : 'السدس لوجود جمع من الإخوة ولو محجوبين', 213);
      else if (h.father && (h.husband || h.wife) && others === 0) { var mg2 = grp('mother', 1, Z, 'fard', 'ثلث الباقي بعد فرض ' + (h.husband ? 'الزوج' : 'الزوجة') + ' (العُمَرية)', 213); mg2.thirdOfRest = true; flags.umariyya = true; }
      else grp('mother', 1, F(1, 3), 'fard', 'الثلث لعدم الفرع الوارث وعدم جمع الإخوة' + (h.grandfather && !h.father && (h.husband || h.wife) ? ' (ثلث كل التركة مع الجد، م212)' : ''), 213);
      ['gm_m', 'gm_f', 'gm_ff'].forEach(function (k) { block(k, 'محجوبة بالأم (م214)'); });
    } else {
      var near = ['gm_m', 'gm_f'].filter(function (k) { return h[k]; });
      if (near.length) block('gm_ff', 'محجوبة بالجدة الأقرب (م214)');
      var gms = near.length ? near : (h.gm_ff ? ['gm_ff'] : []);
      if (gms.length) { var gg = grp(gms.length > 1 ? 'gms' : gms[0], gms.length, F(1, 6), 'fard', 'السدس لعدم الأم' + (gms.length > 1 ? '، تشتركان فيه' : ''), 214); gg.names = gms; gg.equal = true; }
    }

    // 8) التوزيع: الفروض ثم العول أو التعصيب أو الرد
    var sum = Z;
    var spouse = G.filter(function (g) { return g.key === 'husband' || g.key === 'wife'; })[0];
    G.forEach(function (g) { if (g.thirdOfRest) g.fard = div(sub(ONE, spouse.fard), F(3)); sum = add(sum, g.fard); });
    G.forEach(function (g) { g.share = g.fard; });
    var rest = sub(ONE, sum);
    if (cmp(sum, ONE) > 0) {
      flags.awl = true; G.forEach(function (g) { g.share = div(g.fard, sum); });
      if (asabaTop) { asabaTop.g.note = asabaTop.g.kind === 'fard+asaba' ? 'ولم يبق له شيء بالتعصيب لاستغراق الفروض التركة (م227)' : 'لا شيء له لاستغراق الفروض التركة (م227)'; }
    } else if (asabaTop) {
      asabaTop.g.share = add(asabaTop.g.fard, rest);
      if (isZ(rest) && isZ(asabaTop.g.fard)) { asabaTop.g.note = 'سقط لاستغراق الفروض التركة (م227، م229)'; flags.exhausted = true; }
    } else if (cmp(rest, Z) > 0) {
      var raddG = G.filter(function (g) { return g !== spouse; });
      if (raddG.length) {
        flags.radd = true;
        var pool = spouse ? sub(ONE, spouse.fard) : ONE, s2 = raddG.reduce(function (s, g) { return add(s, g.fard); }, Z);
        raddG.forEach(function (g) { g.share = mul(pool, div(g.fard, s2)); g.radd = true; });
      } else if (spouse && !opt.noArham && ARHAM.some(function (k) { return h[k]; })) {
        flags.arham = true; flags.arhamShare = rest;
      } else if (spouse) { spouse.share = ONE; spouse.radd = true; flags.raddSpouse = true; }
    }
    if (!G.length) { if (!opt.noArham && ARHAM.some(function (k) { return h[k]; })) { flags.arham = true; flags.arhamShare = ONE; } else flags.noHeirs = true; }
    // ذوو الأرحام محجوبون بوجود صاحب فرض أو عاصب غير الزوجين (م234)
    if (!flags.arham) ARHAM.forEach(function (k) { if (h[k]) B.push({ key: k, count: h[k], why: 'من ذوي الأرحام، ولا يرثون مع وجود صاحب فرض أو عاصب (م234)' }); });
    if (flags.arham) {
      var ph = {}, people = {};
      ARHAM.forEach(function (k) { if (h[k]) { var t = TANZIL[k]; ph[t] = (ph[t] || 0) + h[k]; (people[t] = people[t] || []).push(k); } });
      ['father', 'mother'].forEach(function (k) { if (ph[k]) ph[k] = 1; });
      var sub2 = solve(ph, { noArham: true });
      sub2.groups.forEach(function (sg) {
        var src = [];
        Object.keys(people).forEach(function (t) { if (sg.key === t || (sg.mf && sg.mf.keys.indexOf(t) >= 0) || (sg.split && sg.split[t]) || (sg.key === 'mbms' && (t === 'mb'))) src = src.concat(people[t]); });
        var n = src.reduce(function (s, k) { return s + h[k]; }, 0);
        if (!n || isZ(sg.share)) { src.forEach(function (k) { B.push({ key: k, count: h[k], why: 'محجوب في التنزيل (م236)' }); }); return; }
        var per = div(mul(flags.arhamShare, sg.share), F(n));
        src.forEach(function (k) { var g = grp(k, h[k], Z, 'arham', 'من ذوي الأرحام، نُزّل منزلة ' + NAMES[TANZIL[k]][0] + ' ويقسم نصيبه بالتساوي (م235)', 235); g.share = mul(per, F(h[k])); g.equal = true; });
      });
    }
    // 9) نصيب كل فرد
    G.forEach(function (g) {
      g.each = [];
      if (g.mf && (g.mf.females && g.mf.males)) {
        var units = g.mf.males * 2 + g.mf.females, u = div(g.share, F(units));
        g.mf.keys.forEach(function (k) { if (h[k]) g.each.push({ key: k, count: h[k], per: FEMALE[k] ? u : mul(u, F(2)) }); });
      } else if (g.mf) {
        g.mf.keys.forEach(function (k) { if (h[k]) g.each.push({ key: k, count: h[k], per: div(g.share, F(g.count)) }); });
      } else if (g.split) {
        ['mb', 'ms'].forEach(function (k) { if (g.split[k]) g.each.push({ key: k, count: g.split[k], per: div(g.share, F(g.count)) }); });
      } else if (g.names) {
        g.names.forEach(function (k) { g.each.push({ key: k, count: 1, per: div(g.share, F(g.count)) }); });
      } else g.each.push({ key: g.key, count: g.count, per: div(g.share, F(g.count)) });
    });
    return { groups: G.filter(function (g) { return g.kind !== 'arham' || !isZ(g.share); }), blocked: B, flags: flags, notes: notes, h: h };
  }

  /* أصل المسألة وعولها وتصحيحها */
  function base(res) {
    var dens = res.groups.filter(function (g) { return !isZ(g.fard); }).map(function (g) { return g.fard.d; });
    var asl = dens.length ? dens.reduce(lcm, 1) : 1;
    if (!dens.length) { // كلهم عصبة: أصل المسألة عدد الرؤوس، والذكر برأسين إن كان معه إناث
      asl = res.groups.reduce(function (s, g) { return s + g.each.reduce(function (t, e) { var mixed = g.mf && g.mf.males && g.mf.females; return t + (mixed && !FEMALE[e.key] ? 2 : 1) * e.count; }, 0); }, 0) || 1; }
    var awlTo = null;
    if (res.flags.awl) awlTo = res.groups.reduce(function (s, g) { return s + g.fard.n * (asl / g.fard.d); }, 0);
    var tas = 1; res.groups.forEach(function (g) { g.each.forEach(function (e) { tas = lcm(tas, e.per.d); }); });
    return { asl: asl, awlTo: awlTo, tas: tas };
  }

  /* الحمل (م240): يوقف للحمل أوفر النصيبين، ويعطى الورثة أقلهما */
  function withHaml(h, n) {
    var sc = [{ label: 'إن ولد ميتًا', son: 0, dau: 0 }];
    for (var k = 0; k <= n; k++) sc.push({ label: n === 1 ? (k ? 'ذكرًا' : 'أنثى') : (k + ' ذكور و' + (n - k) + ' إناث'), son: k, dau: n - k });
    var runs = sc.map(function (s) { var x = Object.assign({}, h); x.son = (x.son || 0) + s.son; x.daughter = (x.daughter || 0) + s.dau; return { s: s, r: solve(x) }; });
    var keys = {}; runs.forEach(function (rr) { rr.r.groups.forEach(function (g) { g.each.forEach(function (e) { keys[e.key] = 1; }); }); });
    var mins = {};
    Object.keys(keys).forEach(function (k) {
      if (!h[k]) return; // نصيب الحمل نفسه
      var m = null; runs.forEach(function (rr) { var v = Z; rr.r.groups.forEach(function (g) { g.each.forEach(function (e) { if (e.key === k) v = e.per; }); }); if (m === null || cmp(v, m) < 0) m = v; });
      mins[k] = m;
    });
    var given = Object.keys(mins).reduce(function (s, k) { return add(s, mul(mins[k], F(parseInt(h[k], 10)))); }, Z);
    return { runs: runs, mins: mins, reserve: sub(ONE, given) };
  }

  root.Mawarith = { solve: solve, base: base, withHaml: withHaml, F: F, val: val, isZ: isZ, NAMES: NAMES, FEMALE: FEMALE, ARHAM: ARHAM, TANZIL: TANZIL, nm: nm, frs: frs, mul: mul, add: add, cmp: cmp };
})(typeof window !== 'undefined' ? window : module.exports);
