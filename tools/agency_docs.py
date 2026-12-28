#!/usr/bin/env python3
"""وثائق الجهات الحكومية بنصوصها أو بصور صفحاتها الأصلية (content/agency-docs/<الجهة>.json.xz → /docs/).

الاستعمال: python3 tools/agency_docs.py import <مفتاح الجهة> manifest.json [--ocr DIR] [--add]
           python3 tools/agency_docs.py stats
--add يضيف وثائق القائمة إلى المنشور للجهة، وبدونه تحل القائمة محل كل وثائقها.
manifest.json قائمة: {"id","t","kind","no","h","g","pub","st","sec":[],"page","about","files":[{"name","url","path"}]}
  وللوثيقة التي تنشر الجهة نصها في صفحتها: "text":[فقرات] بدل "path"، و"src" وصف مصدر النص يظهر في الصفحة.
    والفقرة التي تبدأ بـ"## " عنوان، والتي تبدأ بـ"|" صف جدول خلاياه مفصولة بـ"|".
  - path مسار الملف المنزّل (PDF أو Word)، وurl رابطه الرسمي، وpub تاريخ نشره في موقع الجهة (هجري) لا تاريخ صدوره، وgp مثله ميلادي.
  - "tbl":1 لملف كله جداول عقوبات: تُعرض صور صفحاته ونصه للبحث.
القواعد:
  - ملف بطبقة نص سليمة: يُنقل نصه كما هو (أفضل ثلاثة مستخرجات بحسب نسبة الكلمات المعروفة في المكتبة) وتُحذف كشيدة الإخراج.
  - ملف خطه يعكس وصلات الحروف: تُصحح كلماته بمطابقتها بالقراءة الضوئية للصفحة نفسها (reconcile)، ولا يُنشر نصه إلا إن أكدت القراءة 80% من كلماته.
  - ملف مصوَّر أو تالف الخط: تُعرض صور صفحاته الأصلية، ولا تُعرض القراءة الضوئية نصًا، بل تدخل البحث وحده.
  - وثيقة تنشرها الجهة بالإنجليزية ("en": عدد صفحاتها، بدل "path"): عنوانها العربي ورابطها الرسمي.
  - ملف مصوَّر يزيد على MAXIMG صفحة: رابطه الرسمي وبحث في قراءته الضوئية.
سحب جهة كاملة: أضف مفتاحها إلى content/withdrawn.json، فتختفي نصوصها وصورها من الموقع والبحث عند البناء التالي،
ويعود ما كان له عنوان في فهرس التعاميم إلى عنوانه ورابطه. ولحذفها من المستودع نفسه: احذف ملفها ومجلد صورها.
"""
import argparse
import collections
import difflib
import json
import lzma
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content" / "agency-docs"
IMG = DIR / "img"
MAXIMG, GOOD, SURE, GLUED = 130, 0.045, 0.8, 10  # GLUED: حد الأرقام المزاحة لكل ألف كلمة
AGENCIES = {  # المفتاح: (اسم الجهة، موقعها)
    "hrsd": ("وزارة الموارد البشرية والتنمية الاجتماعية", "https://www.hrsd.gov.sa"),
    "cma": ("هيئة السوق المالية", "https://cma.gov.sa"),
    "ia": ("هيئة التأمين", "https://www.ia.gov.sa"),
    "idc": ("الأمانة العامة للجان الفصل في المنازعات والمخالفات التأمينية", "https://idc.gov.sa"),
    "zatca": ("هيئة الزكاة والضريبة والجمارك", "https://zatca.gov.sa"),
    "gstc": ("الأمانة العامة للجان الزكوية والضريبية والجمركية", "https://gstc.gov.sa"),
    "moj": ("وزارة العدل", "https://www.moj.gov.sa"),
    "bog": ("ديوان المظالم", "https://www.bog.gov.sa"),
    "mc": ("وزارة التجارة", "https://mc.gov.sa"),
    "momah": ("وزارة البلديات والإسكان", "https://momah.gov.sa"),
    "mof": ("وزارة المالية", "https://www.mof.gov.sa"),
    "saip": ("الهيئة السعودية للملكية الفكرية", "https://www.saip.gov.sa"),
    "rega": ("الهيئة العامة للعقار", "https://rega.gov.sa"),
    "misa": ("وزارة الاستثمار", "https://misa.gov.sa"),
    "scj": ("المجلس الأعلى للقضاء", "https://www.scj.gov.sa"),
    "sama": ("البنك المركزي السعودي", "https://www.sama.gov.sa"),
    "chi": ("مجلس الضمان الصحي", "https://www.chi.gov.sa"),
    "gac": ("الهيئة العامة للمنافسة", "https://gac.gov.sa"),
    "cst": ("هيئة الاتصالات والفضاء والتقنية", "https://www.cst.gov.sa"),
    "mim": ("وزارة الصناعة والثروة المعدنية", "https://www.mim.gov.sa"),
    "uqn": ("جريدة أم القرى", "https://www.uqn.gov.sa"),
    "moh": ("وزارة الصحة", "https://www.moh.gov.sa"),
    "sfda": ("الهيئة العامة للغذاء والدواء", "https://www.sfda.gov.sa"),
    "mewa": ("وزارة البيئة والمياه والزراعة", "https://www.mewa.gov.sa"),
    "tga": ("الهيئة العامة للنقل", "https://www.tga.gov.sa"),
    "boe": ("هيئة الخبراء بمجلس الوزراء", "https://laws.boe.gov.sa"),
    "gaca": ("الهيئة العامة للطيران المدني", "https://gaca.gov.sa"),
    "ncar": ("المركز الوطني للوثائق والمحفوظات", "https://ncar.gov.sa"),
    "mot": ("وزارة النقل والخدمات اللوجستية", "https://mot.gov.sa"),
    "sdaia": ("الهيئة السعودية للبيانات والذكاء الاصطناعي", "https://sdaia.gov.sa"),
    "gosi": ("المؤسسة العامة للتأمينات الاجتماعية", "https://www.gosi.gov.sa"),
}
AR = re.compile(r"[\u0621-\u064A]{2,}")
HARAKA = re.compile(r"[\u064B-\u0652]")


def withdrawn():
    f = ROOT / "content" / "withdrawn.json"
    return set(json.loads(f.read_text(encoding="utf-8"))["agencies"]) if f.exists() else set()


def load(key):
    return json.loads(lzma.decompress((DIR / f"{key}.json.xz").read_bytes()))


def everything():
    """[(المفتاح، الوثيقة)] لكل الجهات غير المسحوبة."""
    off = withdrawn()
    return [(f.name.split(".")[0], d) for f in sorted(DIR.glob("*.json.xz")) if f.name.split(".")[0] not in off for d in load(f.name.split(".")[0])]


def covered():
    """{معرّف العنوان في circulars.json: مسار صفحته في /docs/} لما نُقل منه."""
    return {d["cid"]: f"/docs/{k}/{d['id']}" for k, d in everything() if d.get("cid")}


# اسم فرد لم تحجبه الأمانة: قبل رقم هويته، أو بعد صفته وفيه «بن» أو «بنت»
GNAME = re.compile(r"((?:حضر|حضرت|حضرها|من|عن|المدعي|المدعية|المستأنف|المستأنفة|المواطن|المواطنة|لمالكها|لمالكتها)\s*/\s*)(?!المكلف)"
                   r"(?:[\u0621-\u064A]+ ){0,3}?(?:[\u0621-\u064A]+ (?:بن|بنت) [\u0621-\u064A]+(?: (?!ضد)[\u0621-\u064A]+)?|[\u0621-\u064A ]{5,50}(?=،? ?\(?هوية وطنية))")


def gstc_id(p):
    """معرّف صفحة المدونة من سطرها في content/gstc-codices.json."""
    stem = Path(p["file"]).stem
    return "gstc-" + (stem if stem.isascii() else f"Codex-{p['year']}")


def body_text(d, search=False):
    """نص الوثيقة: المعروض وحده، أو معه القراءة الضوئية للبحث."""
    plain = lambda p: p[3:] if p.startswith("## ") else p.strip("|").replace("|", " ") if p.startswith("|") else p
    return "\n".join("\n".join(plain(p) for p in f.get("text", []) + (f.get("ocr", []) if search else [])) for f in d["files"]).strip()


# ---------- الاستخراج ----------
_V = None


def vocab():
    global _V
    if _V is None:
        c = collections.Counter()
        for f in list((ROOT / "content/laws").glob("*.json")) + list((ROOT / "content/orders").glob("*.json")):
            c.update(AR.findall(HARAKA.sub("", re.sub(r"<[^>]+>|\\[nrt]", " ", f.read_text(encoding="utf-8"))).replace("ـ", "")))
        _V = {w for w, n in c.items() if n > 1}
    return _V


def junk(t):
    """رموز خط تالف (^ÿ≈) أو نص بعمودين عربي وإنجليزي متداخلين."""
    n = max(1, len(re.findall(r"[\u0621-\u064A]", t)))
    return len(re.findall(r"[\u00a1-\u00aa\u00ac-\u00ba\u00bc-\u02ff\u2030-\u203f\u2100-\u24ff^=~]", t)) / n > .004 or len(re.findall(r"[A-Za-z]", t)) / n > .25


def score(t):
    if junk(t):
        return 1.0
    w = AR.findall(HARAKA.sub("", unicodedata.normalize("NFKC", t)).replace("ـ", ""))
    return sum(x not in vocab() for x in w) / len(w) if len(w) > 20 else 1.0


def repair(w):
    """«تر» يرمّزها بعض الخطوط «بخ»: تُصحح متى كانت الكلمة غير معروفة وصارت بالتصحيح معروفة."""
    bare = HARAKA.sub("", w)
    if bare in vocab():
        return w
    for m in re.finditer("(?=ال)", w):  # «لا» المركبة تُستخرج «ال»: اللالئحة ← اللائحة
        v = w[:m.start()] + "لا" + w[m.start() + 2:]
        if (m.start() or w.startswith("اال")) and HARAKA.sub("", v) in vocab():
            return v
    if "لال" in w and HARAKA.sub("", w.replace("لال", "لا", 1)) in vocab():
        return w.replace("لال", "لا", 1)
    # تنوين النصب مرمَّز ألفًا: قبوالا ← قبولًا، ثانياا ← ثانيًا
    if bare.endswith("الا") and bare[:-3] + "لا" in vocab():
        return bare[:-3] + "لًا"
    if bare.endswith("اا") and bare[:-1] in vocab():
        return bare[:-2] + "ًا"
    for m in re.finditer("[رز](?=..)", bare[:-1]):  # فراغ أضيق من أن يُرصد بعد حرف لا يتصل: القراررقم ← القرار رقم
        x, y = bare[:m.end()], bare[m.end():]
        if len(x) > 2 and x in vocab() and y in vocab():
            return x + " " + y
    if "بخ" not in bare:
        return w
    return w.replace("بخ", "تر") if bare.replace("بخ", "تر") in vocab() else w


def mend(s):
    """عيوب ترميز في خطوط المدونات: «ضي» تُستخرج «غ ي» أو «/ي»، و«لًا» تُستخرج «ً الا»، ولفظ الجلالة «للها». ولا تُصحح الضاد إلا متى صارت الكلمة معروفة."""
    V = vocab() | {"أفضى", "افضى"}

    def dad(m):
        w = HARAKA.sub("", m[1]) + "ض" + m[2]
        return w if w in V or w[1:] in V and w[0] in "وفبل" else m[0]

    s = re.sub(r"(?<![\u0621-\u064A])([\u0621-\u0652]*)(?:غ |[ ]?/ ?)([ىي])(?![\u0621-\u064A])", dad, s)
    s = re.sub(r"(?<![\u0621-\u064A])([\u0621-\u064A]+)ً ?الا(?![\u0621-\u064A])", r"\1لًا", s)

    def move(m):  # تنوين النصب في غير موضعه: نظًاما ← نظامًا، بنًاء ← بناءً، ريًالاا ← ريالًا
        w = re.sub("االا$|الاا$", "الا", m[1] + m[2])
        return w[:-1] + "ًا" if w[-1] == "ا" else w + "ً" if w[-1] == "ء" else w
    s = re.sub(r"(?<![\u0621-\u0652])([\u0621-\u064A]+)ً(ا[\u0621-\u064A]+)(?![\u0621-\u0652])", move, s)
    return re.sub(r"(?<![\u0621-\u064A])(عبد|[وفب])?للها(?![\u0621-\u064A])", lambda m: (m[1] or "") + "الله", s)


def rejoin(s):
    """فراغ مقحم داخل كلمة (الو زارة): تُوصل متى كان جزؤها غير معروف والموصول كلمة معروفة."""
    w, i, V = s.split(" "), 0, vocab()
    core = lambda x: HARAKA.sub("", x)
    while i < len(w) - 1:
        a, b = core(w[i]), re.sub(r"[^\u0621-\u064A]+$", "", core(w[i + 1]))
        if re.fullmatch(r"[\u0621-\u064A]+", a) and re.fullmatch(r"[\u0621-\u064A]+", b) and (a not in V and a != "و" or b not in V) and a + b in V:
            w[i:i + 2] = [w[i] + w[i + 1]]
        else:
            i += 1
    return " ".join(w)


def clean(lines):
    out = []
    for s in lines:
        s = unicodedata.normalize("NFKC", s)
        s = re.sub(r"(?<![\u0621-\u064A])هـ(?![\u0621-\u064A])", "ه\ue000", s).replace("ـ", "").replace("\ue000", "ـ")
        s = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\ufffd\uf000-\uf8ff\x00-\x08]", "", s)
        s = re.sub(r"[\u0621-\u0652]{3,}", lambda m: repair(m.group()), re.sub(r"\s+", " ", s)).strip()
        if not s or len(s) == 1 or "Classification" in s or re.fullmatch(r"[\W\d_]{1,8}", s) or re.search(r"[.…·]{6,}\s*[\d٠-٩]+$", s):  # آخرها: سطر فهرس محتويات
            continue
        out.append(rejoin(mend(s)))
    n = collections.Counter(out)  # ترويسة الصفحة وذيلها المتكرران
    return [s for i, s in enumerate(out) if not (n[s] > 3 and len(s) < 90 and out.index(s) != i)]


START = re.compile(r"^(?:\(?[\d٠-٩]{1,3}\s*[-.)/–]|[\d٠-٩]{1,3}\s|\(?[\u0621-\u064A]\s*[-.)–]|[•●▪◦✓\-–*]|(?:ال)?(?:مادة|باب|فصل|فرع|قسم|بند|ملحق)\b|المادة|أول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر)")


def paras(lines):
    """يصل أسطر الفقرة الواحدة: السطر القصير أو المنتهي بعلامة وقف ينهي فقرته."""
    if not lines:
        return []
    full = sorted(map(len, lines))[int(len(lines) * .85)]
    out, prev = [], ""
    for s in lines:
        if not out or START.match(s) or prev[-1] in ".:؛؟!" or len(prev) < full * .62:
            out.append(s)
        else:
            out[-1] += " " + s
        prev = s
    return out


LIG = {"مل", "أل", "إل", "ال", "آل", "رت", "رش", "رض", "رس", "ري", "ام", "يف", "ىل", "ين", "يل", "رب", "رث", "زي", "يس", "يئ", "يب", "ىن", "مم", "جم", "حم", "مح", "مج", "مخ", "هم", "مي", "يم", "نم", "من", "بم", "مت", "تم"}


def swaps(w, lig=False):
    """صيغ الكلمة بعد قلب زوج أو زوجين من حروفها المتجاورة (الوصلات يخزنها بعض الخطوط معكوسة: «املتطلبات» ← «المتطلبات»)."""
    one = lambda x: {x[:i] + x[i + 1] + x[i] + x[i + 2:] for i in range(len(x) - 1) if x[i] != x[i + 1] and (not lig or x[i:i + 2] in LIG)}
    a = one(w)
    return a, {y for x in a for y in one(x)} - a - {w}


def reconcile(path, ocr, n):
    """نص ملف خطه يعكس الوصلات، تُصحح كل كلمة فيه بمطابقتها بقراءة الصفحة نفسها ضوئيًا. يعيد الأسطر ونسبة الكلمات التي أكدتها القراءة."""
    bare = lambda x: HARAKA.sub("", unicodedata.normalize("NFKC", x)).replace("ـ", "")
    out, hit, tot = [], 0, 0
    for i in range(1, n + 1):
        f = Path(ocr) / f"{Path(path).stem}-{i}.txt"
        bag = set(AR.findall(bare(f.read_text(encoding="utf-8")))) if f.exists() else set()
        bag |= {w[1:] for w in bag if w[0] in "وبلف" and len(w) > 4}

        def fix(m):
            nonlocal hit, tot
            w = m.group()
            if w in ("ال", "يف", "عىل", "إىل", "أال", "إال"):
                hit, tot = hit + 1, tot + 1
                return {"ال": "لا", "يف": "في", "عىل": "على", "إىل": "إلى", "أال": "ألا", "إال": "إلا"}[w]
            tot += 1
            if w in bag:
                hit += 1
                return w
            for lig in (False, True):
                for group in swaps(w, lig):
                    ok = [v for v in group if v in (vocab() if lig else bag)]
                    if len(ok) == 1 or ok and not lig:
                        if lig and w in vocab():
                            return w
                        hit += not lig
                        return max(ok, key=lambda v: v in vocab())
            return w
        t = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), path, "-"], capture_output=True, text=True, errors="replace").stdout
        out += re.sub(r"[\u0621-\u064A]{2,}", fix, bare(re.sub(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", t))).split("\n")
    return clean(out), hit / max(1, tot)


def glued(paragraphs):
    """أرقام ملتصقة بالكلمات أو أقواس فارغة لكل ألف كلمة: علامة على أن الملف يخزّن الأرقام في غير مواضعها."""
    t = " ".join(paragraphs)
    n = len(re.findall(r"[\d٠-٩](?!هـ)[\u0621-\u064A]{2,}|[\u0621-\u064A]{2,}[\d٠-٩]", t)) + len(re.findall(r"\(\s*\)|\)\s*[\d٠-٩,.]+\s*\(", t))
    return n / max(1, len(t.split())) * 1000


def word(path):
    """نص ملف Word كما هو، فقرةً فقرة."""
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["soffice", f"-env:UserInstallation=file://{t}/u", "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", t, path], check=True, capture_output=True, timeout=170)
        return clean(next(Path(t).glob("*.txt")).read_text(encoding="utf-8-sig").split("\n"))


def majalla(D):
    """يصحح ترميز خط Sakkal Majalla في الملف المفتوح: بعض الملفات ترمّز «لا» لامًا وحدها، والتنوين ألفًا (خلل بدل خلال، ثانياا بدل ثانيًا).
    رقم شكل الحرف ثابت في الخط، فيُعتمد معناه الغالب في 43 مدونة رسمية (majalla-cmap.json). ويعيد هل صحّح شيئًا."""
    import pymupdf
    T, seen, done = {int(k): v for k, v in json.loads((ROOT / "tools/majalla-cmap.json").read_text(encoding="utf-8")).items()}, set(), False
    hexs = lambda c: c.encode("utf-16-be").hex().upper()
    for pno in range(len(D)):
        for f in D.get_page_fonts(pno):
            if f[0] in seen or f[2] != "Type0" or "Majalla" not in f[3].replace(" ", ""):
                continue
            seen.add(f[0])
            k = D.xref_get_key(f[0], "ToUnicode")
            if k[0] != "xref":
                continue
            u = int(k[1].split()[0])
            s = D.xref_stream(u).decode("latin1")
            M = {}
            for b in re.findall(r"beginbfchar(.*?)endbfchar", s, re.S):
                M.update((int(a, 16), c.replace(" ", "")) for a, c in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f ]+)>", b))
            for b in re.findall(r"beginbfrange(.*?)endbfrange", s, re.S):
                for a, z, l in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*\[(.*?)\]", b, re.S):
                    M.update((int(a, 16) + i, c.replace(" ", "")) for i, c in enumerate(re.findall(r"<([0-9A-Fa-f ]+)>", l)))
                for a, z, c in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", b):
                    if int(z, 16) - int(a, 16) <= 255:
                        M.update((int(a, 16) + i, c[:-4] + f"{int(c[-4:], 16) + i:04X}") for i in range(int(z, 16) - int(a, 16) + 1))
            if M.get(614, "").upper() != hexs("ل") or M.get(516, "").upper() != hexs("ا"):  # ترقيم غير ترقيم الخط الأصلي
                continue
            M.update((g, hexs(c)) for g, c in T.items())
            E = [f"<{g:04X}> <{c}>" for g, c in sorted(M.items())]
            body = "\n".join(f"{len(E[i:i + 100])} beginbfchar\n" + "\n".join(E[i:i + 100]) + "\nendbfchar" for i in range(0, len(E), 100))
            D.update_stream(u, ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CMapName /Majalla def\n/CMapType 2 def\n"
                                "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n" + body + "\nendcmap\nend\nend").encode())
            done = True
    pymupdf.TOOLS.store_shrink(100)
    return done


def read(path, ocr=None):
    """(الوضع، الفقرات، عدد الصفحات)، والوضع text أو scan. ملف Word بلا عدد صفحات (0)."""
    if path.endswith((".doc", ".docx")):
        return "text", word(path), 0
    import pymupdf
    sys.path.insert(0, str(ROOT / "tools"))
    import import_pdf
    try:
        D = pymupdf.open(path)
    except Exception:
        return "bad", [], 0
    if majalla(D):
        with tempfile.TemporaryDirectory() as t:
            D.save(t + "/f.pdf")
            D.close()
            return read_pdf(t + "/f.pdf", path, ocr)
    return read_pdf(path, path, ocr)


def read_pdf(path, src, ocr):
    import import_pdf
    import pymupdf
    D = pymupdf.open(path)
    n = len(D)
    raw = "\n".join(p.get_text() for p in D)
    if len(re.findall(r"[\u0621-\u064A\ufb50-\ufeff]", raw)) < 100 * n:
        return "scan", [], n
    # ملف نصه في بعض صفحاته فقط يُعامل مصوَّرًا، فلا يُنشر ناقصًا
    if sum(len(re.findall(r"[\u0621-\u064A\ufb50-\ufeff]", p.get_text())) < 30 and bool(p.get_images()) for p in D) > max(1, n * .15):
        return "scan", [], n
    best = None
    cands = [raw.split("\n"), subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, errors="replace").stdout.split("\n")]
    try:
        cands.insert(0, import_pdf.extract(path))
    except (Exception, SystemExit):
        pass
    for c in cands:
        c = clean(c)
        s = score("\n".join(c))
        if best is None or s < best[0] - .004:
            best = (s, c)
    if best[0] > GOOD and ocr:
        c, sure = reconcile(src, ocr, n)
        if score("\n".join(c)) <= (GOOD if sure < .9 else .08) and sure >= SURE:
            return "text", paras(c), n
    return ("text", paras(best[1]), n) if best[0] <= GOOD else ("scan", [], n)


def shots(path, base, n):
    """صور الصفحات webp رمادية بعرض 1100 نقطة."""
    from PIL import Image
    sizes = []
    for i in range(1, n + 1):
        out = Path(f"{base}-{i}.webp")
        if not out.exists():
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["pdftoppm", "-gray", "-scale-to-x", "1100", "-scale-to-y", "-1", "-f", str(i), "-l", str(i), "-singlefile", path, t + "/p"], check=True, capture_output=True)
                Image.open(t + "/p.pgm").save(out, quality=38, method=5)
        with Image.open(out) as im:
            sizes.append(im.size[1])
    return sizes


STRIP, SMAX = 8, 40


def crisp(t):
    """نص ملف سليم يصلح للعرض: كلماته معروفة، بلا حروف مفردة متناثرة ولا مكررة ولا رموز خط غير عربية ولا أرقام فارسية من قراءة ضوئية."""
    w = max(1, len(t.split()))
    bare = re.sub(r"[\s.\-_ـ…*=]", "", t)
    return (score(t) <= .022 and not re.search(r"[۰-۹]|[\u0250-\u02ff\u0870-\u089f]", t) and len(re.findall(r"([^\d.])\1{3,}", bare)) <= w / 300
            and len(re.findall(r"(?<!\S)[\u0621-\u063a\u0641-\u0647\u0649\u064a](?!\S)", t)) <= w / 150)


def page_image(path, k):
    from io import BytesIO

    from PIL import Image
    return Image.open(BytesIO(subprocess.run(["pdftoppm", "-gray", "-scale-to-x", "1000", "-scale-to-y", "-1", "-f", str(k), "-l", str(k), path], check=True, capture_output=True).stdout))


def strips(pages, base):
    """شرائط webp رمادية: كل ثماني صفحات في ملف، حتى لا يبلغ الموقع حد عدد الملفات. pages: دالة لكل صفحة تعيد صورتها."""
    from PIL import Image
    out = []
    for s in range(0, len(pages), STRIP):
        f = Path(f"{base}-{len(out) + 1}.webp")
        if not f.exists():
            ims = [(lambda im: im.resize((1000, round(im.size[1] * 1000 / im.size[0])), Image.LANCZOS))(p().convert("L")) for p in pages[s:s + STRIP]]
            H = sum(im.size[1] + 8 for im in ims) - 8
            c = Image.new("L", (1000, H), 200)
            y = 0
            for im in ims:
                c.paste(im, (0, y))
                y += im.size[1] + 8
            if H > 16000:
                c = c.resize((round(1000 * 16000 / H), 16000), Image.LANCZOS)
            c.save(f, quality=28, method=5)
        with Image.open(f) as im:
            out.append(list(im.size))
    return out


def job(a):
    key, d, ocr = a
    r = {k: v for k, v in d.items() if k != "files" and v}
    r["files"] = []
    for i, f in enumerate(d["files"]):
        x = {"name": f["name"], "url": f["url"]}
        if f.get("text"):  # نص تنشره الجهة نفسها في صفحتها، لا ملف
            r["files"].append({**x, "text": f["text"], "n": 0})
            continue
        if f.get("en"):  # وثيقة إنجليزية: عنوانها ورابطها الرسمي وحدهما
            r["files"].append({**x, "n": f["en"], "en": 1})
            continue
        if "link" in f:  # وثيقة تُقرأ في موقع الجهة: بياناتها هنا، والقراءة الضوئية للبحث وحده
            x.update(n=f["link"], lnk=1, **({"ocr": f["ocr"]} if f.get("ocr") else {}))
            base = IMG / key / f"{d['id']}-{i}"
            if f.get("path"):  # حتى 40 صفحة صورًا، والأطول بنصه إن سلم
                mode, text, x["n"] = read(f["path"], ocr)
                good = mode == "text" and text and glued(text) <= GLUED and crisp("\n".join(text))
                if good and x["n"] > SMAX:
                    x["text"] = text
                    x.pop("ocr", None)
                elif x["n"] <= SMAX:  # الصور أوفى من النص لأن الاستخراج يخلط خلايا الجداول، والنص السليم للبحث
                    if good:
                        x["ocr"] = text
                    x["str"] = strips([lambda k=k: page_image(f["path"], k) for k in range(1, x["n"] + 1)], base)
            elif f.get("shots") and x["n"] <= SMAX:
                from PIL import Image
                x["str"] = strips([lambda q=q: Image.open(q) for q in f["shots"]], base)
            r["files"].append(x)
            continue
        mode, text, x["n"] = read(f["path"], ocr)
        if key == "gstc":  # المدونات قرارات في خصومات: يُحجب ما فات الأمانة حجبه من أرقام الهويات والجوالات
            import precedents
            text = [GNAME.sub(lambda m: m[1] + "(...)", precedents.nums(p)[0]) for p in text]
        if mode == "text" and x["n"] and (f.get("tbl") or glued(text) > GLUED):  # نص مقروء أرقامه مزاحة، أو جداول غرامات يفككها النص: تُعرض الصور ويبقى النص للبحث
            x["ocr"] = text
            if x["n"] <= MAXIMG:
                x["img"] = shots(f["path"], IMG / key / f"{d['id']}-{i}", x["n"])
            r["files"].append(x)
            continue
        if mode == "text":
            x["text"] = text
        elif mode == "scan":
            if x["n"] <= MAXIMG:
                x["img"] = shots(f["path"], IMG / key / f"{d['id']}-{i}", x["n"])
            if ocr:
                stem = Path(f["path"]).stem
                x["ocr"] = [re.sub(r"\s+", " ", p.read_text(encoding="utf-8")).strip() for p in (Path(ocr) / f"{stem}-{k}.txt" for k in range(1, x["n"] + 1)) if p.exists()]
        r["files"].append(x)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["import", "stats"])
    ap.add_argument("key", nargs="?")
    ap.add_argument("manifest", nargs="?")
    ap.add_argument("--ocr")
    ap.add_argument("--add", action="store_true")
    a = ap.parse_args()
    if a.cmd == "import":
        assert a.key in AGENCIES
        M = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
        assert len({d["id"] for d in M}) == len(M), "معرّف مكرر"
        (IMG / a.key).mkdir(parents=True, exist_ok=True)
        vocab()
        with ProcessPoolExecutor(os.cpu_count()) as p:
            R = list(p.map(job, [(a.key, d, a.ocr) for d in M]))
        if a.add:
            new = {d["id"] for d in R}
            R = [d for d in load(a.key) if d["id"] not in new] + R
        keep = {f"{d['id']}-{i}-{k}.webp" for d in R for i, f in enumerate(d["files"]) for k in range(1, len(f.get("img", f.get("str", []))) + 1)}
        for f in (IMG / a.key).glob("*.webp"):
            if f.name not in keep:
                f.unlink()
        (DIR / f"{a.key}.json.xz").write_bytes(lzma.compress(json.dumps(R, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    for f in sorted(DIR.glob("*.json.xz")):
        k = f.name.split(".")[0]
        c = collections.Counter("نص" if x.get("text") else "صور" if x.get("img") or x.get("str") else "رابط" for d in load(k) for x in d["files"])
        print(k, len(load(k)), dict(c), "صور", len(list((IMG / k).glob("*.webp"))), round(sum(x.stat().st_size for x in (IMG / k).glob("*.webp")) / 1e6, 1), "MB")


def same_title(a, b):
    n = lambda s: re.sub(r"[أإآ]", "ا", re.sub(r"[\u064B-\u0652\u0640]", "", s)).replace("ة", "ه").replace("ى", "ي").replace("السعودي", "").strip()
    return difflib.SequenceMatcher(None, n(a), n(b)).ratio()


if __name__ == "__main__":
    main()
