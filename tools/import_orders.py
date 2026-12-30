#!/usr/bin/env python3
"""ينقل الأوامر والمراسيم والقرارات المنشورة في جريدة أم القرى (uqn.gov.sa) إلى قسم «الأوامر والقرارات» في الموقع.

المصدر الوحيد: الجريدة الرسمية. يُحفظ النص كما نُشر (بعد تنظيف الوسوم فقط) مع رابط الصفحة الرسمية،
ولا يُعاد صياغة شيء منه. التصنيف (النوع، الجهة، الموضوع) يُستخرج آليًا من العنوان والسطور الأولى.

الاستعمال:
  tools/import_orders.py --scan [PAGES]   يفحص أول PAGES صفحات من كل قسم (افتراضيًا 2) وينقل الجديد
  tools/import_orders.py --raw FILE.jsonl  يبني الملفات من تنزيل خام سابق (uid,cat,url,title,hijri,greg,body)
  tools/import_orders.py --reclassify      يعيد التصنيف لكل الملفات الموجودة دون تنزيل
"""
import html
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content" / "orders"
UQN = "https://www.uqn.gov.sa"
CATS = {  # قسم أم القرى ← نوع المستند
    "royal-orders": "أمر ملكي",
    "royal-decrees": "مرسوم ملكي",
    "council-of-ministers-decisions": "قرار مجلس الوزراء",
    "ministerial-decisions": "قرار وزاري",
    "authorities": "قرار مجالس وهيئات",
    "the-royal-court": "أمر سامي",
    "rules-and-regulations": "لائحة أو قواعد",  # ما ليس في المكتبة: القواعد والضوابط والأدلة والتعديلات والمواصفات
    "agreements": "اتفاقية",
    "memorandums-of-understanding": "مذكرة تفاهم",
}

TOPICS = [  # (الموضوع الرئيسي، كلمات في العنوان أو الموضوع أو الجهة)
    ("الأحوال الشخصية", r"الأحوال الشخصية|النفقة|الحضانة|الزواج|الطلاق|الأسرة|المواريث|الولاية على|الوصاية"),
    ("الأحوال المدنية والجنسية", r"الأحوال المدنية|الجنسية|الهوية الوطنية|الإقامة المميزة|الجوازات|السجل المدني|التجنس"),
    ("الأمنية", r"الأمن|الداخلية|المخدرات|الإرهاب|المتسلل|الحدود|الدفاع المدني|الأسلحة|السجون|أمن الدولة|المباحث"),
    ("الأنظمة الأساسية", r"النظام الأساسي للحكم|نظام مجلس الوزراء|نظام مجلس الشورى|نظام المناطق|هيئة البيعة"),
    ("الإجرائية العامة", r"المرافعات|الإثبات|التنفيذ|المحاكم|القضاء|ديوان المظالم|النيابة العامة|التوثيق|المحاماة|المجلس الأعلى للقضاء|الإجراءات"),
    ("الإعلام", r"الإعلام|المطبوعات|النشر|الإذاعة|التلفزيون|المرئي والمسموع|الصحف|الإعلان"),
    ("الإفلاس", r"الإفلاس|لجنة الإفلاس|التسوية الوقائية|إعادة التنظيم المالي|التصفية"),
    ("الاتصالات وتقنية المعلومات", r"الاتصالات|تقنية المعلومات|الفضاء|الأمن السيبراني|البيانات الشخصية|البيانات والذكاء|الذكاء الاصطناعي|التعاملات الإلكترونية|الحكومة الرقمية|الرقمي"),
    ("الاستثمار", r"الاستثمار|المستثمر|صندوق الاستثمارات|المناطق الاقتصادية الخاصة|التخصيص"),
    ("الاقتصاد والتخطيط", r"الاقتصاد والتخطيط|الإحصاء|الميزانية|إيرادات ومصروفات الدولة|المالية العامة|التخطيط|التنافسية|المحتوى المحلي"),
    ("البحري", r"البحري|البحرية|الموانئ|السفن|الملاحة|السواحل|الشواطئ|البحر الأحمر"),
    ("البريد", r"البريد|البريدية"),
    ("البلدية", r"البلدي|البلديات|الأمانة|أمانة|المخالفات البلدية|اللوحات|التشوه البصري|المجالس البلدية"),
    ("البنوك", r"البنك المركزي|البنوك|المصارف|المصرفي|مؤسسة النقد"),
    ("البيئة", r"البيئة|المياه|الزراعة|الحياة الفطرية|الأرصاد|التصحر|الغطاء النباتي|المحميات|الثروة السمكية|الثروة الحيوانية|النخيل"),
    ("التأمين", r"التأمين(?! الاجتماعي|ات الاجتماعية)|الضمان الصحي"),
    ("التأمينات الاجتماعية", r"التأمينات الاجتماعية|التقاعد|المعاشات|التأمين ضد التعطل"),
    ("التجارة والأعمال", r"التجارة|التجاري|التجارية|الشركات|السجل التجاري|حماية المستهلك|الغرف|المنافسة|العلامات|المنشآت الصغيرة|الامتياز التجاري|التستر"),
    ("التحكيم", r"التحكيم|المحكمين|الوساطة|التوفيق"),
    ("التعليم والتدريب", r"التعليم|الجامعات|الجامعة|المدارس|التدريب|المناهج|البحث العلمي|الابتعاث|الطلاب"),
    ("التمويل", r"التمويل|الإيجار التمويلي|الرهن|الصكوك|الصندوق العقاري|بنك التنمية"),
    ("التنمية الاجتماعية", r"التنمية الاجتماعية|الجمعيات|المؤسسات الأهلية|القطاع غير الربحي|الضمان الاجتماعي|الأشخاص ذوي الإعاقة|كبار السن|الطفل|الأيتام|الأوقاف|غير الربحية"),
    ("الثقافة والتراث", r"الثقافة|الثقافي|التراث|المتاحف|المكتبات|اللغة العربية|الفنون|الأدب|السينما|المسرح"),
    ("الجزائية", r"الجزائية|الجزائي|جرائم|الجرائم|العقوبات|التزوير|الرشوة|غسل الأموال|الاتجار بالأشخاص|الاحتيال|التحرش|السجن"),
    ("الجمارك", r"الجمارك|الجمركي|الجمركية|التعرفة"),
    ("الحج والعمرة", r"الحج|العمرة|الحجاج|المعتمرين|المشاعر المقدسة|ضيوف الرحمن"),
    ("الخدمة المدنية", r"الخدمة المدنية|الموظف العام|الموارد البشرية في الحكومة|الوظائف العامة|الانضباط الوظيفي|سلم الرواتب|البدلات"),
    ("الرياضة", r"الرياضة|الرياضي|الأندية|الأولمبية"),
    ("الزكاة", r"الزكاة"),
    ("السوق المالية", r"السوق المالية|هيئة السوق|الأوراق المالية|تداول|الصناديق الاستثمارية|الإدراج"),
    ("السياحة والآثار", r"السياحة|السياحي|الآثار|الضيافة|الفنادق|الإيواء|العلا|الدرعية"),
    ("الشؤون الدينية", r"الشؤون الإسلامية|المساجد|الدعوة|الإفتاء|الحرمين|الأئمة|القرآن|هيئة الأمر بالمعروف"),
    ("الصحة", r"الصحة|الصحي|الصحية|المستشفيات|الطبية|الطبي|الأدوية|الصيدل|التمريض|المختبرات"),
    ("الصناعة والتعدين", r"الصناعة|الصناعي|الصناعية|التعدين|التعديني|الثروة المعدنية|المعادن|المدن الصناعية"),
    ("الضريبة", r"الضريبة|الضريبي|الضرائب|القيمة المضافة|السلع الانتقائية|الدخل"),
    ("الطاقة", r"الطاقة|الكهرباء|الكهربائية|البترول|النفط|الغاز|الطاقة المتجددة|الطاقة الذرية|النووي|الهيدروجين"),
    ("العسكرية", r"العسكري|العسكرية|القوات المسلحة|الدفاع|الحرس الوطني|الخدمة العسكرية"),
    ("العقارات والإسكان", r"العقار|العقاري|العقارية|الإسكان|الأراضي|نزع ملكية|التسجيل العيني|الوساطة العقارية|البيع على الخارطة|الإيجار|التطوير العقاري|رسوم الأراضي"),
    ("العمل والعمال", r"نظام العمل|العمال|العمالة|سوق العمل|التوطين|السعودة|رخص العمل|العمالة المنزلية|الموارد البشرية والتنمية الاجتماعية"),
    ("الغذاء والدواء", r"الغذاء والدواء|الغذاء|الأغذية|الدواء|الأدوية|المستحضرات|الأجهزة الطبية"),
    ("المرور والمركبات", r"المرور|المركبات|السيارات|الطرق|القيادة|رخص القيادة"),
    ("المقاييس والجودة", r"المواصفات|المقاييس|الجودة|المعايرة|المطابقة"),
    ("الملكية الفكرية", r"الملكية الفكرية|حقوق المؤلف|براءات الاختراع|العلامات التجارية|التصاميم"),
    ("المنافسات والمشتريات", r"المنافسات والمشتريات|المشتريات الحكومية|العقود الحكومية|المناقصات"),
    ("المهن الحرة", r"المحاماة|المحاسبين|المهندسين|المهن|المقيمين المعتمدين|التقييم|الممارسين الصحيين"),
    ("النقل والخدمات اللوجستية", r"النقل|الطيران|المطارات|السكك الحديدية|اللوجستي|الشحن|القطارات"),
    ("الوثائق والمحفوظات", r"الوثائق|المحفوظات|الأرشيف|الإيداع"),
]
TOPIC_RE = [(t, re.compile(p)) for t, p in TOPICS]

KEEP = {"p", "br", "table", "thead", "tbody", "tr", "td", "th", "ul", "ol", "li", "strong", "b"}


def fetch(url):
    for _ in range(3):
        r = subprocess.run(["curl", "-sSL", "--max-time", "45", url], capture_output=True)
        if r.returncode == 0 and len(r.stdout) > 10000:
            return r.stdout.decode("utf-8", "replace")
    return ""


# أم القرى صارت (ديسمبر 2026) تنشر الجديد تحت decisions-and-regulations/<القسم>/<المعرّف>، ولا يفتح بالمسار القديم.
# يُحفظ هنا المسار الذي ظهر في القائمة ليُفتح به المستند.
PATHS = {}


def url_of(uid):
    if uid in PATHS:
        return f"{UQN}/decisions-and-regulations/{PATHS[uid]}"
    return f"{UQN}/details?p={uid[1:]}" if uid.startswith("p") else f"{UQN}/decisions-and-regulations/{uid}"


def page(uid, cat):
    s = fetch(url_of(uid))
    t = re.search(r'<h1 class="article-title">\s*(.*?)\s*</h1>', s, re.S)
    d = re.search(r'<div class="date-item">\s*<span>\s*([\d-]+)\s*الموافق\s*([\d-]+)', s)
    b = re.search(r'<article id="article-content"[^>]*>(.*?)</article>', s, re.S)
    return {"uid": uid, "cat": cat, "url": url_of(uid), "title": html.unescape(t.group(1)).strip() if t else "",
            "hijri": d.group(1) if d else "", "greg": d.group(2) if d else "", "body": b.group(1) if b else ""}


def clean_html(b):
    """يبقي وسوم البنية فقط (فقرات وجداول وقوائم) بلا خصائص، ويحذف ما عداها."""
    b = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", b)
    b = re.sub(r"(?i)<breakline\s*/?>", "<br>", b)

    def tag(m):
        close, name = m.group(1), m.group(2).lower()
        if name == "div":
            return "" if close else "<br>"
        if name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            return "</p>" if close else "<p>"
        if name not in KEEP:
            return ""
        if name in ("td", "th") and not close:
            span = re.search(r'(?:col|row)span="?(\d+)', m.group(0))
            sp = re.findall(r'((?:col|row)span)="?(\d+)', m.group(0))
            return f"<{name}" + "".join(f' {k}="{v}"' for k, v in sp) + ">"
        return f"<{'/' if close else ''}{name}>"
    b = re.sub(r"<(/?)([a-zA-Z0-9]+)\b[^>]*>", tag, b)
    b = html.unescape(b).replace("\xa0", " ").replace("‏", "").replace("‎", "")
    b = html.escape(b, quote=False).replace("&lt;", "<").replace("&gt;", ">")  # النص منقى من الوسوم أعلاه
    b = re.sub(r"[ \t]+", " ", b)
    b = re.sub(r"(<br>\s*){2,}", "<br>", b)
    b = re.sub(r"<p>\s*(<br>\s*)*</p>", "", b)
    return b.strip()


def lines(body):
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>|</h\d>", "\n", body)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("‏", "")
    return [re.sub(r"[ \t\xa0]+", " ", x).strip() for x in t.split("\n") if x.strip()]


NUM = re.compile(r"(أمر\s*ملكي|أمرملكي|مرسوم\s*ملكي|قرار|برقية تعميمية|تعميم|أمر تعميمي)[^()\n]{0,80}?رقم\s*\(?\s*([^\s()]+(?:\s*/\s*[^\s()]+)*)\s*\)?\s*(?:و|ب)?\s*تاريخ\s*([\d/ ]+)\s*هـ?")
OPER = re.compile(r"^(?:أولاً|أولًا|أولا)\s*[:：]\s*(.+)$")


def subject(L):
    """موضوع المستند: أول بند منطوق بعد «رسمنا/أمرنا/يقرر»."""
    for i, x in enumerate(L):
        if re.search(r"(رسمنا|أمرنا) بما هو آت|يقرر(?: ما يلي)?\s*[:：]?$|^يقرر", x):
            for y in L[i + 1:i + 3]:
                m = OPER.match(y)
                y = m.group(1) if m else y
                if len(y) > 15:
                    return y
    for x in L:
        m = OPER.match(x)
        if m:
            return m.group(1)
    return ""


def short(s, n=170):
    s = re.split(r"،\s*(?:الصادر|الصادرة|وذلك على النحو|بالصيغة المرافقة|المرافق)", s)[0].strip(" .،")
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


def issuer(cat, L, title):
    if cat == "royal-orders":
        return "الملك"
    if cat == "royal-decrees":
        return "الملك (مرسوم ملكي)"
    if cat == "council-of-ministers-decisions":
        return "مجلس الوزراء"
    head = " ".join(L[:3]) + " " + title
    m = re.search(r"إن[\u064b-\u0652]*\s*(وزير|وزيرة)\s+([^.،\n]+?)(?:\s*(?:بناء|وبناء|بناءً|وبعد|استنادًا|استناداً|وإشارة)|[.،\n]|$)", head)
    if not m:
        m = re.search(r"قرار\s+(?:وكيل\s+)?(وزير)\s+([^\n]+?)(?:\s+لل\S+)?\s+رقم", head)
    if m:
        return "وزارة " + re.sub(r"\s+رئيس.*$", "", m.group(2)).strip()
    m = re.search(r"(?:إن[\u064b-\u0652]*\s*|قرار\s+)(مجلس\s+(?:إدارة\s+)?(?:الهيئة|هيئة|المركز|مركز|البنك|المؤسسة|مؤسسة|الجامعة|صندوق|الصندوق)[^.،\n]*?)(?:\s+رقم|\s*(?:بناء|وبناء|بناءً|وبعد|استنادًا)|[.،\n]|$)", head)
    if m:
        return re.sub(r"^مجلس\s+(?:إدارة\s+)?", "", m.group(1)).strip()
    m = re.search(r"(?:إن[\u064b-\u0652]*\s*|قرار\s+)((?:محافظ|رئيس|الرئيس التنفيذي\s*ل?|أمين عام)\s*[^.،\n]+?)(?=\s+رقم|\s*(?:بناء|وبناء|بناءً|وبعد)|[.،\n]|$)", head)
    if m:
        return m.group(1).strip()
    return ""


def norm_issuer(w):
    w = w.replace("ـ", "")
    w = re.split(r"\s*(?:[؛«(]|-سابق)|\s+(?:بما له|بعد الاطلاع|الموافقة|باجتماع|ذي الرقم|إنفاذ|إنفاذاً|إنفاذًا|المكل[\u064b-\u0652]*ف|السابع|الثامن|المنعقد|في اجتماعه|رقم|بناء|وبناء|بناءً)", w)[0].strip(" .،-")
    if "إن مجلس إدارة" in w:
        w = w.split("إن مجلس إدارة")[-1].strip()
    w = re.sub(r"^رئيس ديوان المظالم.*", "ديوان المظالم", w)
    w = re.sub(r"^ل(?=مركز|المركز)", "", w)
    w = re.sub(r"^(?:محافظ|رئيس|الرئيس التنفيذي\s*ل?|أمين عام)\s*(?=(?:ال|ل)?(?:هيئة|الهيئة|مركز|المركز|لمركز|المؤسسة|مؤسسة|البنك|صندوق|الصندوق))", "", w)
    w = re.sub(r"^لهيئة", "الهيئة", w)
    w = {"رئيس أمن الدولة": "رئاسة أمن الدولة"}.get(w, w)
    w = "ال" + w[1:] if w.startswith("لمركز") else w
    if w in ("الهيئة", "المركز", "المجلس"):
        return ""
    return w if len(w) <= 70 else ""


RULES = ("rules-and-regulations", "agreements", "memorandums-of-understanding")


def bare(s):
    s = re.sub(r"[\u064b-\u0652ـ]", "", (s or "").replace("_", " "))
    return re.sub(r"[^\u0621-\u064a0-9]", "", re.sub("[إأآ]", "ا", s).replace("ة", "ه").replace("ى", "ي"))


def in_library():
    """عناوين المكتبة ومعرّفات أم القرى المنقولة إليها، فلا يُكرر في الأوامر نص له صفحة مبوبة بالمواد."""
    L = json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8"))
    return {bare(x["titleAr"]) for x in L} | {re.sub(r".*\?p=", "p", x["sourceUrl"]).rsplit("/", 1)[-1] for x in L if "uqn.gov.sa" in (x.get("sourceUrl") or "")}


def classify(raw):
    L = lines(raw["body"])
    cat = raw["cat"]
    typ = CATS[cat]
    title = re.sub(r"\s+", " ", re.sub(r"[\u200e\u200f]", "", raw["title"])).strip()
    g = raw["greg"].split("-")
    greg = f"{g[2]}-{int(g[1]):02d}-{int(g[0]):02d}" if len(g) == 3 and len(g[2]) == 4 else raw["greg"]
    head = "\n".join([title] + L[:2])
    m = NUM.search(head)
    number = re.sub(r"\s+", "", m.group(2)) if m else ""
    ddate = re.sub(r"\s+", "", m.group(3)).strip("/") if m else ""
    if cat in RULES:  # الرقم في رأس اللائحة رقم الأداة التي أصدرتها أو النظام الذي بُنيت عليه، لا رقمها
        number = ddate = ""
    generic = bool(re.match(r"^(أمر\s*ملكي|مرسوم\s*ملكي|قرار|برقية تعميمية|تعميم)\s*(رقم|$)", title))
    subj = short(subject(L)) if generic else title
    who = norm_issuer(issuer(cat, L, title))
    if cat in ("agreements", "memorandums-of-understanding"):
        typ, who = "مذكرة تفاهم" if "مذكرة" in title else "اتفاقية", ""
    if cat == "the-royal-court":
        if any(re.search(r"^(برقية تعميمية|تعميم|أمر تعميمي)", x) for x in [title] + L[:1]):
            typ, who = "تعميم", "الديوان الملكي"
        elif re.search(r"^قرار\s", L[0] if L else "") and who:
            typ = "قرار مجالس وهيئات"
        else:
            who = "الديوان الملكي"
    if cat == "ministerial-decisions" and re.match(r"^(هيئة|الهيئة|المركز|مركز|البنك|المؤسسة|صندوق|محافظ|رئيس)", who):
        typ = "قرار مجالس وهيئات"
    hay = " ".join([title, subj, who])
    topics = [t for t, r in TOPIC_RE if r.search(hay)][:3]
    has_tab = "<table" in raw["body"].lower()
    return {"uid": raw["uid"], "type": typ, "number": number, "docDate": ddate, "issuer": who, "topics": topics,
            "title": subj or title, "uqnTitle": title, "hijri": raw["hijri"], "greg": greg, "url": raw["url"],
            "file": "نص وجداول" if has_tab else "نص", "body": clean_html(raw["body"]), "source": "جريدة أم القرى"}


LIB = in_library()


def save(raw):
    if not raw.get("title") or not raw.get("body") or (raw["cat"] == "the-royal-court" and re.search("وفاة", raw["title"][:12])):
        return None
    if raw["cat"] in RULES and (raw["title"].strip().startswith("مشروع") or "(مشروع)" in raw["title"] or len(" ".join(lines(raw["body"]))) < 80 or raw["uid"] in LIB or bare(raw["title"]) in LIB):
        return None  # المسودات، وصفحات الملف بلا نص، وما في المكتبة
    if raw["cat"] in ("agreements", "memorandums-of-understanding") and re.search(r"^\s*[^\s]{0,20}\s*-\s*واس", html.unescape(re.sub(r"<[^>]+>", " ", raw["body"]))):
        return None  # خبر وكالة الأنباء المنشور في قسم الاتفاقيات، لا نص اتفاقية
    d = classify(raw)
    (DIR / f"{d['uid']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    return d


def scan(pages):
    have = {p.stem for p in DIR.glob("*.json")}
    todo = []
    for cat in CATS:
        for p in range(1, pages + 1):
            s = fetch(f"{UQN}/decisions/{cat}?pgno={p}")
            found = re.findall(r"decisions-and-regulations/((?:[a-z-]+/)?(\d+))|details\?p=(\d+)", s)
            for path, a, b in found:
                if a and "/" in path:
                    PATHS[a] = path
            ids = list(dict.fromkeys(a or "p" + b for _, a, b in found))
            new = [i for i in ids if i not in have]
            todo += [(i, cat) for i in new]
            if not new:
                break
    with ThreadPoolExecutor(6) as ex:
        got = [save(r) for r in ex.map(lambda a: page(*a), todo)]
    got = [g for g in got if g]
    print(f"جديد: {len(got)}")
    for g in got:
        print(" ", g["uid"], g["type"], g["title"][:80])


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    a = sys.argv[1:]
    if a and a[0] == "--raw":
        n = 0
        for ln in open(a[1], encoding="utf-8"):
            if save(json.loads(ln)):
                n += 1
        print("نُقل", n)
    elif a and a[0] == "--reclassify":
        print("يتطلب التنزيل الخام؛ استعمل --raw")
    else:
        scan(int(a[1]) if len(a) > 1 else 2)


if __name__ == "__main__":
    main()
