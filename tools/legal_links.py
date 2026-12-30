"""العلاقات بين الأدوات النظامية (إلغاء، إحلال، تعديل، تمديد) وحالة النفاذ، من نصوصها الرسمية المنشورة وحدها.

يُستدعى من build.py: Links(ROOT) ثم .order(uid) و.law(id).
القاعدة: لا تثبت علاقة إلا إذا ذكر نص لاحق رقم الأداة وتاريخها كاملًا في منطوقه (لا في ديباجته)، وطابق ذلك رقم وثيقة
في المكتبة أو الأوامر وتاريخها. ولا يُحكم بعدم النفاذ إلا إذا كان الإلغاء أو الإحلال للأداة كلها لا لمادة أو بند منها.
وما لا دليل عليه حالته «غير محدد».
مصادر الحالة بترتيبها: الإلغاء الصريح النافذ بأداة لاحقة، ثم المركز الوطني للوثائق (حقل valid أو content/ncar-validity.json)،
ثم قائمة هيئة الخبراء (boeStatus) للأداة التي صدر بها نظام أو تنظيم في المكتبة.
"""
import datetime
import html
import json
import re
from collections import defaultdict

from consolidate import consolidate, part_repeal

AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
CIT = re.compile(r"رقم\s*:?\s*\(?\s*([^\s()][^()]{0,24}?)\s*\)?\s*(?:و\s*تاريخ|بتاريخ|في|،?\s*المؤرخ في)\s*:?\s*\(?\s*"
                 r"(\d{1,4}\s*/\s*\d{1,2}\s*/\s*\d{2,4})")
KILL = r"(?:يُ?لغي|تُ?لغي|يُ?لغى|تُ?لغى|إلغاء|الغاء)"
SWAP = r"(?:يحلّ?ُ?|تحلّ?ُ?)"
VERB = re.compile(rf"(?<![ء-ي])[وف]?(?:(?P<kill>{KILL})|(?P<swap>{SWAP})|(?P<ext>تمديد|يُ?مدد)|"
                  r"(?P<amend>تعديل|يُ?عدل|تُ?عدل|إضافة(?= (?:فقر|ماد|مواد|بند|عبارة|تعريف|عضو|ممثل|نص))|حذف|إيقاف|استبدال))(?![ء-ي])")
# ما بعد فعل الإلغاء يجب أن يكون الأداة نفسها أو الوثيقة الصادرة بها، لا جزءًا منها ولا غيرها
TOOL = r"(?:قرار|القرار|المرسوم|الأمر|التعميم)"
DOC = (r"(?:نظام|النظام|لائحة|اللائحة|اللوائح|لوائح|تنظيم|التنظيم|الترتيبات|ترتيبات|قواعد|القواعد|ضوابط|الضوابط|"
       r"تعليمات|التعليمات|دليل|الدليل|سياسة|آلية)")
WHOLE = re.compile(rf"^(?:العمل ب)?ـ?(?:{TOOL}\b[^،]{{0,60}}|(?:{DOC}\b.{{2,170}}?|.{{2,80}} و(?:تنظيمه|نظامه|لائحته))[،\s]*"
                   rf"(?:الصادرة?|الموافق عليها?|المعتمدة?)[^،]{{0,70}})$")
PART = re.compile(r"الماد(?:ة|تين|تان)|المواد|الفقر|البند|البنود|عبارة|ما ورد|الواردة?|ما يتعارض|الأحكام|البابين|الباب |الفصل|الجدول|جدول|"
                  r"تعديل|الملحق|جزء|المهلة|المدة|استثناء|فيما ")
OPER = re.compile(r"(?:بعد الا?إ?طلاع|بناء ?ً? ?على|بناءًا على).{0,6000}?(?:يقرر|قرر|رسمنا بما هو آ?ت|أمرنا بما هو آ?ت|اعتمدوا|نرغب إليكم)")


def clean(b):
    s = html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", b or "", flags=re.S))
    return re.sub(r"\s+", " ", s).translate(AR).replace("\u200b", "").replace("ـ", "")


def num(s):
    return re.sub(r"[\s()]", "", (s or "").translate(AR)).strip("/").replace("أ", "ا")


def date(s):
    p = [int(x) for x in re.findall(r"\d+", (s or "").translate(AR))]
    if len(p) != 3:
        return None
    if p[0] >= 1300:
        y, m, d = p
    elif p[2] >= 1300:
        d, m, y = p
    elif 40 < p[2] < 100:
        d, m, y = p[0], p[1], 1300 + p[2]
    else:
        return None
    return (y, m, d) if 1 <= m <= 12 and 1 <= d <= 30 and y < 1460 else None


def cites(t):
    for m in CIT.finditer(t):
        k = (num(m[1]), date(m[2]))
        if k[1]:
            yield m, k


def relations(t):
    """[(النوع، المفتاح، الموضع)] من نص منطوق: repeal وpart-repeal وextend وamend."""
    out = []
    for m, k in cites(t):
        pre = t[max(0, m.start() - 280):m.start()]
        cut = max(pre.rfind(c) for c in ("¶", ". ", "؛", ":"))
        seg = pre[cut + 1:].strip()
        v = VERB.search(seg)
        lst = None
        if not v and cut >= 0 and re.match(r"[\d\s\-–.أ-ي)(]{0,6}", seg):  # قائمة: «يلغي ... ما يأتي: 1- نظام كذا الصادر ...»
            head = t[max(0, m.start() - 2500):m.start()]
            lst = None
            for lst in re.finditer(rf"(?<![ء-ي])[وف]?(?:{KILL}|{SWAP} محل)[^:.¶]{{0,120}}(?:ما يأتي|ما يلي|الآتية?|التالية)\s*:", head):
                pass
            if lst and re.search(r"(?:ثانيا|ثالثا|رابعا|خامسا|سادسا|سابعا|ثامنا|المادة \()", head[lst.end():]):
                lst = None
        if not v and not lst:
            continue
        if lst:
            obj, kind = re.sub(r"^[\s\d\-–.()]+", "", seg), "kill"
        else:
            kind = v.lastgroup
            obj = seg[v.end():].strip(" :")
            if kind == "swap":
                if " محل " not in " " + obj:
                    continue
                obj = (" " + obj).rsplit(" محل ", 1)[1]
        obj = re.sub(r"^.*\d{3,4}\s*ه?ـ?\s*[-،]?\s*و(?=[ء-ي])", "", obj.strip(" -–،"))  # ما بعد آخر أداة سبق ذكرها في القائمة
        obj = re.sub(r"^(?:هذه?ا? (?:النظام|التنظيم|القرار|اللائحة|القواعد|المرسوم)|(?:النظام|التنظيم|القرار|القواعد)(?= (?:نظام|تنظيم|قرار|لائحة|قواعد|كل)))\s+", "", obj)
        obj = re.sub(r"^كلّ?ا?[ًٌٍَُِّْ]* من ", "", obj)
        if kind in ("kill", "swap"):
            whole = bool(WHOLE.match(obj)) and not PART.search(obj) and "فيما يتعلق" not in seg
            out.append(("repeal" if whole else "part", k, seg + " " + m.group(0)))
        else:
            out.append(("extend" if kind == "ext" else "amend", k, seg + " " + m.group(0)))
    return out


MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
SELF = re.compile(r"^(?:الموافقة على )?(?:إلغاء|تعديل|تمديد|إضافة|استمرار|حذف)")
DAYS = re.compile(r"(?:يُ?عمل|تُ?نفذ|ينفذ|يسري|تسري)[^.؛]{0,60}?بعد (?:مضي |انقضاء )?\(?(\d+|[^()\d]{3,24})\)?\s*(?:\(\d+\)\s*)?(?:[^()]{0,16}\s)?يوم[^.؛]{0,12} من (?:تاريخ )?نشر")
ONDATE = re.compile(r"(?:يُ?عمل|تُ?نفذ|ينفذ|يسري|تسري|ت?ُ?طبق) [^.؛:]{0,70}?من تاريخ (?:\d{1,2}/\d{1,2}/14\d\d\s*هـ?\s*الموافق\s*)?(\d{1,2})/(\d{1,2})/(20\d\d)")
WITHLAW = re.compile(r"(?:يُ?عمل|تُ?نفذ|ينفذ|يسري|تسري|ت?ُ?طبق) (?:بها|به|بهما|بموجبها|بموجبه|اعتبار|ابتداء)[^.؛:]{0,40}?من تاريخ (?:العمل ب|نفاذ )(?:هذا )?النظام\s*(?:[.؛]|$)")
WORDS = {"ثلاثين": 30, "خمسة واربعين": 45, "ستين": 60, "تسعين": 90, "مائة": 100, "مائة وعشرين": 120, "مائة وثمانين": 180, "مئة وثمانين": 180, "مئة وعشرين": 120}


def ar_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}م"


def delay(t):
    """عدد الأيام في «يعمل به بعد (N) يومًا من تاريخ نشره»، أو None."""
    m = DAYS.search(t)
    if not m:
        return None
    w = re.sub(r"[ً-ْ]", "", m[1]).replace("أ", "ا").strip()
    return int(w) if w.isdigit() else WORDS.get(w)


APPROVE = re.compile(r"^(?:الموافقة على|اعتماد|إصدار|إقرار)\s+(?:تعديل\s+|تحديث\s+)?")


AMEND_T = re.compile(r"(?:الموافقه علي |اعتماد |اقرار )?(?:تعديل|اضافه|حذف|الغاء|احلال)")  # بعد norm


def norm(s):
    s = re.sub("[\u064b-\u0652ـ]", "", s.replace("_", " "))
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"[()«»\"“”،.\-–:]", " ", s)
    s = re.sub(r"\b(?:1[34]|20)\d\d\s*(?:هـ|ه|م)?(?=\s|$)", " ", s)
    s = re.sub(r"(?<![ء-ي])(?:المعدله|لعام|المحدثه|في المملكه العربيه السعوديه|السعودي)(?![ء-ي])", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def approx(h):
    """تاريخ ميلادي تقريبي (± يومين) لتاريخ هجري (سنة، شهر، يوم)."""
    return datetime.date(622, 7, 19) + datetime.timedelta(days=int((h[0] - 1) * 354.367 + (h[1] - 1) * 29.53 + h[2] - 1))


def pub_date(law):
    m = re.search(r"\((\d+)-(\d+)-(\d{4})م\)", law.get("uqnDate") or "")
    return datetime.date(int(m[3]), int(m[2]), int(m[1])) if m else None


# أدوات أُلغي النظام الصادر بها دون ما تضمنته من أحكام أخرى هي موضوع الوثيقة، فلا يسري عليها إلغاؤه
ONLY_LAW = {"n6090450a12"}
CITED = re.compile(r"(?:بعد الاطلاع|بناءً? على|الصادرة?|الموافق عليه(?:ا|ما)?|المتوجة?|الأحكام الواردة)[^.¶؛]{0,60}$")


def cited_number(d, k):
    """هل الرقم المستخرج رقم أداة أقدم مذكورة في الديباجة لا رقم الوثيقة نفسها؟ (الأداة أقدم من النشر بسنتين فأكثر، وذكرها مسبوق بصيغة إحالة)"""
    if not d.get("greg") or (int(d["greg"][:4]) - 622) * 1.0307 - k[1][0] < 2:
        return False
    t = clean(d["body"])
    i = t.find(d["number"].translate(AR).split("/")[0])
    return i > 0 and bool(CITED.search(t[max(0, i - 110):i]))


def tool_type(s):
    for k in ("مرسوم", "مجلس الوزراء", "سامي", "أمر ملكي", "الأمر الملكي"):
        if k in (s or ""):
            return "أمر ملكي" if "ملكي" in k else k
    return ""


class Links:
    def __init__(self, root, today=None):
        self.today = today or datetime.date.today()
        c = root / "content"
        self.laws = {x["id"]: x for x in json.loads((c / "laws-index.json").read_text(encoding="utf-8"))}
        self.st = {int(k): v for k, v in json.loads((c / "law-status.json").read_text(encoding="utf-8")).items()}
        self.extra = json.loads((c / "validity-parts.json").read_text(encoding="utf-8"))
        self._beg, self._part = {}, {}
        f = c / "ncar-validity.json"
        self.ncar = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        self.ncar_date, self.ncar_laws = self.ncar.pop("_date", ""), set(self.ncar.pop("_laws", ()))
        self.orders = {d["uid"]: d for d in (json.loads(p.read_text(encoding="utf-8")) for p in sorted((c / "orders").glob("*.json")))}
        self.arts = {}
        self.key, self.okey, self.cited = defaultdict(list), {}, set()
        for i, x in self.laws.items():
            a = json.loads((c / "laws" / f"{i}.json").read_text(encoding="utf-8"))["getArticles"]
            self.arts[i] = a if isinstance(a, list) else []
            for m, k in cites(clean(x.get("boeDecree"))):
                self.key[k].append(("law", i, tool_type(x["boeDecree"])))
        for u, d in self.orders.items():
            k = (num(d["number"]), date(d["docDate"]))
            # عنوان «إلغاء/تعديل القرار رقم كذا» قد يكون الرقم المستخرج فيه رقم الأداة المعدَّلة لا رقم الوثيقة
            if k[0] and k[1] and cited_number(d, k):
                self.cited.add(u)
            elif k[0] and k[1] and not (SELF.match(d["title"]) and d["number"] in d["title"]):
                self.okey[u] = k
                self.key[k].append(("ord", u, tool_type(d["type"])))
        # نظام منقول من أم القرى بلا رقم أداته: يؤخذ من قرار الموافقة عليه بالاسم نفسه المنشور في المدة ذاتها
        nm = defaultdict(list)
        for i, x in self.laws.items():
            if pub_date(x) and x.get("importedFrom") == "uqn":
                nm[norm(x["titleAr"])].append(i)
        for u, k in self.okey.items():
            d = self.orders[u]
            t = re.sub(r"،? وفق[اً]* (?:ال|لل)صي[غف]ة المرافقة.*$", "", APPROVE.sub("", d["title"]))
            if t == d["title"] or not d.get("greg"):
                continue
            for i in nm.get(norm(t), ()):
                if abs((pub_date(self.laws[i]) - datetime.date.fromisoformat(d["greg"])).days) <= 45:
                    self.key[k].append(("law", i, tool_type(d["type"])))
        self.inb = defaultdict(list)   # الهدف: [(النوع، المصدر، رقم المادة، النص)]
        for u, d in self.orders.items():
            self._scan(OPER.sub(" ¶ ", clean(d["body"])), ("ord", u), None, self.okey.get(u))
        for i, a in self.arts.items():
            for x in a:
                t = clean(x.get("contentAr"))
                if "رقم" in t:
                    self._scan(t, ("law", i), x.get("articleNumber"), None)

        # قرار عنوانه «تعديل ... <اسم الوثيقة>» نُشر بعدها: علاقة تعديل، ويُعدّ في later ما لم تُثبت تعديلاته تحت موادها (uqn-amendments.json)
        f = c / "uqn-amendments.json"
        am = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
        merged = {(a["law"], u) for a in am if not a.get("notice") for u in (a["src"], *a.get("with", ()))}
        self.later = defaultdict(list)
        nm = [(i, f" {norm(x['titleAr'])} ".replace(" لنظام البيئه ", " ")) for i, x in self.laws.items()
              if x.get("importedFrom") != "boe" and pub_date(x) and self.st.get(i, {}).get("k") not in ("repealed", "ncar", "same", "mix")]
        for u, d in self.orders.items():
            t = f" {norm(d['title'])} ".replace(" لنظام البيئه ", " ")
            if not d.get("greg") or not AMEND_T.match(t.strip()):
                continue
            for i, n in nm:
                if len(n.split()) >= 3 and n in t and datetime.date.fromisoformat(d["greg"]) > pub_date(self.laws[i]):
                    if (i, u) not in merged:
                        self.later[i].append(u)
                    if not any(r[1] == ("ord", u) for r in self.inb["law", i]):
                        self.inb["law", i].append(("amend", ("ord", u), None, d["title"]))

        # ما أثبتته القائمة نفسها على أنظمة الهيئة بعد حواشيها أو لم تورده: ما وُسم notice لم يُدمج فيُعدّ في later
        for a in am:
            i, u = a["law"], a["src"]
            if i in self.laws and u in self.orders and (a.get("notice") or self.laws[i].get("importedFrom") == "boe"):
                if a.get("notice") and u not in self.later[i]:
                    self.later[i].append(u)
                if not any(r[1] == ("ord", u) for r in self.inb["law", i]):
                    self.inb["law", i].append(("amend", ("ord", u), None, self.orders[u]["title"]))

        # أداة تعديل أثبتتها هيئة الخبراء في حاشية نظام ساري لديها
        self.noted = {}
        for i, a in self.arts.items():
            if self.laws[i].get("boeStatus") == "ساري" and i not in self.st:
                for x in a:
                    for m, k in cites(clean(x.get("amendAr"))) if x.get("amendAr") else ():
                        self.noted.setdefault((k, tool_type(clean(x["amendAr"])[max(0, m.start() - 60):m.start()])), i)
        # قرار «الموافقة على <اسم وثيقة>» والوثيقة في المكتبة بالاسم نفسه، وأداتها أو نشرها في 62 يومًا من القرار
        self.approved = {}
        nm = defaultdict(list)
        for i, x in self.laws.items():
            nm[norm(x["titleAr"])].append(i)
        for u, d in self.orders.items():
            t = APPROVE.sub("", d["title"])
            if t == d["title"] or re.match(r"(?:الموافقة على|اعتماد|إقرار)\s+(?:تعديل|تحديث)", d["title"]) or not d.get("greg"):
                continue
            g = datetime.date.fromisoformat(d["greg"])
            for i in nm.get(re.sub(r"^مشروع ", "", norm(re.sub(r"،? وفق[اً]* (?:ال|لل)صي[غف]ة المرافقة.*$", "", t))), ()):
                x = self.laws[i]
                ds = [approx(k[1]) for _, k in cites(clean(x.get("boeDecree")))][:1] or ([pub_date(x)] if pub_date(x) else [])
                if ds and -75 <= (ds[0] - g).days <= 75 and self.st.get(i, {}).get("k") not in ("same", "mix"):
                    self.approved.setdefault(u, i)
        # قرار مجلس الوزراء الذي استند إليه مرسوم ملكي صدر عقبه: {uid القرار: [uid المرسوم]}
        self.decreed = defaultdict(list)
        cab = {self.okey[u]: u for u in self.okey if self.orders[u]["type"] == "قرار مجلس الوزراء"}
        for v in self.okey:
            if self.orders[v]["type"] == "مرسوم ملكي":
                b = clean(self.orders[v]["body"])
                for m, k in cites(b):
                    u = cab.get(k)
                    if u and v not in self.decreed[u] and re.search(r"مجلس الوزراء", b[max(0, m.start() - 40):m.start()]) \
                            and -3 <= (approx(self.okey[v][1]) - approx(k[1])).days <= 70:
                        self.decreed[u].append(v)
        self.approved.update(self.extra["approves"])
        f = c / "order-effect.json"
        self.effect = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

        self.by_slug = {x["slug"]: i for i, x in self.laws.items()}
        self.out = defaultdict(list)
        for tgt, rs in self.inb.items():
            for kind, src, art, q in rs:
                self.out[src].append((kind, tgt, None, q))

    def _scan(self, t, src, art, own):
        for kind, k, q in relations(t):
            if k == own:
                continue
            ty = tool_type(q[-90:])
            for tk, ti, tt in self.key.get(k, ()):
                if (tk, ti) == src or (ty and tt and ty != tt):
                    continue
                if not any(r[0] == kind and r[1] == src for r in self.inb[tk, ti]):
                    self.inb[tk, ti].append((kind, src, art, q))

    def eff(self, src):
        """(هل بدأ العمل بالأداة، بيان ذلك). None إذا لم يُعرف."""
        kind, i = src
        if kind == "law":
            x = self.laws[i]
            p, t = pub_date(x), " ".join(clean(a.get("contentAr")) for a in self.arts[i][-4:])
        else:
            d = self.orders[i]
            p, t = datetime.date.fromisoformat(d["greg"]) if d.get("greg") else None, clean(d["body"])[-1800:]
        n = delay(t)
        if p and n:
            return self.today > p + datetime.timedelta(days=n), p, n
        if hasattr(self, "approved") and self.begins(src):
            return False, p, None
        if re.search(r"(?:يُ?عمل|ينفذ|تنفذ|يسري|تسري) (?:ب[^ .]{1,12} )?(?:اعتبارًا )?من تاريخ (?:نشر|صدور|الموافقة|إصدار)", re.sub("[\u064b-\u0652]", "", t)):
            return True, p, None
        if p and (self.today - p).days < 400 and re.search(r"(?:بعد|عند|تاريخ) نفاذ|بعد [^.]{0,20}(?:يوم|أشهر|شهر|سنة)[^.]{0,20}من تاريخ", t):
            return None, p, None
        return True, p, None

    def begins(self, src):
        """بدء العمل المؤجل لوثيقة منشورة، من نصها أو نص قرار الموافقة عليها، أو None إذا بدأ العمل بها أو لم يُنص على أجل:
        {"from": أول يوم عمل, "k": days|date|law, "pub", "days", "law": النظام الذي يبدأ العمل بها بنفاذه, "src": موضع النص}."""
        if src in self._beg:
            return self._beg[src]
        self._beg[src] = None  # يقطع الدور إذا أحال نص إلى نفسه
        kind, i = src
        near = [src]
        if kind == "law":
            if self.laws[i].get("importedFrom") != "uqn" or i in self.st:
                return None
            near += [("ord", u) for u, l in self.approved.items() if l == i]
        r = None
        for s in near:
            r = r or self._begins(s)
        if r and r["from"] > self.today:
            self._beg[src] = r
        return self._beg[src]

    def _begins(self, src):
        kind, i = src
        if kind == "law":
            p, t = pub_date(self.laws[i]), " ".join(clean(a.get("contentAr")) for a in self.arts[i][-4:])
        else:
            d = self.orders[i]
            if (d.get("greg") or "") < "2024":
                return None
            p, t = datetime.date.fromisoformat(d["greg"]), clean(d["body"])[-1800:]
        t = re.sub("[\u064b-\u0652\u200b-\u200f]", "", t)
        n = delay(t)
        if p and n:
            return {"from": p + datetime.timedelta(days=n + 1), "k": "days", "pub": p, "days": n, "src": src}
        m = ONDATE.search(t)
        if m:
            return {"from": datetime.date(int(m[3]), int(m[2]), int(m[1])), "k": "date", "src": src}
        if WITHLAW.search(t):  # «ويعمل بها من تاريخ العمل بالنظام»: النظام المذكور برقمه وتاريخه في ديباجة القرار، أو في قرار الموافقة
            for s in [src] if kind == "ord" else [("ord", u) for u, l in self.approved.items() if l == i]:
                for _, k in cites(clean(self.orders[s[1]]["body"])):
                    for tk, j, _ in self.key.get(k, ()):
                        b = tk == "law" and j != i and self.begins(("law", j))
                        if b:
                            return {"from": b["from"], "k": "law", "law": j, "src": src}
        return None

    def pending(self, i):
        """نظام أو لائحة في المكتبة نُشرت ولم يبدأ العمل بها بعد (begins)، أو None."""
        return self.begins(("law", i))

    def partial(self, kind, i):
        """ما أُلغي من وثيقة بقي سائرها: {"arts": [أرقام المواد الملغاة]} من موادها، أو {"what", "by", "art"} من القائمة المراجعة، أو None."""
        r = self.extra["partial"].get(f"{kind}:{i}")
        if kind != "law":
            return r
        if i not in self._part:
            a = [x["articleNumber"] for x in self.arts[i] if (x.get("amendAr") or x.get("amendLater") or part_repeal(i, x))
                 for c in [consolidate(x, i)] if c["state"] == "repealed" and not c.get("gone")]
            self._part[i] = {"arts": a} if a and len(a) < len(self.arts[i]) else r
        return self._part[i]

    def law(self, i):
        """حالة نظام المكتبة: {k, by, ord, quote, end, done} أو None. done=False إذا لم ينقضِ أجل نفاذ البديل."""
        v = self.st.get(i)
        if not v:
            return None
        r = dict(v, done=True, end=None)
        if v.get("days"):
            r["pubd"] = datetime.date.fromisoformat(v["pub"])
            r["end"] = r["pubd"] + datetime.timedelta(days=v["days"])
            r["done"] = self.today > r["end"]
        if v["k"] == "cond":
            r["done"] = False
        if v.get("art"):
            r["quote"] = next(" ".join(a["contentAr"].split()) for a in self.arts[v["by"]] if a["articleNumber"] == v["art"])
        return r

    def order(self, u):
        """(الحالة، السبب، المصدر) للوثيقة. الحالة: سارية أو سارية جزئيًا أو مؤجلة النفاذ أو غير سارية أو محددة الأثر أو ''. المصدر: ('law'|'ord', المعرف) أو None."""
        r = self._order(u)
        if r[0] == "سارية" and self.partial("ord", u):
            return "سارية جزئيًا", *r[1:]
        if r[1] == "pend":
            return "مؤجلة النفاذ", *r[1:]
        if r[0] != "غير سارية" and self.begins(("ord", u)):
            return "مؤجلة النفاذ", "self", None
        return r

    def _order(self, u):
        """حالة الوثيقة قبل تمييز الساري جزئيًا والمؤجل.

        الإلغاء الصريح النافذ بأداة لاحقة مقدَّم على قائمة المركز، لأنها قد تتأخر عنه. والمركز يصف بعدم السريان أيضًا ما
        نُشر ولم يبدأ العمل به، فلا يُعدّ ذلك إلغاءً."""
        d = self.orders[u]
        nv = d.get("valid") or self.ncar.get(u, {}).get("valid", "")
        wait = None
        for kind, src, art, q in self.inb.get(("ord", u), ()):
            if kind == "repeal" and u not in ONLY_LAW:
                if self.eff(src)[0]:
                    return "غير سارية", "repeal", src
                wait = src
        laws = [i for tk, i, _ in self.key.get(self.okey.get(u), ()) if tk == "law"]
        for i in laws:
            v = self.law(i)
            if v and v["k"] == "repealed" and v["done"]:
                return "غير سارية", "law", ("law", i)
            if self.pending(i):
                return "", "pend", ("law", i)
        if nv == "غير سارية":
            boe = next((i for i in laws if self.laws[i].get("boeStatus") == "ساري" and self.st.get(i, {}).get("k", "conf") == "conf"), None)
            if boe:
                return "", "conf", ("law", boe)
            if self.eff(("ord", u))[0] is None:
                return "", "new", None
        if nv:
            return nv, "ncar-wait" if wait and nv == "سارية" else "ncar", wait if nv == "سارية" else None
        if wait:
            return "", "wait", wait
        for i in laws:
            if i not in self.st and self.laws[i].get("boeStatus") == "ساري":
                return "سارية", "law", ("law", i)
        i = self.noted.get((self.okey.get(u), tool_type(d["type"])))
        if i:
            return "سارية", "noted", ("law", i)
        for v in self.decreed.get(u, ()):
            st, why, _ = self._order(v)
            if st in ("سارية", "غير سارية") or why == "pend":
                return st, why if why == "pend" else "decree", _ if why == "pend" else ("order", v)
        i = self.approved.get(u)
        if i:
            if self.pending(i):
                return "", "pend", ("law", i)
            m = (self.meta(i) or {}).get("st")
            if m in ("ساري", "معدل", "ملغى"):
                return "غير سارية" if m == "ملغى" else "سارية", "appr", ("law", i)
        e = self.effect.get(u)
        if e and e["k"] == "tool":
            old = d.get("greg") and (self.today - datetime.date.fromisoformat(d["greg"])).days > 365
            return (e["valid"], "tool", None) if e["valid"] == "سارية" or old else ("", "new", None)
        if e:
            return "محددة الأثر", e["k"], None
        return "", "", None

    def meta(self, i):
        """الحقل السادس في /ls/meta.json: {"st": ساري|ملغى|لم ينفذ بعد، "by": البديل، "from": بدء البديل، "chk"}، أو None لما لم يُتحقق منه. وpart عدد المواد الملغاة من وثيقة بقي سائرها ساريًا."""
        x, v, p = self.laws[i], self.law(i), self.pending(i)
        name = lambda j: (self.laws[j]["titleAr"] or "").replace("_", " ")
        chk = self.today.isoformat()
        if p:
            return {"st": "لم ينفذ بعد", "from": p["from"].isoformat(), "chk": chk}
        r = self._meta(i, x, v, name, chk)
        pt = r and r["st"] in ("ساري", "معدل") and "by" not in r and self.partial("law", i)
        return {**r, "part": len(pt.get("arts", [])) or 1} if pt else r

    def _meta(self, i, x, v, name, chk):
        by = {"by": name(v["by"])} if v and v.get("by") else {}
        if v and v["k"] == "repealed":
            return {"st": "ملغى", **by, "chk": chk} if v["done"] else {"st": "ساري", **by, "from": (v["end"] + datetime.timedelta(days=1)).isoformat(), "chk": chk}
        if v and v["k"] == "ncar":
            return {"st": "ملغى", **by, "chk": self.ncar_date or chk}
        if x.get("boeStatus") == "لاغي" and (not v or v["k"] == "newer"):  # نسخة سابقة تدرجها هيئة الخبراء لاغية
            return {"st": "ملغى", **by, "chk": (x.get("updatedAt") or "")[:10]}
        if v and v["k"] in ("cond", "newer", "conf", "wait"):
            return {"st": "تحقق", **by, "chk": chk}
        if v:
            return {"st": "نسخة", **by, "chk": chk}
        if x.get("boeStatus") == "ساري":
            return {"st": "معدل" if any(a.get("amendAr") or a.get("amendLater") for a in self.arts[i]) else "ساري", "chk": (x.get("updatedAt") or "")[:10]}
        if i in self.ncar_laws:
            return {"st": "معدل" if any(a.get("amendAr") or a.get("amendLater") for a in self.arts[i]) else "ساري", "chk": self.ncar_date}
        return None

    def unreviewed(self):
        """أنظمة ذكر نص لاحق إلغاءها كاملة ولم تُراجع في content/law-status.json (تنبيه عند البناء)."""
        return [(i, r[1], r[3][-160:]) for (tk, i), rs in self.inb.items() if tk == "law" and i not in self.st
                for r in rs if r[0] == "repeal"]
