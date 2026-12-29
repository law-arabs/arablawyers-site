import { articleRefs, looseRefs } from "./refs.js";

// الاسترجاع: مواد الأنظمة من فهرس /ls/، والأحكام والقرارات والمبادئ والمدونات من فهرس /ds/ (الفهرسان نفسهما اللذان يخدمان صفحة البحث).
// التطبيع والتجذيع مطابقان لـ tools/lawsearch.py وstatic/lsearch.js وstatic/dsearch.js؛ أي تعديل يُجرى في المواضع كلها.
const TASHKEEL = /[\u064B-\u0652\u0670\u0640]/g;
const PREFIXES = ["وبال", "وكال", "فبال", "فال", "وال", "بال", "كال", "لل", "ال"];
const STOP = new Set("في من على الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم".split(" "));
// كلمات الاستفهام ومفردات السؤال العامة: لا تدل على الموضوع
const ASK = new Set("هل كم متي كيف ماذا لماذا اين من يجوز يحق يمكن يلزم يجب انا اريد السعودي السعوديه المملكه نظام النظام قانون ماهي ماهو حكم".split(" ").map((w) => stem(w)));

export function norm(s) {
  return (s || "").replace(TASHKEEL, "").toLowerCase()
    .replace(/[أإآٱ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").replace(/ؤ/g, "و").replace(/ئ/g, "ي")
    .replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 1632));
}
export function stem(w) {
  for (const p of PREFIXES) if (w.startsWith(p) && w.length - p.length >= 2) return w.slice(p.length);
  return w;
}
export function tokens(s) {
  const out = [];
  for (let w of norm(s).split(/[^0-9a-zء-ي]+/)) {
    if (w.length < 2 || STOP.has(w)) continue;
    w = stem(w);
    if (w.length >= 2 && !STOP.has(w)) out.push(w);
  }
  return out;
}
const key = (w) => [...w.slice(0, 2)].map((c) => c.charCodeAt(0).toString(16).padStart(4, "0")).join("-");
function decode(s) {
  let prev = 0;
  return s ? s.split(",").map((x) => (prev += parseInt(x, 36))) : [];
}

// لواحق شائعة تُقارن بها الكلمات المتقاربة (عامل/عاملا/عاملين، دعوى/دعاوى تبقى لتوسيع النموذج)
const SUFFIX = /(?:هما|هم|ها|ات|ين|ون|ان|يه|ه|ا|ي)$/;
const root = (w) => (w.length > 4 ? w.replace(SUFFIX, "") : w);

/** صيغ الكلمة الموجودة في الفهرس: التطابق التام، ثم ما يشاركها الأصل بعد حذف اللاحقة. */
function forms(shard, w) {
  const r = root(w), out = [];
  for (const k in shard) {
    if (k === w) out.push([k, 1]);
    else if (r.length >= 3 && k.startsWith(r) && k.length - r.length <= 3 && root(k) === r) out.push([k, 0.8]);
  }
  return out;
}

/** موضع النظام المسمى: أطول عنوان في المكتبة يبدأ به النص، وإلا أقصر عنوان يشتمل على كلمات الاسم. */
export function findLaw(laws, name) {
  const plain = (x) => norm(x).replace(/[^0-9a-zء-ي]+/g, " ").trim().replace(/^(?:لل|بال)/, "ال").replace(/^[لب](?=نظام|لايحه)/, "");
  const n = plain(name) + " ";
  let best = -1, len = 0;
  laws.forEach((L, i) => { const t = plain(L[1]); if (n.startsWith(t + " ") && t.length > len) { best = i; len = t.length; } });
  if (best >= 0) return best;
  const reg = /^(ال)?لايح/.test(n), all = tokens(name).filter((x) => x !== "نظام").slice(0, 5);
  for (let k = all.length; k >= 1; k--) {
    const w = all.slice(0, k);
    len = Infinity;
    laws.forEach((L, i) => {
      const t = tokens(L[1]);
      // «لائحة كذا» لا تُجاب من نظامه، ولا العكس
      if (reg === /^(ال)?لايح/.test(norm(L[1])) && w.every((x) => t.includes(x)) && t.length < len) { best = i; len = t.length; }
    });
    if (best >= 0) return best;
  }
  return -1;
}

/** النظام الذي يبدأ النص باسمه مجردًا من كلمة «نظام»: «المعاملات المدنية ...». */
export function bareLaw(laws, tail) {
  const plain = (x) => norm(x).replace(/[^0-9a-zء-ي]+/g, " ").trim().replace(/^(?:لل|بال)/, "ال"), n = plain(tail) + " ";
  let best = -1, len = 0;
  laws.forEach((L, i) => { const t = plain(L[1]), k = t.startsWith("نظام ") ? t.slice(5) : ""; if (k.length > len && n.startsWith(k + " ")) { best = i; len = k.length; } });
  return best;
}

/** أكبر الملفات: سجلات الوثائق ونصوص الأنظمة ونصوص الأحكام */
const KEEP = { "ds/r": 16, "ls/t": 30, "ds/p": 12 };
/** مجموع الأوزان لكل موضع في مصفوفة ثابتة الحجم، بدل خريطة بعشرات الآلاف من المداخل لكل بحث */
class Scores {
  constructor(n) { this.v = new Float32Array(n + 1); }
  add(i, x) { if (i < this.v.length) this.v[i] += x; }
  has(i) { return this.v[i] > 0; }
  /** أعلى k موضعًا بعد الترجيح، والمتساويان بترتيب الفهرس */
  top(k, by = () => 1) {
    const out = [];
    const low = (a, b) => b[1] - a[1] || a[0] - b[0];
    let min = 0;
    for (let i = 0; i < this.v.length; i++) {
      if (!this.v[i]) continue;
      const s = this.v[i] * by(i);
      if (out.length >= k && s <= min) continue;
      out.push([i, s]);
      if (out.length >= 4 * k) { out.sort(low).length = k; min = out[k - 1][1]; }
    }
    return out.sort(low).slice(0, k);
  }
}

/** لا يعمل أكثر من n معًا، ومن بعدهم ينتظر دوره */
export function gate(n) {
  const wait = [];
  let busy = 0;
  const next = () => { busy--; wait.shift()?.(); };
  return async (fn) => {
    if (busy >= n) await new Promise((ok) => wait.push(ok));
    busy++;
    try { return await fn(); } finally { next(); }
  };
}

export class Library {
  /** get(path) يعيد JSON أو null، وtext(path) يعيد نصًا أو "" */
  constructor(get, text, site, near, reasons) {
    this.site = site; this.text = text;
    /** reasons(نص، عدد) يعيد أقرب الأحكام بأقرب مقطع من أسبابها (search/reasons/worker.js). وبدونه لا يُعمل best */
    this.reasons = reasons;
    /** near(نص، عدد المواد، عدد الوثائق) يعيد نتائج البحث بالمعنى {l, d} (search/worker.js). وبدونه يبقى البحث باللفظ وحده */
    this.near = near || (async () => null);
    this.get = get;
  }

  /**
   * نسخة لطلب واحد: الملف الذي يتكرر طلبه في مسائل المستند يُجلب مرة ما دام في الذاكرة.
   * ذاكرة العامل 128 م.ب، والمستند يقرأ نحو 600 ملف. فلا يُحتفظ من كل نوع إلا بآخر ما استُعمل، ولا تُقرأ إلا ملفات قليلة معًا.
   */
  session() {
    const line = gate(6), few = gate(4), kept = {};
    const once = (fn) => (p) => {
      const kind = p.split("/").slice(1, 3).join("/"), seen = (kept[kind] ||= new Map()), hit = seen.get(p);
      if (hit) { seen.delete(p); seen.set(p, hit); return hit; }
      const got = line(() => fn(p));
      seen.set(p, got);
      if (seen.size > (KEEP[kind] || 30)) seen.delete(seen.keys().next().value);
      return got;
    };
    // أجزاء الفهرس لا تُحفظ، وتُحفظ منها مواضع الكلمات المطلوبة
    const raw = once(this.get), get = (p) => (/^\/[ld]s\/i\//.test(p) ? few(() => this.get(p)) : raw(p)), words = new Map();
    const me = Object.assign(Object.create(this), { get, text: once(this.text) });
    me.posting = (base, w) => { const k = base + w; if (!words.has(k)) words.set(k, this.posting.call(me, base, w)); return words.get(k); };
    return me;
  }

  today() { return new Date(Date.now() + 3 * 36e5).toISOString().slice(0, 10); } // بتوقيت الرياض

  /** مواضع الكلمة في الفهرس ووزن كل موضع. يُحتفظ بها وحدها لا بجزء الفهرس كله، فالجزء يبلغ ميغابايت */
  async posting(base, w) {
    const shard = await this.get(`/${base}/i/${key(w)}.json`);
    if (!shard) return null;
    const best = new Map();
    let df = 0;
    for (const [k, f] of forms(shard, w)) {
      const v = shard[k], all = decode(typeof v === "string" ? v : v[0]);
      df += all.length;
      for (const i of all) best.set(i, Math.max(best.get(i) || 0, f));
      if (typeof v !== "string") for (const i of decode(v[1])) best.set(i, Math.max(best.get(i) || 0, f * 1.6));
    }
    return df ? { df, ids: Uint32Array.from(best.keys()), fs: Float32Array.from(best.values()) } : null;
  }

  async score(base, words, N) {
    const sc = new Scores(N), idfs = new Map();
    await Promise.all(words.map(async ({ w, weight }) => {
      const p = await this.posting(base, w);
      if (!p) return;
      const idf = Math.log(1 + N / p.df) * weight;
      idfs.set(root(w), Math.max(idfs.get(root(w)) || 0, idf));
      p.ids.forEach((i, n) => sc.add(i, p.fs[n] * idf));
    }));
    return { sc, idfs };
  }

  /** plan: {question, terms?: [عبارات], laws?: [أسماء أنظمة مرجحة], near?: [صيغ السؤال للبحث بالمعنى]} */
  async retrieve(plan, { laws = 10, judgments = 4, others = 4 } = {}) {
    const W = new Map();
    const add = (s, weight) => { for (const w of tokens(s)) if (!ASK.has(w) && !/^\d{1,2}$/.test(w)) W.set(w, Math.max(W.get(w) || 0, weight)); };
    add(plan.question, 1);
    for (const t of plan.terms || []) add(t, 0.9);
    const words = [...W].slice(0, 28).map(([w, weight]) => ({ w, weight }));
    if (!words.length) return [];
    const [N, A, D, M] = await Promise.all([this.named(plan.question), this.articles(words, plan, laws), this.documents(words, judgments, others), this.meaning(plan, judgments, others)]);
    const direct = new Set(N.map((x) => x.url)), have = new Set(A.map((x) => x.url));
    // ألفاظ الواقعة قد تغلب على القاعدة العامة التي تحكمها («الفسخ بعد الإعذار» في سؤال عن الإيجار)،
    // فتُبحث كل عبارة من الخطة وحدها أيضًا وتُضم أعلى موادها
    const single = [];
    for (const t of (plan.terms || []).slice(0, 10)) {
      const w = [...new Set(tokens(t))].filter((x) => !ASK.has(x)).map((x) => ({ w: x, weight: 1 }));
      if (w.length > 1) single.push(this.articles(w, { question: t, laws: plan.laws }, 2, { pool: 24, near: false }));
    }
    const extra = [];
    const named = (plan.laws || []).map((x) => norm(x).replace(/\s+/g, " ").trim()); // من الأنظمة التي رجحتها الخطة وحدها
    const each = await Promise.all(single);
    for (const x of [...each.map((l) => l[0]), ...each.map((l) => l[1])]) if (x && named.includes(norm(x.law).trim()) && x.cover >= 0.6 && x.validity.state !== "repealed" && !have.has(x.url) && extra.length < 5) { have.add(x.url); extra.push(x); }
    // ما وافق المعنى ولم يوافق اللفظ: يُضم بعد نتائج اللفظ، والمادة نفسها في نسختي النظام تُعد واحدة
    const same = new Set([...N, ...A, ...extra].map(twin)), docs = new Set(D.map((x) => x.url));
    const add2 = M.articles.filter((x) => !same.has(twin(x)) && same.add(twin(x))).slice(0, 8);
    return [...N, ...[...A, ...extra].filter((x) => !direct.has(x.url)), ...add2, ...D, ...M.docs.filter((x) => !docs.has(x.url))].map((s, i) => ({ ...s, id: `S${i + 1}` }));
  }

  /** مسائل المستند: لكل مسألة بحثها، ثم تُضم النتائج بلا تكرار، ومعها أحكام طبّقت مواد المسألة نفسها أو وافقت واقعتها. */
  async issues(list, base, { laws = 5, others = 1, max = 34, cases = 8, grade } = {}) {
    const direct = base ? await this.named(base.question) : []; // المسمى برقمه لا يخضع لحصة ولا لترتيب
    const two = gate(2); // مسألتان معًا لا أكثر: كل مسألة تقرأ عشرات النصوص الكاملة
    const all = await Promise.all([base && { x: { t: base.question, terms: base.terms }, got: await two(() => this.retrieve(base, { laws: 8, judgments: 4, others: 2 })) }, ...list.slice(0, 6).map((x) => two(async () => {
      const got = await this.retrieve({ question: x.t, terms: x.terms, laws: x.laws }, { laws, judgments: 10, others });
      return { x, got, applied: await this.applied(got.filter((s) => s.kind === "article").slice(0, 8), x, 4) };
    }))].filter(Boolean));
    const seen = new Set(direct.map(twin)), turn = (lists, k) => {
      // بالتناوب بين المسائل حتى لا تستأثر الأولى بالحد
      const out = [];
      for (let n = 0; lists.some((l) => n < l.length) && out.length < k; n++) for (const l of lists) { const s = l[n]; if (s && out.length < k && !seen.has(twin(s))) { seen.add(twin(s)); out.push(s); } }
      return out;
    };
    // الأحكام لها حصتها، فلا تزاحمها المواد: تُرتب في كل مسألة بشمولها ألفاظ المسألة وموضوع المستند معًا
    const bag = (x) => new Set([x?.t || x?.question, ...(x?.terms || [])].flatMap((t) => tokens(t || "")).filter((w) => !ASK.has(w)).map(root)), topic = bag(base);
    const share = (W, T) => (W.size ? [...W].filter((w) => T.has(w)).length / W.size : 0);
    // العبارة الاصطلاحية بلفظها («الشرط الجزائي»، «سند لأمر») أدل على المسألة من كلماتها متفرقة (F)
    const market = [...list, base || {}].some((x) => (x.laws || []).some((l) => /السوق المالي/.test(l)));
    const rank = ({ x, got, applied = [] }, kind, min) => {
      const W = bag(x), F = phrases([...(x?.terms || []), ...(base?.terms || [])]), done = new Set(applied.map((s) => s.url));
      return [...(kind === "judgment" ? applied : []), ...got.filter((s) => (kind === "judgment") === (s.kind === "judgment") && !["article", "absent"].includes(s.kind) && !done.has(s.url))].filter((s) => market || !/\/crsd\//.test(s.url)).map((s) => {
        const words = tokens(s.title + " " + s.text).map(root), T = new Set(words);
        return { s, v: 0.3 * said(F, words) + share(W, T) + 0.7 * share(topic, T) + (done.has(s.url) ? 0.25 : 0) - (s.past ? 0.2 : 0) };
      }).filter((r) => r.v >= min).sort((a, b) => b.v - a.v).map((r) => r.s);
    };
    // ومع البحث في أسباب الأحكام يقرؤها النموذج ويقدّر صلتها، وإلا فالترتيب باللفظ
    const rulings = await Promise.all(all.map(async (l) => {
      const old = rank(l, "judgment", 0.75), x = l.x?.t && { t: l.x.t, terms: l.x.terms };
      return (grade && this.reasons && x && (await this.best(x, old.length ? old : l.got.filter((s) => s.kind === "judgment"), grade, cases))) || old;
    }));
    const arts = turn(all.map((l) => l.got.filter((s) => s.kind === "article" || s.kind === "absent")), max);
    return [...direct, ...arts, ...turn(rulings, cases), ...turn(all.map((l) => rank(l, "other", 1)), 4)].map((s, i) => ({ ...s, id: `S${i + 1}` }));
  }

  /**
   * أقرب k أحكام إلى المسألة: ما وُجد باللفظ (have) وما وافق المعنى من أسباب الأحكام، يقرأ النموذج موضع كل منها ويقدّره (grade).
   * grade(مسألة، [مقتطف]) يعيد درجات 0–3 بترتيب المقتطفات. وnull إن تعذر البحث أو التقدير، فيبقى الترتيب السابق.
   */
  async best({ t, terms = [] }, have, grade, k) {
    const market = /سوق مالي|السوق المالي|أوراق مالي|الأوراق المالي/.test([t, ...terms].join(" "));
    const got = await Promise.all([t, terms.slice(0, 4).join("، ")].filter(Boolean).map((q) => this.reasons(q.slice(0, 600), 24).catch(() => null)));
    if (!got.some((l) => l?.length)) return null;
    const words = [...new Set([t, ...terms].flatMap((x) => tokens(x)).filter((w) => !ASK.has(w)).map(root))], seen = new Set(), list = [];
    for (const s of have.slice(0, 6)) if (!seen.has(s.url)) { seen.add(s.url); list.push({ s, part: s.text.length > PART ? passage(s.text, words, PART)?.text || s.text.slice(0, PART) : s.text }); }
    const add = [];
    for (let i = 0; i < 24 && add.length < 12; i++) for (const l of got) {
      const x = l?.[i], url = x && this.site + x.u;
      if (x && !seen.has(url) && add.length < 12 && (market || !x.u.startsWith("/crsd/"))) { seen.add(url); add.push({ x, url }); }
    }
    list.push(...(await Promise.all(add.map(async ({ x, url }) => {
      const text = await this.text(x.p).catch(() => "");
      return text ? { s: clip({ kind: "judgment", title: x.t, sub: x.s, text, url, ...(x.u.startsWith("/ahkam/") && { past: true }) }, 3500, words, x), part: text.slice(x.a, x.a + Math.min(x.n, PART)) } : null;
    }))).filter(Boolean));
    const g = await grade(t, list.map((c) => `${c.s.title}\n${c.part}`)).catch(() => null);
    if (!g) return null;
    return list.map((c, i) => ({ s: c.s, v: Number(g[i]) || 0 })).filter((c) => c.v >= 2).sort((a, b) => b.v - a.v || (a.s.past ? 1 : 0) - (b.s.past ? 1 : 0)).slice(0, k).map((c) => c.s);
  }

  async meaning(plan, nj, no) {
    const law = (plan.laws || [])[0], q = [...new Set(plan.near || [plan.question]), plan.terms?.length && `${law ? law + ": " : ""}${plan.terms.slice(0, 4).join("، ")}`].filter(Boolean);
    const got = (await Promise.all(q.map((x) => this.near(x.slice(0, 300), 8, 6).catch(() => null)))).filter(Boolean);
    const mix = (k) => { const out = []; for (let i = 0; i < 8; i++) for (const g of got) if (g[k]?.[i]) out.push(g[k][i]); return out; };
    const [articles, docs] = await Promise.all([this.byUrl([...new Set(mix("l").filter((x) => x.st !== "ملغى").map((x) => x.u))].slice(0, 12)), this.byIndex(mix("d"), nj, no)]);
    return { articles, docs };
  }

  /** مواد بروابطها من فهرس الأنظمة، بنصها الساري وبترتيب الروابط. */
  async byUrl(urls) {
    const meta = await this.get("/ls/meta.json"), docs = new Map();
    const doc = (law) => { if (!docs.has(law)) docs.set(law, this.document({ law })); return docs.get(law); };
    const got = await Promise.all(urls.map(async (u) => {
      const m = /\/saudi-laws\/([^#]+)#(.+)$/.exec(u || "");
      if (!m) return null;
      const x = (await doc(m[1]))?.items.find((i) => i.url.endsWith("#" + m[2]));
      // النسخة التي تجمع النظام ولائحته أقدم غالبًا: تُقدَّم عليها المادة نفسها من نص النظام وحده
      const base = x && FAMILY.test(x.law) && meta.laws.find((L) => L[1] === x.law.replace(FAMILY, ""));
      const own = base && (await doc(base[0]))?.items.find((i) => i.article === x.article && overlap(new Set(tokens(i.text)), new Set(tokens(x.text))) > 0.4);
      return own || x;
    }));
    return got.filter((x) => x && x.validity.state !== "repealed").map((x) => clip(x, 5000));
  }

  /** مصادر جواب سابق بروابطها: يُعاد جلبها من المكتبة، فيبقى سند المسودة معها عند تعديلها. */
  async cited(refs) {
    const own = refs.flatMap((x) => { try { return x.u.startsWith(this.site + "/") ? [{ ...x, u: decodeURIComponent(x.u) }] : []; } catch { return []; } });
    const [a, d] = await Promise.all([this.byUrl(own.map((x) => x.u).filter((u) => u.includes("/saudi-laws/"))), this.byIndex(refs.filter((x) => Number.isInteger(x.i)).map((x) => ({ i: x.i, u: x.u.startsWith(this.site) ? x.u.slice(this.site.length) : x.u })), 20, 20)]);
    const h = await Promise.all(own.map((x) => /\/hukm\/([\w-]+)$/.exec(x.u)?.[1]).filter(Boolean).slice(0, 12).map((k) => this.ruling(k)));
    return [...a, ...d, ...h.filter(Boolean).map((x) => clip(x))];
  }
  /** وثائق بأرقامها في فهرس /ds/. u يؤكد أن الرقم من البناء نفسه. */
  async byIndex(rows, nj, no) {
    const meta = rows.some((x) => Number.isInteger(x.i)) && (await this.get("/ds/meta.json"));
    if (!meta) return [];
    const out = [], n = { j: nj, o: no }, seen = new Set();
    const got = await Promise.all(rows.filter((x) => Number.isInteger(x.i) && !seen.has(x.u) && seen.add(x.u)).slice(0, nj + no + 4).map(async (x) => {
      const r = (await this.get(`/ds/r/${Math.floor(x.i / meta.chunk)}.json`))?.[x.i % meta.chunk];
      return r && r[4] === x.u && r[0] !== 4 ? this.record(r, x.i) : null;
    }));
    for (const d of got) if (d && d.text) { const k = d.kind === "judgment" ? "j" : "o"; if (n[k]-- > 0) out.push(clip(d)); }
    return out;
  }

  /** سجل من /ds/r/ بنصه */
  async record(r, i) {
    const text = (r[7] && (await this.text(r[7]))) || r[3] || "";
    return {
      kind: ["judgment", "order", "principle", "codex", "project", "codex"][r[0]] || "doc", title: r[1], sub: r[2], text,
      url: r[4].startsWith("/") ? this.site + r[4] : r[4], ...(Number.isInteger(i) && { i }),
      // مجموعتا وزارة العدل 1434 و1435هـ: أرقام المواد فيهما من الأنظمة النافذة وقت الحكم
      ...(r[4].startsWith("/ahkam/") && { past: true }),
    };
  }

  /** حكم من صفحات /hukm برقمه في الفهرس (tools/hukm.py). note: ما يُذكر معه في بياناته. */
  async ruling(key, note = "") {
    const idx = await this.get("/hukm/index.json"), at = idx ? idx.d[0].findIndex((k) => String(k) === String(key)) : -1;
    const text = at >= 0 && (await this.text(`/ds/p/j/${idx.d[0][at]}.txt`));
    if (!text) return null;
    const d = String(idx.d[1][at]), court = idx.o[idx.d[2][at]] || "المحكمة";
    return { kind: "judgment", title: `حكم ${court} رقم ${String(key).split("-")[0]}`, sub: [d.length === 8 && `${+d.slice(6)}/${+d.slice(4, 6)}/${d.slice(0, 4)}هـ`, note].filter(Boolean).join(" · "), text, url: `${this.site}/hukm/${key}` };
  }
  /** أحدث الأحكام التي طبّقت هذه المواد وأقربها إلى المسألة (فهرس /hukm/c/ من tools/hukm.py). */
  async applied(articles, issue, k = 1) {
    const laws = await this.get("/hk/l.json"), idx = laws && (await this.get("/hukm/index.json"));
    if (!idx) return [];
    const words = new Set([issue.t, ...(issue.terms || [])].flatMap((t) => tokens(t)).filter((w) => !ASK.has(w)).map(root)), keys = new Map(), F = phrases(issue.terms || []), lists = [];
    await Promise.all(articles.map(async (a, n) => {
      const li = laws.findIndex(([t]) => t === a.law.replace(FAMILY, ""));
      const list = li >= 0 && (await this.get(`/hukm/c/${li}.json`))?.[a.article];
      let p = 0;
      lists[n] = [];
      for (const d of (list || []).slice(0, 12)) { p += d; lists[n].push([idx.d[0][p], `طبّق المادة (${a.article}) من ${a.law.replace(FAMILY, "")}`]); }
    }));
    // بالتناوب بين المواد: المادة الكثيرة الأحكام لا تحجب غيرها
    for (let i = 0; i < 12; i++) for (const l of lists) if (l?.[i] && !keys.has(l[i][0])) keys.set(...l[i]);
    const got = await Promise.all([...keys].slice(0, 24).map(async ([key, note]) => {
      const x = await this.ruling(key, note);
      if (!x) return null;
      const all = roots(x.text), t = new Set(all), hit = [...words].filter((w) => t.has(w)).length / (words.size || 1);
      return { hit, v: hit + 0.3 * said(F, all), x: clip(x, 3500, [...words]) };
    }));
    return got.filter((g) => g && g.hit >= 0.4).sort((a, b) => b.v - a.v).slice(0, k).map((g) => g.x);
  }

  /** مواد رشحها النموذج بأرقامها: الرقم قد يخطئ، فلا يُقبل منها إلا الموجود النافذ الذي يشترك نصه مع السؤال في لفظين فأكثر. */
  async suggested(list, plan, have, k = 5, look = 6) {
    const W = new Set([plan.question, ...(plan.terms || []), ...(plan.issues || []).flatMap((x) => [x?.t, ...(x?.terms || [])])].flatMap((t) => tokens(t || "")).filter((w) => !ASK.has(w)).map(root)), seen = new Set(have.map(twin));
    const got = await this.named(list.slice(0, look).join("\n"));
    const ok = got.filter((x) => x.kind === "article" && x.validity.state !== "repealed" && !seen.has(twin(x)) && seen.add(twin(x))).map((x) => ({ x, v: new Set(roots(x.text).filter((w) => W.has(w))).size })).filter((r) => r.v >= 2);
    return (ok.length > k ? ok.sort((a, b) => b.v - a.v) : ok).slice(0, k).map((r) => clip(r.x, 5000));
  }

  /** المواد المسماة برقمها ونظامها في السؤال. فإن لم توجد مادة بالرقم عاد بيان بذلك حتى لا يُخترع نصها. */
  async named(question) {
    const refs = articleRefs(question).filter((r) => r.law), loose = looseRefs(question);
    if (!refs.length && !loose.length) return [];
    const meta = await this.get("/ls/meta.json");
    if (!meta) return [];
    const out = [], want = new Map();
    for (const { n, law } of refs) want.set(`${findLaw(meta.laws, law)}|${n}`, [findLaw(meta.laws, law), n]);
    for (const { n, tail } of loose) { const li = /^(?:ال|لل|بال)?(?:نظام|لايح|لوايح|قواعد|تنظيم)/.test(tail) ? findLaw(meta.laws, tail) : bareLaw(meta.laws, tail); want.set(`${li}|${n}`, [li, n]); }
    for (const [li, n] of [...want.values()].filter(([li]) => li >= 0).slice(0, 12)) {
      const doc = await this.document({ law: meta.laws[li][0] });
      // قد يحمل الرقم مادتين: الأصلية ومادة أضيفت لاحقًا بالرقم نفسه (نظام العمل 233–235)
      const hits = doc.items.filter((x) => x.article === String(n));
      // رقم آخر مادة لا عدد الصفوف: فقد يكون في النظام «مكرر» ومواد أُعيد ترقيمها
      const last = Math.max(0, ...doc.items.map((x) => (/^\d+$/.test(x.article) ? Number(x.article) : 0)));
      out.push(...(hits.length ? hits.map((x) => ({ ...x, score: 1e3, cover: 1 })) : [{
        kind: "absent", title: `لا توجد مادة برقم (${n}) في ${meta.laws[li][1]}`, score: 1e3, cover: 1,
        text: `${last ? `آخر مواد ${meta.laws[li][1]} في مكتبة الموقع المادة (${last})، و` : ""}ليس في النظام مادة برقم (${n}).`,
        url: `${this.site}/saudi-laws/${encodeURIComponent(meta.laws[li][0])}`,
      }]));
    }
    return out;
  }

  async articles(words, plan, k, { pool: size = 80, near: around = true } = {}) {
    const meta = await this.get("/ls/meta.json");
    if (!meta) return [];
    const { sc, idfs } = await this.score("ls", words, meta.n);
    const hint = (plan.laws || []).map((x) => new Set(tokens(x).filter((w) => w !== "نظام"))).filter((s) => s.size);
    const q = new Set(tokens(plan.question));
    const lawOf = (g) => {
      let a = 0, b = meta.laws.length - 1;
      while (a < b) { const m = (a + b + 1) >> 1; if (meta.laws[m][3] <= g) a = m; else b = m - 1; }
      return a;
    };
    const asked = new Set(); // أنظمة ذُكر اسمها كاملًا في السؤال
    // ترجيح النظام المسمى في السؤال أو في خطة البحث
    const boost = meta.laws.map((L) => {
      const base = L[2] === "نظام" ? 1.1 : 1;
      const t = tokens(L[1]).filter((w) => !["نظام", "لايحه", "تنفيذيه", "لايحته", "لوايحه"].includes(w));
      if (!t.length) return base;
      const frac = (S) => t.filter((w) => S.has(w)).length / t.length;
      const h = Math.max(0, ...hint.map((S) => { const c = [...S].filter((w) => t.includes(w)).length / S.size; return Math.min(c, frac(S)); }));
      if (frac(q) >= 0.99) asked.add(L);
      return base * (1 + 0.9 * h + (frac(q) >= 0.99 ? 0.5 : 0));
    });
    const pool = sc.top(size, (g) => boost[lawOf(g)]);
    const need = [...new Set(pool.map(([g]) => lawOf(g)))];
    const status = await this.get("/ls/c/meta.json");
    const [T, C] = await Promise.all([
      Promise.all(need.map(async (li) => [li, await this.get(`/ls/t/${li}.json`)])).then((x) => new Map(x)),
      Promise.all(need.filter((li) => status?.[li]?.c).map(async (li) => [li, await this.get(`/ls/c/${li}.json`)])).then((x) => new Map(x)),
    ]);
    const read = (g, s) => {
      const li = lawOf(g), L = meta.laws[li], row = T.get(li)?.[g - L[3]];
      if (!row || !row[2]) return null;
      const change = C.get(li)?.[g - L[3]], v = validity(status?.[li], change, meta, status, this.today());
      const text = change?.[0] === "merged" ? change[1] : row[2];
      const r = rerank(s, L[1] + " " + text, idfs);
      // المادة الملغاة لا يُجاب بها إلا بيانًا لإلغائها، والنظام الملغى يتأخر عن بديله، والجديد يتأخر حتى يبدأ العمل به
      if (v.state === "repealed") r.score *= 0.35;
      if (v.replacedBy?.some((b) => b.inForce !== false)) r.score *= 0.7;
      if (v.effect?.inForce === false) r.score *= 0.7;
      return { g, kind: "article", law: L[1], article: row[0], title: `${artName(row[0])} من ${L[1]}`, text, validity: v,
        url: `${this.site}/saudi-laws/${encodeURIComponent(L[0])}#${meta.a[g]}`, ...r };
    };
    const out = pool.map(([g, s]) => read(g, s)).filter(Boolean);
    const best = cut(out.sort((a, b) => b.score - a.score || (b.validity.source ? 1 : 0) - (a.validity.source ? 1 : 0)), k, 5000, 0, 0.3);
    // أحكام المسألة الواحدة متتالية غالبًا: تُضم المادتان المجاورتان لكل من أعلى ثلاث نتائج إن كان فيهما شيء من ألفاظ البحث.
    // والنظام المسمى في السؤال إن لم يبدأ العمل به تُضم مادة نفاذه.
    if (!around) return best.map(({ g, ...x }) => x);
    const more = [];
    for (const x of best.slice(0, 3)) for (const g of [x.g - 1, x.g + 1]) if (sc.has(g) && lawOf(g) === lawOf(x.g)) more.push(g);
    for (const L of asked) {
      const li = meta.laws.indexOf(L), eff = status?.[li]?.eff;
      if (!eff || !(status[li].on > this.today()) || !T.get(li)) continue;
      const i = T.get(li).findIndex((x) => x[0] === String(eff[0]));
      if (i >= 0) more.push(L[3] + i);
    }
    const had = new Set(best.map((x) => x.g));
    const near = [...new Set(more)].filter((g) => !had.has(g)).map((g) => read(g, 0)).filter((x) => x && x.validity.state !== "repealed");
    return [...best, ...near.map((x) => (x.text.length > 5000 ? { ...x, text: x.text.slice(0, 5000), truncated: true } : x))].map(({ g, ...x }) => x);
  }

  async documents(words, nj, no) {
    const meta = await this.get("/ds/meta.json");
    if (!meta) return [];
    const { sc, idfs } = await this.score("ds", words, meta.n);
    const pool = sc.top(60);
    const chunks = new Map(await Promise.all([...new Set(pool.map(([i]) => Math.floor(i / meta.chunk)))].map(async (c) => [c, await this.get(`/ds/r/${c}.json`)])));
    const rows = pool.map(([i, s]) => ({ i, r: chunks.get(Math.floor(i / meta.chunk))?.[i % meta.chunk], s })).filter((x) => x.r);
    const full = await Promise.all(rows.map(async ({ i, r, s }) => {
      const d = await this.record(r, i);
      return { ...d, ...rerank(s, d.title + " " + d.text, idfs) };
    }));
    full.sort((a, b) => b.score - a.score);
    // ما لا نص له إلا عنوانه (المبادئ والمدونات والمشاريع) يُذكر مرجعًا، ولا يُقتبس إلا عنوانه
    for (const d of full) if (!d.text) d.text = d.title;
    return [...cut(full.filter((d) => d.kind === "judgment"), nj, 3500, 0.45, 0.5, words.map((x) => root(x.w))), ...cut(full.filter((d) => d.kind !== "judgment" && d.kind !== "project"), no, 5200, 0.6, 0.6)];
  }

  /** نص وثيقة واحدة كاملة لملخصها أو لمقارنتها: {law: slug} أو {order: uid} */
  async document(ref) {
    if (ref.law) {
      const meta = await this.get("/ls/meta.json");
      const li = meta?.laws.findIndex((L) => L[0] === ref.law) ?? -1;
      if (li < 0) return null;
      const L = meta.laws[li];
      const status = await this.get("/ls/c/meta.json");
      const [rows, ch] = await Promise.all([this.get(`/ls/t/${li}.json`), status?.[li]?.c ? this.get(`/ls/c/${li}.json`) : null]);
      return { title: L[1], items: (rows || []).map((r, i) => ({ id: `S${i + 1}`, kind: "article", law: L[1], article: r[0], title: `${artName(r[0])} من ${L[1]}`,
        text: ch?.[i]?.[0] === "merged" ? ch[i][1] : r[2], validity: validity(status?.[li], ch?.[i], meta, status, this.today()), url: `${this.site}/saudi-laws/${encodeURIComponent(L[0])}#${meta.a[L[3] + i]}` })).filter((x) => x.text) };
    }
    if (ref.order && /^[A-Za-z0-9_-]{1,40}$/.test(ref.order)) {
      const text = await this.text(`/ds/p/o/${ref.order}.txt`);
      return text ? { title: "الوثيقة", items: [{ id: "S1", kind: "order", title: "نص الوثيقة", text, url: `${this.site}/orders/${ref.order}` }] } : null;
    }
    return null;
  }
}

// المقدمة والملاحق ومعايير الأدلة تُسمى باسمها لا برقم مادة
const artName = (n) => (/^\d/.test(n) ? `المادة (${n})` : `«${n}»`);

// ---- السريان: ما تقوله /ls/c/ عن النظام والمادة (tools/assistant_index.py) ----
const STATE = { merged: "معدّلة، والنص هنا هو النص بعد آخر تعديل", repealed: "ملغاة", unmerged: "دخلها تعديل جزئي مبين في حاشيتها" };

/** حالة مادة: ملغاة، أو في نظام نص غيره على إلغائه، أو معدّلة، ومعها السند وتاريخ آخر مطابقة. */
function validity(law, change, meta, status, today) {
  const v = {};
  if (change) { v.state = change[0]; v.note = STATE[change[0]]; if (change[2]) v.by = change[2]; }
  if (law?.src) v.source = law.src;
  if (law?.chk) v.checked = law.chk;
  // نظام نص غيره على إلغائه: لا يُعد ملغى إلا إذا بدأ العمل بالجديد
  if (law?.by?.length) v.replacedBy = law.by.map(([li, n]) => { const on = status[li]?.on; return { law: meta.laws[li][1], article: n, ...(on && { on, inForce: on <= today }) }; });
  if (law?.eff) v.effect = { article: law.eff[0], text: law.eff[1], ...(law.on && { on: law.on, inForce: law.on <= today }) };
  if (law?.miss) v.missing = true;
  if (law?.lx) { v.law = { state: law.lx[0], by: law.lx[1] }; if (law.lx[0] === "ملغى") v.state = "repealed"; }
  return v;
}

// الحكم الواحد يُقرأ في أكثر من مسألة: تُحفظ أصول كلماته حتى لا يُحلل مرتين
const READ = new Map();
function roots(text) {
  let t = READ.get(text);
  if (!t) { if (READ.size > 250) READ.clear(); READ.set(text, t = tokens(text).map(root)); }
  return t;
}
/** إعادة ترتيب بعد قراءة النص: ما ورد فيه من كلمات البحث موزونًا بندرتها، وتقاربها في موضع واحد. */
function rerank(s, text, idfs) {
  const t = roots(text), pos = [];
  let total = 0;
  const found = new Set();
  // الكلمات النادرة أدل على الموضوع: يُحسب المجموع من أثقل ثماني كلمات
  for (const v of [...idfs.values()].sort((a, b) => b - a).slice(0, 8)) total += v;
  t.forEach((w, i) => { if (idfs.has(w)) { found.add(w); pos.push([i, w]); } });
  let have = 0;
  for (const w of found) have += idfs.get(w);
  const cover = Math.min(1, have / (total || 1));
  let near = 0;
  for (let i = 0; i < pos.length; i++) {
    const seen = new Set();
    let v = 0;
    for (let j = i; j < pos.length && pos[j][0] - pos[i][0] <= 14; j++) if (!seen.has(pos[j][1])) { seen.add(pos[j][1]); v += idfs.get(pos[j][1]); }
    near = Math.max(near, v);
  }
  const len = 1 / (1 + Math.max(0, t.length - 250) / 900);
  return { cover, score: s * (0.4 + 0.6 * cover + 0.9 * Math.min(1, near / (total || 1))) * len };
}
/** مقتطف الحكم الطويل: أوله (الموضوع والأسانيد)، ثم ما حول آخر عبارة نطق بالحكم، فلا يصل إلى النموذج كلام الخصوم دون التسبيب والمنطوق. */
export const GAP = "\n[حُذف هنا جزء من نص الحكم]\n";
export function ruling(text, max, words = [], hit = null) {
  // ألفاظ المسألة إن عُرفت: يُضم موضعها من التسبيب، فقد تكون العلة بعيدة عن المنطوق
  // وhit موضع عُرف بالبحث في الأسباب {a، n}: هو أولى مما دلت عليه الألفاظ
  const size = Math.floor(max * 0.4), spot = hit ? { from: hit.a, text: text.slice(hit.a, hit.a + Math.min(hit.n, size)) } : words.length ? passage(text, words, size) : null;
  if (spot) {
    const rest = ruling(text, max - spot.text.length), at = rest.indexOf(GAP), cut = at < 0 ? rest.length : at;
    const tail = rest.slice(cut + GAP.length), end = text.indexOf(tail);
    if (at >= 0 && spot.from > cut && spot.from + spot.text.length < end) return rest.slice(0, cut) + GAP + spot.text + GAP + tail;
    return ruling(text, max);
  }
  const head = Math.floor(max * 0.25), room = max - head - GAP.length;
  // محضر الاستئناف الملحق بآخر الصك يأتي بعد المنطوق، فيُبحث عن المنطوق قبله
  const review = Math.max(...["اطلعنا نحن", "اطلعت الدائرة", "اطلاعنا نحن", "قضاة الدائرة"].map((w) => text.lastIndexOf(w)));
  const end = review > text.length * 0.4 ? review : text.length;
  const at = [...text.matchAll(/حكمت|ثبت لدي|فقد قرر|صرفت النظر|رددت|قررت الدائرة|لذلك كله|لما تقدم/g)].map((m) => m.index).filter((i) => i > head && i < end);
  const last = at.length ? at[at.length - 1] : end;
  const from = Math.max(head, Math.min(last - Math.floor(room * 0.65), text.length - room));
  return text.slice(0, head) + GAP + text.slice(from, from + room);
}
/** عبارات الخطة ذات الكلمتين فأكثر بأصول كلماتها، وكم منها ورد متصلًا في النص (بحد اثنتين) */
const phrases = (terms) => [...new Set(terms.map((t) => tokens(t).map(root).join(" ")).filter((t) => t.includes(" ")))];
function said(list, words) { const line = ` ${words.join(" ")} `; return Math.min(2, list.filter((f) => line.includes(` ${f} `)).length); }
/** أكثر مواضع النص اشتمالًا على ألفاظ المسألة، بحدود الكلمات. words أصول الكلمات. */
function passage(text, words, size) {
  const W = new Set(words), hits = [];
  if (W.size < 2) return null;
  for (const m of text.matchAll(/[\u0621-\u0652]+/g)) { const w = tokens(m[0]).map(root)[0]; if (W.has(w)) hits.push([m.index, w]); }
  let best = 0, from = -1;
  for (let i = 0; i < hits.length; i++) {
    const seen = new Set();
    for (let j = i; j < hits.length && hits[j][0] - hits[i][0] < size * 0.8; j++) seen.add(hits[j][1]);
    if (seen.size > best) { best = seen.size; from = hits[i][0]; }
  }
  if (best < Math.max(2, W.size * 0.4)) return null;
  const a = text.lastIndexOf(" ", Math.max(0, from - Math.floor(size * 0.15))) + 1, b = text.lastIndexOf(" ", a + size);
  return { from: a, text: text.slice(a, b > a ? b : a + size) };
}
/** طول المقتطف الذي يُقدَّر به الحكم (Library.best) */
const PART = 750;
/** المادة نفسها في «النظام» وفي «النظام ولائحته» مصدر واحد */
const FAMILY = / و(?:(?:لائحته|لوائحه)(?: التنفيذية)?|أدلته الإجرائية)$/;
const twin = (x) => (x.kind === "article" ? x.law.replace(FAMILY, "") + "|" + x.article : x.url || x.title);
/** النص بالحد الذي يصل إلى النموذج، مع بيان أنه مقتطع */
const clip = (x, max = x.kind === "judgment" ? 3500 : 5200, words = [], at = null) => (x.text.length > max ? { ...x, text: x.kind === "judgment" ? ruling(x.text, max, words, at) : x.text.slice(0, max), truncated: true } : x);
/** أول k نتيجة بعد حذف الضعيف (دون minShare من أعلى نتيجة في مجموعتها) والمكرر (وثيقتان في المكتبة لنص واحد). */
function cut(list, k, max, minCover = 0, minShare = 0, words = []) {
  const sets = [], out = [], top = list[0]?.score || 0;
  for (const x of list) {
    if (x.cover < minCover || x.score < top * minShare) continue;
    const S = new Set(tokens(x.text)), key = x.article || "";
    if (sets.some(([k2, S2]) => k2 === key && overlap(S, S2) > 0.6)) continue;
    sets.push([key, S]);
    // لا يُقطع النص دون إعلام: النموذج والقارئ يعرفان أن الباقي في الرابط
    out.push(x.text.length > max ? { ...x, text: x.kind === "judgment" ? ruling(x.text, max, words) : x.text.slice(0, max), truncated: true } : x);
    if (out.length === k) break;
  }
  return out;
}
function overlap(A, B) {
  let n = 0;
  for (const w of A) if (B.has(w)) n++;
  return n / (A.size + B.size - n || 1);
}
