"""قسم /hukm/: صفحة لكل حكم من أحكام البوابة القانونية لوزارة العدل بنصه الكامل (content/moj-full، tools/moj_full.py).

الأحكام أكثر من أن تُبنى صفحات ثابتة (حد Cloudflare 100,000 ملف)، فتُجمع في أجزاء مضغوطة _site/hk/<رقم>.json.gz،
ويركّب العامل cloudflare/worker.js صفحة /hukm/<المفتاح> ونص البحث /ds/p/j/<المفتاح>.txt من جزئه ومن القالب _site/hk/t.txt.
دالة التوزيع (slot) واختيار نص البحث (search_text) متطابقتان هنا وفي worker.js.
"""
import collections, gzip, hashlib, html, importlib.util, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLOTS = 4000
E = html.escape
_s = importlib.util.spec_from_file_location("moj_full", ROOT / "tools/moj_full.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)
P = M.P

# موضوع النزاع: كلمات الموضوع في الوقائع والأسباب، ولا يُثبت إلا إذا غلب غيره
TOPICS = [
    ("توريد وبيع بضائع", r"توريد|(?<![ء-ي])بضاع|بضائع|فواتير|مبيعات|(?<![ء-ي])(?:ت|ي|ا)?بيع(?![ء-ي])|(?<![ء-ي])(?:ال)?(?:بيع|مبيع|شراء|ثمن)(?![ء-ي])"), ("مقاولة وإنشاء", r"مقاول|مقاولات|تنفيذ (?:ال)?(?:اعمال|مشروع)|مستخلص|تشطيب|انشاء مبني"),
    ("إيجار", r"ايجار|استيجار|تاجير|المستاجر|الموجر|الماجور"), ("شراكة وشركات", r"الشركاء|(?<![ء-ي])شراكه|عقد التاسيس|الجمعيه العامه|الحصص|تصفيه الشركه|(?<![ء-ي])مضاربه|راس المال"),
    ("نقل وشحن", r"(?<![ء-ي])(?:ال)?نقل (?:ال)?(?:بضاع|بري|بحري|جوي|مواد)|(?<![ء-ي])(?:ال)?شحن|الناقل|بوليصه الشحن"), ("تأمين", r"شركه (?:ال)?تامين|وثيقه (?:ال)?تامين|المومن له|عقد (?:ال)?تامين"),
    ("وساطة وعمولة وتسويق", r"عموله|(?<![ء-ي])(?:ال)?سعي(?![ء-ي])|وساطه|تسويق|سمسره"), ("قرض وتمويل وضمان", r"(?<![ء-ي])(?:ال)?قرض(?![ء-ي])|تمويل|(?<![ء-ي])كفاله|(?<![ء-ي])كفيل|سند لامر"),
    ("خدمات مهنية وتقنية", r"خدمات استشاريه|استشارات|تصميم (?:ال)?(?:موقع|تطبيق)|برمج|تطبيق الكتروني|اتعاب (?:ال)?محاما|تدقيق|محاسبيه"),
    ("تشغيل وصيانة وعمالة", r"تشغيل|صيانه|تاجير عماله|توفير عماله|(?<![ء-ي])اعاره|خدمات عماليه|نظافه|حراسات"), ("إفلاس", r"افتتاح اجراء|(?<![ء-ي])افلاس|اعاده التنظيم المالي|امين الافلاس|التصفيه الاداريه"),
    ("تحكيم", r"حكم التحكيم|هييه التحكيم|(?<![ء-ي])المحكم(?:ين|ون)?(?![ء-ي])|شرط التحكيم"), ("امتياز تجاري", r"امتياز تجاري|عقد (?:ال)?امتياز|الفرنشايز|مانح الامتياز"),
    ("ملكية فكرية وعلامات", r"علامه تجاريه|العلامه التجاريه|حقوق المولف|براءه اختراع"), ("منافسة وأسرار تجارية", r"منافسه غير مشروعه|عدم المنافسه|الاسرار التجاريه"),
]
_T = [(k, re.compile(p)) for k, p in TOPICS]
_nz = lambda s: re.sub("[أإآ]", "ا", re.sub("[\u064B-\u0652\u0640]", "", s)).replace("ة", "ه").replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")


def topic(t):
    t = _nz(t[:9000])
    c = sorted(((len(p.findall(t)), k) for k, p in _T), reverse=True)
    return c[0][1] if c[0][0] >= 3 and c[0][0] >= 1.5 * c[1][0] else ""


def slot(k):
    h = 0
    for ch in k:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % SLOTS


def parts(t):
    s = [[k, t[a:b].strip(" :.\n")] if k == "f" else [k, t[a:b].strip()] for k, a, b in M.sections(t)]
    return [x for x in s if x[1]]


def search_text(r):
    """ما يُفهرس ويُطابق في البحث: الأسباب والمنطوق وحكم الاستئناف، لا الوقائع وأقوال الخصوم."""
    s = [x[1] for x in r["s"] if x[0] in "sj"] or [x[1] for x in r["s"]]
    return "\n".join(s + ([x[1] for x in r["a"]["s"]] if r.get("a") else []))


hd = lambda h: P.hdate(h) if h else ""


def name(r):
    o = r["o"] or "محكمة غير مسماة في المصدر"
    return ("قرار " if "العليا" in o else "حكم ") + o + (f" ب{r['y']}" if r["y"] and r["y"] not in o else "")


_C = None


def load():
    """الأحكام بلا المكرر، ومعها المفتاح k والموضوع p والأجزاء s، الأحدث أولًا."""
    global _C
    if _C is not None:
        return _C
    seen, by = set(), collections.defaultdict(list)
    for r in M.load():
        x = hashlib.md5((r["t"] + "|" + (r["a"]["t"] if r.get("a") else "")).encode()).digest()
        if x in seen or not r["t"].strip():
            continue
        seen.add(x)
        by[r["n"] if re.fullmatch(r"\d{4,14}", r["n"]) else ""].append(r)
    out = []
    for n, v in by.items():
        v.sort(key=lambda r: (r["d"], r["id"]))
        for i, r in enumerate(v):
            m = hashlib.md5(r["id"].encode()).hexdigest()
            r["k"] = n if n and not i else (f"{n}-{m[:5]}" if n else "m" + m[:10])
            r["p"] = topic(r["t"])
            r["s"] = parts(r["t"])
            if r.get("a"):
                r["a"]["s"] = parts(r["a"]["t"])
            out.append(r)
    out.sort(key=lambda r: (r["d"], r["k"]), reverse=True)
    _C = out
    return out


def excerpt(r, c):
    t = r["a"]["t"] if c[3] == "a" else r["t"]
    return P.clean(t[c[4]:c[5]]).strip(" ،.؛")


def precs(old):
    """يضم الأحكام الكاملة إلى السوابق تحت المواد: {الملف: {المادة: [(الحكم، الموضع)]}}. المحفوظ سابقًا يبقى إن لم يرد في الكاملة."""
    D = load()
    if not D:
        return old
    alias = {}
    for v in json.loads((ROOT / "content/precedents/laws.json").read_text(encoding="utf-8")).values():
        if isinstance(v, dict):
            alias[v["slugs"][0]] = v["slugs"][1:]
    new, key = collections.defaultdict(lambda: collections.defaultdict(list)), {r["id"]: r["k"] for r in D}
    for r in D:
        if not r["c"]:
            continue
        op = P.clean(M.ruling(r["t"]))
        op = P.scrub_op(op if len(op) <= 240 else op[:240].rsplit(" ", 1)[0] + "…")
        it = {"no": r["n"], "id": r["id"], "k": r["k"], "date": r["d"], "court": r["o"], "city": r["y"], "level": "appeal" if r.get("a") else "first-final", "op": op, "cites": {}}
        if r.get("a"):
            it["appeal"] = {"no": r["a"]["n"], "hd": r["a"]["d"], "court": r["a"]["o"], "city": r["a"]["y"], "r": r["a"]["r"]}
        for c in r["c"]:
            x = {"ex": P.scrub_ex(P.trim(excerpt(r, c), c[1])), "via": c[2], "part": c[3]}
            it["cites"][str(c[1])] = x
            new[c[0]][c[1]].append((it, x))
    out = dict(old)
    for slug, by in new.items():
        mix = {n: list(v) for n, v in by.items()}
        for n, v in old.get(slug, {}).items():
            have = {i["id"] for i, _ in mix.get(n, [])}
            for it, c in v:
                if it["id"] in key:
                    it["k"] = key[it["id"]]
                if it["id"] not in have:
                    mix.setdefault(n, []).append((it, c))
        for v in mix.values():
            v.sort(key=lambda ic: ic[0].get("date") or "", reverse=True)
            v.sort(key=lambda ic: "العليا" not in (ic[0].get("court") or ""))
        for s in [slug] + alias.get(slug, []):
            out[s] = mix
    return out


def similar(D):
    """خمسة أحكام لكل حكم: أكثرها اشتراكًا معه في مواد قليلة الورود، ثم في الموضوع."""
    inv = collections.defaultdict(list)
    for i, r in enumerate(D):
        for c in r["c"]:
            inv[(c[0], c[1])].append(i)
    pos = [dict() for _ in D]
    for k, v in inv.items():
        for j, i in enumerate(v):
            pos[i][k] = j
    out = []
    for i, r in enumerate(D):
        sc = collections.Counter()
        for k, j in pos[i].items():
            v = inv[k]
            w = 1 / len(v) ** .5
            for x in v[max(0, j - 25):j + 26]:
                if x != i:
                    sc[x] += w
        for x in sc:
            if r["p"] and D[x]["p"] == r["p"]:
                sc[x] *= 1.6
        out.append([x for x, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:5]])
    return out


def build(B):
    D = load()
    if not D:
        return
    out, CH = B["out"], B["checked"]
    L = {d["meta"]["slug"]: B["law_title"](d["meta"]["titleAr"]) for d in B["laws"]}
    slugs = sorted({c[0] for r in D for c in r["c"] if c[0] in L}, key=lambda s: L[s])
    li = {s: i for i, s in enumerate(slugs)}
    sim = similar(D)
    # ---------- الأجزاء ----------
    sh = collections.defaultdict(dict)
    for i, r in enumerate(D):
        x = {"n": r["n"], "d": r["d"], "o": r["o"], "y": r["y"], "p": r["p"], "r": r["r"], "s": r["s"], "id": r["id"], "m": r["m"],
             "c": [[li[c[0]], c[1], c[2], c[3], P.scrub_ex(P.trim(excerpt(r, c), c[1]))] for c in r["c"] if c[0] in li],
             "z": [[D[j]["k"], name(D[j]), D[j]["n"], D[j]["d"], D[j]["p"]] for j in sim[i]]}
        if r.get("a"):
            x["a"] = {k: r["a"][k] for k in "ndoyrs"}
        sh[slot(r["k"])][r["k"]] = x
    hk = out / "hk"
    hk.mkdir(parents=True, exist_ok=True)
    for k, v in sh.items():
        (hk / f"{k}.json.gz").write_bytes(gzip.compress(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    # ---------- القالب ----------
    cr, crld = B["crumbs"]([("الرئيسية", "/"), ("أحكام المحاكم", "/hukm/"), ("HKNUM", None)])
    body = f"""{cr}<article class="order"><h1>HKTITLE</h1>
<p class="lead">HKLEAD</p><div class="dmeta">HKMETA</div>
HKBODY
<p class="note"><b>المصدر:</b> <a href="HKSRC" rel="noopener nofollow" target="_blank">البوابة القانونية، وزارة العدل</a>، ضمن الأحكام التي تنشرها للعموم. نُقل النص في {B['ardate'](CH)} كما نشرته الوزارة، وقُسمت فقراته للقراءة، وحُجب ما بقي فيه من أسماء الأفراد وأرقام هوياتهم وتواقيع القضاة، ولم يُغيَّر فيه غير ذلك. وموضوع النزاع والنتيجة والمواد المستند إليها مستخرجة آليًا من النص، والعبرة بأصل الحكم.</p>
<p><a href="/contact" rel="nofollow">أبلغ عن خطأ في هذا الحكم أو اطلب حجب بيان فيه</a> · <a href="/hukm/">كل أحكام المحاكم ←</a></p></article>"""
    (hk / "t.txt").write_text(B["page"]("/hukm/HKKEY", "HKPT", body, "HKDESC", jsonld=[crld], og_type="article"), encoding="utf-8")
    (hk / "l.json").write_text(json.dumps([[L[s], B["enc"](f"/saudi-laws/{s}")] for s in slugs], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # ---------- الفهرس بالتصفية ----------
    lists = {k: [] for k in "oyrap"}
    ix = {k: {} for k in lists}

    def g(k, v):
        if v not in ix[k]:
            ix[k][v] = len(lists[k])
            lists[k].append(v)
        return ix[k][v]
    for k in lists:
        g(k, "")
    rows = [[r["k"], int(r["d"].replace("-", "") or 0), g("o", r["o"]), g("y", r["y"]), g("r", r["r"]), g("a", r["a"]["r"] or "نتيجته غير مقروءة آليًا") if r.get("a") else 0, g("p", r["p"])] for r in D]
    hx = out / "hukm"
    (hx / "c").mkdir(parents=True, exist_ok=True)
    (hx / "index.json").write_text(json.dumps(dict(lists, d=[list(c) for c in zip(*rows)]), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    arts = [collections.defaultdict(list) for _ in slugs]
    for i, r in enumerate(D):
        for c in r["c"]:
            if c[0] in li:
                arts[li[c[0]]][c[1]].append(i)
    for i, a in enumerate(arts):
        (hx / "c" / f"{i}.json").write_text(json.dumps({n: [v[0]] + [y - x for x, y in zip(v, v[1:])] for n, v in sorted(a.items())}, separators=(",", ":")), encoding="utf-8")
    nlaw = [len({x for v in a.values() for x in v}) for a in arts]
    cnt = lambda f: collections.Counter(filter(None, map(f, D)))
    opt = lambda c: "".join(f'<option value="{E(k)}">{E(k)} ({v:,})</option>' for k, v in sorted(c.items(), key=lambda x: (-x[1], x[0])))
    years = sorted({r["d"][:4] for r in D if r["d"]}, reverse=True)
    top = cnt(lambda r: r["p"])
    first = "".join(f'<li><a href="/hukm/{r["k"]}"><b>{E(name(r))}{" في " + E(r["p"]) if r["p"] else ""}</b></a><span class="om">{E(" · ".join(filter(None, ["رقم " + r["n"] if r["n"] else "", hd(r["d"]), r["r"], ("الاستئناف: " + r["a"]["r"]) if r.get("a") and r["a"]["r"] else ""])))}</span></li>' for r in D[:40])
    toparts = sorted(((len(v), s, n) for s, a in zip(slugs, arts) for n, v in a.items()), reverse=True)[:12]
    ta = "".join(f'<li><a href="/hukm/?law={li[s]}&amp;art={n}">المادة ({n}) من {E(L[s])}</a><span class="om">{k:,} حكمًا</span></li>' for k, s, n in toparts)
    cr, crld = B["crumbs"]([("الرئيسية", "/"), ("أحكام المحاكم", None)])
    nap = sum(1 for r in D if r.get("a"))
    body = f"""{cr}<h1>أحكام المحاكم بنصوصها الكاملة</h1>
<p class="lead">{len(D):,} حكمًا من {years[-1]}هـ إلى {years[0]}هـ، بوقائعها وأسبابها ومنطوقها، ومعها {nap:,} حكم استئناف بنتيجته، ومواد الأنظمة التي استند إليها كل حكم.</p>
<form class="libbar" role="search" action="/search"><input name="q" type="search" placeholder="ابحث داخل نصوص الأحكام، مثال: فسخ عقد التوريد" aria-label="بحث داخل نصوص الأحكام"><button class="btn" type="submit">بحث في النصوص</button></form>
<div class="ofilt" role="search"><div class="orow">
<label>النظام الذي استند إليه الحكم<select id="hl"><option value="">كل الأنظمة</option>{"".join(f'<option value="{li[s]}" data-s="{E(s)}">{E(L[s])} ({k:,})</option>' for k, s in sorted(zip(nlaw, slugs), key=lambda x: (-x[0], x[1])))}</select></label>
<label>رقم المادة<input id="ha" inputmode="numeric" placeholder="اختر النظام أولًا" disabled></label>
<label>موضوع النزاع<select id="hp"><option value="">كل الموضوعات</option>{opt(top)}</select></label>
<label>نتيجة الدعوى<select id="hr"><option value="">كل النتائج</option>{opt(cnt(lambda r: r["r"]))}</select></label>
<label>نتيجة الاستئناف<select id="hs"><option value="">الكل</option><option value="*">صدر فيها استئناف ({nap:,})</option>{opt(cnt(lambda r: r["a"]["r"] if r.get("a") else ""))}</select></label>
<label>المحكمة<select id="ho"><option value="">كل المحاكم</option>{opt(cnt(lambda r: r["o"]))}</select></label>
<label>المدينة<select id="hy"><option value="">كل المدن</option>{opt(cnt(lambda r: r["y"]))}</select></label>
<label>السنة (هجري)<select id="hh"><option value="">كل السنوات</option>{"".join(f'<option value="{y}">{y}هـ</option>' for y in years)}</select></label>
<label>رقم الحكم<input id="hn" inputmode="numeric" placeholder="مثال: {D[0]['n']}"></label>
</div><p id="hc" class="meta" aria-live="polite"></p><p id="hd" class="meta"></p></div>
<ol id="hx" class="olist">{first}</ol>
<p><button type="button" id="hm" class="btn" hidden>عرض المزيد</button></p>
<h2>أكثر المواد ورودًا في أسباب الأحكام</h2><ol class="olist">{ta}</ol>
<p class="note">المصدر: <a href="{P.SRC_URL}" rel="noopener nofollow" target="_blank">البوابة القانونية، وزارة العدل</a>. موضوع النزاع والنتيجة والمواد مستخرجة آليًا من نص الحكم، ويُترك ما لم يُقرأ بيقين. والأعداد للأحكام المنشورة هنا وحدها، لا لكل ما أصدرته المحاكم. والحكم يطبّق النظام على وقائع دعواه، ولا يلزم قاضيًا في غيرها. وأحكام 1434هـ و1435هـ في <a href="/ahkam/">قسم المجموعات القضائية</a>.</p>
<script src="/static/hukm.js?v={B['ver']}" defer></script>"""
    B["write"]("/hukm/", B["page"]("/hukm/", "أحكام المحاكم السعودية بنصوصها الكاملة", body,
               f"نصوص {len(D):,} حكم من المحاكم السعودية بوقائعها وأسبابها ومنطوقها ونتيجة استئنافها، مع التصفية بالنظام والمادة وموضوع النزاع والنتيجة والمدينة والسنة.", jsonld=[crld]), CH)
    # ---------- خرائط الموقع للأحكام: 45,000 رابط في الملف (الحد 50,000) ----------
    maps = []
    for i in range(0, len(D), 45000):
        fn = f"sitemap-hukm-{i // 45000 + 1}.xml"
        (out / fn).write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                              "\n".join(f"<url><loc>{B['site']}/hukm/{r['k']}</loc><lastmod>{CH}</lastmod></url>" for r in D[i:i + 45000]) + "\n</urlset>\n", encoding="utf-8")
        maps.append(fn)
    print(f"hukm: {len(D)} حكمًا في {len(sh)} جزءًا، و{len(slugs)} نظامًا")
    return maps
