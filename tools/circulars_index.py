#!/usr/bin/env python3
"""فهرس التعاميم (content/circulars.json → /circulars/): رقم التعميم وعنوانه وتاريخه وحالته ورابطه الرسمي، دون نصه.
الاستعمال: python3 tools/circulars_index.py sama.txt moj.txt hrsd.txt cma.txt
- sama.txt: صفوف جدول «تعاميم البنك المركزي» في rulebook.sama.gov.sa (المعرّف ¦ الرقم ¦ العنوان ¦ هـ ¦ م ¦ الحالة ¦ النطاق).
- moj.txt: صفوف بوابة التعاميم في وزارة العدل (المسلسل ¦ الرقم ¦ الموضوع ¦ هـ). يتكرر الرقم بعدد موضوعاته فتُدمج.
- hrsd.txt: قائمة «القرارات العامة» في موقع وزارة الموارد البشرية (المسار ¦ العنوان ¦ تاريخ النشر في الموقع). تاريخ النشر ليس تاريخ القرار، فيُعلَّم pub.
- cma.txt: صفحة «التعاميم» في موقع هيئة السوق المالية (# المجال، ثم: اسم الملف|العنوان). الصفحة لا تذكر رقم التعميم ولا تاريخه إلا ما ورد في عنوانه.
لا يفتح أي منها من الحاوية؛ يُجمع الجدول من المتصفح. لا تُنقل النصوص: شروط هذه المواقع تمنع النسخ لغرض تجاري أو تقصره على الاستعمال الشخصي.
"""
import datetime
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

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


HM = ["محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"]
GM = ["يناير", "فبراير", "مارس", "ابريل", "مايو", "يونيو", "يوليو", "اغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر"]


def hrsd(txt):
    out = []
    for ln in txt.strip().split("\n"):
        slug, t, d = [clean(x) for x in ln.split("¦")]
        hd, hm, hy, gd, gm, gy = re.match(r"(\d+)-([^-]+)-(\d+)-(\d+)-([^-]+)-(\d+)$", d).groups()
        m = re.search(r"\s*(\d{4,6})$", t) or re.search(r"(?<=السعوديين)(\d{4,6})$", t)
        no = m.group(1) if m else ""
        t = re.sub(r"\bفي في\b", "في", (t[:m.start()] if m else t).strip())
        t = re.sub(r"(?<=\d)ه(?= )", "هـ", t)
        out.append({"id": "h" + slug, "iss": "وزارة الموارد البشرية والتنمية الاجتماعية", "no": no, "t": t, "h": f"{hy}-{HM.index(hm) + 1:02}-{int(hd):02}",
                    "g": f"{gy}-{GM.index(gm) + 1:02}-{int(gd):02}", "st": "", "sec": ["العمل والتنمية الاجتماعية"], "pub": 1,
                    "url": "https://www.hrsd.gov.sa/knowledge-centre/decisions-and-regulations/ministerial-decisions/" + quote(slug)})
    return out


def cma(txt):
    out, sec, dropped = [], "", []
    for ln in filter(None, map(str.strip, txt.split("\n"))):
        if ln.startswith("#"):
            sec = ln[1:].strip()
            continue
        f, t = ln.split("|", 1)
        t = clean(t).replace("...", "").strip()
        if "مكتب المحاسبة" in t or "أحد مكاتب المحاسبة" in t:  # تعميم يسمّي منشأة بعينها
            dropped.append(f)
            continue
        m = re.search(r"(?<=رقم )(\d{5,})(?= (?:إلى|قواعد))", t)
        out.append({"id": "c" + f.lower(), "iss": "هيئة السوق المالية", "no": m.group(1) if m else "", "t": t, "h": "", "g": "", "st": "", "sec": ["السوق المالية: " + sec],
                    "url": f"https://cma.gov.sa/RulesRegulations/circulars/Documents/{f}.pdf"})
    return out, dropped


if __name__ == "__main__":
    s, dropped = sama(Path(sys.argv[1]).read_text(encoding="utf-8"))
    m = moj(Path(sys.argv[2]).read_text(encoding="utf-8"))
    w = hrsd(Path(sys.argv[3]).read_text(encoding="utf-8"))
    c, cd = cma(Path(sys.argv[4]).read_text(encoding="utf-8"))
    D = sorted(s + m + w + c, key=lambda r: (r["h"], r["id"]), reverse=True)
    OUT.write_text(json.dumps({"checked": "2026-12-24", "items": D}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(len(s), "البنك المركزي،", len(m), "وزارة العدل،", len(w), "الموارد البشرية،", len(c), "هيئة السوق المالية، استُبعد", len(dropped), dropped, cd, "تاريخ متعارض:", [(r["no"], r["h"], r["g"]) for r in s if r.get("dq")])
