#!/usr/bin/env python3
"""نصوص أحكام ديوان المظالم الكاملة: من ملفات المدونات القضائية الرسمية إلى content/bog-text/<المجموعة>.json.xz.
  python3 tools/bog_full.py import unicodedata
import <مجلد فيه رقم الملف.pdf>   (الرقم موضع الملف في items بـcontent/bog-ahkam.json.xz)
  python3 tools/bog_full.py volumes <مجلد فيه المجلدات الكاملة وmap.json {اسم الملف: مساره في موقع الديوان}>
  python3 tools/bog_full.py stats

القراءة في tools/bog_text.py. ولا يُحفظ نص فيه حرف غير مقروء، ولا نص لا يطابق العنوان الرسمي للحكم، فيبقى له رابط الديوان وحده.
السجل (مفتاحه key(مسار الملف)): {m [[البيان، القيمة]]، t عناوين الحكم كما في الملف، s [[النوع، [الفقرات]]]، q عدد الآيات التي أُثبت نصها من المصحف}
النوع: b ملخص، l المستند، p أحكام مرتبطة، f الوقائع، s الأسباب، j المنطوق، a حكم التدقيق أو الاستئناف، n النص متصلًا.
"""
import collections, difflib, gzip, hashlib, html, importlib.util, json, lzma, multiprocessing, re, sys, unicodedata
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
    # كلمات بخط المصحف لا تُقرأ، بأقواسها أو بلا أقواس
    t = re.sub(r"\s*\u02da[^\u02da\u02dd]{4,1500}\u02dd\s*", " " + NOV + " ", t)  # آية بخط لا تُقرأ رموزه، بين قوسيها
    t = re.sub(r"\s*[﴿\u02da\u02c6\ufd3f\ufb8b]?\s*¤(?:[^\S\n]*¤)+\s*[﴾\u02dd\u02c7\ufd3e\ufb8a]?", " " + NOV, t)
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
        if not m and meta and len(b[0][0][0]) < 60 and re.match(r"(?:لعام\s*1[34]\d\d|\d+/\d+).{0,45}$", b[0][0][0]):  # تتمة البيان في سطر تالٍ
            meta[-1][1] += " " + re.sub(r"(?<=\d)\s+هـ", "هـ", b[0].pop(0)[0]).strip(" .")
            if not b[0]:
                b.pop(0)
            continue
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
    return finish(B, F, P)


_PV = re.compile(r"^[(\d\s.\-–]*(?:حكم رقم\s*)?\(?\d+/[^/\s]+/|^\d* ?حكم رقم")
_LW = re.compile(r"^[(\s\d.\-–]*(?:ال)?(?:مادة|ماداتان|مادتان|مواد|نظام|لائحة|أمر|أمران|مرسوم|قرار|قرارات|تعميم|آلية|قول الله|قوله|قواعد|قاعدة|ضوابط)(?![ء-ي])")


def twob(S):
    """قسمان باسم «ملخص الحكم»: أحدهما أحكام مرتبطة أو مستند الحكم."""
    if sum(k == "b" for k, _ in S) > 1:
        for x in S:
            if x[0] == "b" and sum(len(p) for p in x[1]) < 2500:
                x[0] = next((k for k, r in (("p", _PV), ("l", _LW)) if all(r.match(_D.sub("", p)) for p in x[1])), "b")
    return S


def finish(B, F, P):
    for p in P:  # رمز الصلاة على النبي بخط بلا مقابل نصي (مجموعة 1446)
        for l in p["l"]:
            l[0] = re.sub(r"((?:الرسول|النبي|رسول الله)) \ufffd(?=\s*[:\s])", r"\1 ﷺ", l[0])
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
    r = {"m": meta, "t": title, "s": twob(out)}
    s = json.dumps(r, ensure_ascii=False)
    if "\ufffd" in s or "¤" in s or re.search("[\u02c6-\u02dd√∞≈∑«»][\u00c0-\u02dd]|[\u00c0-\u00ff\u0131-\u02dd√∞≈]{3}|[\u02da\u02dd]", s) or re.search("[\u0671\u06d6-\u06ed]", re.sub("﴿[^﴾]*﴾", "", s)) or re.search("[\ue000-\uf8ff\ufb50-\ufd3d\ufe70-\ufefc]", s):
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
    save(new)
    print({c: len(v) for c, v in new.items()}, sum(map(len, new.values())))
    print({k: (len(v), v[:12]) for k, v in why.items()})


def save(new):
    DIR.mkdir(exist_ok=True)
    for c, v in new.items():
        f = DIR / f"{c}.json.xz"
        old = json.loads(lzma.decompress(f.read_bytes())) if f.exists() else {}
        old.update(v)
        f.write_bytes(lzma.compress(json.dumps(dict(sorted(old.items())), ensure_ascii=False, separators=(",", ":")).encode(), preset=9))


# ---------- المجلدات الكاملة ----------
_MT = re.compile(r"^\s*(?:رقم (?:ال)?(?:قضية|قضيتين|قضايا|حكمين|أحكام|حكم|دعوى|دعويين|اعتراض|استئناف|قرار|طلب)|أرقام|تاريخ (?:ال)?(?:جلسة|حكم))")
_IX = re.compile(r"رقم الصفحة|^\s*(?:ال)?فهرس|^\s*م\s*الأنظمة واللوائح")
ORDV = {w: n for n, w in [(n + 11, w + " عشر") for n, w in enumerate("الحادي الثاني الثالث الرابع الخامس السادس السابع الثامن التاسع".split())] + [(n + 1, w) for n, w in enumerate("الأول الثاني الثالث الرابع الخامس السادس السابع الثامن التاسع العاشر".split())]}  # المركب أولًا


def vol_info(path):
    """(رمز المجموعة، نوع القضاء، رقم الجزء) من مسار المجلد."""
    p = unicodedata.normalize("NFC", path).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")).split("/")
    n = p[-1].replace("الاول", "الأول")
    if p[5].startswith("مجموعة الأحكام"):  # 1432: ملف لكل حكم في مجلد لكل موضوع
        n = f"{p[5]} {p[6]}".replace("الاول", "الأول")
    b = next((v for k, v in {"داري": "الإدارية", "Admin": "الإدارية", "تجاري": "التجارية", "trade": "التجارية", "جزائي": "الجزائية"}.items() if k in n), "")
    m = re.search(r"(?:ج|الجزء|Part_|Volume_)\s*(\d+)\.pdf", n)
    v = int(m[1]) if m else next((k for w, k in ORDV.items() if w in n), 0)
    return p[3], b, v


def single(path):
    return path.split("/")[5].startswith("مجموعة الأحكام")


def split(P):
    """صفحات كل حكم في المجلد: يبدأ بصفحة في أعلاها بيانان على الأقل، ولا تدخل فيه الفهارس ولا الصفحات الفارغة بين الأبواب."""
    st = [n for n, p in enumerate(P) if sum(bool(_MT.match(_D.sub("", l[0]))) for l in p["l"][:9]) >= 2]
    for a, b in zip(st, st[1:] + [len(P)]):
        x = P[a:b]
        e = next((n for n, p in enumerate(x) if not [l for l in p["l"] if "Hacen" not in l[5]] or any(_IX.search(l[0]) for l in p["l"][:3])), len(x))
        rest = [p for p in x[e:] if len(p["l"]) > 4 and not any(_IX.search(l[0]) for l in p["l"][:3])]
        yield a, x[:e], bool(rest) and b != len(P)


def _pages(a):
    f, k, n = a
    o = f.with_name(f"{f.stem}.{k}-{n}.json")
    if not o.exists():
        o.write_text(json.dumps(_mod("bog_text").read(f, k, n), ensure_ascii=False), encoding="utf-8")
    return o


def _vol(a):
    f, n, path = a
    B, F = _mod("bog_text"), _mod("moj_full")
    P = [p for k in range(n) for p in json.loads(f.with_name(f"{f.stem}.{k}-{n}.json").read_text(encoding="utf-8"))]
    for p in P:  # «القضيَّة رقم: …» في مجلدات 1424–1427 = «رقم القضية: …»
        for l in p["l"]:
            if len(l[0]) < 75 and (m := re.match(r"(القضية|الحكم الابتدائي|الحكم|حكم (?:التدقيق|الاستئناف|هيئة التدقيق))\s*رقم\s*:?\s*(\d.*)$", _D.sub("", l[0]))):
                l[0] = f"رقم {m[1]}: " + re.sub(r"(?<=\d)ه$", "هـ", m[2])
    out, bad = [], []
    for at, x, cut in split(P):
        try:
            r, w = (None, "صفحة فارغة في وسطه") if cut else finish(B, F, x)
        except Exception as e:
            r, w = None, "خطأ " + repr(e)[:80]
        if r and not {"s", "n", "f"} & {k for k, _ in r["s"]}:
            r, w = None, "بلا أسباب"
        (out.append((at + 1, r)) if r else bad.append((at + 1, w)))
    return path, out, bad


def align(A, T):
    """مطابقة أحكام المجلد بعناوين فهرسه مع حفظ الترتيب: {موضع الحكم: موضع العنوان}. وعنوان الفهرس اسم ملف قد يكون مبتورًا أو مختصرًا."""
    k = lambda x: re.sub(r"[^ء-ي0-9]", "", _D.sub("", unicodedata.normalize("NFC", x)).replace("ی", "ي").replace("ک", "ك"))
    U = [k((re.split(r"[-–]", x, maxsplit=1) + [""])[1]) for x in T]  # الفهرس قد يزيد الباب قبل العنوان («خدمة مدنية - …»)
    A, T = [k(x) for x in A], [k(x) for x in T]
    W = [[0.0] * len(T) for _ in A]
    for i, a in enumerate(A):
        for j, t, cut in [(j, t, 0) for j, t in enumerate(T)] + [(j, t, .01) for j, t in enumerate(U) if len(t) > 7]:
            if t and a and (a[:6] == t[:6] or t in a):
                m = difflib.SequenceMatcher(None, a[:len(t) + 8], t, False)
                if m.quick_ratio() > .8 and (r := sum(z.size for z in m.get_matching_blocks() if z.size > 2) / min(len(t), len(a))) > .88:
                    W[i][j] = max(W[i][j], r - cut)
    S = [[0.0] * (len(T) + 1) for _ in range(len(A) + 1)]
    for i in range(len(A)):
        for j in range(len(T)):
            S[i + 1][j + 1] = max(S[i][j + 1], S[i + 1][j], S[i][j] + W[i][j] if W[i][j] else 0)
    out, i, j = {}, len(A), len(T)
    while i and j:
        if W[i - 1][j - 1] and abs(S[i][j] - S[i - 1][j - 1] - W[i - 1][j - 1]) < 1e-9:
            i, j = i - 1, j - 1
            out[i] = j
        elif S[i][j] == S[i - 1][j]:
            i -= 1
        else:
            j -= 1
    used = set(out.values())
    for r, i, j in sorted(((W[i][j], i, j) for i in range(len(A)) for j in range(len(T)) if W[i][j]), reverse=True):  # ما اختلف ترتيبه بين المجلد والفهرس
        if i not in out and j not in used:
            out[i] = j
            used.add(j)
    return out


def volumes(d):
    """المجلدات الكاملة: حكم مفهرس يُطابق بعنوانه فيأخذ نصه، وما ليس له سجل (مجموعات 1431–1439هـ) يُضاف إلى الفهرس برابط صفحته في المجلد."""
    d, N = Path(d), 4
    mp = json.loads((d / "map.json").read_text(encoding="utf-8"))
    fs = [f for f in sorted(d.glob("*.pdf")) if f.stem in mp]
    topic = _mod("bog_ahkam").topic
    X = json.loads(lzma.decompress((ROOT / "content/bog-ahkam.json.xz").read_bytes()))
    I = X["items"]
    old = {i["c"] for i in I if "#page=" not in i["p"]}
    byc = collections.defaultdict(list)
    for i in I:
        byc[i["c"]].append(i)
    new, add = collections.defaultdict(dict), []
    with multiprocessing.Pool(N) as p:
        p.map(_pages, [(f, k, N) for f in fs for k in range(N)], 1)
        for path, out, bad in p.imap_unordered(_vol, [(f, N, mp[f.stem]) for f in fs], 1):
            c, b, v = vol_info(path)
            miss = 0
            I[:] = [i for i in I if not i["p"].startswith(path + "#")]
            if c in old:
                its = [i for i in byc[c] if "#page=" not in i["p"] and i["v"] == v and (not b or not i["b"] or i["b"] == b)] or byc[c]
                got = align([" ".join(r["t"]) for _, r in out], [i["t"] for i in its])
                for n, (at, r) in enumerate(out):
                    if n in got:
                        new[c][key(its[got[n]]["p"])] = r
                    else:
                        miss += 1
                        if len(got) == len(its) and its is not byc[c]:  # حكم في المجلد ليس في فهرس الديوان
                            q, t = f"{path}#page={at}", re.sub(r"\s+", " ", " ".join(r["t"])).strip(" .")
                            new[c][key(q)] = r
                            add.append((its[-1], dict(its[0], no="", t=t, s=topic(re.split(r"\s*[-–]\s*", t)[0]), u="", p=q)))
            else:
                for n, (at, r) in enumerate(out, 1):
                    t = re.sub(r"\s+", " ", " ".join(r["t"])).strip(" .")
                    s = topic(re.split(r"\s*[-–]\s*", t)[0])
                    q = f"{path}#page={at}"
                    I.append({"c": c, "b": b or "الإدارية", "v": v, "no": str(n), "t": t, "s": s if len(s) < 45 else "", "u": "", "p": q})
                    new[c][key(q)] = r
                X["cols"].setdefault(c, {"name": f"مجموعة الأحكام والمبادئ لعام {c} هـ", "y": c})
                if single(path):
                    I[-1]["s"] = topic(re.sub(r"^\d+-\s*", "", path.split("/")[7]))
                    continue
                fl = X["full"].setdefault("JudicialBlogs/" + c, [])
                if path not in [z[1] for z in fl]:
                    fl.append([re.sub(r"\.pdf$", "", path.split("/")[-1]).replace("_", " "), path])
                    fl.sort(key=lambda z: (lambda y: ("أتج".find((y[1] or "الإدارية")[2:3]), y[2]))(vol_info(z[1])))
            for x, y in add:
                I.insert(I.index(x) + 1, y)
            add.clear()
            print(c, b, v, "قُبل", len(out), "رُفض", len(bad), bad[:6], *(["بلا مطابق", miss] if miss else []), flush=True)
    save(new)
    g = collections.defaultdict(list)
    for i in I:
        if "#page=" in i["p"] and single(i["p"]):
            g[i["c"], i["b"], i["v"]].append(i)
    for x in g.values():  # رقم الحكم في مجلده بترتيب الموضوعات ثم الملفات
        x.sort(key=lambda i: [int((re.match(r"\d+", y) or [0])[0]) for y in i["p"].split("/")[7:]])
        for n, i in enumerate(x, 1):
            i["no"] = str(n)
    I.sort(key=lambda i: (i["c"], i["b"], i["v"], int(i["no"])) if "#page=" in i["p"] and i["c"] not in old else ("",))
    (ROOT / "content/bog-ahkam.json.xz").write_bytes(lzma.compress(json.dumps(X, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    print(sum(map(len, new.values())), "حكمًا، والفهرس", len(I))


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
    elif sys.argv[1] == "volumes":
        volumes(sys.argv[2])
    else:
        R = load()
        print(len(R), collections.Counter("".join(s[0] for s in r["s"]) for r in R.values()).most_common(20))
