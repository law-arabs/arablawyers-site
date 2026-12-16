#!/usr/bin/env python3
"""نقل الأنظمة واللوائح من البوابة القانونية لوزارة العدل (laws.moj.gov.sa) إلى مكتبة الأنظمة.

المدخل: ملف JSON يُصدَّر من متصفح مسجَّل في البوابة (انظر AGENTS.md)، وهو قائمة عناصر:
{serial, name, legalType, status, cls, summary, issuanceDate, publishDate, validFromDate, tool, tree}
حيث tree هي statuteStructure من get-Statute-gateway-Detail (الأنواع: 3 باب، 2 فصل، 1 مادة، 4 قسم وصفي).

النص المنقول هو النص الحالي كما تنشره البوابة (تدمج الوزارة تعديلاتها في المادة وتَسِمها: معدلة/مضافة/ملغاة)،
فتُثبت حالة المادة وأداة تعديلها حاشيةً تحتها. لا يُغيَّر حرف من النص سوى تحويل HTML إلى أسطر.

الاستعمال: python3 tools/import_moj.py moj.json [--dry]
"""
import argparse, datetime, html, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from import_law import ordinal, INDEX, LAWS  # noqa: E402

BASE = 7000000
AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
KIND_FOLDER = "السلطة القضائية وحقوق الإنسان"


def h2t(s):
    """HTML البوابة ← أسطر نصية. الجداول صفوف مفصولة بـ « | »، وعناصر <ol> تُرقَّم كما يعرضها المتصفح."""
    if not s:
        return ""
    s = s.replace("\r", "")
    s = re.sub(r"<tr[^>]*>(.*?)</tr>", lambda m: "\n" + " | ".join(
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", m.group(1), re.S)) + "\n", s, flags=re.S)

    def ol(m):
        k = [0]

        def li(x):
            k[0] += 1
            return f"\n{k[0]}- {x.group(1)}\n"
        return re.sub(r"<li[^>]*>(.*?)</li>", li, m.group(1), flags=re.S)
    s = re.sub(r"<ol[^>]*>(.*?)</ol>", ol, s, flags=re.S)
    s = re.sub(r"<li[^>]*>", "\n- ", s)
    s = re.sub(r"<br\s*/?>|</p>|<p[^>]*>|</div>|<div[^>]*>|</li>|</?ul[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ")
    s = re.sub("[\u200b\u200c\u200e\u200f\ufeff]", "", s)  # محارف خفية لا أثر لها في النص
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in s.split("\n")]
    return "\n".join(l for l in lines if l)


def seq_num(seq):
    """رقم المادة من تسميتها، و«مكرر» إن وُجدت: (رقم، مكرر) أو (None، None)."""
    s = (seq or "").strip().rstrip(":：").strip()
    s = re.sub(r"^(المادة|القاعدة|مادة)\s+", "", s)
    bis = None
    m = re.search(r"\s+(مكرر[ةا]?(\s*\(?[\d٠-٩]+\)?)?)$", s)
    if m:
        bis, s = m.group(1), s[:m.start()]
    s = re.sub(r"(?<=[ةى])و(?=ال)", " و", s)  # «السادسةوالعشرون»
    n = ordinal(s)
    return (n, bis) if n else (None, None)


def hdate(s):
    return s[:10].replace("-", "/") + "هـ" if s else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    items = json.loads(Path(a.src).read_text(encoding="utf-8"))
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for it in items:
        url = f"https://laws.moj.gov.sa/ar/legislation/{it['serial']}"
        old = next((x for x in idx if x.get("sourceUrl") == url), None)
        lid = (old and old["id"]) or max([x["id"] for x in idx if BASE <= x["id"] < BASE + 1000000] + [BASE]) + 1
        secs, chaps, arts = [], [], []

        def add_art(n, sec, chap):
            st = n.get("legalStatusName") or ""
            txt = h2t(n.get("text"))
            if n.get("type") == 4:  # قسم وصفي (أهداف، مهام...) يُعرض بعنوانه
                lab = (n.get("name") or "").strip().rstrip(":")
            else:
                lab = (n.get("sequence") or "").strip().rstrip(":").strip()
                if n.get("name"):
                    lab = (lab + " " + n["name"].strip()).strip()
            note = None
            if st in ("معدلة", "مضافة", "ملغاة", "ملغي"):
                word = {"معدلة": "معدَّلة", "مضافة": "مضافة", "ملغاة": "ملغاة", "ملغي": "ملغاة"}[st]
                by = f" بـ{n['decree']}" if n.get("decree") else ""
                dt = f" وتاريخ {hdate(n.get('decreeDate'))}" if n.get("decreeDate") else ""
                note = f"هذه المادة {word}{by}{dt}، والنص أعلاه هو نصها الحالي كما تنشره البوابة القانونية لوزارة العدل." if st in ("معدلة", "مضافة") else f"هذه المادة ملغاة{by}{dt} بحسب البوابة القانونية لوزارة العدل."
            if not txt and st not in ("ملغاة", "ملغي"):
                sys.exit(f"{it['name']}: مادة بلا نص: {lab}")
            num, bis = seq_num(n.get("sequence")) if n.get("type") == 1 else (None, None)
            arts.append({"seq": lab, "name": (n.get("name") or "").strip() if n.get("type") == 1 else "", "num": num, "bis": bis,
                         "txt": txt or "(ملغاة)", "note": note, "s": sec, "c": chap})

        def walk(nodes, sec, chap):
            for n in nodes:
                t = n.get("type")
                if t in (1, 4):
                    add_art(n, sec, chap)
                    walk(n.get("items") or [], sec, chap)
                elif t == 3:
                    title = " ".join(x for x in [(n.get("sequence") or "").strip().rstrip(":"), (n.get("name") or "").strip()] if x)
                    secs.append(title or "—")
                    si = len(secs) - 1
                    if (n.get("text") or "").strip():
                        arts.append({"seq": title, "num": None, "bis": None, "txt": h2t(n["text"]), "note": None, "s": si, "c": None})
                    walk(n.get("items") or [], si, None)
                elif t == 2:
                    title = " ".join(x for x in [(n.get("sequence") or "").strip().rstrip(":"), (n.get("name") or "").strip()] if x)
                    chaps.append((title or "—", sec))
                    ci = len(chaps) - 1
                    if (n.get("text") or "").strip():
                        arts.append({"seq": title, "num": None, "bis": None, "txt": h2t(n["text"]), "note": None, "s": sec, "c": ci})
                    walk(n.get("items") or [], sec, ci)
                else:
                    sys.exit(f"{it['name']}: نوع عقدة غير معروف {t}")
        walk(it["tree"], None, None)
        if len(arts) < 3:
            print("تخطٍّ (أقل من 3 مواد):", it["name"])
            continue
        # مرقمة: المواد ذوات الأرقام (غير المكررة) متسلسلة 1..ن بترتيبها، وما سواها (جداول وملاحق) يُعرض بتسميته
        main = [x["num"] for x in arts if x["num"] and not x.get("bis")]
        numbered = bool(main) and main == list(range(1, len(main) + 1)) and len(main) >= len(arts) / 2
        A = []
        for i, x in enumerate(arts, 1):
            bis = None
            if numbered and x["num"]:
                n, bis, lab = x["num"], x.get("bis"), None
            elif numbered:
                n, lab = 1000 + i, x["seq"]
            else:
                n, lab = i, x["seq"]
                if re.fullmatch(r"[\d٠-٩]+/[\d٠-٩]+", lab):
                    lab = f"اللائحة {lab}"
            A.append({"id": lid * 10000 + i, "lawId": lid, "sectionId": (lid * 1000 + x["s"]) if x["s"] is not None else None,
                      "chapterId": (lid * 1000 + 500 + x["c"]) if x["c"] is not None else None, "articleNumber": n,
                      "articleTitleAr": (x.get("name") or None) if lab is None else None, **({"bis": bis} if bis else {}), **({"label": lab} if lab else {}), "articleTitleEn": None,
                      "contentAr": x["txt"], "notesAr": x["note"]})
        S = [{"id": lid * 1000 + i, "lawId": lid, "sectionNumber": i + 1, "titleAr": t, "titleEn": None, "sortOrder": i} for i, t in enumerate(secs)]
        C = [{"id": lid * 1000 + 500 + i, "sectionId": (lid * 1000 + s) if s is not None else None, "lawId": lid, "chapterNumber": i + 1,
              "titleAr": t, "titleEn": None, "sortOrder": i} for i, (t, s) in enumerate(chaps)]
        title = re.sub(r"\s+", " ", it["name"]).strip().rstrip(".")
        slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s؀-ۿ]", "", title)).strip("_")
        while len(slug.encode()) > 180 and "_" in slug:
            slug = slug.rsplit("_", 1)[0]
        tool = "، ".join(d.get("name") or d.get("issuanceDepartmentName") or "" for d in it.get("tool") or [] if isinstance(d, dict)).strip("، ")
        nam = sum(1 for x in arts if x["note"])
        meta = {"id": lid, "slug": slug, "titleAr": title, "titleEn": None,
                "descriptionAr": f"نص {title}" + (f" الصادر بـ{it['toolName']}" if it.get("toolName") else "") + (f" بتاريخ {hdate(it.get('issuanceDate'))}" if it.get("issuanceDate") else "")
                                 + f"، منقولًا من البوابة القانونية لوزارة العدل ({len(A)} مادة)" + (f"، ومنها {nam} مادة معدلة أو مضافة أو ملغاة بحسب البوابة" if nam else "") + ".",
                "sourceUrl": url, "mojIssuance": it.get("toolName") or "", "mojIssueDate": hdate(it.get("issuanceDate")), "mojValidFrom": hdate(it.get("validFromDate")),
                "sortOrder": (old or {}).get("sortOrder", 100 + len(idx)), "updatedAt": now, "importedFrom": "moj", **({} if numbered else {"seqNumbers": True}),
                "boeFolder": (old or {}).get("boeFolder") or (KIND_FOLDER if not re.search("العقار|البلدية", title) else ""),
                "boeKind": it.get("legalType") if it.get("legalType") in ("نظام", "لائحة", "تنظيم") else "لائحة",
                "textStatus": {"text": ("النص المعروض هو النص الحالي كما تنشره البوابة القانونية لوزارة العدل، وتحت كل مادة معدلة أو مضافة أو ملغاة "
                                        f"({nam} مادة) أداة تعديلها كما أوردتها البوابة." if nam else
                                        "النص المعروض منقول كما تنشره البوابة القانونية لوزارة العدل، ولم تَسِم البوابة أيًّا من مواده بتعديل حتى تاريخ النقل."),
                               "url": url, "urlTitle": "النص في البوابة القانونية"}}
        print(lid, title, "|", len(A), "مادة،", len(S), "باب،", len(C), "فصل، مرقمة" if numbered else "، بالتسلسل", "، معدلة:", nam)
        if a.dry:
            continue
        (LAWS / f"{lid}.json").write_text(json.dumps({"law": meta, "getSections": S, "getChapters": C, "getArticles": A, "getAttachments": []},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
        idx = [x for x in idx if x["id"] != lid] + [meta]
    if not a.dry:
        INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
