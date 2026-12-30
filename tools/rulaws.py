"""ربط الأحكام بالأنظمة واللوائح التي استندت إليها، في الاتجاهين (AGENTS.md، قسم «ربط الأحكام بالأنظمة»).

القاعدة: لا يُربط رقم مادة بنظام في المكتبة إلا إذا ثبت أنه النظام نفسه الذي طبقه الحكم: بأداة إصداره (المرسوم أو القرار ورقمه وسنته)،
أو باسمه مع صدور الحكم بعد النظام بسنتين فأكثر وخلو الحكم من أداة نظام سابق بالاسم نفسه. وما استند إلى نظام سابق يُذكر باسمه وأداته،
ويُشار إلى النظام القائم بلا رقم مادة، لاختلاف الترقيم.
"""
import collections, importlib.util, json, lzma, re
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location("precedents", ROOT / "tools/precedents.py")
P = importlib.util.module_from_spec(_s)
_s.loader.exec_module(P)

DOCW = r"(?:نظام|لائح[ةه]|لوائح|قواعد|تعليمات|ضوابط|تنظيم|قانون)"
_TR = str.maketrans("٠١٢٣٤٥٦٧٨٩ﺆ", "0123456789ؤ")


def nz(s):
    """اسم موحد للمقارنة: بلا تشكيل ولا همزات ولا أقواس."""
    s = re.sub("[\u064B-\u0652\u0640]", "", s.translate(_TR)).replace("_", " ")
    s = re.sub(r"\([^)]*\)", " ", re.sub("[أإآٱ]", "ا", s)).replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"\s*(?:لعام|لسنه)?\s*1[34]\d\d\s*ه?ـ?\s*$", "", re.sub(r"[^\w ]", " ", s))
    return re.sub(r"\s+", " ", s).strip()


STOP = set("نظام لائحه لوائح قواعد تعليمات ضوابط تنظيم قانون التنفيذيه في من علي الي و عن العامه العام لنظام للنظام الخاص الخاصه بشان المعدل المعدله الجديد الموحد الموحده بن".split())


def words(n):
    out = set()
    for w in nz(n).split():
        w = re.sub(r"^(?:وال|بال|كال|فال|ال|لل|ول)(?=\w{3})", "", w)
        w = re.sub(r"^[ول](?=\w{4})", "", w)
        w = re.sub(r"(?:ات|ين|ون|يه|ه)$", "", w) if len(w) > 4 else w
        if w not in STOP and len(w) > 1:
            out.add(w)
    return out


def alike(a, b):
    a, b = words(a), words(b)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= .5


# ---------- أداة الإصدار: نوعها ورقمها وتاريخها ----------
KIND = [("م", r"(?:ال)?مرسوم (?:ال)?ملكي(?: ال?كريم)?"), ("أ", r"(?:ال)?[أا]مر (?:ال)?(?:ملكي|سام[يى])(?: ال?كريم)?"), ("و", r"(?:ال)?قرار (?:مجلس الوزراء|رئيس مجلس الوزراء)(?: الموقر)?"),
        ("ق", r"(?:ال)?قرار(?:ات)?(?: ال?وزاري| (?:وزير|مجلس|معالي|سمو|رئيس|وزارة|الهيئة|هيئة|اللجنة|محافظ)[^()\d\n.؛:]{0,75}?)?")]
INST = re.compile("(" + "|".join(p for _, p in KIND) + r")\s*(?:ذي الرقم|رقم|ذو الرقم)?\s*[:]?\s*\(?\s*((?:[ء-ي]{1,3}\s*/\s*)?\d[\d/\-]*(?:\s*/\s*[ء-ي]{1,3})?|[ء-ي]{1,2}\s*/\s*\d+)\s*\)?"
                  r"(?:\s*(?:،|و|في|ب|بـ|المؤرخ(?: في)?)*\s*(?:ال)?(?:تاريخ|صادر في)?\s*:?\s*\(?\s*(\d{1,4}\s*[/\-]\s*\d{1,2}\s*[/\-]\s*\d{1,4}|1[34]\d\d))?")


def when(s):
    """«1423/11/3» أو «3/11/1423» ← (السنة، الشهر، اليوم)، والمجهول صفر."""
    v = [int(x) for x in re.findall(r"\d+", s or "")]
    y = next((x for x in v if 1340 <= x <= 1460), 0)
    if not y:
        return 0, 0, 0
    if len(v) != 3 or v[1] > 12:
        return y, 0, 0
    d = v[2] if v[0] == y else v[0]
    return (y, v[1], d) if d <= 30 else (y, 0, 0)


def num(s):
    """الرقم مجردًا من الحرف ومن ترتيب أجزائه: «م/51» و«51/م» سواء."""
    return "-".join(sorted(re.findall(r"\d+", s)))


def inst(s):
    """أداة الإصدار في عبارة: (النوع، الرقم، السنة، الشهر، اليوم) أو None."""
    m = INST.search(s.translate(_TR))
    return _inst(m) if m else None


def _inst(m):
    k = next(k for k, p in KIND if re.match(p, m[1]))
    return (k, num(m[2]), *when(m[3]))


# أسماء شائعة في الأحكام لأنظمة في المكتبة
AKA = {"نظام_مكافحة_جرائم_المعلوماتية": ["نظام مكافحة الجرائم المعلوماتية", "نظام الجرائم المعلوماتية", "نظام جرائم المعلوماتية"], "نظام_مكافحة_المخدرات_والمؤثرات_العقلية": ["نظام مكافحة المخدرات"],
       "نظام_مكافحة_غسل_الأموال": ["نظام مكافحة غسيل الأموال", "نظام غسل الأموال"], "نظام_السوق_المالية": ["نظام هيئة السوق المالية"]}
# «النظام التجاري (نظام المحكمة التجارية)» تنسبه هيئة الخبراء إلى المرسوم م/2 لعام 1390هـ، والأحكام إلى الأمر 32 لعام 1350هـ، ونصه واحد (قورنت المادة 443)
ALSO = {"النظام_التجاري_نظام_المحكمة_التجارية": [("م", "32", 1350), ("أ", "32", 1350)]}
# أنظمة لا سابق لها باسمها في المملكة، فلا يلتبس ترقيمها بنسخة أقدم
FRESH = {nz(x) for x in ("نظام الإثبات", "نظام المحاكم التجارية", "نظام المعاملات المدنية", "نظام الأحوال الشخصية", "نظام الإفلاس", "نظام التجارة الإلكترونية", "نظام الامتياز التجاري",
         "نظام ضمان الحقوق بالأموال المنقولة", "نظام مكافحة جرائم المعلوماتية", "نظام مكافحة الجرائم المعلوماتية", "نظام السوق المالية", "نظام هيئة السوق المالية", "نظام التكاليف القضائية",
         "نظام المرافعات أمام ديوان المظالم", "اللائحة التنفيذية لنظام المحاكم التجارية", "اللائحة التنفيذية لنظام الإفلاس", "نظام التنفيذ أمام ديوان المظالم")}
# اسم صار بعد هذا التاريخ يُطلق على نظام آخر (المحاكم التجارية)، فلا يُربط بلا أداة
UNTIL = {nz("نظام المحكمة التجارية"): (1441, 8, 15), nz("النظام التجاري"): (1441, 8, 15)}
KILL = re.compile(r"(?:يحل|تحل)[^.؛\n]{0,45}محل|[يت]لغ[يى]|أُ?لغي")

# ---------- فهرس المكتبة ووثائق المركز الوطني والأوامر ----------
_I = None


def own(t):
    """اسم النظام أو اللائحة إن كانت الوثيقة نصه، لا تعديلًا عليه ولا قرارًا فيه."""
    if not re.match("(?:ال)?" + DOCW + r"\s", t):
        return []
    t = re.sub(r"\s*(?:ال)?معدل[ةه]?(?=\s*(?:لعام|$))", "", t)
    return [re.sub(r"\s*و(?:مذكرته|لائحته|جدول|ملحق)\S*(?: (?!لعام)\S+)*", "", t)]


class Index:
    def __init__(self):
        cfg = json.loads((ROOT / "content/precedents/laws.json").read_text(encoding="utf-8"))
        cfg = {v["slugs"][0]: (k, v) for k, v in cfg.items() if k != "_"}
        combined = {s for _, v in cfg.values() for s in v["slugs"][1:]}
        ends = []
        self.docs, self.by, self.names = {}, collections.defaultdict(list), collections.defaultdict(list)
        for f in sorted((ROOT / "content/laws").glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            m = d["law"][0] if isinstance(d["law"], list) else d["law"]
            m = m if "titleAr" in m else m["law"]
            if m["slug"] in combined or not isinstance(d.get("getArticles"), list):
                continue
            t = re.sub(r"\s+", " ", re.sub(r"(?<=\D)1$", "", m["titleAr"].replace("_", " "))).strip()
            arts = {a["articleNumber"] for a in d["getArticles"] if isinstance(a.get("articleNumber"), int)}
            src = m.get("boeDecree") or (m.get("mojIssuance") or "") + " وتاريخ " + (m.get("mojIssueDate") or "")
            i = inst(src)
            yt = max([int(x) for x in re.findall(r"(?<!\d)1[34]\d\d(?!\d)", t.translate(_TR))], default=0)
            years = [when(x) for x in re.findall(r"\d{1,4}\s*/\s*\d{1,2}\s*/\s*\d{1,4}", src.translate(_TR))]
            since = max(years, default=(0, 0, 0))
            if not since[0]:
                g = re.match(r"(1[34]\d\d)-(\d+)-(\d+)", m.get("uqnDate") or "")
                since = tuple(map(int, g.groups())) if g else (0, 0, 0)
            nm = [t] + AKA.get(m["slug"], []) + [x for x in re.findall(r"\(\s*((?:نظام|لائحة)[^)]{6,60}?)\s*\)", t)]
            if m["slug"] in cfg:
                k, v = cfg[m["slug"]]
                nm.append(k)
                g = tuple(map(int, v["minDate"].split("-")))
                since = max(since, g) if since[0] else g
                if not i and v.get("decree"):
                    i = ("م", num(v["decree"]), g[0], 0, 0)
            if yt > since[0]:  # «لعام 1434هـ» في العنوان: نسخة أحدث من أداة الإصدار الأصلية
                since, i = (yt, 1, 1), None
            e = {"k": "L", "id": m["slug"], "t": t, "inst": i, "since": since, "arts": arts, "names": nm}
            self._add(e)
            for x in ALSO.get(m["slug"], ()):
                self.by[x].append(e)
            for a in d["getArticles"]:
                x = a.get("contentAr") or ""
                if (g := KILL.search(x)):
                    ends.append((e, a.get("articleNumber"), x[g.start():]))
        A = json.loads(lzma.open(ROOT / "content/agency-docs/ncar.json.xz").read())
        for x in A:
            w = when(x.get("h", "").replace("-", "/"))
            k = {"مرسوم ملكي": "م", "أمر ملكي": "أ", "أمر سامي": "أ", "قرار مجلس الوزراء": "و"}.get(x["by"], "ق")
            self._add({"k": "N", "id": x["id"], "t": x["t"], "inst": (k, num(x.get("no") or ""), *w), "since": w, "arts": set(), "names": [] if "تعديل" in x.get("kind", "") else own(x["t"]), "off": x.get("st") == "غير سارية"})
        # لوائح منشورة في أقسام الجهات الأخرى، وأداة إصدارها من قائمة المركز الوطني
        for p, (t, by, no, h, st) in json.loads((ROOT / "content/precedents/agency-inst.json").read_text(encoding="utf-8")).items():
            w = when(h.replace("-", "/"))
            self._add({"k": "N", "id": p.split("/")[1], "ag": p.split("/")[0], "t": t, "inst": ({"مرسوم ملكي": "م", "أمر ملكي": "أ", "أمر سامي": "أ", "قرار مجلس الوزراء": "و"}.get(by, "ق"), num(no), *w), "since": w, "arts": set(), "names": own(t), "off": st == "غير سارية"})
        for f in sorted((ROOT / "content/orders").glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("number") and d.get("type") and d["number"] not in d.get("title", ""):
                w = when((d.get("docDate") or d.get("hijri") or "").replace("-", "/"))
                k = {"مرسوم ملكي": "م", "أمر ملكي": "أ", "أمر سامي": "أ", "قرار مجلس الوزراء": "و"}.get(d["type"], "ق")
                self._add({"k": "O", "id": d["uid"], "t": d.get("title") or d["type"], "inst": (k, num(d["number"]), *w), "since": w, "arts": set(), "names": own(d.get("title") or ""), "off": d.get("valid") == "غير سارية"})
        # ما نص نظام في المكتبة على حلوله محله أو إلغائه: أداته ← (النظام الجديد، مادته)
        self.after = {}
        for e, n, x in ends:
            for r in reads(x[:900]):
                i = r["i"]
                if i and i[2] and not r["a"] and not MAD.search(x[max(0, r["p"] - 70):r["p"]].rsplit("نظام", 1)[-1]) and not re.search("تعديل|المضاف", x[max(0, r["p"] - 40):r["p"]]) and (not e["inst"] or e["inst"][:3] != i[:3]):
                    self.after.setdefault((i[0] if i[0] in "مأو" else "ق", i[1], i[2]), []).append((e, n, r["n"]))
        # الأسماء مرتبة بالأطول، للمطابقة من أول العبارة. والاسم الواحد قد تكون له نسختان
        self.heads = collections.defaultdict(list)
        for n in sorted(self.names, key=lambda n: -len(n)):
            self.heads[" ".join(n.split()[:2])].append(n)

    def _add(self, e):
        self.docs[(e["k"], e["id"])] = e
        i = e["inst"]
        if i and i[1] and i[2]:
            self.by[(i[0] if i[0] in "مأو" else "ق", i[1], i[2])].append(e)
        for n in {nz(x) for x in e["names"]}:
            if len(n.split()) > 1 and n != "اللائحه التنفيذيه":  # اسم لا يعيّن لائحة بذاتها
                self.names[n].append(e)

    def name(self, s):
        """أطول اسم وثيقة تبدأ به العبارة."""
        s = nz(s)
        s = re.sub("^ال(?=(?:نظام|قواعد|تعليمات|ضوابط) )", "", s)
        w = s.split()
        for n in self.heads.get(" ".join(w[:2]), ()):
            if s == n or s.startswith(n + " "):
                return n
        return None

    def find(self, i, name=""):
        """الوثيقة بأداة إصدارها، ولا تُقبل إلا إذا شابه اسمها ما سماه الحكم. والمكتبة قبل المركز الوطني قبل الأوامر."""
        c = self.by.get((i[0], i[1], i[2]), []) if i and i[1] and i[2] else []
        if name:
            if not c and i and i[1] and i[2]:  # قد يخطئ الحكم في نوع الأداة (مرسوم أو أمر)، والاسم فاصل
                c = [e for k in "مأو" for e in self.by.get((k, i[1], i[2]), [])]
            isreg = bool(re.match("(?:ال)?(?:لائح|لوائح)", name))
            c = [e for e in c if e["names"] and any(alike(name, n) and isreg == bool(re.match("(?:ال)?(?:لائح|لوائح)", n)) for n in e["names"])]
        else:
            c = [e for e in c if i[3] and e["inst"][3:] == i[3:]]
            if len({e["id"] for e in c if e["k"] == c[0]["k"]}) > 1:
                return None
        return min(c, key=lambda e: "LNO".index(e["k"])) if c else None


def index():
    global _I
    _I = _I or Index()
    return _I


# ---------- قراءة الحكم ----------
MAD = re.compile(r"(?<![ء-ي])[وفبلك]{0,2}(?:ال|ل)?(?:ماد[ةه]|مادت(?:ان|ين)|مواد)(?![ء-ي])")
LAW = re.compile(r"(?<![ء-ي])(?:من |في |ل|و|ب)?((?:ال)?" + DOCW + r"(?![ء-ي])[^\n؛:.()\[\]«»\"0-9٠-٩،,]{3,110})")
HEAD = re.compile(r"\s*(?:رقم)?\s*:?\s*[(\[«\"]*\s*(?:[ء-ي]{1,3}\s*/\s*)?(?:\d|(?:ال)?(?:[أا]ول|حادي|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر|عشر[وي]|ثلاث[وي]|[أا]ربع[وي]|خمس[وي]|ست[وي]|سبع[وي]|ثمان[وي]|تسع[وي]|\S{0,6}مائ|\S{0,6}مئ))")
ORDW = re.compile(r"(?:(?:ال)?(?:[أا]ول[ىي]?|حادي[ةه]?|ثاني[ةه]?|ثالث[ةه]?|رابع[ةه]?|خامس[ةه]?|سادس[ةه]?|سابع[ةه]?|ثامن[ةه]?|تاسع[ةه]?|عاشر[ةه]?)(?: عشر[ةه]?)?|(?:ال)?(?:عشر|ثلاث|[أا]ربع|خمس|ست|سبع|ثمان|تسع)[وي]ن|(?:ال)?(?:[ء-ي]{0,6})?(?:مائ[ةه]|مئ[ةه]|مائتين|مئتين)|بعد)(?![ء-ي])")
UNIT = re.compile(r"(?:ال)?(?:حادي|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع)[ةه]?$")
TENS = re.compile(r"(?:ال)?(?:عشر|ثلاث|[أا]ربع|خمس|ست|سبع|ثمان|تسع)[وي]ن$")


def one(tok):
    """رقم المادة في مرجع واحد بين قوسين: «13/ب»، «1/36»، «8/1/أ». والملتبس صفر."""
    v = re.findall(r"\d+|[ء-ي]+", tok)
    if any(x[0] == "0" for x in v):  # رقم معكوس في الأصل
        return 0
    d = [int(x) for x in v if x.isdigit()]
    if not d:
        return 0
    if len(d) == 1:
        return d[0]
    big = [x for x in d if x >= 10]
    if len(big) == 1 and len(d) == 2:
        return big[0]
    if len(big) > 1:
        return 0
    if not v[-1].isdigit() and v[0].isdigit():  # الحرف فقرة فرعية، فالمادة في الطرف المقابل
        return d[0]
    if not v[0].isdigit() and v[-1].isdigit():
        return d[-1]
    return 0


def articles(s):
    """أرقام المواد في العبارة الواقعة بين «المادة» و«من النظام». ولا تُحسب أرقام الفقرات."""
    out = []
    for x in re.split(MAD, s.translate(_TR))[1:]:
        if not HEAD.match(x):  # «لمادة الأمفيتامين»
            continue
        x = re.split(r"(?<![ء-ي])[وفب]?(?:ال)?فقر(?:[ةه]|ات|تان|تين)|(?<![ء-ي])[وب]?(?:ال)?بند", x)[0]
        x = re.sub(r"\s*/\s*", "/", x)
        d = re.findall(r"(?:[ء-ي]{1,3}/)?\d+(?:/(?:\d+|[ء-ي]{1,3}(?![ء-ي])))*", x)
        if d:
            if re.search(r"\d\s*(?:-|إلى|الى|حتى)\s*\(?\s*\d", x):  # مدى مواد: يؤخذ طرفاه
                pass
            out += [n for n in map(one, d) if n]
            continue
        g = [m[0] for m in ORDW.finditer(x)] if ORDW.search(x) else []
        # «الثانية والثالثة» مادتان، و«الثانية والعشرون» مادة
        cur = []
        toks = re.findall(r"[ء-ي]+", x)
        for w in toks + [""]:
            b = re.sub("^[و](?=ال)", "", w)
            o = P.ordinal(b) if b else None
            if o is None and b not in ("عشر", "عشرة", "عشره", "بعد") or not b:
                if cur:
                    n = P.ordinal(" ".join(cur))
                    out += [n] if n else []
                    cur = []
                if b and out:
                    break
                continue
            if cur and w.startswith("و") and not (TENS.match(b) and UNIT.match(cur[-1])) and not re.search("مائ|مئ", b):
                n = P.ordinal(" ".join(cur))
                out += [n] if n else []
                cur = []
            cur.append(b)
    return list(dict.fromkeys(out))


CUT = re.compile(r"\s(?:و?المعد[ّل]|بعد |قبل |وفق|لأن |لعدم |لكون|فإن |فقد |الصادر|والصادر|الصادة|المتوج|الموافق|المصادق|المعتمد|المشار|المذكور|السابق|الملغ|القديم|على |التي |الذي |والتي |والذي |تنص |نصت |ونصها |حيث |بأن |بشأن |بموجب |بالمرسوم |بقرار |والماد|من الماد|في الماد|في ماد|ولائح|ولوائح|أو |وقد |وهو |وهي |وذلك |آنف|سالف)")


def reads(t, date="", part=""):
    """كل ذكر لوثيقة نظامية في النص: {n: الاسم، a: المواد، i: أداة الإصدار، p: الموضع، e: آخره}."""
    t = t.translate(_TR)
    out, end, pos = [], 0, 0
    while m := LAW.search(t, pos):
        raw = m[1]
        c = CUT.search(raw)
        pos = m.start(1) + max(c.start() if c else len(raw), 5)
        name = re.sub(r"\s+", " ", raw[:c.start()] if c else raw).strip()
        if len(name.split()) < 2 or UNIT.match(name.split()[1]) or re.match("النظام ", name) and not re.match("النظام (?:الأساسي|الاساسي|الجزائي|التجاري|الموحد|الجمركي)", name):
            pos = m.start(1) + len(raw.split()[0])  # «يلغي هذا النظام نظام كذا»
            continue
        a = m.start(1)
        # أداة الإصدار بعد الاسم مباشرة
        tail = t[a + len(raw[:c.start()] if c else raw):a + len(raw) + 170]
        tail = re.split(r"\n|؛|\.\s", tail)[0]
        g = INST.search(tail)
        i, at = None, -1
        if g and not re.search(DOCW + r"|ماد[ةه]", tail[:g.start()]) and re.search("صادر|متوج|مواف|مصادق|بال|بقرار|بموجب|معتمد", tail[:g.end()]) and not re.search("المعدل|وتعديلات|عُدل|المعدّل", tail[:g.start()]):
            i = _inst(g)
            at = a + len(raw[:c.start()] if c else raw) + g.start()
        # المواد قبله: من آخر حد إلى «من»
        b = t[max(end, a - 170):a]
        b = re.split(r"\n|؛|\.\s|\s[وف]?نظام\s|لائح[ةه]\s", b)[-1]
        k = MAD.search(b)
        arts = articles(b[k.start():]) if k and re.search(r"(?:من|في|ب|ل)\s*(?:أحكام\s*)?$", b) and not re.search(r"\sمن\s(?!أحكام\s*$)(?!$)", b[k.end():]) else []
        out.append({"at": at, "w": re.sub(r"\s+", " ", g[0]).strip() if i else "", "n": name, "a": arts, "i": i, "p": a - (len(b) - k.start() if k and arts else 0), "e": a + len(raw), "e2": m.end(), "q": bool(c and re.match(r"\s(?:السابق|الملغ|القديم)", raw[c.start():]))})
        end = pos
    return out


def orders(t, used=()):
    """قرارات وأوامر ذُكرت مستقلة برقمها وتاريخها كاملًا: (الأداة، الموضع، العبارة). used: مواضع أدوات قُرئت مع أنظمتها."""
    for m in INST.finditer(t.translate(_TR)):
        i = _inst(m)
        if i[4] and i[0] in "مأو" and m.start() not in used:
            yield i, m.start(), m[0]


WAIT = 2
JUNK = re.compile("(?:ال)?لائح[ةه] (?:ال)?(?:اعتراض|دعو|استئناف|جوابي|الدعو)|نظام (?:أبشر|ابشر|التبليغ|ناجز|تراضي|معين)")


def resolve(texts, date, bare=True):
    """texts: [(النص، رمز الجزء)]، وأولها أولى بالمقتطف. يعيد قائمة ما ذكره الحكم من وثائق:

    doc: الوثيقة في الموقع أو None. a: {المادة: (الجزء، البداية، النهاية)}. n: الاسم. i وw: أداة الإصدار كما في الحكم.
    now: الوثيقة الأحدث إن كان ما ذكره الحكم نسخة سابقة، فلا يُحال إلى مادتها.
    """
    X = index()
    R = [(r, pt, t) for t, pt in texts for r in reads(t)]
    y = when((date or "").replace("-", "/"))
    vers = collections.defaultdict(dict)  # الاسم ← نسخه المسماة بأداة إصدارها في هذا الحكم
    for r, _, _ in R:
        r["x"], r["d"] = X.name(r["n"]), None
        i, L = r["i"], [e for e in X.names.get(r["x"], ()) if e["k"] == "L"]
        if not i:
            continue
        if i[2]:
            # لوائح تُسمى بقرار المجلس الذي وضعها، ويوردها المركز بأداة الموافقة عليها: الاسم نفسه والسنة نفسها أو تاليتها
            r["d"] = X.find(i, r["n"]) or next((e for e in X.names.get(r["x"], ()) if e["since"][0] and 0 <= e["since"][0] - i[2] <= (i[0] == "ق")), None)
        if (not r["d"] or r["d"]["k"] != "L") and L and i[1]:
            # الاسم والرقم مطابقان وأخطأ الحكم في السنة أو لم يذكرها، أو نظام لا سابق له
            r["d"] = next((e for e in L if e["inst"] and e["inst"][:2] == i[:2] and y[0] >= e["inst"][2]), None) or (L[0] if r["x"] in FRESH and len(L) == 1 else r["d"]) \
                or next((e for e in X.names.get(r["x"], ()) if not i[2] and e["inst"] and e["inst"][:2] == i[:2] and y[0] >= e["inst"][2]), None)
        if r["d"] or i[2]:
            vers[r["x"] or nz(r["n"])][(r["d"]["k"], r["d"]["id"]) if r["d"] else i[:3]] = (r["d"], i, r["w"])
        else:
            r["skip"] = True  # أداة لا سنة لها ولم تُعرف
    out = {}
    for r, pt, _ in R:
        if r.get("skip") or JUNK.match(r["n"]):
            continue
        key, now, d, i, w = r["x"] or nz(r["n"]), None, r["d"], r["i"], r["w"]
        if not i:
            v = list(vers.get(key, {}).values())
            if len(v) == 1:  # سماه الحكم بأداته في موضع آخر
                d, i, w = v[0]
            elif v or not bare or not r["x"] or not y[0] or y > UNTIL.get(r["x"], (9999,)):
                continue
            else:
                a = [e for e in X.names[r["x"]] if e["since"][0]]
                g = 0 if r["x"] in FRESH else WAIT
                c = [] if r["q"] else [e for e in a if e["since"] <= y]
                d = max(c, key=lambda e: e["since"], default=None)  # النسخة القائمة وقت الحكم، ولو أُلغيت بعده
                if d:  # نسخة المكتبة أولى بالوثيقة نفسها
                    d = next((e for e in c if e["k"] == "L" and abs(e["since"][0] - d["since"][0]) <= 1), d)
                if d and (d["since"][0] + g, *d["since"][1:]) > y:  # في السنتين الأوليين قد يكون المطبق ما قبلها
                    d = None
                if not d:  # طبّق نسخة سابقة، أو لم يتبين أي النسختين طبّق
                    now = max((e for e in a if e["k"] == "L"), key=lambda e: e["since"], default=None)
                    if not now:
                        continue
        if not i and d and d["k"] != "L" and d.get("off"):
            i = d["inst"]
        if i and i[2] and (not d or d["k"] != "L"):
            now = next((e for e, _, n in X.after.get((i[0] if i[0] in "مأو" else "ق", i[1], i[2]), ()) if alike(n, r["n"]) and X.name(n) == X.name(r["n"])), None) or max((e for e in X.names.get(r["x"], ()) if e["k"] == "L" and e["since"][0] > i[2]), key=lambda e: e["since"], default=None) \
                or next((e for e, _, n in X.after.get((i[0] if i[0] in "مأو" else "ق", i[1], i[2]), ()) if alike(n, r["n"])), None)
        if not d and not now and not (r["a"] or pt == "l"):
            continue
        k = (d["k"], d["id"]) if d else ("X", "لائح" in r["n"], *i[:3]) if i and i[2] else ("X", key)
        nm = X.names[r["x"]][0]["t"] if r["x"] else r["n"]
        if not d and not r["x"] and len(nm.split()) > 14:
            nm = " ".join(nm.split()[:12]) + "…"
        o = out.setdefault(k, {"doc": d, "now": now, "n": nm, "i": i, "w": "", "a": {}, "at": (pt, r["p"], r["e2"])})
        o["w"] = o["w"] or w
        for n in r["a"]:
            if 0 < n < 1000 and (not d or d["k"] != "L" or n in d["arts"]):
                o["a"].setdefault(n, (pt, r["p"], r["e2"]))
    seen = {r["i"][:2] for r, _, _ in R if r["i"]} | {o["doc"]["inst"][:2] for o in out.values() if o["doc"] and o["doc"]["inst"]}
    used = {(pt, r["at"]) for r, pt, _ in R if r["at"] >= 0}
    for t, pt in texts:
        for i, p, w in orders(t, {q for z, q in used if z == pt}):
            d = X.find(i) if i[:2] not in seen else None
            if d and (d["k"], d["id"]) not in out:
                out[(d["k"], d["id"])] = {"doc": d, "now": None, "n": d["t"], "i": i, "w": w, "a": {}, "at": (pt, p, p + len(w))}
    return list(out.values())


# ---------- العرض ----------
def url(e):
    return quote({"L": "/saudi-laws/", "N": f"/docs/{e.get('ag', 'ncar')}/", "O": "/orders/"}[e["k"]] + str(e["id"]))


def nice(s):
    return re.sub(r"\s*\(\s*", " (", re.sub(r"\s+", " ", s.replace("_", " "))).strip()


def others(q, arts=False):
    """ما ذكره الحكم ولا تُربط مادته: [[الاسم، الرابط، أداة الإصدار، المواد، اسم الأحدث، رابطه]]. arts: ومعه مواد أنظمة المكتبة."""
    out = []
    for o in q:
        d = o["doc"]
        if d and d["k"] == "L" and (o["a"] and not arts):
            continue
        lib = d and d["k"] == "L"
        w = "" if d and d["k"] == "O" and not d["names"] else nice(o["w"])
        w = re.sub(r"^(?=مرسوم|أمر|امر)", "ال", re.sub(r"^القرار (?=وزير|مجلس|رئيس|معالي|سمو|هيئة|اللجنة|الهيئة)", "قرار ", w)).replace("الملكي ملكي", "الملكي")
        out.append([nice(d["t"] if d else o["n"]), url(d) if d else "", "" if lib else w, "" if lib else "، ".join(map(str, sorted(o["a"]))),
                    *((nice(o["now"]["t"]), url(o["now"])) if o["now"] and (not d or d["names"]) else ("", ""))])
    return out[:30]


def others_html(rows, esc):
    """يطابق othersHtml في cloudflare/bog.js."""
    return "".join("<li>" + ("المادة (" + ("، ".join(f'<a href="{u}#a{x}">{x}</a>' for x in a.split("، ")) if u else esc(a)) + ") من " if a else "") + (f'<a href="{u}">{esc(n)}</a>' if u else esc(n)) + (f" <small>({esc(w)})</small>" if w else "")
                   + (f'<br><small>{"نص سابق" if w else "النص القائم وقت الحكم بحسب تاريخه" if u else "لم يتبين من الحكم أي نسخة طبّق"}، والأحدث في المكتبة: <a href="{v}">{esc(m)}</a>. وقد يختلف ترقيم المواد بينهما.</small>' if v else "") + "</li>" for n, u, w, a, m, v in rows)


def arts_of(q):
    """[(ملف النظام، المادة، الجزء، البداية، النهاية)] لما ثبت أنه نظام المكتبة نفسه."""
    return [(o["doc"]["id"], n, *at) for o in q if o["doc"] and o["doc"]["k"] == "L" for n, at in sorted(o["a"].items())]


def excerpt(t, n, b, e):
    c = max(t.rfind(x, 0, b) for x in ("،", ". ", "؛", ":", "\n"))
    c = c + 1 if b - c < 160 else max(0, t.rfind(" ", 0, max(1, b - 110)))
    z = min(len(t), e + 170)
    z = max(e, t.rfind(" ", e, z)) if z < len(t) else z
    nl = t.find("\n", e, z)
    return P.scrub_ex(P.trim(P.clean(t[c:nl if nl > 0 else z]).strip(" ،.؛"), n))


def anchors(h):
    """معرّفات #aN لمواد نظام منشور وثيقةً: الفقرة التي تبدأ بـ«المادة كذا»، بشرط التسلسل."""
    last = 0

    def f(m):
        nonlocal last
        x = re.match(r"\s*\(?\s*(?:ال)?ماد[ةه]\s*:?\s*\(?\s*(?:رقم\s*)?\(?\s*(?:(\d+)|((?:ال)?[ء-ي]+(?:\s+(?:و?(?:ال)?[ء-ي]+)){0,4}))", re.sub(r"\s+", " ", re.sub("<[^>]+>|&nbsp;", " ", m[2])).translate(_TR))
        n = x and (int(x[1]) if x[1] else next((v for j in range(len(x[2].split()), 0, -1) if (v := P.ordinal(" ".join(x[2].split()[:j])))), 0))
        if not n or not last < n <= last + 8 or " id=" in m[1]:
            return m[0]
        last = n
        return f'{m[1]} id="a{n}">{m[2]}'
    return re.sub(r"(<(?:p|h[1-6]|li|div)\b[^>]*)>((?:\s|&nbsp;|<(?!/?(?:p|div|li|table)\b)[^>]*>|[^<]){0,400})", f, h)


# ---------- الاتجاه المقابل: الوثيقة ← الأحكام التي ذكرتها ----------
def collect(bog, bogm, ahkam, crsd, hukm):
    """يقرأ أحكام الأقسام الثلاثة ويعيد (صفحات الأحكام، الوثائق): الأولى {(القسم، المفتاح): {"c": مواد المكتبة، "o": ما عداها}}،
    والثانية {(النوع، الملف): {"a": {المادة: [صف]}، "g": صفوف الذكر بلا مادة، "p": صفوف ما طبّق نسخة سابقة}} والصف [الرابط، العنوان، البيان، التاريخ، المقتطف]."""
    pages, D = {}, {}

    def put(sec, key, texts, date, row):
        q = resolve(texts, date)
        T = {}
        for t, pt in texts:
            T.setdefault(pt, t)
        c = arts_of(q)
        pages[(sec, key)] = {"c": [(s, n) for s, n, *_ in c], "o": others(q)}
        for o in q:
            d = o["doc"]
            if d:
                x = D.setdefault((d["k"], d["id"]), {"a": {}, "g": [], "p": []})
                if o["a"]:
                    for n, (pt, b, e) in o["a"].items():
                        x["a"].setdefault(n, []).append([*row, excerpt(T[pt], n, b, e)])
                else:
                    x["g"].append([*row, ""])
            if o["now"]:
                D.setdefault((o["now"]["k"], o["now"]["id"]), {"a": {}, "g": [], "p": []})["p"].append([*row, ""])

    for k, r in bog.load().items():
        parts = {}
        for x, ps in r["s"]:
            parts.setdefault(x, []).extend(ps)
        no = next((b for a, b in r["m"] if "القضية" in a or "الدعوى" in a), "")
        d = bog.when(r)
        put("bog", k, [("\n".join(parts[z]), z) for z in "snal" if z in parts], d, [f"/bog/{k}", r["i"]["t"], " · ".join(filter(None, ["ديوان المظالم", no and "القضية " + no, P.hdate(d) if d else ""])), d])
    for x, t in ahkam:
        d = x.get("apd") or x.get("date") or ""
        d = d if len(d) > 4 else d and d + "-01-01"
        put("ahkam", x["id"], [("\n".join(x["text"]), "t"), ("\n".join(x.get("basis", [])), "b")], d, [f"/ahkam/{x['id']}", t, " · ".join(filter(None, [x.get("court") or "حكم قضائي", P.hdate(d) if d and len(x.get("apd") or x.get("date")) > 4 else ""])), d])
    for x, t in crsd:
        parts, z = {"s": [], "f": []}, "s" if not any(p.startswith("## ") and "أسباب" in p for p in x["text"]) else "f"
        for p in x["text"]:
            if p.startswith("## "):
                z = "f" if "الوقائع" in p else "s"
            else:
                parts[z].append(p)
        d = x.get("ad") or x.get("dd") or ""
        put("crsd", x["id"], [("\n".join(parts["s"]), "s")], d, [f"/crsd/{x['id']}", t, " · ".join(filter(None, ["لجان الأوراق المالية", P.hdate(d) if d else ""])), d])
    for r in hukm:  # أحكام المحاكم لها تصفية بالنظام والمادة في /hukm/، فلا يضاف هنا إلا ما ذكر وثيقة خارج المكتبة
        for k in dict.fromkeys(r.get("ol", ())):
            D.setdefault(k, {"a": {}, "g": [], "p": []})["g"].append([f"/hukm/{r['k']}", "حكم " + (r["o"] or "محكمة") + (" في " + r["p"] if r["p"] else ""), " · ".join(filter(None, [r["n"] and "رقم " + r["n"], P.hdate(r["d"]) if r["d"] else ""])), r["d"], ""])
    for x in D.values():
        for v in [*x["a"].values(), x["g"], x["p"]]:
            v.sort(key=lambda r: r[3], reverse=True)
    return pages, D


def total(x):
    return len({r[0] for v in [*x["a"].values(), x["g"]] for r in v})
