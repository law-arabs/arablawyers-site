"""مجموعة الأحكام القضائية لوزارة العدل (1434هـ و1435هـ): من نص ملفات PDF الرسمية إلى حكم مستقل لكل قضية.

الاستعمال: python3 tools/moj_ahkam.py pages.json.gz
المدخل: {"1435-1": {"1": "نص الصفحة", ...}, ...}، والسطر العريض مسبوق بـ«*»، و«§» حرف لم يُقرأ من خط العناوين.
الناتج: content/moj-ahkam/<المجلد>.json.gz، ويقرؤه build.py (build_ahkam) وtools/docsearch.py.

لا يُنقل ملخص الوزارة التحريري، بل بيانات الحكم وكلماته الدالة وسنده ونصه. وأسماء الأطراف محجوبة في الأصل، وتُحجب هنا
أرقام الهويات إن بقيت. ونوع القضية (cls) تصنيف من الموقع لا من الوزارة.
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from precedents import names, nums  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "content" / "moj-ahkam"
DIA = re.compile("[\u064B-\u0652\u0670\u0640]")
DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
META = re.compile(r"رقم\s*الصك\s*:|محكمة الدرجة ا[لأ]*ولى\s*:|رقم\s*القضية\s*:|رقم\s*الدعوى\s*:")
INDEX = re.compile(r"التصنيف (?:ال)?موضوع|كشاف الموضوعات|^(?:ال)?فهر.{0,2}س|تصنيف فرعي")
BEGIN = re.compile(r"(?:ال)?حمد\s*(?:و?\s*الله|لله|وحده)|بسم الله|ف?لدي أنا|إنه في يوم|و?في يوم|المدعي، وما جاء به جواب")
# أخطاء خط العناوين التي لا تصلحها القاعدة العامة
TOPIC = {
    "ضمان إتلاف مال": "ضمان: إتلاف مال", "الاعتداء على العرض زنا": "الاعتداء على العرض: زنا", "مخدرات تهريب": "مخدرات: تهريب",
    "بيع إثبات بيع": "بيع: إثبات بيع", "الاختصاص شرط التحكيم": "الاختصاص: شرط التحكيم", "انتحال صخصية": "انتحال شخصية",
    "الإجارة إثبات عقد الإجارة": "الإجارة: إثبات عقد الإجارة", "مقاولة إثبات عقد": "مقاولة: إثبات عقد",
    "اختصاصالهيئاتالعمالية": "اختصاص الهيئات العمالية", "اختصاض لجنة فض منازعات صناعة الكهرباء": "اختصاص لجنة فض منازعات صناعة الكهرباء",
    "اختصاصلجان الفصلفيالمنازعاتوالمخالفات التأمينية": "اختصاص لجان الفصل في المنازعات والمخالفات التأمينية"}
GLYPH = {"ال§صخ§صية": "الشخصية", "و§شب و§شتم": "وسب وشتم", "و§سذوذ": "وشذوذ", "ت§سمين م§ست§أجر": "تضمين مستأجر",
         "§لاعتد§ء على §لمال §إتلاف ممتلكات": "الاعتداء على المال: إتلاف ممتلكات"}
APC = re.compile(r"محكمة\s*(?:الا?إ?ستئناف|التمييز)\s*(?:ب|في )\s*(?:ال)?(?:منطقة\s*)?(الرياض|مكة|المدينة|القصيم|الشرقية|عسير|حائل|تبوك|"
                 r"الجوف|جازان|نجران|الباحة|الحدود الشمالية)")
CITY = """الرياض|مكة المكرمة|المدينة المنورة|محافظة جدة|جدة|الدمام|الطائف|عنيزة|الأحساء|ينبع|حائل|الخبر|جازان|القطيف|عرعر|بريدة|نجران|الخرج|تبوك|
حفر الباطن|الرس|خميس مشيط|سكاكا|أبي عريش|أبها|عيون الجواء|النماص|صبيا|صبياء|المذنب|الجبيل|قلوة|تثليث|صامطة|دومة الجندل|الباحة|ضمد|حوطة بني تميم|
البكيرية|الشعف|بقعاء|شرورة|الخرمة|رجال ألمع|القريات|القنفذة|القوارة|طبرجل|رماح|بلقرن|رأس تنورة|الجفر|الدرب|وادي جازان|الدرعية|أحد المسارحة|
السعيرة|المخواة|طريف|العيص|المزاحمية|المظيلف|محايل عسير|الدوادمي|ثادق|العمار|وادي الدواسر|النبهانية|الأسياح|الجموم|العرضية الشمالية|المويه|
رفحاء|البدائع|أحد رفيدة|الليث|رابغ|العلا|بيشة|الزلفي|المجمعة|شقراء|عفيف|الأفلاج|القويعية|بدر|خيبر|ضباء|الوجه|تيماء|الخفجي|المدينة|بلجرشي|المندق|العقيق""".replace("\n", "").split("|")
CITY.sort(key=len, reverse=True)
COURT = re.compile(r"ال?محكمة\s*(العامة|الجزائية|الجزئية)\s*(?:ب|في\s|لدى\s)\s*(محافظة\s|منطقة\s)?(" + "|".join(["ل" + c[2:] for c in CITY if c.startswith("ال")] + CITY)
                   + r")(?![\u0621-\u064A])")
APN = {"مكة": "مكة المكرمة", "المدينة": "المدينة المنورة"}


def nz(s):
    return re.sub(r"\s+", " ", DIA.sub("", s).translate(DIG)).strip(" *")


def clean(s):
    s = re.sub("[\u0001-\u0008§]", "", s)
    s = re.sub(r"[()]\s*[.…]{2,}\s*[()]|\.{4,}|\(\s*…\s*\)", "(...)", s)
    s = re.sub(r"\s*\(\.\.\.\)\s*", " (...) ", s)
    s = re.sub(r"\s+([،؛.:؟])", r"\1", s)
    s = re.sub(r"([،؛:؟])(?=[\u0621-\u064A])", r"\1 ", s)
    return re.sub(r"\s+", " ", s).strip()


def mask(s):
    """حجب رقم الهوية أو الإقامة أو الجواز الشخصي، واسم الفرد داخل اسم منشأة، إن بقي في الأصل."""
    return names(nums(re.sub(r"((?:السجل المدني|سجل(?:ه|ها)? (?:ال)?مدني|سجل رقم|السجل رقم|[وب]?ال?هوية|إقامة|اقامة|الإقامة|جواز|بطاقة|البطاقة|الحاسب الآلي)[^.\d٠-٩]{0,25}?)[12١٢][\d٠-٩]{9}(?![\d٠-٩])", r"\1(...)", s))[0])


def date(s):
    s = nz(s)
    m = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(1[34]\d\d)", s)
    p = (m[3], m[2], m[1]) if m else None
    if not p:
        m = re.search(r"(1[34]\d\d)\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})", s)
        p = (m[1], m[2], m[3]) if m else None
    if p:
        return f"{p[0]}-{int(p[1]):02d}-{int(p[2]):02d}" if 1 <= int(p[1]) <= 12 and 1 <= int(p[2]) <= 30 else p[0]
    m = re.search(r"\b(1[34]\d\d)\b", s)
    return m[1] if m else ""


def topic(h):
    h = h.strip(" *")
    for a, b in GLYPH.items():
        h = h.replace(a, b)
    h = re.sub(r"\s+", " ", h.replace("اإ", "إ").replace("اأ", "أ").replace("§ل", "ال").replace("§", "")).strip()
    return "" if h.startswith("الفهرس") else TOPIC.get(h, h)


def court(s):
    """اسم المحكمة موحدًا: النوع ثم المدينة، بلا «محافظة» ولا «منطقة» لتجتمع أحكامها في التصفية."""
    m = COURT.search(nz(s).replace("الاحساء", "الأحساء").replace("الإحساء", "الأحساء").replace("ابها", "أبها").replace("أبو عريش", "أبي عريش")
                     .replace("المدينة النبوية", "المدينة المنورة"))
    if not m:
        return "المحكمة الجزائية المتخصصة" if "القاضي بالمحكمة الجزائية المتخصصة" in s or "القاضي في المحكمة الجزائية المتخصصة" in s else ""
    c = {"محافظة جدة": "جدة", "صبياء": "صبيا", "المدينة": "المدينة المنورة"}.get(m[3], m[3])
    return f"المحكمة {m[1]} ب{c}"


def split(V):
    """تقسيم صفحات كل مجلد إلى أحكام: يبدأ الحكم بصفحة فيها جدول بياناته."""
    out = []
    for v, ps in V.items():
        late, cur = v.startswith("1435"), None
        for n in sorted(map(int, ps)):
            L = [x for x in ps[str(n)].split("\n") if re.search(r"[^\W_]", DIA.sub("", x))]
            if any(INDEX.search(nz(x).replace("§", "")) for x in L[:4]):
                cur = None
                continue
            for k in (-1, 0):
                if L and re.fullmatch(r"\d{1,3}", nz(L[k])):
                    L.pop(k)
                    break
            hd = ""
            if late and L and L[0].startswith(("*", "§")) and len(L[0]) < 60 and not re.search(r"[\d٠-٩.:]", L[0]):
                hd = L.pop(0)
            k = next((i for i, x in enumerate(L[:9]) if META.search(nz(x))), None)
            if k is not None and sum(bool(META.search(nz(x)) or "التصديق" in x or "الاستئناف" in x) for x in L[:10]) >= 2:
                cur = {"v": v, "p": n, "L": L[k:], "hd": collections.Counter()}
                out.append(cur)
            elif cur:
                cur["L"] += L
            if cur:
                cur["e"] = n
                if hd:
                    cur["hd"][topic(hd)] += 1
    return out


BREAK = re.compile(r"\s(?=(?:الحمد لله وحده|وفي (?:جلسة|الجلسة|هذه الجلسة|يوم)|و?في هذا اليوم|ففي يوم|ثم في (?:يوم|جلسة)|[وف]بناء ?ً? ?على ما (?:تقدم|سبق)|"
                   r"[وف]بعد (?:سماع|دراسة|الاطلاع على ما)|وبعرض (?:ذلك|الحكم|الدعوى|ما)|وبسؤال|وبطلب البينة|لذا فقد|لذلك (?:كله|فقد)|ولما تقدم|"
                   r"فقد اطلعنا نحن|وبالله التوفيق|ثم جرى|ثم سألت|أسباب الحكم|ثم عادت|فجرى)\b)")


def paras(L):
    """فقرات النص: عند نهاية الفقرة في الأصل، ثم تُقسم الطويلة عند مفاصل الحكم دون تغيير في كلماته."""
    P, b = [], ""
    W = sorted(map(len, L))[len(L) * 3 // 4] if L else 60
    for x in L:
        x = x.strip(" *")
        if not x or re.fullmatch(r"[\d٠-٩]{1,3}", x):
            continue
        b = (b + " " + x).strip()
        if re.search(r"[.؟]$", x) and len(x) < W * .88:
            P.append(b)
            b = ""
    if b:
        P.append(b)
    out = []
    for p in map(mask, map(clean, P)):
        if len(p) < 900:
            out.append(p)
            continue
        b = ""
        for s in BREAK.split(p):
            for t in (re.split(r"(?<=[.؛])\s(?=\S{3})", s) if len(s) > 1500 else [s]):
                if b and len(b) > 380:
                    out.append(b)
                    b = ""
                b = (b + " " + t).strip()
        out.append(b)
    return out


def parse(r):
    L, late = r["L"], r["v"].startswith("1435")
    i, meta = 0, []
    while i < len(L) and i < 9:
        x = nz(L[i])
        if i and L[i].startswith("*") and not re.search(r"الصك|الدعوى\s*:|التصديق|الاستئناف\s*:|تاريخه|محكمة الدرجة", x):
            break
        if i >= 3 and not re.search(r"الصك|الدعوى\s*:|القضية|التصديق|الاستئناف|تاريخه|القرار|الدرجة|^[\d/ :هـ.-]+$", x):
            break
        meta.append(x)
        i += 1
    M = " | ".join(meta)

    def g(p):
        return (re.search(p, M) or ["", ""])[1].strip()
    d = {"id": f"{r['v']}-{r['p']}", "v": r["v"], "p": r["p"], "e": r["e"]}
    if late:
        d["court"] = clean(g(r"الدرجة ا[لأ]*ولى\s*:\s*([^|]+)"))
        d["no"] = g(r"رقم\s*القضية\s*:?\s*([\d/]+)")
        d["date"] = date(g(r"رقم\s*القضية[^|]*?تاريخها\s*:?\s*([^|]+)"))
        d["ap"] = g(r"رقم\s*القرار\s*:?\s*([\d/]+)")
        d["apd"] = date(g(r"رقم\s*القرار[^|]*?تاريخه\s*:?\s*([^|]+)"))
        apc = g(r"محكمة\s*الاستئناف\s*:\s*([^|]+)")
    else:
        d["deed"] = g(r"رقم\s*الصك\s*:?\s*([\d/]+)")
        d["date"] = date(g(r"الصك.*?تاريخه\s*:?\s*([\d/ |]+)"))
        d["no"] = g(r"رقم\s*الدعوى\s*:?[\s|]*([\d/]+)")
        t = re.split(r"التصديق", M)[-1] if "التصديق" in M else ""
        d["ap"] = (re.search(r"(\d{5,})", t) or ["", ""])[1]
        d["apd"] = date((re.search(r"تاريخه\s*:?\s*([\d/ |]+)", t) or ["", ""])[1])
        apc = ""
    kw, bs = [], []
    while i < len(L) and L[i].startswith("*"):
        x = L[i].strip("* ")
        if bs or re.match(r"\d{1,2}\s*[-.ـ/]|(ال)?ماد[ةه]|قول |قوله|حديث|الفقرة|نظام |القاعدة|ما ", nz(x)) or (kw and nz(kw[-1]).endswith(".")):
            bs.append(x)
        else:
            kw.append(x)
        i += 1
    d["kw"] = [k.strip(" .،") for k in re.split(r"\s*[-–]\s+|\s+[-–]\s*", clean(" ".join(kw))) if k.strip(" .،")]
    B = []
    for x in bs:
        if not B or re.match(r"\d{1,2}\s*[-.ـ/]\s*\D", nz(x)):
            B.append(x)
        else:
            B[-1] += " " + x
    d["basis"] = [b for b in (re.sub(r"﴿…﴾", "(آية كريمة)", clean(re.sub(r"^[\d٠-٩]{1,2}\s*[-.ـ/]+\s*", "", b))) for b in B) if b]
    rest = [x for x in L[i:] if not (late and x.startswith("*") and len(x) < 40)]
    s = next((k for k, x in enumerate(rest) if BEGIN.match(nz(x))), None)
    if s is None or sum(map(len, rest[s:])) < 900:
        raise SystemExit(f"لم يُعرف أول النص: {d['id']}")
    d["cut"] = nz(rest[s]).startswith("المدعي، وما جاء")
    d["text"] = [re.sub(r"﴿…﴾", "(آية كريمة)", p) for p in paras(rest[s:])]
    d["topic"] = r["hd"].most_common(1)[0][0] if r["hd"] else ""
    full = nz(" ".join(d["text"]))
    m = APC.search(nz(apc)) or APC.search(full)
    d["apc"] = ("محكمة الاستئناف " + ("بالمنطقة الشرقية" if m[1] == "الشرقية" else "بمنطقة " + APN.get(m[1], m[1]))) if m else ""
    if not late:
        d["court"] = court(full[:2500])
        if d["apd"] and d["date"] and d["apd"][:len(d["date"])] < d["date"][:len(d["apd"])]:
            d["apd"] = ""  # تاريخ التصديق سابق للصك في الأصل: خطأ طباعي فلا يُعرض
    else:
        d["court"] = court(d["court"]) or d["court"]
    k = nz(" ".join(d["kw"]) + " " + d["topic"])
    if re.search(r"المدع[يى] العام", full):
        d["cls"] = "جزائية"
    elif d["topic"].startswith("إنهاءات") or re.search(r"(?<!\S)(?:و)?(المنهي|المنهية|المنهيان|إنهاء|أنهى)(?!\S)", k + " " + full[:1500]):
        d["cls"] = "إنهائية"
    elif re.search(r"نفق[ةه]|حضان|طلاق|خلع|نكاح|زيار[ةه]|مواريث|ميراث|زوج|عضل|لعان|نسب(?!ة)|مهر|صداق|رجع[ةه]|(?<!\S)عد[ةه](?!\S)|وصي[ةه]|ولاي[ةه]|"
                   r"ترك[ةه]|(?<!\S)إرث|حصر ورث", k):
        d["cls"] = "أحوال شخصية"
    else:
        d["cls"] = "حقوقية"
    # مصدَّق: في 1434هـ يسمي المصدر القرار «قرار التصديق»، وفي 1435هـ لا يثبت إلا من منطوق قرار الاستئناف في آخر النص
    d["ok"] = bool(d["ap"]) if not late else bool(re.search(
        r"(?:تقرر\S*|قررنا|قررت|نقرر|قرروا|قرر أصحاب الفضيلة|بالأكثرية|بالإجماع|الأخير\S*)[^.]{0,60}(?:المصادقة|الموافقة|تصديق)|جرت (?:المصادقة|الموافقة)|لم (?:يظهر|نجد)[^.]{0,20} ما (?:يوجب|يستوجب)", full[-2500:]))
    return d


def main(src):
    V = json.loads(gzip.decompress(Path(src).read_bytes()))
    R = [parse(r) for r in split(V)]
    OUT.mkdir(parents=True, exist_ok=True)
    by = collections.defaultdict(list)
    for d in R:
        by[d["v"]].append({k: x for k, x in d.items() if x not in ("", False, [])})
    for v, rs in by.items():
        (OUT / f"{v}.json.gz").write_bytes(gzip.compress(json.dumps(rs, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    return R


if __name__ == "__main__":
    R = main(sys.argv[1])
    C = collections.Counter
    print(len(R), C(d["cls"] for d in R))
    print({k: sum(bool(d.get(k)) for d in R) for k in ("court", "no", "date", "ap", "apd", "apc", "kw", "basis", "topic", "deed", "ok")})
