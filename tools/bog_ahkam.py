#!/usr/bin/env python3
"""فهرس المدونات القضائية لديوان المظالم ← content/bog-ahkam.json.xz وcontent/bog-principles.json
الاستعمال: python3 tools/bog_ahkam.py bog1.txt
المدخل JSON جُمع من متصفح المالك (انظر AGENTS.md): {"rows": [[مسار المجلد، العنوان، اسم الملف، تاريخ التعديل]], "PG": {القسم/المجموعة: عنوانها}}.
المخرج: العناوين الرسمية ومسارات الملفات فقط، دون نصوصها."""
import collections, json, lzma, pathlib, re, sys, unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORD = {w: i + 1 for i, w in enumerate("الأول الثاني الثالث الرابع الخامس السادس السابع الثامن التاسع العاشر".split())}
ORD["الاول"] = 1
ORD.update({"الحادي عشر": 11, **{k + " عشر": 10 + v for k, v in list(ORD.items()) if 1 < v < 10}})
YEARS = {"1408-1423": "1423", "1424-1427": "1427", "Blog1427": "1427", "Blog1428": "1428", "A1402-1436": "1436", "AA1402-1426": "1426",
         "1402-1427": "1427", "1402": "1402", "intellectual-property": "", "admin-court-principles-penalties": "", "english": ""}
# صور متعددة لاسم الباب الواحد في مجلدات الأعوام
SAME = {b: a for a, bs in {"اختصاص": "إختصاص|الاختصاص", "عقد إيجار": "إيجار|عقد إجارة|تأجير", "شركات": "الشركات|شركة", "تزوير": "التزوير", "رشوة": "الرشوة",
        "تحكيم": "التحكيم", "وكالة تجارية": "الوكالة التجارية|الوكالات التجارية", "عقد توريد": "توريد|التوريد|عقد التوريد", "عقد بيع": "بيع|البيع|عقد البيع",
        "عقد مقاولة": "مقاولة|المقاولات|عقد المقاولة", "عقد نقل": "نقل|النقل|عقد النقل", "قرار إداري": "قرار اداري", "نزع ملكية": "نزع ملكية عقار",
        "مؤسسات ومهن صحية": "مهن ومؤسسات صحية", "انتحال صفة رجل السلطة العامة": "إنتحال صفة رجل السلطة العامة", "إساءة استعمال السلطة": "اساءة استعمال السلطة",
        "تزييف العملة": "عملة مزيفة|العملة المزيفة", "اختلاس": "الاختلاس", "إفلاس": "افلاس|الافلاس", "استغلال النفوذ الوظيفي": "استغلال النفوذ الوظيفى",
        "غرامات": "غرامة", "الأسلحة والذخائر": "الاسلحة والذخائر", "مخالفات بريدية": "المخالفات البريدية", "سوء الاستعمال الإداري": "سوء الإستعمال الإداري",
        "أوامر قضائية مستعجلة": "أوامر قضائية عاجلة", "تنفيذ حكم أجنبي": "حكم أجنبي"}.items() for b in bs.split("|")}
FULL = re.compile("كاملة|الكاملة|الفهارس")


def clean(s):
    s = unicodedata.normalize("NFC", re.sub("[\u200b-\u200f\u202a-\u202e\ufeff]", "", s or "")).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    s = re.sub(r"\s+", " ", re.sub(r"(?i)\.pdf$", "", s)).strip()
    return s


def split_no(s):
    m = re.match(r"(\d+)\s*[-–ـ.]+\s*(.+)", s)
    return (m[1], m[2].strip(" .-–")) if m else ("", s.strip(" -–"))


def title(row):
    """عنوان الصف، أو اسم الملف إذا خلا العنوان أو قصه حد القائمة (255 حرفًا)."""
    t, f = clean(row[1]), clean(row[2])
    if not t or (len(row[1]) >= 255 and len(f) > len(t)):
        t = f
    return split_no(t)


def topic(s):
    s = re.sub(r"\s*\d+$", "", split_no(clean(s))[1]).strip()
    return SAME.get(s, s)


def main(src):
    D = json.load(open(src, encoding="utf-8"))
    items, full, pr = [], collections.defaultdict(list), []
    for r in sorted(D["rows"], key=lambda r: (r[0], r[2])):
        p = r[0].split("/")
        kind, col, sub = p[2], p[3], p[5:]
        no, t = title(r)
        path = r[0] + "/" + r[2]
        if sub and FULL.search(sub[0]):
            t = "الفهارس" if t == "Indexes" else re.sub(r"\s*\(PDF\)$", "", t.replace("_", " ").replace("Volume", "المجلد"))
            full[kind + "/" + col].append([t if t.startswith("المجلد") else " - ".join([clean(x) for x in sub[1:]] + [t]), path])
            continue
        vol = next((x for x in sub if x.startswith("المجلد")), "")
        rest = sub[sub.index(vol) + 1:] if vol else []
        if kind == "PrinciplesBlogs":
            lab = col.replace("-", "–") + "هـ"
            pr.append({"year": col[-4:] if "-" not in col else col, "yearLabel": lab, "vol": clean(vol), "no": no, "title": t, "pdf": path})
            continue
        b = next((k for k in ("الإدارية", "التجارية", "الجزائية") if sub and k in sub[0]), "") or next((k for k in ("الإدارية", "التجارية", "الجزائية") if k in D["PG"].get(kind + "/" + col, "")), "")
        items.append({"c": col, "b": b, "v": ORD.get(clean(vol).replace("المجلد ", ""), 0), "no": no, "t": t,
                      "s": topic(rest[0]) if rest else "ملكية فكرية" if col.startswith("intell") else t if col == "A1402-1436" else "", "u": topic(rest[1]) if len(rest) > 1 else "", "p": path})
    cols = {k.split("/")[1]: {"name": clean(v), "y": YEARS.get(k.split("/")[1], k.split("/")[1])} for k, v in D["PG"].items() if k.startswith("Judicial") and any(i["c"] == k.split("/")[1] for i in items)}
    out = {"source": "https://www.bog.gov.sa/knowledge-center/JudicialBlogs/Pages/default.aspx", "checked": "2026-12-28", "cols": cols, "full": full, "items": items}
    # المجموعات المستخرجة من المجلدات الكاملة (tools/bog_full.py volumes) ليست في الجرد: تبقى كما هي
    old = json.loads(lzma.decompress((ROOT / "content/bog-ahkam.json.xz").read_bytes()))
    for i in old["items"]:
        if "#page=" in i["p"]:
            items.append(i)
            cols.setdefault(i["c"], old["cols"][i["c"]])
    for k, v in old["full"].items():
        full.setdefault(k, v)
    (ROOT / "content/bog-ahkam.json.xz").write_bytes(lzma.compress(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    # المبادئ: القديم في موضعه (content/doc-links.json يشير إلى المبدأ بترتيبه)، والجديد بعده
    f = ROOT / "content/bog-principles.json"
    J = json.loads(f.read_text(encoding="utf-8"))
    lab = {i["year"]: i["yearLabel"] for i in J["items"]}
    n = lambda s: unicodedata.normalize("NFC", s)
    have = {n(i["pdf"]) for i in J["items"]}
    pr.sort(key=lambda i: (i["year"][:4], ORD.get(i["vol"].replace("المجلد ", ""), 0), int(i["no"] or 0)))
    new = [dict(i, yearLabel=lab.get(i["year"], i["yearLabel"])) for i in pr if n(i["pdf"]) not in have]
    J["items"] += new
    J["_"] = J["_"].replace("(16 ديسمبر 2026)", "(16 و28 ديسمبر 2026)")
    f.write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(items), "حكم", len(new), "مبدأ جديد، المجموع", len(J["items"]), "ملفات كاملة", sum(map(len, full.values())))
    return out


if __name__ == "__main__":
    main(sys.argv[1])
