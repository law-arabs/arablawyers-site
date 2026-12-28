"""نصوص ملفات PDF الرسمية المربوطة من الموقع، للبحث فيها صفحةً صفحة.

  python3 tools/pdf_text.py gstc   مدونات اللجان الزكوية والضريبية والجمركية (content/gstc-codices.json)
  python3 tools/pdf_text.py bog    مبادئ المحكمة الإدارية العليا (content/bog-principles.json)
  python3 tools/pdf_text.py bfc    مدونة المبادئ المصرفية والتمويلية (content/bfc-codex.json، يحتاج pdfplumber)

ينزّل كل ملف من موقع الجهة نفسها (gstc.gov.sa وwww.bog.gov.sa)، ويستخرج طبقة النص صفحةً صفحة بـpdftotext،
ويحفظ في content/pdf-text/<kind>/<key>.json.gz: {"url", "pages": [نص الصفحة...], "ok": [هل حروف الصفحة سليمة]}.
الصفحة «غير سليمة» إذا قلّت نسبة كلماتها الموجودة في مفردات مكتبة الأنظمة عن 45% (خط تالف)، فتُفهرس أرقامها فقط ولا يُعرض منها مقتطف.
النص للبحث والإحالة إلى الصفحة في الملف الرسمي؛ لا يُنشر صفحةً في الموقع. إعادة التشغيل تتخطى ما حُفظ (--force لإعادته).
"""
import json, re, subprocess, sys, hashlib, time, gzip
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "pdf-text"
CACHE = Path("/tmp/pdf-cache")
sys.path.insert(0, str(ROOT / "tools"))
import lawsearch as LS  # noqa: E402
from precedents import nums  # noqa: E402

_VOCAB = None


def vocab():
    global _VOCAB
    if _VOCAB is None:
        v = set()
        for f in (ROOT / "content" / "laws").glob("*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for x in d.get("getArticles") or []:
                if isinstance(x, dict):
                    v.update(LS.tokens(x.get("contentAr") or ""))
        _VOCAB = v
    return _VOCAB


def sound(text):
    ws = [w for w in LS.tokens(text) if not w.isdigit()]
    if len(ws) < 8:
        return bool(ws)
    V = vocab()
    return sum(w in V for w in ws) / len(ws) >= 0.45


def fetch(url):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".pdf")
    if not p.exists() or p.stat().st_size < 1000:
        for k in range(3):
            try:
                with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (site search indexer)"}), timeout=300) as r:
                    p.write_bytes(r.read())
                break
            except Exception as e:
                if k == 2:
                    raise
                time.sleep(3 * (k + 1))
    return p


def pages(pdf):
    t = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, text=True, timeout=600).stdout
    t = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", t)
    ps = [re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", x)).strip() for x in t.split("\f")]
    while ps and not ps[-1]:
        ps.pop()
    return ps


def glyph_pages(pdf):
    """نص الصفحات بترتيب الحروف على السطر من اليمين (pdfplumber). pdftotext يعكس الحروف المركبة في هذا الملف
    (المجال ← املجال)، وهنا يُقرأ كل حرف مركب وحدةً واحدة، ثم تُعاد الأرقام إلى اتجاهها."""
    import pdfplumber
    num = re.compile(r"\d+(?:[/.]\d+)*")
    out = []
    with pdfplumber.open(str(pdf)) as d:
        for p in d.pages:
            rows = []
            for c in sorted((c for c in p.chars if c["text"].strip(" ") or c["text"] == " "), key=lambda c: c["bottom"]):
                if re.fullmatch(r"[\u064b-\u0652]+", c["text"]):
                    continue  # التشكيل المنفصل يقع على سطر مستقل
                if rows and c["bottom"] - rows[-1][0] < 5:
                    rows[-1][1].append(c)
                else:
                    rows.append([c["bottom"], [c]])
            lines = []
            for _, cs in rows:
                t = "".join(c["text"] for c in sorted(cs, key=lambda c: -(c["x0"] + c["x1"])))
                t = t.replace("\u0640", "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
                t = re.sub(r"[ \t]+", " ", num.sub(lambda m: m.group()[::-1], t)).strip()
                if t:
                    lines.append(t)
            # ألف التنوين المفصولة عن كلمتها بمسافة في الملف («تأمين ا») تُوصل بها
            out.append(re.sub(r"(?<=[\u0621-\u064a]) ا(?=[ .،؛:)]|$)", "ا", "\n".join(lines), flags=re.M))
            p.close()
    return out


def items(kind):
    if kind == "bfc":
        B = json.loads((ROOT / "content/bfc-codex.json").read_text(encoding="utf-8"))
        return [("codex", B["base"] + quote(B["file"]))]
    if kind == "gstc":
        G = json.loads((ROOT / "content/gstc-codices.json").read_text(encoding="utf-8"))
        return [(Path(p["file"]).stem, G["base"] + quote(p["file"])) for p in G["items"]]
    P = json.loads((ROOT / "content/bog-principles.json").read_text(encoding="utf-8"))["items"]
    return [(hashlib.md5(p["pdf"].encode()).hexdigest()[:12], "https://www.bog.gov.sa" + quote(p["pdf"])) for p in P]


def run(kind, force=False):
    d = OUT / kind
    d.mkdir(parents=True, exist_ok=True)
    done = bad = fail = 0
    for key, url in items(kind):
        f = d / f"{key}.json.gz"
        if f.exists() and not force:
            continue
        try:
            ps = [nums(x)[0] for x in (glyph_pages if kind == "bfc" else pages)(fetch(url))]
        except Exception as e:
            print("تعذر:", url, e); fail += 1
            continue
        ok = [sound(x) for x in ps]
        bad += ok.count(False)
        f.write_bytes(gzip.compress(json.dumps({"url": url, "pages": ps, "ok": ok}, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
        done += 1
        print(f"{key}: {len(ps)} صفحة، سليمة {sum(ok)}")
    print(f"{kind}: حُفظ {done} ملفًا، صفحات غير سليمة {bad}، تعذر {fail}")


if __name__ == "__main__":
    run(sys.argv[1], "--force" in sys.argv)
