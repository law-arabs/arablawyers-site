#!/usr/bin/env python3
"""فهرس التعاميم (content/circulars.json → /circulars/): رقم التعميم وعنوانه وتاريخه وحالته ورابطه الرسمي، دون نصه.
الاستعمال: python3 tools/circulars_index.py sama.txt moj.txt
- sama.txt: صفوف جدول «تعاميم البنك المركزي» في rulebook.sama.gov.sa (المعرّف ¦ الرقم ¦ العنوان ¦ هـ ¦ م ¦ الحالة ¦ النطاق).
- moj.txt: صفوف بوابة التعاميم في وزارة العدل (المسلسل ¦ الرقم ¦ الموضوع ¦ هـ). يتكرر الرقم بعدد موضوعاته فتُدمج.
كلا الموقعين لا يفتح من الحاوية؛ يُجمع الجدول من المتصفح. لا تُنقل النصوص: شروط الموقعين تمنع النسخ لغرض تجاري.
"""
import datetime
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "content" / "circulars.json"
SECT = ["القطاع المصرفي", "قطاع التمويل", "نظم المدفوعات ومقدمو خدمات المدفوعات", "قطاع الصرافة", "شركات المعلومات الائتمانية", "شركات الدفع الآجل"]
STATUS = {"معدل": "معدّل", "ارشادي": "إرشادي", "إستشاري": "استشاري", "ملغى": "ملغى", "غير ساري": "غير سارٍ"}
# قرارات فردية تسمّي منشأة صرافة بعينها (إلغاء ترخيص أو إيقافه أو إعادته): لا تُدرج
PERSONAL = re.compile(r"(إلغاء|إيقاف) ترخيص|إعادة نشاط مزاولة")
TOPICS = ["تنظيم المعاملات", "إثبات الإعالة", "الدعوى على الأجنبي", "صلاحيات المسئولين بالوزارة", "أنظمة الضبط والسجل", "الدعوى المشطوبة", "هيئة النظر",
          "أملاك الدولة", "تقارير طبية", "استخلاف", "المحاكم", "القضاة", "تنظيم", "الصلح", "تنازل", "أحداث", "إجارة", "زراعة", "الحكم", "أختام", "استثمار"]


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"[\u200b-\u200f\u202a-\u202e\u0640]", "", s)).strip()


def iso(s):
    p = [int(x) for x in re.findall(r"\d+", s)]
    if len(p) != 3:
        return ""
    y, m, d = p if p[0] > 999 else p[::-1]
    return f"{y}-{m:02}-{d:02}" if 1 <= m <= 12 and 1 <= d <= 31 else ""


def h2g(h):
    y, m, d = map(int, h.split("-"))
    jd = d + -(-59 * (m - 1) // 2) + (y - 1) * 354 + (3 + 11 * y) // 30 + 1948439
    return datetime.date.fromordinal(jd - 1721425)


def split(s, vocab):
    out = []
    while s:
        k = next((v for v in sorted(vocab, key=len, reverse=True) if s.startswith(v)), None)
        if not k:
            raise SystemExit(f"موضوع غير معروف: {s}")
        out.append(k)
        s = s[len(k):].strip()
    return list(dict.fromkeys(out))


def sama(txt):
    out, dropped = {}, []
    for ln in txt.strip().split("\n"):
        i, no, t, h, g, st, sec = [clean(x) for x in ln.split("¦")]
        if PERSONAL.search(t):
            dropped.append(t)
            continue
        h, g = iso(h), iso(g)
        r = {"id": "s" + i, "iss": "البنك المركزي السعودي", "no": "" if no == "N/A" else no, "t": t.rstrip("."), "h": h, "g": g,
             "st": STATUS.get(st, st), "sec": split(sec.replace("الإئتمانية", "الائتمانية"), SECT), "url": f"https://rulebook.sama.gov.sa/ar/node/{i}"}
        if h and g and abs((h2g(h) - datetime.date.fromisoformat(g)).days) > 5:
            r["dq"] = 1
        out.setdefault(i, r)
    return list(out.values()), dropped


def moj(txt):
    rows = [[clean(x) for x in ln.split("¦")] for ln in txt.strip().split("\n")]
    single = {t for i, _, t, _ in rows if int(i) < 34435}
    out = {}
    for i, no, t, h in rows:
        no = re.sub(r"^13/ت(\d)", r"13/ت/\1", no)
        r = out.setdefault((no, iso(h)), {"id": "m" + i, "iss": "وزارة العدل", "no": no, "t": "", "h": iso(h), "g": "", "st": "", "sec": []})
        r["sec"] += [x for x in split(t, single | set(TOPICS)) if x not in r["sec"]]
    return list(out.values())


if __name__ == "__main__":
    s, dropped = sama(Path(sys.argv[1]).read_text(encoding="utf-8"))
    m = moj(Path(sys.argv[2]).read_text(encoding="utf-8"))
    D = sorted(s + m, key=lambda r: (r["h"], r["id"]), reverse=True)
    OUT.write_text(json.dumps({"checked": "2026-12-23", "items": D}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(len(s), "البنك المركزي،", len(m), "وزارة العدل، استُبعد", len(dropped), dropped, "تاريخ متعارض:", [(r["no"], r["h"], r["g"]) for r in s if r.get("dq")])
