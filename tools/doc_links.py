"""يبني content/doc-links.json: ربط مبادئ المحكمة الإدارية العليا (ديوان المظالم) ومدونات اللجان الزكوية والضريبية والجمركية
بأنظمة المكتبة وموادها. المدخلات مستخرجة من الملفات الرسمية في متصفح المالك (انظر AGENTS.md):
  python3 tools/doc_links.py --bog /tmp/bog/bog_dump.json --gstc /tmp/bog/gstc_hits.json --bog-ocr /tmp/bog/ocr.json
لا يُربط بمادة إلا إذا: طابق اسم الوثيقة اسمًا في المكتبة، ووافق رقم المرسوم وسنته (إن ذُكرا) إصدار النظام في المكتبة،
ووُجد رقم المادة فيه. ومبادئ الديوان (حروف طبقة نصها تالفة): الاسم من القراءة الضوئية لصورة «مستند الحكم» (--bog-ocr، يُنشئها tools/bog_ocr.py)
والأرقام من طبقة النص، ولا يُربط بمادة إلا باتفاقهما (انظر tools/bog_links.py).
"""
import argparse, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lawlinks, precedents, garbled_ref as G

AR_NUM = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def load_laws():
    laws = []
    for L in json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")):
        d = json.loads((ROOT / f"content/laws/{L['id']}.json").read_text(encoding="utf-8"))
        d["meta"] = L
        laws.append(d)
    return laws


def lib_decree(L):
    """(رقم أداة الإصدار، سنتها) للنظام أو اللائحة في المكتبة، أو (None، سنة النشر في أم القرى)."""
    for k in ("boeDecree", "decreeNumber", "descriptionAr"):
        t = (L.get(k) or "").translate(AR_NUM)
        m = re.search(r"رقم\s*\(?\s*(?:م\s*/\s*|أ\s*/\s*)?(\d+)", t)
        y = re.search(r"(1[34]\d\d)", t[m.end():] if m else "")
        if m and y:
            return (int(m.group(1)), int(y.group(1)))
    y = re.search(r"(1[34]\d\d)-\d+-\d+هـ", L.get("uqnDate") or "")
    return (None, int(y.group(1))) if y else (None, None)


def version_ok(L, cite_num, cite_year):
    num, year = lib_decree(L)
    if cite_year is None:
        return False
    if num is not None:
        return num == cite_num and abs(year - cite_year) <= 1
    if year is not None:  # نُشر في أم القرى: سنة النشر هي سنة الإصدار أو بعدها بقليل
        return 0 <= year - cite_year <= 1
    return False


def version_in(L, nums, years):
    """إصدار النظام في المكتبة يوافق ما ذُكر في المقطع: رقم أداته بين أرقامه وسنته بين سنواته."""
    num, year = lib_decree(L)
    if year is None or not any(abs(year - y) <= 1 for y in years):
        return False
    return num is None and any(0 <= year - y <= 1 for y in years) or num in nums


# ---------- مدونات اللجان ----------
def canon(s):
    """صورة موحدة للمقارنة تتجاوز عيوب طبقة النص في المدونات: الحركات، والألف المهموزة، والتاء المربوطة، وانقلاب «لا» و«لم»، والفراغات."""
    s = re.sub(r"[\u064b-\u0652\u0640]", "", s)
    s = s.replace("ة", "ه").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("لا", "ال").replace("الم", "امل")
    s = re.sub(r"\s+", "", s)
    return s.replace("االلئحه", "اللئحه").replace("الالئحه", "اللئحه")


GSTC_TITLE = [  # كلمات عنوان المدونة ← أنظمتها (الربط على مستوى النظام)
    (("جمرك",), ["نظام_قانون_الجمارك_الموحد_لدول_مجلس_التعاون_لدول_الخليج_العربية"]),
    (("زكاة", "الزكوية"), ["نظام_جباية_الزكاة"]),
    (("القيمة المضافة",), ["نظام_ضريبة_القيمة_المضافة", "اللائحة_التنفيذية_لنظام_ضريبة_القيمة_المضافة"]),
    (("ضريبة الدخل", "الاستقطاع"), ["نظام_ضريبة_الدخل", "اللائحة_التنفيذية_لنظام_ضريبة_الدخل"]),
    (("الانتقائية",), ["نظام_الضريبة_الانتقائية", "اللائحة_التنفيذية_لنظام_الضريبة_الانتقائية"]),
    (("اللجان الضريبية", "الاستئناف الضريبية"), ["نظام_ضريبة_القيمة_المضافة", "نظام_ضريبة_الدخل"]),
]
# مواد هذه الوثائق مستقرة الترقيم في الإصدار الذي تطبقه المدونات (2015–2025)؛ غيرها لا يُربط بمادة
GSTC_ART_OK = {"نظام_قانون_الجمارك_الموحد_لدول_مجلس_التعاون_لدول_الخليج_العربية", "نظام_ضريبة_الدخل", "نظام_ضريبة_القيمة_المضافة",
               "اللائحة_التنفيذية_لنظام_ضريبة_القيمة_المضافة", "اللائحة_التنفيذية_لنظام_ضريبة_الدخل", "نظام_الضريبة_الانتقائية",
               "اللائحة_التنفيذية_لنظام_الضريبة_الانتقائية", "نظام_المرافعات_الشرعية", "اللائحة_التنفيذية_لطرق_الاعتراض_على_الأحكام"}
BAD_TEXT = {30, 42}
  # مدونتان خطوطهما تالفة: ربط على مستوى النظام فقط


def gstc(I, hits, codices):
    names = sorted(((canon(n), s) for n, s in I.names.items()), key=lambda x: -len(x[0]))
    names.append((canon("نظام الجمارك الموحد"), "نظام_قانون_الجمارك_الموحد_لدول_مجلس_التعاون_لدول_الخليج_العربية"))
    names.sort(key=lambda x: -len(x[0]))
    out = {}
    for ci, c in enumerate(codices):
        laws = []
        for keys, slugs in GSTC_TITLE:
            if any(k in c["title"] for k in keys):
                laws += [s for s in slugs if s in I.by_slug and s not in laws]
        out[ci] = {"laws": laws, "arts": []}
    seen = set()
    for ci, pn, nums, aft in hits:
        if ci in BAD_TEXT:
            continue
        a = canon(aft)
        segs = [a] + [canon(x) for x in re.split(r"\d{1,3}\s*\)\s*من\s+", aft)[1:]]
        tgt = None
        for sg in segs:
            for n, s in names:
                if sg.startswith(n):  # الأسماء مرتبة من الأطول، فيُقدَّم الاسم الأتم
                    tgt = s; break
            if tgt:
                break
        if not tgt or tgt not in GSTC_ART_OK:
            continue
        ns = [int(x) for x in re.findall(r"\d{1,3}", nums)]
        if len(set(ns)) != 1:  # «25 ( 25) و 26(» ونحوه: نص مكرر مختلط، لا يُعتمد
            continue
        n = ns[0]
        if n not in I.by_slug[tgt]["nums"]:
            continue
        k = (ci, tgt, n, pn)
        if k in seen:
            continue
        seen.add(k)
        out[ci]["arts"].append([tgt, n, pn])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bog"); ap.add_argument("--gstc"); ap.add_argument("--bog-ocr")
    a = ap.parse_args()
    laws = load_laws()
    I = lawlinks.Index(laws, precedents.ordinal)
    res = {"_": "ربط آلي متحقق منه بين مبادئ المحكمة الإدارية العليا ومدونات اللجان الزكوية والضريبية والجمركية وأنظمة المكتبة؛ انظر tools/doc_links.py.",
           "bog": {}, "gstc": {}}
    if a.gstc:
        cod = json.loads((ROOT / "content/gstc-codices.json").read_text(encoding="utf-8"))["items"]
        res["gstc"] = gstc(I, json.loads(Path(a.gstc).read_text(encoding="utf-8")), cod)
    if a.bog:
        import bog_links
        res["bog"] = bog_links.run(I, laws, json.loads(Path(a.bog).read_text(encoding="utf-8")),
                                   json.loads(Path(a.bog_ocr).read_text(encoding="utf-8")) if a.bog_ocr else None)
    (ROOT / "content/doc-links.json").write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    print("gstc arts", sum(len(v["arts"]) for v in res["gstc"].values()), "bog", len(res["bog"]))


if __name__ == "__main__":
    main()
