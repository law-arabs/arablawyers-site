"""فهرس السريان للمساعد الذكي: _site/ls/c/ (يُستدعى من build.py بعد lawsearch.py وبالترتيب نفسه للأنظمة).

  meta.json   لكل نظام: {"src": جهة النقل، "url": رابطها، "st": حالته عند المصدر، "chk": تاريخ آخر نقل أو مطابقة، "miss": 1 إن كانت له تعديلات غير مضمّنة،
              "eff": [المادة، جملة بدء العمل كما وردت]، "on": تاريخ بدء العمل ميلاديًا إن أمكن حسابه من تاريخ النشر في أم القرى، "c": 1 إن وُجد له ملف <n>.json، "lx": [ملغى|تحقق، اسم البديل] من المراجعة اليدوية، "by": [[موضع النظام الذي نص على إلغائه أو الحلول محله، المادة]]}
  <n>.json    مواد النظام رقم n التي مسّها تعديل: {موضع المادة: [الحالة، النص الساري، سطر أداة آخر تعديل]}
              الحالة: merged (النص الساري في العنصر الثاني)، repealed (ملغاة)، unmerged (تعديل جزئي لم يُدمج، فالنص الأصلي مع حاشيته)
والتصنيف كله من tools/consolidate.py، وهو ما تعرضه صفحة النظام نفسها.
"""
import datetime
import json
import re
from pathlib import Path

from consolidate import consolidate

SRC = {"boe": "هيئة الخبراء بمجلس الوزراء", "uqn": "جريدة أم القرى", "ncar": "المركز الوطني للوثائق والمحفوظات",
       "moj": "البوابة القانونية لوزارة العدل", "mawani": "الهيئة العامة للموانئ", "tga": "الهيئة العامة للنقل", "pdf": "الملف الرسمي للجهة المصدرة"}


# أداة الإصدار: نوعها ورقمها وتاريخها الهجري، بترتيبي الكتابة (1433/8/13 أو 13 / 8 / 1433)
DECREE = re.compile(r"رقم\s*\(?\s*([مأا]\s*/\s*\d+|\d+)\s*\)?\s*(?:و?تاريخ|بتاريخ)\s*\(?\s*(\d+)\s*/\s*(\d+)\s*/\s*(\d+)")
EFFECT = re.compile(r"[^.\n]*(?:يُ?عمل (?:بهذا النظام|بهذه اللائحة|بالنظام|باللائحة|به|بها)|(?:يسري|تسري) (?:هذا النظام|هذه اللائحة|النظام|اللائحة) )[^.\n]*")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


NUM = {"ثلاثين": 30, "خمسة وأربعين": 45, "ستين": 60, "تسعين": 90, "مائة وعشرين": 120, "مئة وعشرين": 120, "مائة وخمسين": 150,
       "مائة وثمانين": 180, "مئة وثمانين": 180, "سنة": 365, "عام": 365}


def starts_on(sentence, published):
    """تاريخ بدء العمل من جملته وتاريخ النشر «… (27-11-2026م)»: من تاريخ النشر، أو بعد مدة معلومة منه. وما سوى ذلك لا يُحسب."""
    m = re.search(r"\((\d{1,2})-(\d{1,2})-(\d{4})م\)", (published or "").translate(DIGITS))
    t = re.sub(r"[ً-ْ()]", "", sentence.translate(DIGITS))
    if not m or not re.search(r"(?:تاريخ|من) نشر", t):
        return None
    day = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    after = re.search(r"بعد (?:مضي |انقضاء |مرور )?(\d+|[^\d]+?) ?(?:يوم[اً]*)? من", t)
    if not after:
        return day if re.search(r"(?:من|اعتبارا من|ابتداء من) تاريخ نشر", t) else None
    n = after.group(1).strip()
    days = int(n) if n.isdigit() else NUM.get(n)
    return day + datetime.timedelta(days=days + 1) if days else None  # «بعد مضي» المدة: اليوم التالي لانقضائها، كما في legal_links.py


def decrees(text):
    """(مفتاح الأداة، موضعها) لكل أداة إصدار مؤرخة في النص."""
    t = (text or "").translate(DIGITS)
    for m in DECREE.finditer(t):
        a, b, c = (int(m.group(k)) for k in (2, 3, 4))
        y, d = (a, c) if a > 1300 else (c, a)
        yield (re.sub(r"\s", "", m.group(1)), y, b, d), m.start()


def final_provisions(laws):
    """أحكام النفاذ والإلغاء من المواد الختامية: جملة بدء العمل، وما نُص صراحة على إلغائه أو الحلول محله بأداة إصداره كاملة."""
    own = {}
    for li, d in enumerate(laws):
        for k, _ in decrees(d["meta"].get("boeDecree")):
            own.setdefault(k, li)
    date = lambda li: max((k[1:] for k, _ in decrees(laws[li]["meta"].get("boeDecree"))), default=(9999, 0, 0))
    eff, by = {}, {}
    for li, d in enumerate(laws):
        arts = d["getArticles"] if isinstance(d["getArticles"], list) else []
        for x in arts[-8:]:
            t, lab = x.get("contentAr") or "", str(x.get("articleNumber"))
            m = EFFECT.search(t)
            if m:
                eff[li] = [lab, m.group(0).strip()[:300]]
            if not re.search(r"يحل|تحل|ي?لغي|تُ?لغى|يُ?لغى|إلغاء", t):
                continue
            for k, pos in decrees(t):
                # «المادة (الثانية) من نظام كذا الصادر ب…»: إلغاء مادة لا إلغاء نظام
                clause = re.split(r"\n|؛|\s[أ-ي]\s*-|، و(?=ي|ت)", t[:pos])[-1]
                if k in own and own[k] != li and not re.search(r"الماد[ةت]|المواد|الفقرة|الباب|الفصل|يتعارض", clause) \
                        and date(own[k]) < date(li) \
                        and laws[own[k]]["meta"].get("boeKind", "نظام") == laws[li]["meta"].get("boeKind", "نظام"):
                    by.setdefault(own[k], []).append([li, lab])
    return eff, by


def build(laws, out, reviewed=lambda i: None):
    dest = out / "ls" / "c"
    dest.mkdir(parents=True, exist_ok=True)
    meta, n = [], 0
    eff, by = final_provisions(laws)
    done = Path(__file__).resolve().parent.parent / "content/uqn-amendments.json"
    put = {(str(e["law"]), s) for e in (json.loads(done.read_text(encoding="utf-8")) if done.exists() else []) for s in [e["src"], *e.get("with", [])]}
    for li, d in enumerate(laws):
        L = d["meta"]
        row = {"chk": (L.get("updatedAt") or "")[:10]}
        if L.get("importedFrom") in SRC:
            row["src"] = SRC[L["importedFrom"]]
        for k, v in (("url", L.get("sourceUrl")), ("st", L.get("boeStatus"))):
            if v:
                row[k] = v
        # ما أُدمج في المواد (tools/uqn_amend.py) لا يُعد ناقصًا
        if any((str(L["id"]), "p" + a["url"].rsplit("=", 1)[-1]) not in put for a in L.get("amendments") or []):
            row["miss"] = 1
        if li in eff:
            on = starts_on(eff[li][1], L.get("uqnDate"))
            # شرط بدء العمل يهم في الحديث وحده: ما صدر منذ 1447هـ (2026م)
            years = [int(y) for y in re.findall(r"\b(14\d\d|20\d\d)\b", f"{L.get('boeDecree') or ''} {L.get('uqnDate') or ''}".translate(DIGITS))]
            if on or max((y if y > 2000 else y + 579 for y in years), default=0) >= 2026:
                row["eff"] = eff[li]
            if on:
                row["on"] = on.isoformat()
        if li in by:
            row["by"] = by[li]
        # الحالة المراجعة يدويًا (content/law-status.json عبر legal_links.py) مقدمة على المستخرج آليًا
        lx = reviewed(L["id"]) or {}
        if lx.get("st") == "لم ينفذ بعد":
            row["on"] = lx["from"]
        elif lx.get("st") in ("ملغى", "تحقق"):
            row["lx"] = [lx["st"], lx.get("by", "")]
        meta.append(row)
        changed = {}
        for i, x in enumerate(d["getArticles"] if isinstance(d["getArticles"], list) else []):
            c = consolidate(x, L["id"]) if L.get("importedFrom") == "boe" or x.get("amendAr") else {"state": "orig"}
            if c["state"] in ("orig", "info"):
                continue
            head = c["events"][-1][0].strip(" -–") if c["events"] else ""
            changed[i] = [c["state"], c["cur"] if c["state"] == "merged" else "", head[:300]]
        if changed:
            row["c"] = 1
            n += len(changed)
            (dest / f"{li}.json").write_text(json.dumps(changed, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (dest / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return n
