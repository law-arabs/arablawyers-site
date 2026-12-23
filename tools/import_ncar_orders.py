#!/usr/bin/env python3
"""ينقل القرارات والأوامر والاتفاقيات من المركز الوطني للوثائق والمحفوظات (ncar.gov.sa) إلى قسم «الأوامر والتعاميم» (content/orders/).

المدخل ملف JSON يُجمع من متصفح المالك (الطريقة في AGENTS.md): {مفتاح: {t, n, dt, tool, org, cat, valid, uq, uqd, nupd, body, url}}
حيث body نص content_ar الرسمي بعد حذف الخصائص والوسوم غير البنيوية، ومفتاح «d…» للأنظمة واللوائح و«t…» للاتفاقيات.
  python3 tools/import_ncar_orders.py ncar_all.json [--write]
  python3 tools/import_ncar_orders.py new.json --add     (المتابعة اليومية: يضيف الجديد وحده ولا يمس الملفات السابقة)
تنبيه: --write يحذف كل ملفات n*.json ويعيد كتابتها من المدخل، فلا يُستعمل إلا مع الجمع الكامل.

يُستبعد: ما نُقل إلى مكتبة الأنظمة (نفس رابط المصدر أو الاسم)، وما في قسم الأوامر من أم القرى (نفس الرقم وسنة المستند أو نفس العنوان).
النص لا يُعدَّل: يُمرَّر بـclean_html نفسها التي تنقل من أم القرى. uid = «n» + ترتيب ثابت من رابط المصدر.
"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_orders as IO

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content" / "orders"
BASE = "https://ncar.gov.sa/document-details/"
AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
TYPES = {"قرار مجلس الوزراء": "قرار مجلس الوزراء", "قرار مجالس وهيئات": "قرار مجالس وهيئات", "قرار وزاري": "قرار وزاري",
         "مرسوم ملكي": "مرسوم ملكي", "أمر ملكي": "أمر ملكي", "أمر سامي": "أمر سامي", "قرار إداري": "قرار إداري",
         "الموافقات والتوجيهات الكريمة": "أمر سامي"}


def nt(s):
    s = re.sub(r"[\u064b-\u0652\u0640]", "", s or "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        s = s.replace(a, b)
    s = re.sub(r"\s*(لعام\s*)?\d{4}\s*(هـ|ه)?\s*$", "", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def hij(s):
    """«١٤٤٧/٠٨/١٨» ← «1447-8-18» بصيغة قسم الأوامر."""
    m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})", (s or "").translate(AR))
    return f"{m.group(1)}-{int(m.group(2))}-{int(m.group(3))}" if m else ""


def uid_of(d):
    return "n" + hashlib.sha1((d["t"] + "|" + (d.get("n") or "") + "|" + (d.get("dt") or "")).encode()).hexdigest()[:10]


def main():
    G = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    write, add = "--write" in sys.argv, "--add" in sys.argv
    laws = json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8"))
    lawt = {nt(L["titleAr"].replace("_", " ")) for L in laws}
    lawu = {L.get("sourceUrl") for L in laws}
    old = [json.loads(p.read_text(encoding="utf-8")) for p in DIR.glob("*.json")]
    uqn = [o for o in old if o.get("source") != IO_SRC]
    seen_t = {nt(o["uqnTitle"]) for o in uqn} | {nt(o["title"]) for o in uqn}
    def yr(o):
        m = re.search(r"1[34]\d\d", (o.get("docDate") or "").translate(AR))
        return m.group(0) if m else o["hijri"][:4]
    seen_n = {(re.sub(r"\s+", "", o["number"].translate(AR)), yr(o)) for o in uqn if o["number"]}
    out, skip = [], {"law": 0, "uqn": 0}
    for k, d in G.items():
        if not d:
            continue
        t = re.sub(r"\s+", " ", d["t"]).strip()
        if BASE + d["url"] in lawu or nt(t) in lawt:
            skip["law"] += 1; continue
        num = re.sub(r"\s+", "", (d.get("n") or "").translate(AR))
        dd = hij(d.get("dt"))
        if nt(t) in seen_t or (num and (num, dd[:4]) in seen_n):
            skip["uqn"] += 1; continue
        treaty = k.startswith("t")
        typ = "اتفاقية" if treaty else TYPES.get((d.get("tool") or "").split("|")[0], "قرار مجالس وهيئات")
        who = d.get("org") or ""
        hay = " ".join([t, who])
        topics = [tp for tp, r in IO.TOPIC_RE if r.search(hay)][:3]
        body = IO.clean_html(d["body"])
        out.append({"uid": uid_of(d), "type": typ, "number": d.get("n") or "", "docDate": dd.replace("-", "/") if dd else "",
                    "issuer": who, "topics": topics, "title": t, "uqnTitle": t, "hijri": hij(d.get("uqd")) or dd, "greg": "",
                    "url": BASE + d["url"], "file": "نص وجداول" if "<table" in body else "نص", "body": body,
                    "source": IO_SRC, "valid": d.get("valid") or "", "uqIssue": d.get("uq") or "", "amended": d.get("nupd") or 0,
                    "ncarTool": (d.get("tool") or "").split("|")[0]})
    uids = {}
    for o in out:
        uids.setdefault(o["uid"], []).append(o)
    print("جديد", len(out), "مكرر uid", sum(len(v) - 1 for v in uids.values()), "مستبعد", skip)
    from collections import Counter
    print(Counter(o["type"] for o in out).most_common())
    if add:
        new = [o for o in out if not (DIR / f"{o['uid']}.json").exists()]
        for o in new:
            (DIR / f"{o['uid']}.json").write_text(json.dumps(o, ensure_ascii=False, indent=0), encoding="utf-8")
            print("أضيف", o["uid"], o["type"], o["number"], o["title"])
        print("أضيف", len(new), "وموجود سابقًا", len(out) - len(new))
    elif write:
        for p in DIR.glob("n*.json"):
            p.unlink()
        for o in out:
            (DIR / f"{o['uid']}.json").write_text(json.dumps(o, ensure_ascii=False, indent=0), encoding="utf-8")


IO_SRC = "المركز الوطني للوثائق والمحفوظات"

if __name__ == "__main__":
    main()
