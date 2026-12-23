#!/usr/bin/env python3
"""حالة سريان وثائق أم القرى (content/orders بلا حقل valid) من قائمتي المركز الوطني للوثائق والمحفوظات.

  python3 tools/ncar_validity.py ملف.txt ... [--write]
المدخل صفوف «الحالة|الرقم|النوع@1448/07/06|العنوان» من /api/documents/list و/api/treaties/list (الجمع من متصفح المالك، الطريقة في AGENTS.md).
المطابقة بالرقم والتاريخ الكاملين معًا. ولا تُثبت الحالة إلا إذا:
  - اتفقت كل وثائق المركز التي تحمل الرقم والتاريخ نفسيهما على حالة واحدة،
  - واتفق النوع أو العنوان؛ ويلزم العنوان في القرارات الوزارية وقرارات الجهات ذات الرقم القصير لأن أرقامها تتكرر بين الجهات.
وأنظمة المكتبة المنقولة من غير هيئة الخبراء تُطابق بالاسم نفسه مع قرب تاريخ الأداة من تاريخ النشر (أو بالرقم والتاريخ لما نُقل من المركز)،
ولا يُكتب منها إلا «سارية»؛ وما يورده المركز «غير سارية» يُطبع للمراجعة ثم يُثبت يدويًا في content/law-status.json، لأن المركز يصف بذلك
أيضًا ما لم يبدأ العمل به، وقد تختلف النسخة.
الناتج content/ncar-validity.json: {uid: {valid, t: عنوان الوثيقة في المركز}} و«_laws» [معرفات الأنظمة السارية] و«_date» تاريخ القراءة.
"""
import collections
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from legal_links import norm, pub_date  # noqa: E402

ALIAS = {"الموافقات والتوجيهات الكريمة": "أمر سامي", "قرار إداري": "قرار مجالس وهيئات"}
UNIQUE = ("مرسوم ملكي", "أمر ملكي", "أمر سامي", "قرار مجلس الوزراء")


def key(n):
    return tuple(sorted(re.findall(r"[ء-يA-Za-z]+|\d+", n or "")))


def day(s):
    a = [int(x) for x in re.findall(r"\d+", s or "")]
    return None if len(a) != 3 else tuple(a) if a[0] > 1000 else (a[2], a[1], a[0])


def sim(a, b):
    A, B = ({w for w in norm(x).split() if len(w) > 2} for x in (a, b))
    return len(A & B) / max(1, min(len(A), len(B)))


def greg(h):
    """تاريخ ميلادي تقريبي (± يومين) لتاريخ هجري (سنة، شهر، يوم)."""
    return datetime.date(622, 7, 19) + datetime.timedelta(days=int((h[0] - 1) * 354.367 + (h[1] - 1) * 29.53 + h[2] - 1))


def laws(idx):
    by = collections.defaultdict(list)
    for (n, d), hs in idx.items():
        for v, typ, t in hs:
            by[norm(t)].append((v, d, n))
    ok = []
    for x in json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")):
        src = x.get("importedFrom")
        if src == "boe":
            continue
        hits, p, dec = by.get(norm(x["titleAr"]), []), pub_date(x), x.get("boeDecree") or ""
        if p:
            hits = [h for h in hits if h[1] and -5 <= (p - greg(h[1])).days <= 240]
        elif src == "ncar":
            m = re.search(r"رقم \((.+?)\) وتاريخ ([\d/]+)", dec)
            hits = [h for h in hits if m and h[2] == key(m[1]) and h[1] == day(m[2])]
        else:
            continue
        st = {h[0] for h in hits}
        if st == {"سارية"}:
            ok.append(x["id"])
        elif st:
            print("  غير سارية أو مختلفة:", x["id"], x["titleAr"], st)
    return ok


def main():
    idx = collections.defaultdict(list)
    for f in (a for a in sys.argv[1:] if not a.startswith("--")):
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            v, n, ap, t = line.split("|", 3)
            for one in ap.split(";"):
                typ, _, d = one.partition("@")
                idx[key(n), day(d)].append((v, ALIAS.get(typ, typ), t))
    out, c = {}, collections.Counter()
    for f in sorted((ROOT / "content/orders").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        k = key(d.get("number")), day(d.get("docDate"))
        if d.get("valid") or not all(k):
            continue
        hits = idx.get(k, [])
        if not hits:
            c["بلا مقابل"] += 1
            continue
        if len({h[0] for h in hits}) > 1:
            c["وثائق مختلفة الحالة"] += 1
            continue
        s, same, v, t = max((sim(d["title"], h[2]), h[1] == d["type"], h[0], h[2]) for h in hits)
        same = any(h[1] == d["type"] for h in hits)
        big = len(re.sub(r"\D", "", d["number"])) >= 4
        if s >= .5 or (same and (d["type"] in UNIQUE or big or s >= .2)):
            out[d["uid"]] = {"valid": v, "t": t}
            c[v] += 1
        else:
            c["مشتبه"] += 1
    law_ok = laws(idx)
    print(dict(c), "أنظمة المكتبة السارية:", len(law_ok))
    if "--write" in sys.argv:
        out["_laws"] = law_ok
        out["_date"] = datetime.date.today().isoformat()
        (ROOT / "content/ncar-validity.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
