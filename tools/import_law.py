#!/usr/bin/env python3
"""ينقل نص نظام أو لائحة من جريدة أم القرى (uqn.gov.sa) إلى مكتبة الأنظمة في الموقع، آليًا دون إعادة كتابة.

الاستخدام:
  python3 tools/import_law.py --id 4002491          نقل صفحة بعينها (أو --id p23125 لصفحات الأرشيف details?p=)؛ وأضف --rules لقبول «القواعد» الصادرة بموجب نظام، و--approved لصفحة «مشروع نظام» بعد التحقق من قرار الموافقة ومرسومه المنشورين معها
  python3 tools/import_law.py --auto 2              نقل أحدث نظامين/لائحتين لم يُنقلا بعد (يمسح المعرفات تنازليًا)

ضمانات الدقة:
  - النص يُستخرج من HTML الصفحة الرسمية كما هو، ولا يمر بأي نموذج لغوي.
  - يجب أن تتسلسل أرقام المواد 1، 2، 3... دون نقص أو تكرار، وإلا يُرفض النقل.
  - يُحفظ رابط المصدر وتاريخ النشر، وتنبيه بأن المرجع للتعديلات اللاحقة هيئة الخبراء.
"""
import html, json, re, subprocess, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAWS = ROOT / "content/laws"
INDEX = ROOT / "content/laws-index.json"
STATE = ROOT / "content/uqn-scan.json"
BASE = "https://www.uqn.gov.sa/decisions-and-regulations/"

UNITS = {"الأولى": 1, "الأول": 1, "الحادية": 1, "الحادي": 1, "الثانية": 2, "الثاني": 2, "الثالثة": 3, "الثالث": 3,
         "الرابعة": 4, "الرابع": 4, "الخامسة": 5, "الخامس": 5, "السادسة": 6, "السادس": 6, "السابعة": 7, "السابع": 7,
         "الثامنة": 8, "الثامن": 8, "التاسعة": 9, "التاسع": 9, "العاشرة": 10, "العاشر": 10,
         "الثلاثة": 3, "الأربعة": 4, "الخمسة": 5, "الستة": 6, "السبعة": 7, "الثمانية": 8, "التسعة": 9}  # سهو شائع في المصادر
TENS = {"عشرة": 10, "عشر": 10, "العشرون": 20, "العشرين": 20, "الثلاثون": 30, "الثلاثين": 30, "الأربعون": 40, "الأربعين": 40,
        "الخمسون": 50, "الخمسين": 50, "الستون": 60, "الستين": 60, "السبعون": 70, "السبعين": 70, "الثمانون": 80, "الثمانين": 80,
        "التسعون": 90, "التسعين": 90}
HUNDREDS = {"المائة": 100, "المئة": 100, "المائتين": 200, "المئتين": 200, "المالتين": 200, "المائتان": 200, "المئتان": 200, "الثلاثمائة": 300, "الثلاثمئة": 300,
            "الأربعمائة": 400, "الأربعمئة": 400, "الخمسمائة": 500, "الخمسمئة": 500, "الستمائة": 600, "الستمئة": 600,
            "السبعمائة": 700, "السبعمئة": 700, "الثمانمائة": 800, "الثمانمئة": 800, "التسعمائة": 900, "التسعمئة": 900}
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def ordinal(s):
    """يحول «الحادية والعشرون بعد المائة» أو «(121)» إلى رقم، أو None."""
    s = s.strip().translate(AR_DIGITS)
    m = re.fullmatch(r"\(?\s*(\d+)\s*\)?", s)
    if m:
        return int(m.group(1))
    s = re.sub(r"[ًٌٍَُِّْـ]", "", s)
    s = re.sub(r"(^|\s|و)الا(ول|ربع)", r"\1الأ\2", s)  # «الاولى» بلا همز
    total, hund = 0, 0
    m = re.search(r"بعد\s+(\S+)$", s)
    if not m:  # سهو في المصدر بإسقاط «بعد»: «الثامنة والعشرون المائتين»
        m2 = re.search(r"\s(\S+)$", s)
        if m2 and m2.group(1) in HUNDREDS:
            m = m2
    if m:
        hund = HUNDREDS.get(m.group(1))
        if hund is None:
            return None
        s = s[:m.start()].strip()
    if s in HUNDREDS:
        return HUNDREDS[s] + hund if not hund else None
    words = [w for w in re.split(r"\s+", s.replace(" و", " ")) if w]
    for w in words:
        w = w[1:] if w.startswith("و") and w[1:] in TENS else w
        if w in UNITS:
            total += UNITS[w]
        elif w in TENS:
            total += TENS[w]
        else:
            return None
    return total + hund if total else None


def fetch(url):
    r = subprocess.run(["curl", "-sS", "--max-time", "60", url], capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[:200])
    return r.stdout.decode("utf-8", "replace")


def page_meta(s):
    t = re.search(r'<h1 class="article-title">\s*(.*?)\s*</h1>', s, re.S)
    d = re.search(r'<div class="date-item">\s*<span>\s*([\d-]+)\s*الموافق\s*([\d-]+)', s)
    body = re.search(r'<article id="article-content"[^>]*>(.*?)</article>', s, re.S)
    return (html.unescape(t.group(1)).strip() if t else ""), (d.groups() if d else ("", "")), (body.group(1) if body else "")


def lines_of(body):
    body = re.sub(r"(?i)<br\s*/?>|<breakline\s*/?>|</p>|</div>|</li>|</h\d>", "\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = re.sub(r"(?m)^(\s*المادة)(?=ال\S+\s*:)", r"\1 ", body)  # «المادةالسابعة:»
    out = []
    for ln in html.unescape(body).replace("\xa0", " ").split("\n"):
        ln = re.sub(r"[ \t]+", " ", ln).strip()
        if ln:
            out.append(ln)
    return out


ART = re.compile(r"^المادة\s+(.+?)\s*(?:[:：]\s*(.*))?$")
SEC = re.compile(r"^((الباب|القسم)\s+\S+|باب تمهيدي)")
SUBH = re.compile(r"^((أولاً|أولًا|ثانياً|ثانيًا|ثالثاً|ثالثًا|رابعاً|رابعًا|خامساً|خامسًا|سادساً|سادسًا|سابعاً|سابعًا|ثامناً|ثامنًا|تاسعاً|تاسعًا|عاشراً|عاشرًا)\s*[:：-]\s*\S.*|\([^()]{3,60}\))$")
CHAP = re.compile(r"^(الفصل|الفرع)\s+\S+")


def _merge_heads(lines):
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if (SEC.match(ln) or CHAP.match(ln)) and ":" not in ln and len(ln.split()) <= 4 and i + 1 < len(lines):
            nx = lines[i + 1]
            if not (ART.match(nx) or SEC.match(nx) or CHAP.match(nx)) and len(nx) <= 90 and not nx.endswith((".", "؛", "،")):
                out.append(f"{ln}: {nx}"); i += 2; continue
        out.append(ln); i += 1
    return out


def parse(lines):
    lines = _merge_heads(lines)
    secs, chaps, arts = [], [], []
    cur_s = cur_c = None
    # «المادة (الأولى)» و«القاعدة (1)»: يُرفع القوس عن الرقم لتعرف الرأس (وتبقى «القاعدة» وسمًا للمادة)
    rule = {}
    for i, ln in enumerate(lines):
        m0 = re.match(r"^(المادة|القاعدة|مادة)\s*\(\s*([^()]{1,40}?)\s*\)\s*(.*)$", ln)
        if m0 and ordinal(m0.group(2)):
            lines[i] = "المادة " + m0.group(2) + ((" " + m0.group(3)) if m0.group(3) else "")
            if m0.group(1) == "القاعدة":
                rule[i] = True
        elif ln.startswith("القاعدة "):
            lines[i] = "المادة " + ln[len("القاعدة "):]
            rule[i] = True
    for i, ln in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if SUBH.match(ln) and len(ln) <= 70 and ART.match(nxt) and not ln.endswith((".", "؛", "،")):
            chaps.append((ln, cur_s)); cur_c = len(chaps) - 1
            continue
        m = ART.match(ln)
        num = ordinal(m.group(1)) if m else None
        if m and num is None:
            # «المادة الأولى» قد تكون متبوعة بنص دون نقطتين: نجرب أول كلمتين/ثلاث
            parts = m.group(1).split()
            for k in (4, 3, 2, 1):
                n2 = ordinal(" ".join(parts[:k]))
                if n2:
                    num, rest = n2, " ".join(parts[k:])
                    m = None
                    arts.append({"n": num, "title": None, "lines": [rest] if rest else [], "s": cur_s, "c": cur_c})
                    break
            if num:
                continue
        if m and num:
            tail = (m.group(2) or "").strip()
            title, first = None, []
            if tail:
                if len(tail) <= 70 and not tail.endswith((".", "؛", "،")):
                    title = tail
                else:
                    first = [tail]
            arts.append({"n": num, "title": title, "lines": first, "s": cur_s, "c": cur_c})
            continue
        if SEC.match(ln) and len(ln) < 120:
            secs.append(ln); cur_s = len(secs) - 1; cur_c = None
            if arts and arts[-1]["s"] != cur_s and not arts[-1]["lines"]:
                pass
            continue
        if CHAP.match(ln) and len(ln) < 120:
            chaps.append((ln, cur_s)); cur_c = len(chaps) - 1
            continue
        if arts:
            arts[-1]["lines"].append(ln)
    return secs, chaps, arts


def build_law(uid, title, dates, secs, chaps, arts, url=None):
    lid = int(uid)
    annex = False
    last = arts[-1]["lines"] if arts else []
    for i, l in enumerate(last):
        if i and re.match(r"^\s*(جدول|الجدول|ملحق|الملحق|نموذج|النموذج|مرفق)\b", l):
            arts[-1]["lines"], annex = last[:i], True
            break
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    S = [{"id": lid * 1000 + i, "lawId": lid, "sectionNumber": i + 1, "titleAr": t, "titleEn": None, "sortOrder": i} for i, t in enumerate(secs)]
    C = [{"id": lid * 1000 + 500 + i, "sectionId": (lid * 1000 + s) if s is not None else None, "lawId": lid, "chapterNumber": i + 1,
          "titleAr": t, "titleEn": None, "sortOrder": i} for i, (t, s) in enumerate(chaps)]
    A = [{"id": lid * 10000 + a["n"] + (8000 if a.get("dup") else 0), **({"dup": True} if a.get("dup") else {}), "lawId": lid, "sectionId": (lid * 1000 + a["s"]) if a["s"] is not None else None,
          "chapterId": (lid * 1000 + 500 + a["c"]) if a["c"] is not None else None, "articleNumber": a["n"],
          "articleTitleAr": a["title"], "articleTitleEn": None, "contentAr": "\n".join(a["lines"]), "notesAr": None} for a in arts]
    hij, greg = dates
    slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s؀-ۿ]", "", title)).strip("_")
    while len(slug.encode()) > 180 and "_" in slug:  # حد طول اسم الملف
        slug = slug.rsplit("_", 1)[0]
    meta = {"id": lid, "slug": slug, "titleAr": title, "titleEn": None,
            "descriptionAr": f"نص {title} كما نُشر في جريدة أم القرى بتاريخ {hij}هـ الموافق {greg}م، مرتبًا بالأبواب والمواد ({len(A)} مادة).",
            "sourceUrl": url or BASE + str(uid), "uqnDate": f"{hij}هـ ({greg}م)",
            "sortOrder": 100 + len(json.loads(INDEX.read_text(encoding="utf-8"))), "updatedAt": now, "importedFrom": "uqn", **({"hasAnnex": True} if annex else {})}
    return meta, {"law": meta, "getSections": S, "getChapters": C, "getArticles": A, "getAttachments": []}


def validate(arts):
    nums = [a["n"] for a in arts]
    if len(nums) < 3:
        return "عدد المواد أقل من 3"
    if nums != list(range(1, len(nums) + 1)):
        bad = next((i for i, n in enumerate(nums, 1) if n != i), None)
        return f"تسلسل المواد غير سليم عند الموضع {bad}: {nums[max(0, bad - 3):bad + 2]}"
    empty = [a["n"] for a in arts if not "".join(a["lines"]).strip()]
    if empty:
        return f"مواد بلا نص: {empty[:5]}"
    return None


def _url(uid):
    uid = str(uid)
    if uid.startswith("http"):
        n = re.search(r"(\d+)\D*$", uid).group(1)
        return uid, (5000000 + int(n)) if "details?p=" in uid else int(n)
    if uid.startswith("p"):
        return f"https://www.uqn.gov.sa/details?p={uid[1:]}", 5000000 + int(uid[1:])
    return BASE + uid, int(uid)


def first_seq(arts):
    """إذا اكتمل تسلسل 1..k ثم بدأ الترقيم من 1 مجددًا (جدول مقارنة أو ملحق بعد النص)، يُكتفى بالتسلسل الأول."""
    for i in range(3, len(arts)):
        if arts[i]["n"] == 1 and [a["n"] for a in arts[:i]] == list(range(1, i + 1)):
            return arts[:i]
    return arts


def import_id(uid, quiet=False, rules=False, first=False, anytitle=False, approved=False, dup=False):
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    url, lid = _url(uid)
    if any(str(L["id"]) == str(lid) or L.get("sourceUrl") == url for L in idx):
        return "موجود مسبقًا"
    s = fetch(url)
    title, dates, body = page_meta(s)
    if (not title or not body) and url.startswith(BASE) and str(uid).isdigit():
        # المسار الجديد في أم القرى (ديسمبر 2026): decisions-and-regulations/<القسم>/<المعرّف>؛ الأنظمة واللوائح في rules-and-regulations
        url2 = f"{BASE}rules-and-regulations/{uid}"
        if any(L.get("sourceUrl") == url2 for L in idx):
            return "موجود مسبقًا"
        title, dates, body = page_meta(fetch(url2))
        if title and body:
            url = url2
    if not title or not body:
        return "لا يوجد نص"
    # أم القرى تنشر أحيانًا النظام المعتمد بعنوان «مشروع نظام ...» بجوار قرار «الموافقة على مشروع نظام ...»
    # ومرسومه. ولأن «مشروع» قد يكون مسودة فعلًا، لا يُقبل إلا بالخيار --approved بعد التحقق من قرار الموافقة
    # والمرسوم المنشورين معه، ويُحذف لفظ «مشروع» من العنوان وحده.
    m = re.match(r"^مشروع\s+((?:نظام|النظام|اللائحة|لائحة|تنظيم)\b.*)$", title)
    if m and approved:
        title = m.group(1).strip()
    if not anytitle and not re.match(r"^(نظام|النظام|اللائحة|لائحة|تنظيم)\b", title) and not (rules and re.match(r"^(القواعد|قواعد)\b", title)):
        return f"ليس نظامًا أو لائحة: {title}"
    # الوثيقة نفسها قد تُنشر في أم القرى بمعرّفين (details?p=N في الأرشيف، و400xxxx في المسار الجديد)
    if any(L.get("titleAr") == title and str(L.get("uqnDate", "")).startswith(dates[0]) for L in idx if dates and dates[0]):
        return "موجود مسبقًا (العنوان وتاريخ النشر نفسهما)"
    secs, chaps, arts = parse(lines_of(body))
    if first:
        arts = first_seq(arts)
    if dup:  # رقم مكرر في المصدر نفسه لمادتين متتاليتين: تبقيان كما نُشرتا، والثانية موسومة dup
        for a, b in zip(arts, arts[1:]):
            b["dup"] = a["n"] == b["n"]
    err = validate([a for a in arts if not a.get("dup")])
    if err:
        return f"رُفض ({title}): {err}"
    meta, data = build_law(lid, title, dates, secs, chaps, arts, url)
    (LAWS / f"{lid}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / f"content/orders/{uid}.json").unlink(missing_ok=True)  # صار له صفحة مبوبة في المكتبة
    idx.append(meta)
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"تم: {title} — {len(arts)} مادة"


def auto_forward(st, n, span=120):
    """يمسح المعرّفات الجديدة فوق أعلى معرّف فُحص (st["top"]) صعودًا، لأن أم القرى تنشر الجديد بمعرّفات أعلى.
    يُحدَّث top إلى آخر معرّف له عنوان، فتُعاد محاولة الذيل الفارغ في التشغيل التالي."""
    done, top = 0, st.get("top", 4002647)
    for uid in range(top + 1, top + 1 + span):
        if done >= n:
            break
        try:
            r = import_id(uid)
        except Exception as e:  # شبكة
            r = f"خطأ: {e}"
        print(uid, r, flush=True)
        if r == "لا يوجد نص" or r.startswith("خطأ"):
            continue
        st["top"] = uid
        if r.startswith("تم"):
            done += 1
        if r.startswith("رُفض"):
            st.setdefault("rejected", []).append(uid)
        STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


def auto(n, budget=80):
    st = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"next": 4002596, "tried": []}
    done = auto_forward(st, n)
    uid = st["next"]
    for _ in range(budget):
        if done >= n or uid < 4000000:
            break
        try:
            r = import_id(uid)
        except Exception as e:  # شبكة
            r = f"خطأ: {e}"
        print(uid, r, flush=True)
        if r.startswith("تم"):
            done += 1
        if r.startswith("رُفض"):
            st.setdefault("rejected", []).append(uid)
        uid -= 1
        st["next"] = uid
        STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    st["next"] = uid
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--id"]:
        print(import_id(a[1], rules="--rules" in a, first="--first-seq" in a, anytitle="--any-title" in a, approved="--approved" in a, dup="--dup" in a))
    elif a[:1] == ["--auto"]:
        print("imported", auto(int(a[1]) if len(a) > 1 else 2, int(a[2]) if len(a) > 2 else 80))
    else:
        print(__doc__)
