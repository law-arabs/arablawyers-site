#!/usr/bin/env python3
"""ينقل نص نظام من موقع هيئة الخبراء بمجلس الوزراء (laws.boe.gov.sa) إلى مكتبة الأنظمة.

موقع الهيئة لا يُفتح من بيئة البناء، فيُستخرج النص في المتصفح بسكربت ثابت (tools/boe_extract.js)
إلى صيغة سطرية:  @T|العنوان  @D|أداة الإصدار  @H|عنوان باب/فصل  @A|المادة ...  ثم سطور النص  و@N|تعديلات المادة.
ثم يُطابَق الملف المحفوظ ببصمة SHA-256 التي حسبها المتصفح على النص الأصلي، ولا يُقبل النقل إلا بتطابقها.

الاستخدام:
  python3 tools/import_boe.py FILE.txt GUID FULLHASH16 [--id N] [--folder "اسم مجلد الهيئة"] [--kind نظام|لائحة|تنظيم|أساسي]
"""
import argparse, datetime, hashlib, json, re, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_law import ordinal, INDEX, LAWS  # noqa: E402

SEC = re.compile(r"^(الباب|القسم|باب)\b")
CHAP = re.compile(r"^(الفصل|الفرع)\b")


def fix_marks(s):
    # الهيئة تكتب الشدة قبل الحركة (ـّـَ)، وبعض أدوات النسخ تعيد ترتيبها؛ نعيدها إلى ترتيب المصدر
    return re.sub("([ً-ِ])ّ", "ّ\\1", s)


ADV = {"أول": "الأول", "ثاني": "الثاني", "ثان": "الثاني", "ثالث": "الثالث", "رابع": "الرابع", "خامس": "الخامس", "سادس": "السادس",
       "سابع": "السابع", "ثامن": "الثامن", "تاسع": "التاسع", "عاشر": "العاشر", "حادي": "الحادي"}


def item_num(raw):
    """«أولاً: العنوان» أو «البند الثالث» ← (الرقم، اللفظ كما ورد، العنوان)."""
    r = raw.strip().strip("()").strip()
    m = re.match(r"^(البند\s+[^:：\-–]+?)\s*(?:[:：\-–]\s*(.*))?$", r)
    if m:
        n = ordinal(m.group(1)[5:].strip())
        return (n, m.group(1).strip(), (m.group(2) or "").strip() or None) if n else None
    m = re.match(r"^((?:ال)?(حادي|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع)(?:اً|ًا|ا)?(\s+عشر))\s*(?:[:：\-–]\s*(.*))?$", r) or \
        re.match(r"^(([^\s:：\-–]+?)(?:اً|ًا|ا)(\s+عشر)?)\s*(?:[:：\-–]\s*(.*))?$", r)
    if m and m.group(2) in ADV:
        n = ordinal(ADV[m.group(2)] + (" عشر" if m.group(3) else ""))
        return (n, m.group(1), (m.group(4) or "").strip() or None) if n else None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file"); ap.add_argument("guid"); ap.add_argument("full")
    ap.add_argument("--id", type=int); ap.add_argument("--folder", default=""); ap.add_argument("--kind", default="")
    ap.add_argument("--status", default="")
    ap.add_argument("--any-order", action="store_true", help="يقبل ورود المواد بغير ترتيبها في صفحة الهيئة بشرط أن تكون أرقامها 1..ن كاملة بلا تكرار ولا نقص، ويحفظ ترتيب الهيئة")
    ap.add_argument("--empty-noted", action="store_true", help="يقبل مادة بلا نص إذا أوردت الهيئة تحتها حاشية (إلغاء أو تعديل)")
    ap.add_argument("--items", action="store_true", help="وثائق مرقمة بـ«أولاً، ثانياً...» أو «البند الأول...» بدل المواد: يُحفظ اللفظ كما ورد عنوانًا للبند")
    ap.add_argument("--fix-structure", action="store_true", help="عنوان باب/فصل ورد في المصدر بصفة مادة يُعامل عنوانًا، و«المرفقات/الجدول...» بصفة مادة بداية للملاحق، و«الماة» خطأ طباعي لـ«المادة» في العنوان فقط")
    ap.add_argument("--from", dest="from_h", help="عنوان @H يبدأ عنده الجزء المطلوب من صفحة تجمع أكثر من وثيقة (مع --title و--id)")
    ap.add_argument("--dup-added", action="store_true", help="يقبل رقم مادة مكررًا إذا كان نص المكررة يبدأ بأنها أُضيفت لاحقًا (كما في نظام العمل)")
    ap.add_argument("--title"); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--annex-from", help="عنوان @H تبدأ عنده الجداول والملاحق: يُتحقق من البصمة على النص كاملًا ثم يُستبعد ما بعده ويُحال إلى النص الرسمي")
    a = ap.parse_args()
    raw = fix_marks(Path(a.file).read_text(encoding="utf-8")).rstrip("\n")
    Path(a.file).write_text(raw + "\n", encoding="utf-8")
    h = hashlib.sha256(raw.encode()).hexdigest()[:16]
    if h != a.full:
        sys.exit(f"البصمة لا تطابق: {h} != {a.full}")
    L = raw.split("\n")
    if a.from_h:
        L = [x for x in L if x[:3] in ("@T|", "@D|")] + L[L.index("@H|" + a.from_h):]
    if a.annex_from:
        L = L[:L.index("@H|" + a.annex_from)]
    if a.fix_structure:
        for i, l in enumerate(L):
            r = l[3:].strip()
            if l.startswith("@A|") and re.match(r"^(المرفقات|الملاحق|الجداول|الجدول|جدول|الملحق|ملحق)\b", r):
                if any(x.startswith("@A|") for x in L[:i]):
                    L, a.annex_from = L[:i], r
                    break
                L[i], a.annex_from = "", r  # قائمة مرفقات في رأس الصفحة قبل المواد: لا تُعرض، ويُحال إلى النص الرسمي
                continue
            if l == "@A|0" and not any(x.startswith("@A|") for x in L[:i]):
                L[i] = ""  # ديباجة قرار الإصدار وسمتها الهيئة «0»: لا تُعرض مادةً
                continue
            if l.startswith("@A|") and re.match(r"^\(?\s*(الفصل|الباب|القسم|الفرع)\b", r) and not re.search(r"\b(ال)?مادة\b", r):
                L[i] = "@H|" + r
            elif l.startswith("@A|الماة "):
                L[i] = "@A|المادة " + l[8:]
    title = a.title or next(l[3:] for l in L if l.startswith("@T|"))
    decree = next((l[3:] for l in L if l.startswith("@D|")), "")
    if decree.strip() == title.strip():
        decree = ""  # الهيئة تعرض أحيانًا اسم النظام مكان أداة الإصدار
    secs, chaps, arts = [], [], []
    cs = cc = None
    HS = [l[3:].lstrip("( ") for l in L if l.startswith("@H|")]
    TOP = ("باب" if any(re.match(r"^(الباب|القسم)\b", h) for h in HS) else
           "فصل" if any(re.match(r"^الفصل\b", h) for h in HS) and any(not re.match(r"^الفصل\b", h) for h in HS) else None)
    for l in L:
        if l.startswith("@H|"):
            t = l[3:]
            # باب وفصله الأول في عنوان واحد في المصدر: «الباب الثاني: ... الفصل الأول: ...»
            mm = re.match(r"^(\(?\s*الباب\b.+?)\s+(\(?\s*الفصل\b.+)$", t)
            if mm:
                secs.append(mm.group(1)); cs = len(secs) - 1
                ct = mm.group(2).strip()
                if ct.startswith("(") and ct.endswith(")"): ct = ct[1:-1].strip()
                chaps.append((ct, cs)); cc = len(chaps) - 1
            elif TOP == "فصل":
                # لا أبواب: الفصل أعلى مستوى، وما دونه (أولاً، ثانياً...) عناوين فرعية تحته
                if re.match(r"^الفصل\b", t.lstrip("( ")):
                    secs.append(t); cs = len(secs) - 1; cc = None
                else:
                    chaps.append((t, cs)); cc = len(chaps) - 1
            elif CHAP.match(t.lstrip("( ")) or (any(re.match(r"^(الباب|القسم)\b", x.lstrip("( ")) for x in secs) and not re.match(r"^(الباب|القسم)\b", t.lstrip("( "))):
                # الفصل والفرع، وما دون الباب من عناوين (أولاً، أ - ...) حين يكون للنظام أبواب
                chaps.append((t, cs)); cc = len(chaps) - 1
            else:
                secs.append(t); cs = len(secs) - 1; cc = None
        elif l.startswith("@A|"):
            mh = re.match(r"^(.+?)\s+(المادة\s+.+)$", l[3:])
            if mh and not l[3:].startswith("المادة") and re.match(r"^\(?\s*(الباب|الفصل|القسم|الفرع)", mh.group(1)):
                t = mh.group(1)  # عنوان باب أو فصل مدمج مع عنوان المادة في المصدر
                if CHAP.match(t.lstrip("( ")):
                    chaps.append((t, cs)); cc = len(chaps) - 1
                else:
                    secs.append(t); cs = len(secs) - 1; cc = None
                l = "@A|" + mh.group(2)
            raw = l[3:].strip()
            it = item_num(raw) if a.items else None
            if it:
                arts.append({"n": it[0], "bis": None, "t": it[2], "lab": it[1], "lines": [], "notes": [], "s": cs, "c": cc})
                continue
            mp = re.match(r"^\(\s*((?:ال)?مادة\s+[^()]+?)\s*\)$", raw)
            if mp:  # «( المادة العاشرة مكرر )»
                l = "@A|" + mp.group(1)
            mq = re.match(r"^([^()]+?)\s*\(\s*((?:ال)?مادة\s+[^()]+?)\s*\)$", raw)
            if mq and not raw.startswith(("المادة", "مادة")):  # «العنوان ( المادة الثالثة عشرة )»
                l = "@A|" + mq.group(2) + ": " + mq.group(1)
            mt2 = re.match(r"^([^()]+?)\s+(المادة\s+(.+))$", l[3:].strip())
            if mt2 and not l[3:].strip().startswith(("المادة", "مادة")) and ordinal(mt2.group(3).strip(" .-–:")):
                l = "@A|" + mt2.group(2).strip(" .-–:") + ": " + mt2.group(1)  # «التعريفات المادة الأولى»
            mr = re.match(r"^\(\s*(المادة\s+.+?)\s+حالي[اًّ]*\s*\)\s*(\(.+\))\s*$", l[3:].strip())
            if mr:  # إعادة ترقيم في المصدر: «(المادة ... حالياً) (المادة ... سابقاً)»
                # يُرتَّب بالرقم السابق لأن المصدر يسرده في موضعه القديم، ويُعرض الرقم الحالي عنوانًا
                prev = re.match(r"^\(\s*(المادة\s+.+?)\s+سابق[اًّ]*\s*\)$", mr.group(2))
                l = "@A|" + (prev.group(1) + ": وهي حالياً " + mr.group(1) if prev else mr.group(1) + ": " + mr.group(2))
            h = re.sub(r"^(?:ال)?مادة\s*(?:رقم\s*)?", "", l[3:].strip().strip('"“”').strip()).strip().rstrip(".-–ـ :：").strip().strip("()").strip()
            bis = None
            atitle = None
            mt = re.match(r"^([^:：]+?)\s*[:：]\s*(.+)$", h)
            if mt and not ordinal(h):
                h, atitle = mt.group(1).strip().strip("()").strip(), mt.group(2).strip()
            mb = re.match(r"^(.+?)\s*\(?\s*(مكرر(?:ة|اً|ًا)?(?:\s*\S+)?)\s*\)?$", h)
            if mb and "مكرر" in mb.group(2):
                h, bis = mb.group(1).strip().rstrip("-ـ– ").strip().strip("()").strip(), mb.group(2)
            n = ordinal(h)
            if not n and not atitle:
                w = h.split()
                for k in range(len(w) - 1, 0, -1):
                    if ordinal(" ".join(w[:k])):
                        n, atitle = ordinal(" ".join(w[:k])), " ".join(w[k:]).strip(" -–:")
                        break
            if not n:
                sys.exit(f"تعذر قراءة رقم المادة: {l}")
            arts.append({"n": n, "bis": bis, "t": atitle, "lines": [], "notes": [], "s": cs, "c": cc})
        elif l.startswith("@N|"):
            arts[-1]["notes"].append(l[3:])
        elif l[:3] in ("@T|", "@D|"):
            continue
        elif arts:
            arts[-1]["lines"].append(l)
    if a.dup_added:
        seen = set()
        for x in arts:
            if x["bis"]:
                continue
            first = next((ln for ln in x["lines"] if ln.strip()), "")
            if x["n"] in seen and re.match(r"^[-–\s]*(أُ?ضيفت|اُضيفت|أضيفت|إضافة مادة)", first):
                x["dup"] = True
                x["t"] = x.get("t") or "مادة مضافة بتعديل لاحق"
            seen.add(x["n"])
    if len(arts) < 3:
        sys.exit(f"عدد المواد أقل من 3: {len(arts)}")
    nums = [x["n"] for x in arts if not x["bis"] and not x.get("dup")]
    if a.any_order and sorted(nums) == list(range(1, len(nums) + 1)):
        pass
    elif nums != list(range(1, len(nums) + 1)):
        bad = next(i for i, n in enumerate(nums, 1) if n != i)
        sys.exit(f"تسلسل المواد غير سليم عند {bad}: {nums[max(0, bad - 3):bad + 2]}")
    if any(not x["lines"] and not (a.empty_noted and x["notes"]) for x in arts):
        sys.exit("مادة بلا نص: " + str([x["n"] for x in arts if not x["lines"]][:5]))
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    url = f"https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/{a.guid}/1"
    old = next((x for x in idx if x.get("sourceUrl") == url), None)
    lid = a.id or (old and old["id"]) or max([x["id"] for x in idx if 6000000 <= x["id"] < 7000000] + [6000000]) + 1
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    namend = sum(1 for x in arts if x["notes"])
    S = [{"id": lid * 1000 + i, "lawId": lid, "sectionNumber": i + 1, "titleAr": t, "titleEn": None, "sortOrder": i} for i, t in enumerate(secs)]
    C = [{"id": lid * 1000 + 500 + i, "sectionId": (lid * 1000 + s) if s is not None else None, "lawId": lid, "chapterNumber": i + 1,
          "titleAr": t, "titleEn": None, "sortOrder": i} for i, (t, s) in enumerate(chaps)]
    A = [{"id": lid * 10000 + x["n"] + (5000 if x["bis"] else 0) + (8000 if x.get("dup") else 0), **({"dup": True} if x.get("dup") else {}), "lawId": lid, "sectionId": (lid * 1000 + x["s"]) if x["s"] is not None else None,
          "chapterId": (lid * 1000 + 500 + x["c"]) if x["c"] is not None else None, "articleNumber": x["n"], "articleTitleAr": x.get("t"), **({"bis": x["bis"]} if x["bis"] else {}), **({"label": x["lab"]} if x.get("lab") else {}),
          "articleTitleEn": None, "contentAr": "\n".join(x["lines"]), "notesAr": None,
          **({"amendAr": "\n".join(x["notes"])} if x["notes"] else {})} for x in arts]
    slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s؀-ۿ]", "", title)).strip("_")
    while len(slug.encode()) > 180 and "_" in slug:  # حد طول اسم الملف
        slug = slug.rsplit("_", 1)[0]
    dnote = f" الصادر بـ{decree}" if decree else ""
    meta = {"id": lid, "slug": slug, "titleAr": title, "titleEn": None,
            "descriptionAr": f"نص {title}{dnote}، منقولًا من موقع هيئة الخبراء بمجلس الوزراء مرتبًا بالأبواب والمواد ({len(A)} مادة)"
                             + (f"، مع التعديلات اللاحقة على {namend} مادة كما أوردتها الهيئة" if namend else "") + ".",
            "sourceUrl": url, "boeDecree": decree, "sortOrder": (old or {}).get("sortOrder", 100 + len(idx)), "updatedAt": now,
            "importedFrom": "boe", **({"boeStatus": a.status} if a.status else {}), **({"hasAnnex": True} if a.annex_from else {}), "boeFolder": a.folder or (old or {}).get("boeFolder", ""), "boeKind": a.kind or (old or {}).get("boeKind", ""),
            "textStatus": {"text": (f"النص المعروض هو النص الأصلي كما في موقع هيئة الخبراء، وتحت كل مادة معدلة ({namend} مادة) نص تعديلها كما أوردته الهيئة؛ والعبرة بالنص المعدل."
                                    if namend else "النص المعروض منقول كما هو في موقع هيئة الخبراء، ولم تُثبت الهيئة عليه تعديلات حتى تاريخ النقل."),
                           "url": url, "urlTitle": "النص في هيئة الخبراء"}}
    print(title, lid, len(A), "مادة،", len(S), "باب،", len(C), "فصل، تعديلات:", namend)
    if a.dry:
        return
    (LAWS / f"{lid}.json").write_text(json.dumps({"law": meta, "getSections": S, "getChapters": C, "getArticles": A, "getAttachments": []},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    idx = [x for x in idx if x["id"] != lid] + [meta]
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
