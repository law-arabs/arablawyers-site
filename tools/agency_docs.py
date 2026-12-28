#!/usr/bin/env python3
"""وثائق الجهات الحكومية بنصوصها أو بصور صفحاتها الأصلية (content/agency-docs/<الجهة>.json.xz → /docs/).

الاستعمال: python3 tools/agency_docs.py import <مفتاح الجهة> manifest.json [--ocr DIR]
           python3 tools/agency_docs.py stats
manifest.json قائمة: {"id","t","kind","no","h","g","pub","st","sec":[],"page","about","files":[{"name","url","path"}]}
  - path مسار الملف المنزّل (PDF)، وurl رابطه الرسمي، وpub تاريخ نشره في موقع الجهة (هجري) لا تاريخ صدوره.
القواعد:
  - ملف بطبقة نص سليمة: يُنقل نصه كما هو (أفضل ثلاثة مستخرجات بحسب نسبة الكلمات المعروفة في المكتبة) وتُحذف كشيدة الإخراج.
  - ملف مصوَّر أو تالف الخط: تُعرض صور صفحاته الأصلية، ولا تُعرض القراءة الضوئية نصًا، بل تدخل البحث وحده.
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
MAXIMG, GOOD = 130, 0.045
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


def body_text(d, search=False):
    """نص الوثيقة: المعروض وحده، أو معه القراءة الضوئية للبحث."""
    return "\n".join("\n".join(p for p in f.get("text", []) + (f.get("ocr", []) if search else [])) for f in d["files"]).strip()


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
    if "بخ" not in bare:
        return w
    return w.replace("بخ", "تر") if bare.replace("بخ", "تر") in vocab() else w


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
        if not s or len(s) == 1 or "Classification" in s or re.fullmatch(r"[\W\d_]{1,8}", s):
            continue
        out.append(rejoin(s))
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


def read(path):
    """(الوضع، الفقرات، عدد الصفحات)، والوضع text أو scan."""
    import pymupdf
    sys.path.insert(0, str(ROOT / "tools"))
    import import_pdf
    try:
        D = pymupdf.open(path)
    except Exception:
        return "bad", [], 0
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


def job(a):
    key, d, ocr = a
    r = {k: v for k, v in d.items() if k != "files" and v}
    r["files"] = []
    for i, f in enumerate(d["files"]):
        x = {"name": f["name"], "url": f["url"]}
        mode, text, x["n"] = read(f["path"])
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
    a = ap.parse_args()
    if a.cmd == "import":
        assert a.key in AGENCIES
        M = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
        assert len({d["id"] for d in M}) == len(M), "معرّف مكرر"
        (IMG / a.key).mkdir(parents=True, exist_ok=True)
        vocab()
        with ProcessPoolExecutor(os.cpu_count()) as p:
            R = list(p.map(job, [(a.key, d, a.ocr) for d in M]))
        keep = {f"{d['id']}-{i}-{k}.webp" for d in R for i, f in enumerate(d["files"]) for k in range(1, len(f.get("img", [])) + 1)}
        for f in (IMG / a.key).glob("*.webp"):
            if f.name not in keep:
                f.unlink()
        (DIR / f"{a.key}.json.xz").write_bytes(lzma.compress(json.dumps(R, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    for f in sorted(DIR.glob("*.json.xz")):
        k = f.name.split(".")[0]
        c = collections.Counter("نص" if x.get("text") else "صور" if x.get("img") else "رابط" for d in load(k) for x in d["files"])
        print(k, len(load(k)), dict(c), "صور", len(list((IMG / k).glob("*.webp"))), round(sum(x.stat().st_size for x in (IMG / k).glob("*.webp")) / 1e6, 1), "MB")


def same_title(a, b):
    n = lambda s: re.sub(r"[أإآ]", "ا", re.sub(r"[\u064B-\u0652\u0640]", "", s)).replace("ة", "ه").replace("ى", "ي").replace("السعودي", "").strip()
    return difflib.SequenceMatcher(None, n(a), n(b)).ratio()


if __name__ == "__main__":
    main()
