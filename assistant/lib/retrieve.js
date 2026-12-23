import { articleRefs } from "./refs.js";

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

export class Library {
  /** get(path) يعيد JSON أو null، وtext(path) يعيد نصًا أو "" */
  constructor(get, text, site) { this.get = get; this.text = text; this.site = site; }

  today() { return new Date(Date.now() + 3 * 36e5).toISOString().slice(0, 10); } // بتوقيت الرياض

  async score(base, words, N) {
    const sc = new Map(), idfs = new Map();
    await Promise.all(words.map(async ({ w, weight }) => {
      const shard = await this.get(`/${base}/i/${key(w)}.json`);
      if (!shard) return;
      const best = new Map();
      let df = 0;
      for (const [k, f] of forms(shard, w)) {
        const v = shard[k], all = decode(typeof v === "string" ? v : v[0]);
        df += all.length;
        for (const i of all) best.set(i, Math.max(best.get(i) || 0, f));
        if (typeof v !== "string") for (const i of decode(v[1])) best.set(i, Math.max(best.get(i) || 0, f * 1.6));
      }
      if (!df) return;
      const idf = Math.log(1 + N / df) * weight;
      idfs.set(root(w), Math.max(idfs.get(root(w)) || 0, idf));
      for (const [i, f] of best) sc.set(i, (sc.get(i) || 0) + f * idf);
    }));
    return { sc, idfs };
  }

  /** plan: {question, terms?: [عبارات], laws?: [أسماء أنظمة مرجحة]} */
  async retrieve(plan, { laws = 10, judgments = 4, others = 4 } = {}) {
    const W = new Map();
    const add = (s, weight) => { for (const w of tokens(s)) if (!ASK.has(w) && !/^\d{1,2}$/.test(w)) W.set(w, Math.max(W.get(w) || 0, weight)); };
    add(plan.question, 1);
    for (const t of plan.terms || []) add(t, 0.9);
    const words = [...W].slice(0, 28).map(([w, weight]) => ({ w, weight }));
    if (!words.length) return [];
    const [N, A, D] = await Promise.all([this.named(plan.question), this.articles(words, plan, laws), this.documents(words, judgments, others)]);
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
    return [...N, ...[...A, ...extra].filter((x) => !direct.has(x.url)), ...D].map((s, i) => ({ ...s, id: `S${i + 1}` }));
  }

  /** المواد المسماة برقمها ونظامها في السؤال. فإن لم توجد مادة بالرقم عاد بيان بذلك حتى لا يُخترع نصها. */
  async named(question) {
    const refs = articleRefs(question).filter((r) => r.law);
    if (!refs.length) return [];
    const meta = await this.get("/ls/meta.json");
    if (!meta) return [];
    const out = [];
    for (const { n, law } of refs.slice(0, 5)) {
      const li = findLaw(meta.laws, law);
      if (li < 0) continue;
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
    const pool = [...sc].map(([g, s]) => [g, s * boost[lawOf(g)]]).sort((a, b) => b[1] - a[1]).slice(0, size);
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
      return { g, kind: "article", law: L[1], article: row[0], title: `المادة (${row[0]}) من ${L[1]}`, text, validity: v,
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
    const pool = [...sc].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 60);
    const chunks = new Map(await Promise.all([...new Set(pool.map(([i]) => Math.floor(i / meta.chunk)))].map(async (c) => [c, await this.get(`/ds/r/${c}.json`)])));
    const rows = pool.map(([i, s]) => ({ r: chunks.get(Math.floor(i / meta.chunk))?.[i % meta.chunk], s })).filter((x) => x.r);
    const full = await Promise.all(rows.map(async ({ r, s }) => {
      const text = (r[7] && (await this.text(r[7]))) || r[3] || "";
      return {
        kind: ["judgment", "order", "principle", "codex", "project", "codex"][r[0]] || "doc",
        title: r[1], sub: r[2], text, ...rerank(s, r[1] + " " + text, idfs),
        url: r[4].startsWith("/") ? this.site + r[4] : r[4],
        // مجموعتا وزارة العدل 1434 و1435هـ: أرقام المواد فيهما من الأنظمة النافذة وقت الحكم
        ...(r[4].startsWith("/ahkam/") && { past: true }),
      };
    }));
    full.sort((a, b) => b.score - a.score);
    // ما لا نص له إلا عنوانه (المبادئ والمدونات والمشاريع) يُذكر مرجعًا، ولا يُقتبس إلا عنوانه
    for (const d of full) if (!d.text) d.text = d.title;
    return [...cut(full.filter((d) => d.kind === "judgment"), nj, 3500, 0.45, 0.5), ...cut(full.filter((d) => d.kind !== "judgment" && d.kind !== "project"), no, 5200, 0.6, 0.6)];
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
      return { title: L[1], items: (rows || []).map((r, i) => ({ id: `S${i + 1}`, kind: "article", law: L[1], article: r[0], title: `المادة (${r[0]}) من ${L[1]}`,
        text: ch?.[i]?.[0] === "merged" ? ch[i][1] : r[2], validity: validity(status?.[li], ch?.[i], meta, status, this.today()), url: `${this.site}/saudi-laws/${encodeURIComponent(L[0])}#${meta.a[L[3] + i]}` })).filter((x) => x.text) };
    }
    if (ref.order && /^[A-Za-z0-9_-]{1,40}$/.test(ref.order)) {
      const text = await this.text(`/ds/p/o/${ref.order}.txt`);
      return text ? { title: "الوثيقة", items: [{ id: "S1", kind: "order", title: "نص الوثيقة", text, url: `${this.site}/orders/${ref.order}` }] } : null;
    }
    return null;
  }
}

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

/** إعادة ترتيب بعد قراءة النص: ما ورد فيه من كلمات البحث موزونًا بندرتها، وتقاربها في موضع واحد. */
function rerank(s, text, idfs) {
  const t = tokens(text).map(root), pos = [];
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
export function ruling(text, max) {
  const head = Math.floor(max * 0.25), room = max - head - GAP.length;
  // محضر الاستئناف الملحق بآخر الصك يأتي بعد المنطوق، فيُبحث عن المنطوق قبله
  const review = Math.max(...["اطلعنا نحن", "اطلعت الدائرة", "اطلاعنا نحن", "قضاة الدائرة"].map((w) => text.lastIndexOf(w)));
  const end = review > text.length * 0.4 ? review : text.length;
  const at = [...text.matchAll(/حكمت|ثبت لدي|فقد قرر|صرفت النظر|رددت|قررت الدائرة|لذلك كله|لما تقدم/g)].map((m) => m.index).filter((i) => i > head && i < end);
  const last = at.length ? at[at.length - 1] : end;
  const from = Math.max(head, Math.min(last - Math.floor(room * 0.65), text.length - room));
  return text.slice(0, head) + GAP + text.slice(from, from + room);
}
/** أول k نتيجة بعد حذف الضعيف (دون minShare من أعلى نتيجة في مجموعتها) والمكرر (وثيقتان في المكتبة لنص واحد). */
function cut(list, k, max, minCover = 0, minShare = 0) {
  const sets = [], out = [], top = list[0]?.score || 0;
  for (const x of list) {
    if (x.cover < minCover || x.score < top * minShare) continue;
    const S = new Set(tokens(x.text)), key = x.article || "";
    if (sets.some(([k2, S2]) => k2 === key && overlap(S, S2) > 0.6)) continue;
    sets.push([key, S]);
    // لا يُقطع النص دون إعلام: النموذج والقارئ يعرفان أن الباقي في الرابط
    out.push(x.text.length > max ? { ...x, text: x.kind === "judgment" ? ruling(x.text, max) : x.text.slice(0, max), truncated: true } : x);
    if (out.length === k) break;
  }
  return out;
}
function overlap(A, B) {
  let n = 0;
  for (const w of A) if (B.has(w)) n++;
  return n / (A.size + B.size - n || 1);
}
