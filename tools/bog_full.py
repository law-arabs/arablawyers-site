#!/usr/bin/env python3
"""نصوص أحكام ديوان المظالم الكاملة: من ملفات المدونات القضائية الرسمية إلى content/bog-text/<المجموعة>.json.xz.
  python3 tools/bog_full.py import <مجلد فيه رقم الملف.pdf>   (الرقم موضع الملف في items بـcontent/bog-ahkam.json.xz)
  python3 tools/bog_full.py stats

القراءة في tools/bog_text.py. ولا يُحفظ نص فيه حرف غير مقروء، ولا نص لا يطابق العنوان الرسمي للحكم، فيبقى له رابط الديوان وحده.
السجل (مفتاحه key(مسار الملف)): {m [[البيان، القيمة]]، t عناوين الحكم كما في الملف، s [[النوع، [الفقرات]]]، q عدد الآيات التي أُثبت نصها من المصحف}
النوع: b ملخص، l المستند، p أحكام مرتبطة، f الوقائع، s الأسباب، j المنطوق، a حكم التدقيق أو الاستئناف، n النص متصلًا.
"""
import collections, difflib, gzip, hashlib, html, importlib.util, json, lzma, multiprocessing, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content" / "bog-text"
QURAN = ROOT / "content" / "quran.json.xz"


def _mod(n):
    s = importlib.util.spec_from_file_location(n, ROOT / f"tools/{n}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


SKIP = {"english", "intellectual-property", "A1402-1436"}  # إنجليزية، وصور ممسوحة، وأبواب سوابق لا أحكام
key = lambda p: hashlib.md5(p.encode()).hexdigest()[:10]
_D = re.compile("[\u064b-\u0652\u0670\u0640\u06d6-\u06ed]")
norm = lambda s: re.sub("[^ء-ي]", "", re.sub("[إأآٱا]", "ا", _D.sub("", s)).replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي").replace("ء", ""))
skel = lambda s: re.sub("[اوي]", "", norm(s))  # الرسم العثماني يخالف الإملائي في هذه الحروف


def items():
    return json.loads(lzma.decompress((ROOT / "content/bog-ahkam.json.xz").read_bytes()))["items"]


# ---------- الآيات ----------
_Q = None


def _quran():
    """(هيكل المصحف متصلًا، موضع كل حرف منه: كلمته، الكلمات)"""
    global _Q
    if _Q is None:
        W, S, at = [], [], []
        for c, a, t in json.loads(lzma.decompress(QURAN.read_bytes())):
            for w in t.split():
                k = skel(w)
                if k:
                    S.append(k)
                    at += [len(W)] * len(k)
                W.append((w, c, a))
        _Q = "".join(S), at, W
    return _Q


def verse(t):
    """نص الآية من المصحف إذا طابق هيكلُها هيكلَه بلا لبس، وإلا None."""
    k = skel(t)
    if len(k) < 5:
        return None
    S, at, W = _quran()
    i = S.find(k)
    if i < 0:
        return None
    def words(i):
        a, b = at[i], at[i + len(k) - 1]
        best = None
        for p in range(a, max(a - 4, -1), -1):  # كلمات بلا هيكل (يا، أو، ما كان كله حروف علة) على الطرفين
            if p < a and skel(W[p][0]):
                break
            for q in range(b, min(b + 3, len(W))):
                if q > b and skel(W[q][0]):
                    break
                x = " ".join(w for w, _, _ in W[p:q + 1])
                r = difflib.SequenceMatcher(None, _na(x), _na(t), False).ratio()
                if best is None or r > best[0]:
                    best = r, x
        return best
    r, x = words(i)
    if skel(x) != k or r < .94:  # بداية أو نهاية في وسط كلمة، أو لفظ يخالف المصحف
        return None
    j = S.find(k, i + 1)
    while j >= 0:  # موضع آخر بلفظ مختلف: لبس
        r2, y = words(j)
        if skel(y) == k and norm(y) != norm(x):
            if r2 == r:
                return None
            if r2 > r:
                r, x = r2, y
        j = S.find(k, j + 1)
    return re.sub("[\u06de\u06e9]", "", x).strip()


_na = lambda s: re.sub("ا", "", norm(s))
NOV = "﴿نص الآية في الملف الرسمي﴾"


def verses(t):
    n = [0, 0]

    t = re.sub("(?<![ء-ي\u064b-\u0652])[\u064b-\u0652]+", "", t)  # حركات خط المصحف المنفردة
    t = re.sub(" {2,}", " ", t)

    def f(m):
        v = verse(m[1])
        n[0 if v else 1] += 1
        return f"﴿{v}﴾" if v else NOV
    t = re.sub(r"﴿([^﴾﴿]{0,1500})﴾", f, t)
    t = re.sub(r"((?:^|[.:]\s+))([^.:﴾﴿\n]{5,500})﴾", lambda m: m[1] + f((0, m[2])), t, flags=re.M)  # سقط قوسها الأول
    t = re.sub(r"﴿([^﴾﴿\n]*)$", f, t, flags=re.M)
    return t, n


# ---------- الأقسام ----------
HEAD = re.compile(r"^((?=.{0,50}(?:رقم|تاريخ|القضي|لسنة))\D{4,60}?)\s*:?\s*(\d.*)$")
CITE = re.compile(r"^[(\s\d.\-–]*(?:ال)?(?:مادة|مواد|مادتان|مادتين|فقرة|فقرتان|بند|بندان|نظام|لائحة|أمر|مرسوم|قرار|قاعدة|قواعد|تعميم|مبدأ|بيان|اتفاقية|تعليمات|ضوابط|دليل|حديث|قوله|قول|برقية|خطاب|سلطة|توجيه|تنظيم)(?![ء-ي])")
FACT = re.compile(r"تتلخص|تتحصل|تتحصَّل|وقائع|حاصل|باستدعاء|بلائحة|بصحيفة|لائحة|قرار اتهام|أقام|تقدم")
START = re.compile(r"تتلخص|تتحصل|حاصل وقائع|وقائع (?:هذه )?(?:ال)?(?:قضية|دعوى)|باستدعاء|بصحيفة|لائحة دعوى|لائحة الادعاء|قرار اتهام|سبق وأن أقيمت|تقدم .{0,40}(?:ديوان|محكمة)")
SAID = re.compile(r"(?:(?:و|ف)?(?:ل(?:ذلك|هذه الأسباب|هذا|ذا|كل ما تقدم)|بناء على ذلك)[^.؛:]{0,40}?)?(?:حكمت|قررت) (?:الدائرة|المحكمة|الهيئة)|(?:لهذا|لذلك) (?:حكمت|قررت)|وبه تقضي")
WHY = re.compile(r"^(?:و|ف)?(?:من )?(?:حيث|لما|بما|بعد سماع|بعد الاطلاع|بعد دراسة|تأسيس|بناء)")
RULE = re.compile(r"حكم(?:ت|نا)|قرر(?:ت|نا)|لذلك|ولكل ما|فلهذه|لهذه الأسباب|أولاً|أولا|من أجل|وبالله|والله")


def struct(b):
    """أقسام الصفحات ← (البيانات، العناوين، الأقسام)."""
    b = [[[t.strip(), x] for t, x in s if t.strip()] for s in b]
    b = [s for s in b if s]
    meta = []
    while b and b[0]:
        m = HEAD.match(b[0][0][0])
        if not m and (meta or not any(HEAD.match(t) for t, _ in b[0])):
            break
        if m:
            meta.append([re.sub(r"\s+", " ", _D.sub("", m[1])).strip(), re.sub(r"(?<=\d)\s+هـ", "هـ", m[2]).strip(" .")])
        b[0].pop(0)
        if not b[0]:
            b.pop(0)
            if len(meta) >= 2:
                break
    if len(meta) < 2 or not b:
        return None
    title = []
    while b[0] and b[0][0][1]:
        title.append(b[0].pop(0)[0])
    if not b[0]:
        b.pop(0)
    out, tail = [], []
    # حكم التدقيق أو الاستئناف: آخر قسم عريض أوله
    while len(b) > 1 and b[-1][0][1] and not (b[-2][-1][1] is False and len(b) <= 2):
        tail = b.pop() + tail if not tail else b.pop() + tail
    if not b or not title:
        return None
    T = lambda s: [t for t, _ in s]
    r = b.pop()  # الأسباب والمنطوق
    i = next((i for i, (t, x) in enumerate(r) if x and RULE.search(_D.sub("", t))), None)
    pre = []
    while b and len(b) > 1 or (b and not FACT.search(_D.sub("", b[0][0][0][:260])) and (CITE.match(b[0][0][0]) or sum(len(t) for t, _ in b[0]) < 900)):
        s = b[0]
        c = sum(bool(CITE.match(_D.sub("", t))) for t, _ in s)
        if len(b) > 1 and sum(len(t) for t, _ in s) > 2500 and c < len(s) / 2:
            break
        pre.append(["l" if c >= len(s) / 2 or (len(s) > 3 and re.match("قول", s[0][0])) else "b", T(s)])
        b.pop(0)
        if not b:
            break
    # ما لم يفصله شريط العنوان: المستند في أول الفقرات، ثم الوقائع
    f0, z = [], []
    for k, ps in pre:
        if f0:
            f0 += ps
            continue
        n = 0
        while n < len(ps) and CITE.match(_D.sub("", ps[n])) and len(ps[n]) < 700:
            n += 1
        g = next((j for j, p in enumerate(ps) if j >= n and START.search(_D.sub("", p[:160]))), None)
        if g is not None and (g or z):
            head, f0 = ps[:g], ps[g:]
            if head:
                z.append(["l" if n >= len(head) / 2 else "b", head])
        else:
            z.append([k, ps])
    fx = f0 + [t for s in b for t in T(s)]
    rt = T(r)
    if not fx and START.search(_D.sub("", rt[0][:160])):  # الوقائع والأسباب في قسم واحد
        g = next((j for j, t in enumerate(rt[:len(rt) if i is None else i]) if j and WHY.match(_D.sub("", t))), None)
        if g:
            fx, r = rt[:g], r[g:]
            i = None if i is None else i - g
    out = [["p" if k == "b" and re.match(r"(?:ال)?حكم(?: التدقيق| الاستئناف)? رقم", ps[0]) else k, ps] for k, ps in z]
    if fx:
        out.append(["f", fx])
    b = fx
    rt = T(r)
    a, z = (rt, []) if i is None else (rt[:i], rt[i:])
    if a and z and not re.search(r"[.:؟!»)؛،…\-]$|\d$|هـ$", a[-1]) or not z:  # المنطوق يبدأ في وسط الفقرة
        x = a + z
        g = next((j for j in range(len(x) - 1, -1, -1) if SAID.search(x[j])), None)
        if z:
            x = a[:-1] + [a[-1] + " " + z[0]] + z[1:]
            g = len(a) - 1 if SAID.search(x[len(a) - 1]) else None
        if g is None:
            a, z = x, []
        else:
            p = list(SAID.finditer(x[g]))[-1].start()
            a, z = x[:g] + ([x[g][:p].strip()] if x[g][:p].strip() else []), [x[g][p:]] + x[g + 1:]
    if a:
        out.append(["s" if b else "n", a])
    if z:
        out.append(["j", z])
    if tail:
        out.append(["a", T(tail)])
    return meta, title, out


_M = None


def record(pdf, it):
    """(السجل، السبب إن لم يصلح)."""
    global _M
    if _M is None:
        _M = _mod("bog_text"), _mod("moj_full")
    B, F = _M
    P = B.read(pdf)
    full = " ".join(l[0] for p in P for l in p["l"])
    if len(norm(full)) < 500:
        return None, "صور"
    ws = [w for w in map(norm, re.split(r"[\s\-–_،.()]+", it["t"])) if len(w) > 3]
    hit = sum(w in norm(full) for w in ws) / max(1, len(ws))
    if hit < .6:
        return None, f"لا يطابق العنوان {hit:.2f}"
    x = struct(B.blocks(P))
    if not x:
        return None, "بنية"
    meta, title, S = x
    n, q, bad, out = 0, 0, 0, []
    for k, ps in S:
        t, (a, z) = verses("\n".join(ps))
        q += a
        bad += z
        if k in "fsna":
            t, c = F.mask(t)
            n += c
        out.append([k, [p.strip() for p in t.split("\n") if p.strip()]])
    r = {"m": meta, "t": title, "s": out}
    s = json.dumps(r, ensure_ascii=False)
    if "\ufffd" in s or re.search("[\ue000-\uf8ff\ufb50-\ufd3d\ufe70-\ufefc]", s):
        return None, "حرف غير مقروء"
    if q or bad:
        r["q"] = [q, bad]
    if n:
        r["x"] = n
    return r, ""


def _one(a):
    try:
        return a[0], *record(a[1], a[2])
    except Exception as e:
        return a[0], None, "خطأ " + repr(e)[:120]


def imp(d):
    I = items()
    fs = [(int(f.stem), str(f), I[int(f.stem)]) for f in sorted(Path(d).glob("*.pdf"), key=lambda f: int(f.stem))]
    fs = [f for f in fs if f[2]["c"] not in SKIP]
    new, why = collections.defaultdict(dict), collections.defaultdict(list)
    with multiprocessing.Pool(4) as p:
        for i, r, w in p.imap_unordered(_one, fs, 8):
            if r:
                new[I[i]["c"]][key(I[i]["p"])] = r
            else:
                why[re.sub(r" [\d.]+$", "", w)].append(i)
    DIR.mkdir(exist_ok=True)
    for c, v in new.items():
        f = DIR / f"{c}.json.xz"
        old = json.loads(lzma.decompress(f.read_bytes())) if f.exists() else {}
        old.update(v)
        f.write_bytes(lzma.compress(json.dumps(dict(sorted(old.items())), ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    print({c: len(v) for c, v in new.items()}, sum(map(len, new.values())))
    print({k: (len(v), v[:12]) for k, v in why.items()})


_L = None


def load():
    """{المفتاح: السجل ومعه i بيانات الفهرس}، مرتبة كالفهرس."""
    global _L
    if _L is not None:
        return _L
    R = {}
    for f in sorted(DIR.glob("*.json.xz")):
        R.update(json.loads(lzma.decompress(f.read_bytes())))
    out = {}
    for it in items():
        k = key(it["p"])
        if k in R:
            out[k] = dict(R[k], i=it)
    _L = out
    return out


# ---------- الموقع ----------
SLOTS = 600  # كما في cloudflare/bog.js


def slot(k):
    h = 0
    for ch in k:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % SLOTS


def search_text(r):
    """كما في bogText في cloudflare/bog.js: كل الأقسام عدا الوقائع."""
    return "\n".join([r["i"]["t"], *r["t"]] + [p for x in r["s"] if x[0] != "f" for p in x[1]])


def when(r):
    """تاريخ الجلسة yyyy-mm-dd أو فراغ."""
    v = next((b for a, b in r["m"] if a == "تاريخ الجلسة"), "")
    m = re.search(r"(1[34]\d\d)/(\d{1,2})/(\d{1,2})", v) or None
    if m:
        return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}"
    m = re.search(r"(\d{1,2})/(\d{1,2})/(1[34]\d\d)", v)
    return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else ""


def numbers(r):
    """أرقام القضية والأحكام بترتيبيها: كما في الملف، ومعكوسة الجزأين (3263/1/ق)."""
    out = []
    for a, b in r["m"]:
        m = re.match(r"(\d+)/(\d+)(/ق)?", b)
        if m:
            out += [m[0], f"{m[2]}/{m[1]}{m[3] or ''}", max(m[1], m[2], key=lambda x: (len(x), x))]
        elif "رقم" in a and (m := re.match(r"\d+", b)):
            out.append(m[0])
    return list(dict.fromkeys(out))


def cites(r, M):
    """مواد الأنظمة المذكورة في غير الوقائع: [(ملف النظام، المادة)]."""
    t = "\n".join(p for x in r["s"] if x[0] in "lsna" for p in x[1])
    return sorted({(c[0], c[1]) for c in M.cites(t, 0, when(r) or "1400-01-01", "f")})


def build(B):
    """أجزاء الأحكام والقالب وخريطة الموقع. group: موضع الملف ← صفحة مجلده، col: رمز المجموعة ← اسمها."""
    R = load()
    if not R:
        return []
    out, M, L, E = B["out"], B["moj"], B["laws"], html.escape
    sh = collections.defaultdict(dict)
    for k, r in R.items():
        i = r["i"]
        x = {"m": r["m"], "t": r["t"], "s": r["s"], "c": [[L[s][0], L[s][1], n] for s, n in cites(r, M) if s in L],
             "i": {"t": i["t"], "c": B["col"](i["c"]), "b": i["b"], "v": i["v"], "s": i["s"], "p": B["url"](i["p"]), "g": B["group"](i)}}
        x.update({a: r[a] for a in "qx" if a in r})
        sh[slot(k)][k] = x
    bk = out / "bk"
    bk.mkdir(parents=True, exist_ok=True)
    for k, v in sh.items():
        (bk / f"{k}.json.gz").write_bytes(gzip.compress(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    cr, crld = B["crumbs"]([("الرئيسية", "/"), ("أحكام ديوان المظالم", "/bog-ahkam/"), ("BGNUM", None)])
    body = f"""{cr}<article class="order"><h1>BGTITLE</h1>
<p class="lead">BGLEAD</p><div class="dmeta">BGMETA</div>
BGBODY
<p class="note"><b>المصدر:</b> <a href="BGSRC" rel="noopener" target="_blank">المدونات القضائية، ديوان المظالم</a>. استُخرج النص آليًا من الملف الرسمي، وعناوين الأقسام للتيسير، والعبرة بالملف الرسمي. وقد تكون الأنظمة التي طبقها الحكم عُدلت أو أُلغيت، فيُراجع الساري منها. وهذا الموقع مستقل عن ديوان المظالم.</p>
<p><a href="/contact" rel="nofollow">أبلغ عن خطأ في هذا الحكم أو اطلب حجب بيان فيه</a> · <a href="BGGRP">بقية أحكام المجموعة</a> · <a href="/bog-ahkam/">كل أحكام ديوان المظالم ←</a></p></article>
<script src="/static/hukm-page.js?v={B['ver']}" defer></script>"""
    (bk / "t.txt").write_text(B["page"]("/bog/BGKEY", "BGPT", body, "BGDESC", jsonld=[crld], og_type="article"), encoding="utf-8")
    (out / "sitemap-bog.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                                         "\n".join(f"<url><loc>{B['site']}/bog/{k}</loc></url>" for k in R) + "\n</urlset>\n", encoding="utf-8")
    print(f"bog: {len(R)} حكمًا بنصه في {len(sh)} جزءًا")
    return ["sitemap-bog.xml"]


if __name__ == "__main__":
    if sys.argv[1] == "import":
        imp(sys.argv[2])
    else:
        R = load()
        print(len(R), collections.Counter("".join(s[0] for s in r["s"]) for r in R.values()).most_common(20))
