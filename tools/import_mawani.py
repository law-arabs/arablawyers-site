"""نصوص وثائق الهيئة العامة للموانئ (content/laws/7300001–7300013) من صفحاتها في mawani.gov.sa، وحذفها دفعة واحدة.

  python3 tools/import_mawani.py مصدر.json    ينشئ الوثائق الثلاث عشرة أو يحدثها
  python3 tools/import_mawani.py --remove     يحذف النصوص كلها وروابط موقع الهيئة والتعاميم (إن طلبت الهيئة الحذف)

الموقع يرد 405 على الحاوية، فيُقرأ من متصفح المالك ويُحفظ ملفًا: {"S": {"رقم الصفحة": {"h1", "url", "b": [كتل]}}}، والكتلة:
["H2|H3|H4", نص] أو ["P", نص] أو ["O|L", مستوى، رقم، نص] أو ["T", عنوان، صفوف [[رأس؟، أعمدة، صفوف، نص]]].
أرقام البنود في الملف آلية لا تظهر في صفحة الهيئة، فلا تُنقل. والبيانات (القرار وتاريخه والنفاذ) من content/ports.json.
يتوقف الاستيراد إذا سقط من نص المصدر حرف.
"""
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from precedents import ordinal  # noqa: E402

INDEX, PORTS = ROOT / "content/laws-index.json", ROOT / "content/ports.json"
BASE = 7300000
SITE = "https://mawani.gov.sa"
IDS = {1: "fees", 2: "agents", 3: "chandlers", 4: "licences", 5: "inspection", 6: "hse", 7: "hse-guide", 8: "operational", 9: "storage",
       10: "leasing", 11: "flag-state", 12: "port-state", 13: "investor-guide"}
CODE = re.compile(r"(?:HSES|SEC|OHS|ENV)-P\.\d+(?:\.\d+)?")
ART = re.compile(r"الماد[ةه]\s+([^:]+?)\s*:\s*(.+)")
GROUP = re.compile(r"(?:القسم|الفصل|الباب)\s+ال\S+")
ORDER = re.compile(r"(?:أولا|ثانيا|ثالثا|رابعا)[ً]?\s*:|(?:أولاً|ثانياً|ثالثاً|رابعاً)\s*:")


# عيوب في صفحة الهيئة نفسها تلزم القارئ
NOTES = {1: "لا يظهر في صفحة الهيئة عنوان «الجدول (ب)» الذي تحيل إليه البنود، ومحتواه وارد بعد الجدول (أ)؛ فيُرجع إلى الملف الأصلي في تحديد أوله وقسميه."}


def number(t):
    return ordinal(re.sub(r"^الواحد[ةه]?(?= و)", "الحادية", t))


def clean(t):
    t = re.sub("[\ufb50-\ufdff\ufe70-\ufefc]+", lambda m: unicodedata.normalize("NFKC", m.group()), t)  # حروف مرسومة بأشكالها لا يجدها البحث
    t = re.sub(r"[ \t\u00a0]+", " ", re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]", "", t)).strip()
    return re.sub(r"^\)([^()]+)\($", r"(\1)", t)  # قوسان معكوسان في خلية جدول بصفحة الهيئة


def blocks(raw):
    """كتل المصدر بلا صف التواصل، والبنود بلا أرقامها الآلية."""
    out = []
    for x in raw:
        if x[0] == "X":
            continue
        if x[0] == "T":
            out.append(["t", [[[c[0], c[1], c[2], clean(c[3])] for c in r] for r in x[2]]])
        elif x[0] in "OL":
            if clean(x[3]):
                out.append(["i", x[1], clean(x[3])])
        elif clean(x[1]):
            out.append(["h" if x[0][0] == "H" else "p", clean(x[1])])
    return out


def plain(b):
    if b[0] == "t":
        return "\n".join(" | ".join(c[3].replace("\n", " ") for c in r if c[3]) for r in b[1])
    return (f"{b[3]}- " if b[0] == "i" and len(b) > 3 and b[3] else "") + b[2 if b[0] == "i" else 1]


def split_articles(B):
    """[(رقم، تسمية، عنوان، فصل، كتل)]: المواد، وما قبلها «المقدمة»، وما بعدها ملاحق."""
    units, sec, i = [], None, 0
    cur = [0, "المقدمة وبيانات الإصدار", None, None, []]
    seen = 0
    while i < len(B):
        k, t = B[i][0], B[i][-1]
        m = ART.fullmatch(t) if k == "h" else None
        n = number(m.group(1)) if m else None
        if n:
            units.append(cur); cur = [n, None, m.group(2), sec, []]; seen = n
        elif k in "hp" and GROUP.fullmatch(t) and i + 1 < len(B) and B[i + 1][0] in "hp":
            nxt = B[i + 1][-1]
            two = not ART.fullmatch(nxt) and len(nxt) < 60
            sec = f"{t}: {nxt}" if two else t
            i += 1 if two else 0
        elif k == "h" and ORDER.match(t) and i + 1 < len(B) and B[i + 1][0] == "h" and ART.fullmatch(B[i + 1][-1]):
            sec = t
        elif k == "h" and seen and re.match(r"الملحق|ملاحق|الضوابط التشغيلية للأنشطة", t):
            units.append(cur); cur = [901 + sum(1 for u in units if u[0] > 900), t, None, None, []]
        else:
            cur[4].append(B[i])
        i += 1
    units.append(cur)
    return [u for u in units if u[4] or u[0]]


def split_heads(B):
    """وثيقة بلا مواد: قسم لكل عنوان رئيس."""
    units, cur = [], [None, "المقدمة", None, None, []]
    for b in B:
        if b[0] == "h2":
            units.append(cur); cur = [None, b[1], None, None, []]
        else:
            cur[4].append(b)
    units.append(cur)
    return [[n, *u[1:]] for n, u in enumerate((u for u in units if u[4] or u[1] != "المقدمة"), 1)]


def split_guide(B):
    """دليل المعايير: قسم لكل معيار برمزه (HSES-P.02)، وعنوانه السطر الذي قبل الرمز."""
    units, sec, cur = [], None, [None, "المقدمة", None, None, []]
    i = 0
    while i < len(B):
        k, t = B[i][0], B[i][-1]
        if k in "hp" and re.fullmatch(r"الباب ال\S+", t):
            sec = f"{t}: {B[i + 1][-1]}"; i += 2
            continue
        if k in "hp" and CODE.fullmatch(t):
            title = []
            while cur[4] and cur[4][-1][0] in "hp" and len(title) < 2 and len(cur[4][-1][1]) < 90 and (not title or cur[4][-1][0] == "h"):
                title.insert(0, cur[4].pop()[1])
            units.append(cur); cur = [None, t, " ".join(title) or None, sec, []]
        elif k in "hp" and t.startswith("استمارات ونماذج المعايير"):
            units.append(cur); cur = [None, t, None, sec, []]
        else:
            cur[4].append(B[i])
        i += 1
    units.append(cur)
    return [[n, *u[1:]] for n, u in enumerate((u for u in units if u[4] or u[2]), 1)]


def decision(d):
    last = next((v for v in reversed(d["v"]) if v[2]), None)
    s = f"{last[1]} رقم ({last[2]}) وتاريخ {last[3]}، {last[0]}" if last else ""
    if not s and d["v"]:
        s = f"{d['v'][-1][0]} وتاريخ {d['v'][-1][3]}"
    return "، وآخر تعديل للأجور: ".join(filter(None, [d.get("dec"), s]))


def convert(n, src, d, now, order):
    raw = src["b"]
    B = blocks(raw)
    if n in (1, 13):
        heads = {clean(x[1]) for x in raw if x[0] == "H2"}
        U = split_heads([["h2", b[1]] if b[0] == "h" and b[1] in heads else b for b in B])
    else:
        U = split_guide(B) if n == 7 else split_articles(B)
    lid = BASE + n
    secs = list(dict.fromkeys(u[3] for u in U if u[3]))
    A = [{"id": lid * 10000 + u[0], "lawId": lid, "sectionId": lid * 1000 + secs.index(u[3]) if u[3] else None, "chapterId": None, "articleNumber": u[0],
          **({"label": u[1]} if u[1] else {}), "articleTitleAr": u[2], "articleTitleEn": None,
          "contentAr": "\n".join(filter(None, map(plain, u[4]))), "notesAr": None, "blocks": u[4]} for u in U]
    # لا يسقط من المصدر حرف: مجموع حروف العناوين والكتل يساوي حروفه
    letters = lambda t: re.sub(r"[^\w]", "", clean(t))
    want = sum(len(letters(c[3])) for x in raw if x[0] == "T" for r in x[2] for c in r) + sum(len(letters(x[-1])) for x in raw if x[0] not in "TX")
    got = sum(len(letters(plain(b))) for a in A for b in a["blocks"]) + sum(len(letters(s)) for s in secs) + sum(len(letters(a["articleTitleAr"] or "")) for a in A) \
        + sum(len(letters(a["label"])) for a in A if a.get("label") and a["label"] not in ("المقدمة", "المقدمة وبيانات الإصدار")) \
        + sum(len(letters(ART.fullmatch(clean(x[1])).group(1))) + 6 for x in raw if x[0][0] == "H" and ART.fullmatch(clean(x[1])) and number(ART.fullmatch(clean(x[1])).group(1)))
    if want != got:
        raise SystemExit(f"{d['t']}: حروف المصدر {want} وحروف الناتج {got}")
    arts = sum(1 for a in A if not a.get("label"))
    seq = arts == 0
    slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s]", "", d["t"])).strip("_")
    dec = decision(d)
    few = 3 <= (arts or len(A)) <= 10
    unit = ("مواد" if few else "مادة") if arts else "أقسام" if few else "قسمًا"
    meta = {"id": lid, "slug": slug, "titleAr": d["t"], "titleEn": None,
            "descriptionAr": f"نص {d['t']} كما نشرته الهيئة العامة للموانئ{f' ({dec})' if dec else ''}، {arts or len(A)} {unit}.",
            "sourceUrl": f"{SITE}/regulations/authority-regulations/{n}", "pdfUrl": f"{SITE}/documents/authority-regulations/{n}/ar/download.pdf",
            "importedFrom": "mawani", "boeFolder": "المواصلات والاتصالات", "boeKind": "لائحة", "issuingAuthority": "الهيئة العامة للموانئ",
            "sortOrder": order, "updatedAt": now, "unitCount": arts or len(A), "unitAr": unit, **({"boeDecree": dec} if dec else {}), **({"seqNumbers": True} if seq else {}),
            **({"noteAr": NOTES[n]} if n in NOTES else {}), **({"effectAr": d["eff"]} if d.get("eff") else {}), "portsId": d["id"]}
    S = [{"id": lid * 1000 + i, "lawId": lid, "sectionNumber": i + 1, "titleAr": s, "titleEn": None, "sortOrder": i} for i, s in enumerate(secs)]
    return meta, {"law": meta, "getSections": S, "getChapters": [], "getArticles": A, "getAttachments": []}


def dump(p, o, indent=1):
    p.write_text(json.dumps(o, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")


def drop(origin):
    """يحذف من المكتبة كل وثيقة مصدرها origin ومعها تعديلاتها المدمجة، ويعيد عددها."""
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    gone = {x["id"] for x in idx if x.get("importedFrom") == origin}
    for i in gone:
        (ROOT / f"content/laws/{i}.json").unlink(missing_ok=True)
    dump(INDEX, [x for x in idx if x["id"] not in gone])
    am = ROOT / "content/uqn-amendments.json"
    am.write_text("[\n" + ",\n".join(" " + json.dumps(e, ensure_ascii=False) for e in json.loads(am.read_text(encoding="utf-8")) if e["law"] not in gone) + "\n]\n", encoding="utf-8")
    return len(gone)


def remove():
    n = drop("mawani")
    J = json.loads(PORTS.read_text(encoding="utf-8"))
    J["links"] = False
    for c in J["circulars"]:
        c.pop("f", None)
    dump(PORTS, J)
    print(f"حُذفت {n} وثيقة، وأُزيلت روابط موقع الهيئة. بقيت بطاقات التعريف وعناوين التعاميم في /ports/")


def main(path):
    src = json.loads(Path(path).read_text(encoding="utf-8"))["S"]
    docs = {d["id"]: d for d in json.loads(PORTS.read_text(encoding="utf-8"))["docs"]}
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    old = {x["id"]: x for x in idx}
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for n, pid in IDS.items():
        o = old.get(BASE + n)
        meta, data = convert(n, src[str(n)], docs[pid], now, o["sortOrder"] if o else 100 + len(idx))
        if any(x["slug"] == meta["slug"] and x["id"] != meta["id"] for x in idx):
            raise SystemExit(f"الاسم مستعمل: {meta['slug']}")
        idx = [x for x in idx if x["id"] != meta["id"]] + [meta]
        dump(ROOT / f"content/laws/{meta['id']}.json", data, None)
        print(meta["id"], meta["titleAr"], f"{meta['unitCount']} {meta['unitAr']}", len(data["getArticles"]))
    dump(INDEX, idx)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    remove() if sys.argv[1] == "--remove" else main(sys.argv[1])
