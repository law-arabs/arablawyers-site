"""سحب نصوص جهة بعينها من الموقع كله (إن طلبت الحذف وقرره المالك)، في /docs/ وخارجها.

  python3 tools/withdraw.py                    عدد نصوص كل جهة ومواضعها
  python3 tools/withdraw.py bog                تجربة: ما يُحذف، بلا تغيير
  python3 tools/withdraw.py bog --write        الحذف، ثم build.py وPR
  python3 tools/withdraw.py bog --write --only docs,rulings     أقسام منها فقط

نص كل مادة وأمر يُستبدل بعبارة STUB، وتبقى بطاقته: العنوان والرقم والتاريخ والرابط الرسمي، فلا تنكسر الإحالات إليه. والأحكام تُحذف صفحاتها.
الأقسام: laws (المكتبة) وorders (الأوامر والتعاميم) وrulings (الأحكام والقرارات) وdocs (وثائق /docs/، تُخفى بـcontent/withdrawn.json).
لا يمس فهارس العناوين والروابط الرسمية بلا نصوص (circulars.json وports.json وبطاقات bog-ahkam)، ولا ما نُقل النص نفسه من مصدر آخر.
التراجع قبل الدمج: git checkout -- content. والنص يبقى في تاريخ المستودع العام على GitHub بعد الحذف.
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import agency_docs as AD  # noqa: E402
from import_mawani import INDEX, dump  # noqa: E402

C = ROOT / "content"
NAMES = {k: v[0] for k, v in AD.AGENCIES.items()} | {"mawani": "الهيئة العامة للموانئ", "crsd": "لجان الفصل في منازعات الأوراق المالية"}
HOSTS = {k: urlparse(v[1]).netloc.removeprefix("www.") for k, v in AD.AGENCIES.items()} | {"mawani": "mawani.gov.sa", "boe": "laws.boe.gov.sa", "moj": "laws.moj.gov.sa"}
RULINGS = {"moj": ["moj-full/*.xz", "moj-ahkam/*.gz", "precedents/نظام*.json"], "bog": ["bog-text/*.xz", "bog-principles.json"], "crsd": ["crsd/*.gz"],
           "gstc": ["pdf-text/gstc/*.gz", "gstc-codices.json"]}
PAGES = {"moj": ["/hukm/", "/ahkam/"], "crsd": ["/crsd/"], "gstc": ["/gstc-codices/"]}  # صفحات أقسام تخلو كلها، فيكتب البناء مكانها إشعارًا
STUB = "سُحب النص من هذا الموقع، ويُطلع عليه في موقع الجهة الرسمي عبر الرابط أعلى الصفحة."
WITHDRAWN = C / "withdrawn.json"


def host(u):
    return urlparse(u or "").netloc.removeprefix("www.")


def scan():
    """{الجهة: {القسم: ما يُحذف}}"""
    out = {k: {"laws": [], "orders": [], "rulings": [], "docs": 0} for k in NAMES}
    by = {h: k for k, h in HOSTS.items()}
    for x in json.loads(INDEX.read_text(encoding="utf-8")):
        if k := by.get(host(x.get("sourceUrl"))):
            out[k]["laws"].append(x)
    for f in sorted((C / "orders").glob("*.json")):
        if k := by.get(host(json.loads(f.read_text(encoding="utf-8")).get("url"))):
            out[k]["orders"].append(f)
    for k, gs in RULINGS.items():
        out[k]["rulings"] = [f for g in gs for f in sorted(C.glob(g))]
    off = AD.withdrawn()
    for f in AD.DIR.glob("*.json.xz"):
        k = f.name.split(".")[0]
        if k not in off:
            out[k]["docs"] = len(AD.load(k))
    return out


def withdraw(key, got, only):
    if "laws" in only and got["laws"]:
        for x in got["laws"]:
            f = C / f"laws/{x['id']}.json"
            d = json.loads(f.read_text(encoding="utf-8"))
            for a in d["getArticles"]:
                for k in ("blocks", "amendAr", "amendLater", "amendLaterSrc", "contentEn", "notesEn"):
                    a.pop(k, None)
                a.update(contentAr=STUB, notesAr=None, articleTitleAr=None, articleTitleEn=None)
            d["getAttachments"] = []
            dump(f, d, None)
        if key == "mawani":
            J = json.loads((C / "ports.json").read_text(encoding="utf-8"))
            J["links"] = False
            for c in J["circulars"]:
                c.pop("f", None)
            dump(C / "ports.json", J)
    if "orders" in only:
        for f in got["orders"]:
            dump(f, json.loads(f.read_text(encoding="utf-8")) | {"body": f"<p>{STUB}</p>"}, None)
    if "rulings" in only:
        for f in got["rulings"]:
            if f.name in ("bog-principles.json", "gstc-codices.json"):  # يقرؤهما البناء، فيُفرغان
                dump(f, json.loads(f.read_text(encoding="utf-8")) | {"items": []})
            else:
                f.unlink()
    J = json.loads(WITHDRAWN.read_text(encoding="utf-8"))
    if "docs" in only and got["docs"]:
        J["agencies"] = sorted({*J["agencies"], key})
    if "rulings" in only and key in PAGES:
        J["pages"] = sorted({*J.get("pages", []), *PAGES[key]})
    if J != json.loads(WITHDRAWN.read_text(encoding="utf-8")):
        WITHDRAWN.write_text(json.dumps(J, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("key", nargs="?", choices=sorted(NAMES))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--only", default="laws,orders,rulings,docs")
    a = ap.parse_args()
    S = scan()
    only = set(a.only.split(","))
    if bad := only - {"laws", "orders", "rulings", "docs"}:
        ap.error(f"قسم غير معروف: {bad}")
    for k in [a.key] if a.key else sorted(S, key=lambda k: -sum(v if isinstance(v, int) else len(v) for v in S[k].values())):
        g = S[k]
        print(f"{k:7} {NAMES[k]}: المكتبة {len(g['laws'])}، الأوامر {len(g['orders'])}، ملفات الأحكام {len(g['rulings'])}، الوثائق {g['docs']}")
    if a.key:
        for x in S[a.key]["laws"] if "laws" in only else []:
            print("  -", x["titleAr"])
        if a.write:
            withdraw(a.key, S[a.key], only)
            print("سُحب. الآن: python3 build.py ثم راجع الصفحات وافتح PR")


if __name__ == "__main__":
    main()
