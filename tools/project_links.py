"""يربط كل مشروع مطروح في «استطلاع» بالنظام أو اللائحة القائمة، وبما نُشر بعد طرحه بالاسم نفسه أو معدِّلًا له.

match(projects, links) ← قائمة لكل مشروع: [(النوع، (law|ord، المعرف))]
  now     وثيقة بالاسم نفسه نُشرت قبل الطرح (القائم الذي يستبدله المشروع أو يعدله)
  after   وثيقة بالاسم نفسه نُشرت بعد الطرح
  amended أداة لاحقة للطرح عدّلت الوثيقة القائمة (لمشروعات «تعديل ...» وحدها)
  parent  النظام الذي يصدر المشروع لائحةً له
المطابقة باسم الوثيقة كاملًا بعد توحيد الرسم، لا بالتقريب.
"""
import datetime
import re

from legal_links import APPROVE, date, norm

VERB = re.compile(r"^(?:مشروع|تعديلات|التعديلات|التعديل|تعديل|تحديث|مراجعة|تطوير|إعادة صياغة|استبدال)\s+(?:المقترحة?\s+)?(?:على\s+|في\s+)?(?:بعض\s+)?(?:مواد\s+|أحكام\s+)?(?:(?:المادة|المادتين|المواد|الفقرة|البند)\b.*?\s(?:من|في)\s+)?(?:مشروع\s+)?")
def approx(k):
    """تاريخ ميلادي تقريبي من الهجري (للترتيب الزمني وحده)."""
    return datetime.date(622, 7, 16) + datetime.timedelta(days=int((k[0] - 1) * 354.367 + (k[1] - 1) * 29.53 + k[2])) if k else None


def doc_date(L, kind, i):
    if kind == "ord":
        g = L.orders[i].get("greg")
        return datetime.date.fromisoformat(g) if g else approx(date(L.orders[i]["docDate"]))
    x = L.laws[i]
    m = re.search(r"\((\d+)-(\d+)-(\d{4})م\)", x.get("uqnDate") or "")
    if m:
        return datetime.date(int(m[3]), int(m[2]), int(m[1]))
    m = re.search(r"\d{1,4}\s*/\s*\d{1,2}\s*/\s*\d{1,4}", x.get("boeDecree") or "")
    return approx(date(m[0])) if m else None


def match(P, L):
    names = {}
    for i, x in L.laws.items():
        if L.st.get(i, {}).get("k") in ("mix", "same"):
            continue
        names.setdefault(norm(x["titleAr"]), []).append(("law", i))
    onames = {}
    for u, d in L.orders.items():
        t = APPROVE.sub("", d["title"])
        if t != d["title"] or re.match(r"^(?:نظام|لائحة|اللائحة|قواعد|القواعد|ضوابط|تنظيم)", t):
            onames.setdefault(norm(t), []).append(("ord", u))
    laws_only = sorted((n for n in names if n.startswith("نظام ") and len(n) > 9), key=len, reverse=True)
    out = []
    for p in P:
        full = " ".join(p["name"].replace("ـ", "").split())
        core = VERB.sub("", full, 1)
        amend, n, day = core != full, norm(core), datetime.date.fromisoformat(p["greg"])
        r = []
        hits = names.get(n, [])
        for h in hits + ([] if hits else onames.get(n, [])):
            d = doc_date(L, *h)
            if d and abs((d - day).days) > 3:
                r.append(("after" if d > day else "now", h))
        for h in [h for k, h in r if k == "now"]:
            for kind, src, art, q in L.inb.get(h, ()):
                d = doc_date(L, *src)
                if amend and src[0] == "ord" and kind in ("amend", "part") and d and d > day:
                    r.append(("amended", src))
        if not r:
            for k in laws_only:
                if re.search(r"(?:^|\s)ل?" + re.escape(k) + r"(?:\s|$)", n) and n != k:
                    r = [("parent", h) for h in names[k]]
                    break
        out.append(list(dict.fromkeys(r)))
    return out
