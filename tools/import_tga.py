"""نصوص اللوائح البحرية (content/laws/740xxxx) من صفحاتها في موقع الهيئة العامة للنقل (tga.gov.sa)، وحذفها دفعة واحدة.

  python3 tools/import_tga.py مصدر.json    ينشئ اللوائح المذكورة في DOCS أو يحدثها
  python3 tools/import_tga.py --remove     يحذفها كلها (إن طلبت الهيئة الحذف)

لا يُفتح الموقع من بيئة التشغيل، فيُقرأ من متصفح المالك ويُحفظ ملفًا: {"رقم الصفحة": {"t", "up", "o": [[PART|ART|X، عنوان، كتل]]}}،
والكتل كما في tools/import_mawani.py، إلا أن أرقام البنود هنا ظاهرة في صفحة الهيئة فتُنقل. C تتمة البند السابق.
شروط الموقع (tga.gov.sa/ar/terms-of-use، روجعت 28 ديسمبر 2026) لا تمنع النسخ ولا الربط.
"""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from import_mawani import INDEX, clean, drop, dump, number, plain  # noqa: E402

BASE = 7400000
SITE = "https://tga.gov.sa/ar/regulations/regulation/"
AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
# رقم الصفحة: (أداة الاعتماد، النفاذ، ملاحظة). الأدوات من القرارات المنشورة في أم القرى (p17698، p17699، p19184)
DOCS = {
    2181: ("", "يُعمل بها من تاريخ اعتمادها بقرار من رئيس الهيئة (المادة الثانية عشرة).", ""),
    2183: ("", "يُعمل بها بعد ثلاثين يومًا من تاريخ نشرها (المادة 17).", ""),
    2184: ("", "", "وافق مجلس إدارة الهيئة بالقرار رقم (4/2/2021/3) وتاريخ 10/04/1443هـ على تعديلات عليها لم يظهر نصها مع القرار المنشور، ولا تبيّن صفحة الهيئة هل أُدرجت في هذا النص."),
    2186: ("قرار وزير النقل رقم (201/41/1) وتاريخ 22/8/1441هـ", "يُعمل بها بعد ثلاثين يومًا من تاريخ نشرها (المادة التاسعة والأربعون).",
           "أضاف قرار وزير النقل رقم (172/43/1) وتاريخ 09/05/1443هـ المادة السادسة والأربعين مكرر، وليست في صفحة الهيئة."),
    2187: ("قرار وزير النقل رقم (200/41/1) وتاريخ 22/8/1441هـ", "يُعمل بها بعد ثلاثين يومًا من تاريخ نشرها (المادة الحادية والعشرون).", "لا توجد في صفحة الهيئة مادة عاشرة."),
    3279: ("", "", ""),
    3354: ("", "تدخل حيز النفاذ من تاريخ نشرها (المادة 22).", "وردت المادة (19) في صفحة الهيئة بعد المادة (22)، ورُتبت هنا بحسب رقمها."),
    3399: ("قرار رئيس الهيئة العامة للنقل رقم (200/43/1) وتاريخ 08/06/1443هـ", "نافذة من تاريخ نشرها (المادة التاسعة عشرة).", ""),
    3511: ("", "", ""),
    3512: ("قرار رئيس الهيئة العامة للنقل رقم (7178) وتاريخ 22/1/1440هـ", "", ""),
    4809: ("", "", ""),
}
HEAD = re.compile(r"الماد[ةه]\s*(?:\(\s*(\d+)\s*\)|(\d+)|(ال[^\s:]+(?:\s+(?:عشرة?|وال[^\s:]+))?))\s*:?\s*(.*)")


def blocks(raw):
    out = []
    for b in raw:
        if b[0] == "T":
            out.append(["t", [[[c[0], c[1], c[2], clean(c[3])] for c in r] for r in b[1]]])
        elif b[0] in "OLC":
            out.append(["i", b[1] + (b[0] == "C"), clean(b[3]), b[2] if b[0] == "O" else 0])
        else:
            out.append(["h" if b[0] == "H" else "p", clean(b[1])])
    return out


def convert(n, src, now, order):
    dec, eff, note = DOCS[n]
    title, lid = clean(src["t"]), BASE + n
    secs, A, sec, extra = [], [], None, 900
    numbered = sum(bool(HEAD.fullmatch(clean(x[1]).translate(AR))) for x in src["o"]) > 2
    for kind, t, raw in src["o"]:
        t, B = clean(t), blocks(raw)
        m = HEAD.fullmatch(t.translate(AR))
        num = (int(m.group(1) or m.group(2)) if m.group(1) or m.group(2) else number(m.group(3))) if m else None
        if not B:
            secs.append(t); sec = len(secs) - 1
            continue
        if num:
            label, head = None, t[len(t) - len(m.group(4)):].strip(" :") or None
        else:
            extra += 1
            num, label, head = (extra if numbered else len(A) + 1), t, None
        A.append({"id": lid * 10000 + num, "lawId": lid, "sectionId": lid * 1000 + sec if sec is not None else None, "chapterId": None, "articleNumber": num,
                  **({"label": label} if label else {}), "articleTitleAr": head, "articleTitleEn": None, "contentAr": "\n".join(map(plain, B)), "notesAr": None, "blocks": B})
    if n == 3354:
        A.sort(key=lambda a: a["articleNumber"])
    nums = [a["articleNumber"] for a in A]
    if len(set(nums)) != len(nums) or nums != sorted(nums) and extra == 900:
        raise SystemExit(f"{title}: ترقيم غير متسلسل {nums}")
    arts = sum(1 for a in A if not a.get("label"))
    few = 3 <= (arts or len(A)) <= 10
    slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s]", "", title)).strip("_")
    while len(slug.encode()) > 180:
        slug = slug.rsplit("_", 1)[0]
    meta = {"id": lid, "slug": slug, "titleAr": title, "titleEn": None,
            "descriptionAr": f"نص {title} كما نشرته الهيئة العامة للنقل{f' ({dec})' if dec else ''}، {arts or len(A)} {('مواد' if few else 'مادة') if arts else 'أقسام' if few else 'قسمًا'}.",
            "sourceUrl": f"{SITE}{n}", "importedFrom": "tga", "boeFolder": "المواصلات والاتصالات", "boeKind": "لائحة", "issuingAuthority": "الهيئة العامة للنقل",
            "sortOrder": order, "updatedAt": now, "unitCount": arts or len(A), "unitAr": ("مواد" if few else "مادة") if arts else "أقسام" if few else "قسمًا",
            **({"boeDecree": dec} if dec else {}), **({} if arts else {"seqNumbers": True}), **({"effectAr": eff} if eff else {}), **({"noteAr": note} if note else {}),
            **({"pageDate": src["up"]} if src.get("up") else {})}
    S = [{"id": lid * 1000 + i, "lawId": lid, "sectionNumber": i + 1, "titleAr": s, "titleEn": None, "sortOrder": i} for i, s in enumerate(secs)]
    return meta, {"law": meta, "getSections": S, "getChapters": [], "getArticles": A, "getAttachments": []}


def main(path):
    src = json.loads(Path(path).read_text(encoding="utf-8"))
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    old = {x["id"]: x for x in idx}
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for n in DOCS:
        o = old.get(BASE + n)
        meta, data = convert(n, src[str(n)], now, o["sortOrder"] if o else 100 + len(idx))
        if any(x["slug"] == meta["slug"] and x["id"] != meta["id"] for x in idx):
            raise SystemExit(f"الاسم مستعمل: {meta['slug']}")
        idx = [x for x in idx if x["id"] != meta["id"]] + [meta]
        dump(ROOT / f"content/laws/{meta['id']}.json", data, None)
        print(meta["id"], meta["titleAr"], meta["unitCount"], meta["unitAr"], [a["articleNumber"] for a in data["getArticles"] if a.get("label")])
    dump(INDEX, idx)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--remove":
        print(f"حُذفت {drop('tga')} لائحة")
    else:
        main(sys.argv[1])
