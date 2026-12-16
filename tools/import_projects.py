#!/usr/bin/env python3
"""مشاريع الأنظمة واللوائح المطروحة لأخذ المرئيات في منصة «استطلاع»، كما تعلنها جريدة أم القرى في تقاريرها.

المصدر: تقارير أم القرى «طرح N مشروعًا عبر منصة استطلاع» (uqn.gov.sa/news/reports). يُستخرج من كل تقرير:
اسم المشروع كما ورد بين القوسين، والجهة التي طرحته، والهدف كما ورد، وتاريخ انتهاء الاستطلاع إن ذُكر.
لا يُكتب شيء من عندنا؛ وكل مشروع يُحال إلى التقرير الرسمي وإلى منصة استطلاع.

الاستعمال:
  tools/import_projects.py --scan [PAGES]  يفحص أول PAGES صفحات من تقارير أم القرى (افتراضيًا 3) ويضيف الجديد
  tools/import_projects.py --raw FILE      يبني من تنزيل خام (uid,url,title,hijri,greg,body)
"""
import html
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "projects.json"
UQN = "https://www.uqn.gov.sa"
MONTHS = {"يناير": 1, "فبراير": 2, "مارس": 3, "أبريل": 4, "إبريل": 4, "مايو": 5, "يونيو": 6, "يوليو": 7, "أغسطس": 8,
          "سبتمبر": 9, "أكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12}
DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def fetch(url):
    for _ in range(3):
        r = subprocess.run(["curl", "-sSL", "--max-time", "45", url], capture_output=True)
        if r.returncode == 0 and len(r.stdout) > 10000:
            return r.stdout.decode("utf-8", "replace")
    return ""


def report(uid):
    u = f"{UQN}/details?p={uid[1:]}" if uid.startswith("p") else f"{UQN}/news/reports/{uid}"
    s = fetch(u)
    t = re.search(r'<h1 class="article-title">\s*(.*?)\s*</h1>', s, re.S)
    d = re.search(r'<div class="date-item">\s*<span>\s*([\d-]+)\s*الموافق\s*([\d-]+)', s)
    b = re.search(r'<article id="article-content"[^>]*>(.*?)</article>', s, re.S)
    return {"uid": uid, "url": u, "title": html.unescape(t.group(1)).strip() if t else "", "hijri": d.group(1) if d else "",
            "greg": d.group(2) if d else "", "body": b.group(1) if b else ""}


def text(b):
    b = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", b)
    b = html.unescape(re.sub(r"<[^>]+>", "", b)).replace("‏", "").replace("‎", "").replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", b).translate(DIG)


def paren(s, i):
    """النص بين القوس المفتوح في الموضع i وقوسه المقابل (مع القوسين المتداخلين)."""
    op, cl = s[i], {"(": ")", "«": "»", "“": "”", '"': '"'}[s[i]]
    depth, j = 0, i
    while j < len(s):
        if s[j] == cl and (depth == 1 or op == cl):
            return s[i + 1:j], j + 1
        if s[j] == op:
            depth += 1
        elif s[j] == cl:
            depth -= 1
        j += 1
    return None, i + 1


def end_date(seg):
    m = re.search(r"ينتهي(?: الاستطلاع| استطلاع| طرح)?[^.]{0,40}?(?:بتاريخ|في تاريخ|في|يوم)\s*(?:\S+\s+)?(\d{1,2})\s*(?:من\s*)?(" + "|".join(MONTHS) + r")\s*(\d{4})", seg)
    if m:
        return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"ينتهي[^.]{0,40}?(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d\d)", seg)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return ""


def parse(r):
    t = text(r["body"])
    g = r["greg"].split("-")
    greg = f"{g[2]}-{int(g[1]):02d}-{int(g[0]):02d}" if len(g) == 3 and len(g[2]) == 4 else r["greg"]
    out, entity = [], ""
    ms = list(re.finditer(r"مشروع(?:ي|ات)?\s*([(«“\"])", t))
    for k, m in enumerate(ms):
        name, j = paren(t, m.start(1))
        if not name or len(name) < 8:
            continue
        nxt = ms[k + 1].start() if k + 1 < len(ms) else len(t)
        full = t[j:max(j, nxt)][:1500]
        seg = t[j:j + 700]
        seg = re.split(r"(?:\n|(?<=م)\.\s|كما طرحت|وشملت|وتضمنت|مشروع\s*[(«“\"])", seg)[0]
        before = t[max(0, m.start() - 160):m.start()]
        before = re.split(r"[.\n]", before)[-1]
        entity, aim = "", ""
        em = re.match(r"\s*[)»”\"]?\s*[؛،,]?\s*(?:ال(?:ذي|تي)\s+)?طرح(?:ته|ها|ه)\s+(.+?)\s*(?:[؛،:.]|\bبهدف\b|\bبدف\b|$)", seg)
        hm = re.match(r"\s*[؛،,]?\s*(?:ال(?:ذي|تي)\s+)?(?:و)?(?:ت|ي)(?:هدف|سعى)\s+(?:من خلاله|منه|به)\s+(.+?)\s+(?:إلى|الى)\s+(.+)", seg)
        bm = re.search(r"(?:طرحت|طرح|نشرت|نشر)\s+(?!المنصة)(.+?)\s+(?:عبر المنصة\s+|في المنصة\s+|عبر منصة «?استطلاع»?\s+)?$", before)
        if em:
            entity = em.group(1).strip()
        elif hm:
            entity, aim = hm.group(1).strip(), hm.group(2)
        elif bm:
            entity = bm.group(1).strip()
        entity = re.sub(r"^(?:عبر المنصة|من جانبها|ومن جانبها)\s+", "", entity)
        if len(entity) > 80 or re.search(r"\bمشروع", entity) or re.match(r"^(إلى|الى|على|من)\s", entity):
            entity = ""
        entity = re.sub(r"\s+(?:أيضًا|أيضاً|كذلك)$", "", entity)
        if entity in ("الهيئة", "الوزارة", "المركز", "البنك", "الجهة", "الأمانة", "الصندوق"):
            entity = out[-1]["entity"] if out else ""
        if not aim:
            am = re.search(r"(?:\bبهدف\b|\bبدف\b|(?:ت|ي)هدف(?: منه| من خلاله)?(?: [^،]{0,60}?)? إلى|الهادف إلى)\s+(.+)", seg)
            aim = am.group(1) if am else ""
        aim = re.split(r"،\s*و?ينتهي|،\s*على أن ينتهي", aim)[0].strip(" ،.؛")
        out.append({"name": re.sub(r"\s+", " ", name).strip(), "entity": entity, "aim": aim,
                    "ends": end_date(seg) or end_date(full), "report": r["url"], "reportTitle": r["title"], "hijri": r["hijri"], "greg": greg})
    return out


def load():
    return json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"reports": [], "projects": []}


def merge(data, raws):
    seen = set(data["reports"])
    for r in raws:
        if r["uid"] in seen or "استطلاع" not in r["title"]:
            continue
        data["reports"].append(r["uid"])
        data["projects"] += parse(r)
    data["projects"].sort(key=lambda p: (p["greg"], p["name"]), reverse=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    return data


def main():
    a = sys.argv[1:]
    data = load()
    n0 = len(data["projects"])
    if a and a[0] == "--raw":
        raws = [json.loads(x) for x in open(a[1], encoding="utf-8")]
    else:
        pages = int(a[1]) if len(a) > 1 else 3
        ids = []
        for p in range(1, pages + 1):
            s = fetch(f"{UQN}/news/reports?pgno={p}")
            ids += [(x or "p" + y) for x, y in dict.fromkeys(re.findall(r"news/reports/(\d+)|details\?p=(\d+)", s))]
        ids = [i for i in dict.fromkeys(ids) if i not in set(data["reports"])]
        with ThreadPoolExecutor(6) as ex:
            raws = list(ex.map(report, ids))
    data = merge(data, raws)
    print("مشاريع جديدة:", len(data["projects"]) - n0, "الإجمالي:", len(data["projects"]))


if __name__ == "__main__":
    main()
