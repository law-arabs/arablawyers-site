#!/usr/bin/env python3
"""السوابق القضائية تحت مواد الأنظمة — كبسولات قانونية.

المصدر الوحيد: البوابة القانونية لوزارة العدل (laws.moj.gov.sa)، الأحكام المنشورة رسميًا بنصوصها.
لا يُنقل شيء من منصات تجارية.

الجمع يتم من متصفح المالك (الصفحة نفسها تستدعي واجهة البوابة العامة):
  tools/moj_harvest.js  يجمع الأحكام ويستخرج المواد التي استندت إليها «أسباب الحكم» فقط
  (لا أقوال الخصوم)، ويعرض الناتج JSON بين @@BEGIN@@ و@@END@@.

ثم:
  python3 tools/precedents.py import <ملف_الناتج...> --law نظام_المعاملات_المدنية --name "نظام المعاملات المدنية"
ينظّف النص، ويتحقق آليًا من أن كل مقتطف يذكر رقم المادة فعلًا، ويستبعد غير المؤكد،
ثم يدمج في content/precedents/<slug>.json (إعادة التشغيل آمنة: المفتاح رقم الحكم).

build.py يستدعي load() وrender_*() لعرض الأحكام تحت كل مادة وفي صفحة /madda/.
"""
import html, json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content/precedents"
SRC_NAME = "البوابة القانونية لوزارة العدل"
SRC_URL = "https://laws.moj.gov.sa/ar/JudicialDecisionsList/0"
E = html.escape

AR = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
HMONTHS = ["محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"]


def clean(s):
    s = html.unescape(s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------- حماية البيانات: بعض الأحكام نُشرت في المصدر دون حجب أسماء الأفراد، فلا نعرضها ----------
SIGN = re.compile(r"[\s.،؛,]*(?:<|(?<![ء-ي])(?:و\s*(?:ب?الله|ب?ﷲ|بالله)\s*(?:التوفيق|الموفق|ولي|أعلم|اعلم|تعالى)|و\s*صل[ىي]? \s*(?:الله|ﷲ)|(?:ال)?عضو(?![ء-ي])\s*(?!مجلس)|رئيس الدائرة|أمين السر|امين السر)).*$", re.S)
_NM = ("محمد|أحمد|احمد|محمود|حمد|حامد|حمود|خالد|علي|سعد|سعيد|سعود|فهد|نايف|سالم|سليمان|سلمان|سلطان|صالح|فيصل|حسن|حسين|إبراهيم|ابراهيم|ماجد|طارق|منصور|طلال|موسى|ناصر|سامي|بدر|فارس|"
       "عمر|عمرو|عثمان|يوسف|إسماعيل|اسماعيل|مصطفى|ياسر|وليد|هشام|هاني|سطام|منير|فرج|متعب|عوض|مشعل|مشاعل|لطيفة|نوره|نورة|حنان|ابتسام|فاطمة|فاطمه|عائشة|مريم|سارة|ساره|هند|هدى|منى|أمل|امل|ذعار|عواض|كامل|"
       "تركي|بندر|راشد|رائد|زياد|زيد|عادل|عماد|عصام|غازي|فواز|قاسم|ماهر|مازن|مبارك|مساعد|مسعود|مشهور|معاذ|نواف|هادي|وائل|يحيى|يحي|يزيد|عبد\\s?[اﷲ][ء-ي]*|عبدﷲ|عبيد|عايض|عيسى|جابر|جمال|حاتم|دخيل|رامي|رياض|شادي|ضيف|عبيدالله")
NAMED = re.compile(r"(?<![ء-ي])[ء-يﷲ]+\s+(?:[ء-يﷲ]+\s+)?(?:بن|بنت|ابن)\s+[ء-يﷲ]+"
                   r"|(?:المدع[يى](?: عليه(?:ما|م|ا|ن)?|ة|ان|ين|ن)?|المستدع[يى](?: ضده[ام]?|ة)?|بإلزام|بالزام|إلزام|مؤسسة|مؤسسه|للمواطن|للسيد|السيد|موكل[يت][ء-ي]*(?: وهم)?|لصالح|ضد|صاحبها|لصاحبها|مالكها|لمالكها)[\s/:\-–(\[،]*(?:" + _NM + r")(?![ء-ي])"
                   r"|(?<![ء-ي])ل(?:ـ|لمدع[يى]ة?)?[\s/:\-–(]*(?!صالح )(?:" + _NM + r")(?![ء-ي])")
_NEU = ("سعودي|سعودية|سعوديه|الجنسية|الجنسيه|جنسية|بموجب|رقم|ذو|ذي|ذات|حامل|حاملة|يحمل|تحمل|والذي|والتي|صاحب|صاحبة|المحدودة|المحدوده|العقاري|تجاري|التجاري|للتجارة|للمقاولات|سجل|السجل|شركة|مؤسسة|واحد|شخص|الشخص|"
        "للمدعي|للمدعية|المدعي|المدعية|المدعى|عليه|عليها|مقيم|مقيمة|زائر|وطنية|الوطنية|رخصة|بطاقة|مصري|يمني|سوري|أردني|اردني|باكستاني|هندي|سوداني|بنجلاديشي|بنغلاديشي|تركي|لبناني|فلسطيني|كويتي|إماراتي|بحريني|قطري|عماني|يدفع|تدفع|مبلغ|مبلغا")
# كلمتان متتاليتان غير محايدتين قبل رقم الهوية مباشرة: اسم فرد لم يُحجب
BYID = re.compile(r"(?<![ء-ي])(?!(?:" + _NEU + r")(?![ء-ي]))[ء-يﷲ]{2,}\s+(?!(?:" + _NEU + r")(?![ء-ي]))[ء-يﷲ]{2,}[\s،,–\-(\[]*(?:رقم )?(?:ب?ال)?(?:هوي[ةه]|سجل[ه]? (?:ال)?مدني|سجل[ه]ا? المدني|إقام[ةه]|اقام[ةه])")
IDN = re.compile(r"((?:هوي[ةه]|إقام[ةه]|اقام[ةه]|جواز(?: سفر)?|سجل[ه]? (?:ال)?مدني)[^\d٠-٩.،]{0,25})[12١٢][\d٠-٩]{9}(?![\d٠-٩])")
MASKED = "(حُجب اسم)"
_FIRMS = None
# أرقام تخص الأفراد: رقم الهوية بعد لفظه أو بعد اسم محجوب، ورقم الجوال. أرقام الوكالات والفواتير والعلامات والسجلات تبقى
_D = r"[\d٠-٩]"
NUMS = re.compile(r"((?:هوي(?:[ةه]|ت(?:ه|ها|هم)?)|إقامت?[ةه]|اقامت?[ةه]|جواز(?: سفر)?|سجل[هة]?ا? (?:ال)?مدني)(?:(?!وكال|بلاغ|تبليغ|قضائي|حكم|صك)[^\d٠-٩]){0,30}?)(\(\s*)?[12١٢]" + _D + r"{8,9}(?!" + _D + r")(?(2)\s*\)|)"
                  r"|(المقام[ةه] من\s*/?\s*\(\.\.\.\)\s*رقم\s*)(\(\s*)?[12١٢]" + _D + r"{9}(?!" + _D + r")(?(4)\s*\)|)"
                  r"|(\(\s*)?(?<!" + _D + r")(?<!" + _D + r"[.,٫])(?:(?:\+|00|٠٠)?(?:966|٩٦٦)[ \-]?|[0٠])[5٥]" + _D + r"(?:[ \-]?" + _D + r"){7}(?!" + _D + r")(?(5)\s*\)|)"
                  r"|((?:جوال|واتس|موبايل)[^\d٠-٩\n]{0,30}?)(\(\s*)?[5٥]" + _D + r"{8}(?!" + _D + r")(?(7)[\s.]*\)|)")


def nums(t):
    """يحجب أرقام الهويات والجوالات. يعيد (النص، عدد المحجوب)."""
    return NUMS.subn(lambda m: (m[1] or m[3] or m[6] or "") + "(...)", t or "")


def names(t):
    """يحجب أسماء الأفراد داخل أسماء المنشآت وبعد صفاتهم (القاعدة في moj_full.firms). عند الاستيراد وفي scrub وحدهما، لا عند البناء."""
    global _FIRMS
    if _FIRMS is None:
        import importlib.util
        m = importlib.util.spec_from_file_location("moj_full", ROOT / "tools" / "moj_full.py")
        x = importlib.util.module_from_spec(m)
        m.loader.exec_module(x)
        _FIRMS = x.firms
    return _FIRMS(t or "")[0]


def scrub_op(op):
    """المنطوق بلا توقيعات القضاة ولا وسوم. وإن بقي فيه اسم فرد غير محجوب يعيد نصًا فارغًا: يُقرأ في المصدر."""
    op = nums(IDN.sub(r"\1(...)", SIGN.sub("", op or "")))[0].strip()
    return "" if NAMED.search(op) or BYID.search(op) else op


def scrub_ex(ex):
    """مقتطف الأسباب: يُقطع عند التوقيعات، ويُحجب ما بقي من أسماء الأفراد."""
    m = SIGN.search(ex)
    if m and re.search("الماد|المواد", ex[:m.start()]):
        ex = ex[:m.start()].rstrip() + "…"
    ex = re.sub(r"<[^>]*>?", " ", ex)
    ex = nums(IDN.sub(r"\1(...)", ex))[0]
    return re.sub(r"(?<![ء-ي])[ء-يﷲ]+(?:\s+(?:بن|بنت)\s+[ء-يﷲ]+)+(?:\s+(?:ال|آل )[ء-ي]+)?", lambda x: x.group(0) if re.search("مجموعة|لادن|النزاع", x.group(0)) else MASKED, ex)


def ordinal(s):
    s = re.sub(r"[()\[\]«»\"]", " ", s)
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    U = {"الاول": 1, "الاولي": 1, "الحادي": 1, "الحاديه": 1, "الثاني": 2, "الثانيه": 2, "الثالث": 3, "الثالثه": 3, "الرابع": 4, "الرابعه": 4,
         "الخامس": 5, "الخامسه": 5, "السادس": 6, "السادسه": 6, "السابع": 7, "السابعه": 7, "الثامن": 8, "الثامنه": 8, "التاسع": 9, "التاسعه": 9,
         "العاشر": 10, "العاشره": 10}
    T = {"العشرون": 20, "العشرين": 20, "الثلاثون": 30, "الثلاثين": 30, "الاربعون": 40, "الاربعين": 40, "الخمسون": 50, "الخمسين": 50,
         "الستون": 60, "الستين": 60, "السبعون": 70, "السبعين": 70, "الثمانون": 80, "الثمانين": 80, "التسعون": 90, "التسعين": 90}
    H = {"المائه": 100, "المئه": 100, "مائه": 100, "مئه": 100, "المائتين": 200, "المئتين": 200, "الثلاثمائه": 300, "الاربعمائه": 400,
         "الخمسمائه": 500, "الستمائه": 600, "السبعمائه": 700, "الثمانمائه": 800, "التسعمائه": 900}
    v, anyw = 0, False
    for w in s.split():
        if w.startswith("وال"):
            w = w[1:]
        if w in U: v += U[w]; anyw = True
        elif w in T: v += T[w]; anyw = True
        elif w in ("عشر", "عشره"): v += 10; anyw = True
        elif w in H: v += H[w]; anyw = True
        elif w == "بعد": pass
        else: return None
    return v if anyw else None


CITE = re.compile(r"(?:الماد[ةه]|المواد)\s*(?:رقم\s*)?([^.؛:\n]{1,70}?)\s*من\s*(النظام (?:ذاته|نفسه|المذكور|ذات[هه])|نظام (?:ذاته|نفسه)|(?:ال)?نظام [^\s،,.؛:()]+(?: [^\s،,.؛:()]+){0,3})")


def _slash(a, b):
    hi, lo = max(a, b), min(a, b)
    return str(hi) if lo < 10 <= hi else " "


def cited(ex, law_name, nots=(), decree=None):
    """أرقام مواد law_name المذكورة صراحة في المقتطف (أو بـ«النظام ذاته» بعد تسميته)، بلا أرقام الفقرات."""
    out, last = set(), ""
    ex = ex.replace("…", " ")
    for m in CITE.finditer(ex):
        grp, tgt = m.group(1), re.sub(r"^النظام ", "نظام ", m.group(2))
        if re.match(r"نظام (ذاته|نفسه|المذكور|ذات)", tgt):
            if not last:
                continue
            tgt = last
        else:
            last = tgt
        if not (tgt == law_name or tgt.startswith(law_name + " ")) or re.search(r"\sمن\s|اللائح", f" {grp} "):
            continue
        rest = tgt[len(law_name):].split()
        if rest and rest[0] in nots:
            continue
        if decree and not re.match(r"النظام|نظام (ذاته|نفسه)", m.group(2)):
            after = ex[m.end():m.end() + 90].translate(AR)
            dm = re.search(r"م\s*/\s*(\d+)", after)
            if dm and "م/" + dm.group(1) != decree and not re.search("المعدل|تعديل", after[:dm.start()]):
                continue
        # (317/1) أو (1/29): رقم المادة هو الأكبر إذا كان الآخر رقم فقرة صغيرًا؛ وإلا فالترقيم ملتبس فيُترك
        g = re.sub(r"(\d+)\s*/\s*(\d+)", lambda x: _slash(int(x.group(1)), int(x.group(2))), grp.translate(AR))
        nums = [int(x) for x in re.findall(r"\d+", g)]
        if not nums:
            o = ordinal(grp)
            nums = [o] if o else []
        out.update(nums)
    return out


def trim(ex, n):
    """يبدأ المقتطف من أول الجملة التي فيها الاستناد، ويقف عند نهاية جملة قريبة."""
    i = ex.find("الماد")
    cut = max(ex.rfind(c, 0, max(i, 0)) for c in ("،", ".", "؛", ":"))
    s = ex[cut + 1:] if 0 <= cut < i else ex
    s = s.strip(" ،.؛")
    if len(s) > 300:
        s = s[:300].rsplit(" ", 1)[0] + "…"
    elif not s.endswith((".", "»", "\"")):
        s += "…"
    return s


def hdate(h):
    try:
        y, m, d = (int(x) for x in h.split("-"))
        return f"{d} {HMONTHS[m - 1]} {y}هـ"
    except Exception:
        return h


def read_raw(files):
    raw = []
    for fn in files:
        t = Path(fn).read_text(encoding="utf-8")
        if t.lstrip().startswith("["):
            try:
                j = json.loads(t)
                if j and isinstance(j[0], dict) and "type" in j[0]:
                    t = "".join(x.get("text", "") for x in j)
            except Exception:
                pass
        for part in re.findall(r"@@BEGIN@@(.*?)@@END@@", t, re.S) or [t]:
            raw += json.loads(part)
    return raw


def do_import(files, slug, name, maxn, raw=None, aliases=(), min_date="", nots=(), decree=None):
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / f"{slug}.json"
    db = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"law": slug, "name": name, "source": SRC_NAME, "items": []}
    if aliases:
        db["aliases"] = list(aliases)
    have = {x["no"]: x for x in db["items"]}
    raw = read_raw(files) if raw is None else raw
    kept = dropped = 0
    for r in raw:
        cites = {}
        if min_date and r["hd"] < min_date:
            continue
        for key, v in r["arts"].items():
            lname, _, n = key.rpartition("::")
            if lname and lname != name:
                continue
            ex = clean(v["ex"])
            n = int(n)
            if n < 1 or n > maxn or n not in cited(ex, name, nots, decree):
                dropped += 1
                continue
            cites[str(n)] = {"ex": names(scrub_ex(trim(ex, n))), "via": v.get("h", "x"), "part": v.get("k", "f")}
        if not cites:
            continue
        op = clean(r.get("op", ""))
        op = re.sub(r"\s*،?\s*(وصلى الله|وبالله التوفيق|والله الموفق).*$", "", op)
        if len(op) > 240:
            op = op[:240].rsplit(" ", 1)[0] + "…"
        op = scrub_op(names(op))
        it = {"no": r["no"], "id": r["id"], "date": r["hd"], "court": r["court"], "city": r["city"],
              "level": "first-final" if not r.get("ap") else "appeal", "op": op, "cites": cites}
        if r.get("ap"):
            it["appeal"] = {k: r["ap"].get(k) for k in ("no", "hd", "court", "city")}
        have[r["no"]] = it
        kept += sum(1 for _ in cites)
    db["items"] = sorted(have.values(), key=lambda x: x["date"], reverse=True)
    if not db["items"]:
        return
    f.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{f.name}: {len(db['items'])} حكمًا، أُضيف {kept} ربطًا، واستُبعد {dropped} لعدم تأكد الربط")


# ---------- العرض (يستدعيه build.py) ----------
def load():
    """{slug: {المادة: [عناصر]}}"""
    out = {}
    if not DIR.exists():
        return out
    for f in sorted(DIR.glob("*.json")):
        if f.name == "laws.json":
            continue
        db = json.loads(f.read_text(encoding="utf-8"))
        by = {}
        for it in db["items"]:
            for n, c in it["cites"].items():
                by.setdefault(int(n), []).append((it, c))
        for v in by.values():  # قرارات المحكمة العليا أولًا ثم الأحدث
            v.sort(key=lambda ic: ("العليا" not in (ic[0].get("court") or "")))
        for slug in [db["law"]] + db.get("aliases", []):
            out[slug] = by
    return out


def count_phrase(k):
    w = "حكم قضائي منشور استند إليها" if k == 1 else ("حكمان قضائيان منشوران استندا إليها" if k == 2 else (f"{k} أحكام قضائية منشورة استندت إليها" if k <= 10 else f"{k} حكمًا قضائيًا منشورًا استندت إليها"))
    return "و" + w


def url(it):
    return f"/hukm/{it['k']}" if it.get("k") else f"https://laws.moj.gov.sa/ar/JudicialDecisionsList/1/{it['id']}"


def li(it, c):
    court = it.get("court") or ""
    if "العليا" in court or "الهيئة الدائمة" in court or "الهيئة العامة" in court:
        lvl = "قرار " + ("الهيئة الدائمة" if "الدائمة" in court else "المحكمة العليا")
    else:
        lvl = "حكم ابتدائي" if it.get("level") == "first-final" else "حكم صدر فيه استئناف"
    f = it.get("fate") or (("q", "صدر فيه حكم استئناف، فراجع منطوقه") if it.get("appeal") else ("-", "لا نعلم باستئناف") if lvl == "حكم ابتدائي" else ("", ""))
    fb = f' <span class="hks {f[0] if f[0] != "-" else "u"}">{E(f[1])}</span>' if f[0] else ""
    # نتيجة الاستئناف تُذكر إن قُرئت من منطوقه (content/moj-full)، وإلا نُبّه القارئ إلى مراجعتها
    apn = ""
    if it.get("appeal"):
        ap = it["appeal"]
        ref = "، ".join(filter(None, [f"رقمه {ap['no']}" if ap.get("no") and ap["no"] != it.get("no") else "", f"تاريخه {hdate(ap['hd'])}" if ap.get("hd") else ""]))
        src = "والاستناد إلى المادة ورد في أسباب حكم الاستئناف. " if c.get("part") == "a" else ""
        apn = f'<p class="pap"><b>صدر في القضية حكم استئناف{" (" + E(ref) + ")" if ref else ""}.</b> {src}{"نتيجته: " + E(ap["r"]) + " (قراءة آلية لمنطوقه)." if ap.get("r") else "راجع نتيجته في النص الكامل قبل الاحتجاج بالحكم."}{f" ومما جاء في أسبابه: \"{E(it["why"])}\"" if it.get("why") else ""}</p>'
    if c.get("reg") and c.get("via") == "r":
        c = {**c, "via": "g"}
    via = ' <span class="pv">بإحالة إلى اللائحة أو نظامها المذكور قبلها</span>' if c.get("via") == "g" else ' <span class="pv" title="ذكرت المحكمة النظام صراحة قبلها ثم أحالت إليه بعبارة «النظام ذاته»">بإحالة «النظام ذاته»</span>' if c.get("via") == "r" else ""
    if c.get("party"):
        via += ' <span class="pv">في سياق كلام أحد الخصوم</span>'
    op = f'<p class="pop"><b>المنطوق:</b> {E(it["op"])}</p>' if it.get("op") else ""
    return (f'<li class="pc"><div class="prh"><span class="prt">{lvl}</span> <b>{E(it.get("court") or "")}{(" – " + E(it["city"])) if it.get("city") else ""}</b>'
            f' · رقم {E(it.get("no") or "")} · {E(hdate(it.get("date") or ""))}{fb}{via}</div>'
            f'<blockquote>«{E(c["ex"])}»</blockquote>{op}{apn}'
            + (f'<a class="psrc" href="{url(it)}">اقرأ نص الحكم كاملًا ←</a></li>' if it.get("k") else f'<a class="psrc" href="{E(url(it))}" rel="nofollow noopener" target="_blank">نص الحكم كاملًا في {SRC_NAME} ↗</a></li>'))


NOTE = (f'<p class="pnote">مصدر الأحكام: <a href="{SRC_URL}" rel="nofollow noopener" target="_blank">{SRC_NAME}</a> (منشورة رسميًا مع حجب أسماء الأطراف). '
        'الربط بالمادة آلي من «أسباب الحكم» نفسها، ولا يُعرض إلا ما ذُكر فيه رقم المادة واسم النظام أو اللائحة صراحة أو بإحالة إليه. '
        'والترتيب آلي: ما توسّعت المحكمة في الكلام عن المادة فيه أولًا ثم الأحدث، وآخره ما أُلغي في الاستئناف وما جاء في سياق كلام أحد الخصوم. وحالة الحكم في الاستئناف قراءة آلية لمنطوقه المنشور. '
        'الحكم يُطبّق المادة على وقائعه، ولا يُغني عن الرجوع إلى نصه الكامل.</p>')


OUTCOMES = [("إلزام", r"\bب?الزام"), ("رفض", r"\bو?ب?رفض|\bبرد (هذه )?(الدعوي|دعوي)"), ("عدم قبول أو سماع أو اختصاص", r"عدم (ال)?(قبول|سماع|اختصاص|جواز)"),
            ("صلح", r"\bب?الصلح|\bصلحا|اصطلح|المصالحه"), ("ترك أو تنازل أو شطب", r"(?<![ء-ي])و?ب?ترك(?![ء-ي])|\bب?شطب|تنازل")]


def outcome(it):
    """تصنيف آلي لأول المنطوق المحفوظ. يعيد None إذا لم يُحفظ المنطوق أو لم يُقرأ بيقين."""
    o = re.sub("[أإآ]", "ا", it.get("op") or "").replace("ة", "ه").replace("ى", "ي")
    o = re.sub(r" +", " ", re.sub(r"[^ء-ي ]", " ", o))[:150]
    w = [k for k, p in OUTCOMES if re.search(p, o)]
    return None if not w else w[0] if len(w) == 1 else "منطوق جمع أكثر من نتيجة"


def _bars(rows, total):
    return '<table class="pbars">' + "".join(
        f'<tr><th scope="row">{E(k)}</th><td><i style="width:{max(2, round(100 * v / total))}%"></i></td><td>{v:,}</td></tr>' for k, v in rows) + "</table>"


def analysis(items, n, least=10):
    """«كيف طبّقت المحاكم المادة»: توزيع الأحكام المنشورة تحتها. أعداد فقط بلا استنتاج."""
    if len(items or []) < least:
        return ""
    its = [i for i, _ in items]
    years = Counter((i.get("date") or "")[:4] for i in its)
    years.pop("", None)
    cities = Counter(i["city"] for i in its if i.get("city"))
    top = cities.most_common(6)
    if len(cities) > 6:
        top.append(("مدن أخرى", sum(cities.values()) - sum(v for _, v in top)))
    first = [i for i in its if i.get("level") == "first-final" and "العليا" not in (i.get("court") or "") and "الهيئة" not in (i.get("court") or "")]
    outs = Counter(filter(None, map(outcome, first)))
    k = sum(outs.values())
    ap = sum(1 for i in its if i.get("appeal"))
    sup = sum(1 for i in its if "العليا" in (i.get("court") or ""))
    facts = [f"<li><b>{len(its):,}</b> حكمًا مفهرسًا استند إليها</li>"] + ([f"<li><b>{sup:,}</b> من المحكمة العليا</li>"] if sup else []) + ([f"<li><b>{ap:,}</b> صدر فيها استئناف</li>"] if ap else [])
    cols = f'<section><h3>حسب السنة الهجرية</h3>{_bars(sorted(years.items(), reverse=True)[:8], max(years.values()))}</section>' if years else ""
    cols += f'<section><h3>حسب المدينة</h3>{_bars(top, max(v for _, v in top))}</section>' if len(cities) > 1 else ""
    if k >= least:
        cols += f'<section><h3>منطوق الأحكام التي لم يُذكر فيها استئناف</h3>{_bars(outs.most_common(), max(outs.values()))}<p>من {k:,} حكمًا أمكن تصنيف منطوقه.</p></section>'
    return (f'<h2 id="applied">كيف طبّقت المحاكم المادة ({n})</h2><ul class="pfacts">{"".join(facts)}</ul><div class="pcols">{cols}</div>'
            '<p class="pnote">الأعداد للأحكام المفهرسة في هذا الموقع وحدها، لا لكل ما أصدرته المحاكم. وتصنيف المنطوق آلي، ويصف نتيجة الدعوى كلها لا أثر هذه المادة فيها.</p>')


def samples(items, n, least=10):
    """نموذج حديث من كل نتيجة انتهت إليها الأحكام: في الدعوى، ثم في الاستئناف."""
    if len(items) < least:
        return ""
    got = {}
    for it, _ in items:
        if not it.get("k"):
            continue
        ap = (it.get("appeal") or {}).get("r")
        if ap and ap.startswith(("قرار في", "عدول", "عدم قبول التماس")):
            continue  # قرار لاحق لا يدل على مصير الحكم
        keys = ["استئناف: " + ap] if ap else [] if it.get("appeal") else [outcome(it)]
        for x in keys:
            if x and not x.startswith("منطوق"):
                got.setdefault(x, []).append(it)
    if len(got) < 2:
        return ""
    row = lambda k, v: (f'<li><a href="{url(v[0])}"><b>{E(k)}</b>: {E(v[0].get("court") or "")}{(" – " + E(v[0]["city"])) if v[0].get("city") else ""} رقم {E(v[0].get("no") or "")}</a>'
                        f'<span class="om">{E(hdate(v[0].get("date") or ""))} · وله {len(v):,} من الأحكام المنشورة هنا</span></li>')
    order = sorted(got.items(), key=lambda kv: (kv[0].startswith("استئناف"), -len(kv[1])))
    return (f'<h2 id="trends">نموذج من كل نتيجة</h2><p>أحدث حكم من كل نتيجة انتهت إليها الدعاوى التي طُبقت فيها المادة ({n})، لتقارن بين الوقائع. والنتيجة قراءة آلية للمنطوق.</p>'
            f'<ol class="olist">{"".join(row(k, v) for k, v in order)}</ol>')


def render_law(items, n, more_url=None, top=1):
    if not items:
        return ""
    lst = "".join(li(it, c) for it, c in items[:top])
    more = f'<a class="pmore" href="{more_url}">كل الأحكام ({len(items)}) في صفحة المادة ←</a>' if more_url and len(items) > top else ""
    return (f'<details class="prec"><summary>⚖ أحكام قضائية استندت إلى المادة ({n}) <span>{len(items)}</span></summary>'
            f'<ul class="plist">{lst}</ul>{more}{NOTE}</details>')


def render_madda(items, n, top=25, slug=None):
    if not items:
        return ""
    more = (f'<p class="pmore">يُعرض هنا {top} حكمًا، ويُقدَّم ما توسّعت المحكمة في الكلام عن المادة فيه. <a href="/hukm/?l={quote(slug)}&amp;art={n}">تصفّح الأحكام التي طبّقت المادة ({n}) بنصوصها الكاملة، وصفّها بالنتيجة والمدينة والسنة ←</a></p>'
            if slug and any(it.get("k") for it, _ in items) else "") if len(items) > top else ""
    return (analysis(items, n) + samples(items, n) + f'<h2 id="prec">أحكام قضائية استندت إلى المادة ({n}) <small>({len(items)})</small></h2>'
            f'<ul class="plist">{"".join(li(it, c) for it, c in items[:top])}</ul>{more}{NOTE}')


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "import-multi":
        cfg = json.loads((DIR / "laws.json").read_text(encoding="utf-8"))
        raw = read_raw(a[1:])
        for name, c in cfg.items():
            if name != "_":
                do_import(None, c["slugs"][0], name, c["max"], raw, c["slugs"][1:], c.get("minDate", ""), c.get("not", ()), c.get("decree"))
    elif a and a[0] == "reverify":
        # يعيد فحص كل ربط محفوظ بقواعد cited الحالية: يحذف ما لا يثبت، ويضيف رقمًا صححته القواعد من المقتطف نفسه
        cfg = json.loads((DIR / "laws.json").read_text(encoding="utf-8"))
        for name, c in cfg.items():
            if name == "_":
                continue
            f = DIR / (c["slugs"][0] + ".json")
            if not f.exists():
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            rm = add = 0
            for it in d["items"]:
                new = {}
                for k, v in it["cites"].items():
                    got = {n for n in cited(v["ex"], name, c.get("not", ()), c.get("decree")) if 0 < n <= c["max"]}
                    if int(k) in got:
                        new.setdefault(k, v)
                    else:
                        rm += 1
                        for n in got - {int(x) for x in it["cites"]}:
                            if str(n) not in new:
                                new[str(n)] = v
                                add += 1
                it["cites"] = new
            d["items"] = [it for it in d["items"] if it["cites"]]
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f.name, "حُذف", rm, "صُحح", add, "بقي", len(d["items"]))
    elif a and a[0] == "scrub":  # يطبق حجب الأسماء على المحفوظ (آمن للتكرار)
        for f in sorted(DIR.glob("*.json")):
            if f.name == "laws.json":
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            k = h = e = 0
            for it in d["items"]:
                o = it.get("op") or ""
                it["op"] = scrub_op(names(o))
                k += it["op"] != o
                h += bool(o and not it["op"])
                for c in it["cites"].values():
                    x = names(scrub_ex(c["ex"]))
                    e += x != c["ex"]
                    c["ex"] = x
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{f.name}: تغيّر {k} منطوقًا (منها {h} حُجب كله) و{e} مقتطفًا")
    elif a and a[0] == "import":
        files = [x for x in a[1:] if not x.startswith("--") and a[a.index(x) - 1] not in ("--law", "--name", "--max")]
        opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
        do_import(files, opt("--law"), opt("--name"), int(opt("--max", "2000")))
    else:
        print(__doc__)
