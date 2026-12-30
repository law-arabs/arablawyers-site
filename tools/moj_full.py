#!/usr/bin/env python3
"""الأحكام بنصوصها الكاملة من البوابة القانونية لوزارة العدل (content/moj-full/*.json.xz → /hukm/<الرقم>).

الجمع: tools/moj_full.js في متصفح المالك. ثم:
  python3 tools/moj_full.py import <ملفات الناتج...>   يحجب الأسماء، ويستخرج المواد والنتيجة، ويدمج (المفتاح معرّف الحكم في البوابة)
  python3 tools/moj_full.py redo                       يعيد استخراج المواد والنتيجة على المحفوظ بعد تعديل القواعد
  python3 tools/moj_full.py nums                       يحجب أرقام الهويات والجوالات وحدها في المحفوظ
  python3 tools/moj_full.py stats

السند: سياسة البيانات المفتوحة للوزارة تشمل «الأحكام والسوابق القضائية»، بشرط ذكر الوزارة وعدم التعديل. فلا يُغيَّر النص إلا بالحجب،
ويُذكر الحجب في الصفحة. الملف الخام فيه أسماء لم تحجبها الوزارة: لا يُحفظ في المستودع.

السجل: {n رقم، id، d تاريخ هجري، o المحكمة، y المدينة، t النص، r النتيجة، p موضوع النزاع، a {n, d, o, y, t, r} حكم الاستئناف،
        c [[ملف النظام، المادة، x صريح|r إحالة، f ابتدائي|a استئناف، بداية المقتطف، نهايته]]، m عدد ما حُجب}
"""
import gzip
import importlib.util
import json
import lzma
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "content" / "moj-full"
_s = importlib.util.spec_from_file_location("precedents", ROOT / "tools" / "precedents.py")
P = importlib.util.module_from_spec(_s)
_s.loader.exec_module(P)

W = r"[ء-يﷲ\u064B-\u0652ـ]"
_FN = ("بسام|سلمى|صهيب|نجيب|مهدي|هلال|نزار|رغد|هديل|فاتن|غالية|أنور|انور|أكرم|اكرم|أيمن|ايمن|أسامة|اسامة|أشرف|اشرف|باسل|بشار|تهاني|جواهر|جاسر|جاسم|حسناء|خلود|داود|دلال|رشيد|رشا|رنا|ريم|زكريا|زينب|سحر|سلوى|سميرة|سمير|سهام|شاكر|"
       "شيخة|صلاح|ضاوي|عائض|عايد|عبير|عدنان|عفاف|عليان|عوضة|غادة|غسان|فايز|فائز|فاضل|فؤاد|فهيد|قيس|كريم|لؤي|ليلى|مرزوق|مروان|مسفر|معتز|معيض|مفرح|مناحي|منيرة|مها|مهند|مؤيد|نبيل|نجلاء|نجوى|نوف|هاشم|هيفاء|هيلة|يعقوب|ثامر|ثنيان|جهاد|شعيل|غرم الله")
NM = re.compile(r"(?!كامل\Z)(?:" + P._NM + "|" + _FN + r")\Z")
# ألقاب الأسر والقبائل الأكثر ورودًا في الأحكام
SUR = re.compile(r"(?:ال|آل )(?:زهراني|حربي|قحطاني|غامدي|عمري|عتيبي|عنزي|سديري|دوسري|مالكي|شهري|سلمي|شمري|صبي|حديثي|عمودي|غازي|خريجي|فضلي|قرني|شمالي|ظاهري|عنقري|مليكي|مساعدي|ثقفي|بقمي|خثعمي|صمعاني|حمدي|علمي|روقي|عسيري|[أا]حمري|حارثي|يامي|بلوي|جهني|رشيدي|شهراني|"
                 r"خالدي|تميمي|بيشي|مطيري|سبيعي|سبيعى|هذلي|شريف|عمري|عجمي|هاجري|مري|رويلي|شراري|عطوي|حويطي|جعيد|حازمي|صاعدي|لحياني|زبيدي|شهراني|أكلبي|اكلبي|سهلي|فيفي|مالكى|كعبي|نجمي|عبدلي|خبراني|قرشي|جديعي|نفيعي|ذيابي|مقاطي|سلولي|مطرفي|بارقي|ألمعي|المعي|فيفى|حازمى|هويمل|شلوي|طويرقي|عصيمي|ربيعي|مغامسي|أنصاري|انصاري|مزيني)\Z")
NEU = set(re.sub(r"\\s\?", "", P._NEU).split("|"))
STOPW = set("""من في على الى إلى عن مع أن إن ان ضد بن ما لا ثم أو او حيث وحيث كما بأن وأن لأن قد التي الذي هو هي هذا هذه ذلك بصفته بصفتها وكيل وكيلا وكيلة المدعي المدعية المدعى عليه عليها عليهم
مالك مالكة لصاحبها لصاحبه صاحبها مالكها لمالكها لصاحبته لصاحبتها مؤسسة شركة مكتب مصنع محل المواطن المواطنة السيد السيدة والسيد الشاهد القاضي الشيخ المحامي المحامية حامل حاملة يحمل تحمل سعودي سعودية الجنسية بموجب
رئيسا رئيساً رئيس عضوا عضواً عضو أمين السر الدائرة أصالة وكالة أصيلا أصالةً وكالةً بإلزام إلزام الزام بالزام للمدعي للمدعية يدفع تدفع بدفع مبلغ لصالح وهو وهي كل الأول الثاني الثالث وقد حضر حضرت تاجر""".split())
SCHOLAR = re.compile(r"تيمي[ةه]|قدام[ةه]|القيم|حجر|رجب|عابدين|باز|عثيمين|الصامت|شعيب|عباس|مسعود|حنبل|ماجه?|حزم|كثير|رشد|عمر|الخطاب|عفان|أبي|ابي|مالك|أنس|انس|سعدي|إبراهيم آل|ابراهيم آل|عبدالبر|البر|عقيل|مفلح|فرحون|نجيم|الهمام|حبان|خزيمة|العربي|جبل|حزام|سيرين|المسيب|العاص|جندب|سمرة|هبيرة|المنذر|شهاب|سليمان المرداوي|حصين|عوف|سلمة|سلمه|مسلم[ةه]|سلمان|عبدالعزيز آل سعود|عبد العزيز آل سعود|عبدالعزيز ولي|فيصل بن عبد|خالد بن الوليد|ثابت|كعب|زيد|بشير|وهب|يسار|سعيد الخدري|الأثير|جزي|منظور|فارس|عبدالله بن محمد بن|سلمان بن")
HADITH = re.compile(r"رضي الله|رحمه|حديث|رواه|أخرجه|صلى الله عليه|قال ابن|فتاوى|المغني|الإمام|خادم الحرمين|ولي العهد|الملك |أبي |عن أبيه|عن جده|مجموع|كشاف|شرح")
_V = None


def vocab():
    global _V
    if _V is None:
        _V = set((ROOT / "static/redact-vocab.txt").read_text(encoding="utf-8").split("\n"))
    return _V


def _norm(s):
    return re.sub("[\u064B-\u0652\u0640]", "", s).translate(str.maketrans("أإآٱىة", "اااايه"))


_PRE = re.compile("^(?:[وف])?(?:ال|لل|[بلكس]ال|[بلكس])?(.{3,})$")


def common(w):
    """كلمة معتادة في النصوص النظامية، فليست اسمًا."""
    if SUR.match(w):
        return False
    if re.search("لز[اـ]*م|حكم", w):
        return True  # ألفاظ المنطوق لا تُحجب ولو شذّ رسمها
    if w in STOPW or w in NEU:
        return True
    n = _norm(w)
    m = _PRE.match(n)
    return len(n) < 3 or (m.group(1) if m else n) in vocab() or n in vocab()


def _grab(words, limit):
    """عدد الكلمات المتتالية من أول القائمة التي يظهر أنها من اسم شخص."""
    k = 0
    while k < min(limit, len(words)):
        w = words[k]
        if w in ("بن", "بنت", "ابن", "آل", "ال") or NM.match(w) or not common(w):
            k += 1
        else:
            break
    while k and words[k - 1] in ("بن", "بنت", "ابن", "آل", "ال"):
        k -= 1
    return k


ROLE = re.compile(r"(?<!" + W + r")((?:[وفبلك]{0,2}(?:ال)?(?:مدع[يى](?:[ةه]|ان|ين)?(?: عليه(?:ما|م|ا|ن)?)?|مستأنف(?: ضده[ام]?|[ةه])?|محامي[ةه]?|وكيل(?:[ةه]|ه|ها)?|شاهد|سيد[ةه]?|مواطن[ةه]?|قاضي|شيخ|مهندس|دكتور|مدير|شريك|كفيل|ورث[ةه]|خبير|مصفي|أمين)|"
                  r"لصاحب[هةت]*ا?|صاحب[هةت]*ا?|لمالك[هةت]*ا?|مالك[هةت]*ا?|بإلزام|بالزام|إلزام|ضد|المقام[ةه] من|و?حضرت?|بحضور|المدعو[ةه]?|والمدعو[ةه]?|الأستاذ[ةه]?|القاضي|وعضوي[ةه]|عضو|رئيس الدائرة)(?: وكال[ةه]| أصال[ةه])?)([\s/:\\\-–(\[،]{1,4})(" + W + r"+(?: +" + W + r"+){0,6})")
IDM = re.compile(r"((?:" + W + r"+\s+){1,6}" + W + r"+)([\s،,–\-(\[]*(?:رقم )?(?:ب?ال)?(?:هوي[ةه]|سجل[ه]?ا? (?:ال)?مدني|إقام[ةه]|اقام[ةه]|جواز سفر)(?!" + W + r"))")
CHAIN = re.compile(r"(?<!" + W + r")(" + W + r"+)((?: +(?:بن|بنت|ابن) +" + W + r"+(?:\s?الله|\s?ﷲ|\s+الرحمن|\s+العزيز)?)+)((?: +" + W + r"+){0,2})")
SIGROLE = re.compile(r"^[\s\-–/]*(?:القاضي|القضاة|(?:ال)?عضو[ًا]*(?: الأول| الثاني| الدائرة)?|رئيس(?: الدائرة)?(?: القضائية)?|رئيس[ًا]+|(?:أمين|امين) السر|كاتب الضبط)(?![ء-ي])")


_TAIL = re.compile(r"((?:[أا]جمعين|التوفيق|وسلم|كثيرا|كثيرًا|تسليما|تسليمًا)[\s.،]+)((?:حرر في[\d\s/هـ.٠-٩]+)?[^\d٠-٩]{4,160})\Z")


def untail(t):
    """توقيع ملحق بختام الحكم في السطر نفسه: «وصحبه أجمعين. فلان الفلاني»."""
    m = _TAIL.search(t, max(0, len(t) - 330))
    if not m or re.search("حكم|قرر|مدع|الدعوى|الزام|إلزام|رفض|محمد وعل|الاعتراض|استئناف|نسخة", m.group(2)):
        return t
    w = m.group(2).split()
    if len(w) <= 18 and any(NM.match(x) or SUR.match(x) or x == "بن" for x in w):
        return t[:m.end(1)].rstrip()
    return t


def unsign(t):
    """يقطع أسماء القضاة وأمناء السر الموقعة في آخر الحكم."""
    L = t.split("\n")
    k = len(L)
    while k > 1:
        w = L[k - 1].strip(" .،/:-")
        short = len(w.split()) <= 9 and not re.search(r"حكم|قرر|الدعوى|رفض|إلزام|الزام|قبول|\d", w)
        if not w or short and (SIGROLE.search(w) or re.fullmatch(r"(?:د\.)?\(?[.…]+\)?(?:\s*(?:عضو|رئيس|أمين|القاضي)[ء-ي\u064B ]*)?|(?:د\.)?" + W + r"+(?: " + W + r"+){1,8} (?:عضو[ًا]*|رئيس[ًا]*|القاضي|(?:أمين|امين) السر)(?: الدائرة)?", w)
                               or k > 1 and SIGROLE.fullmatch(L[k - 2].strip(" .،/:-")) and len(w.split()) <= 6):
            k -= 1
        else:
            break
    return "\n".join(L[:k]).rstrip()


_WD = re.compile(r"[ء-يﷲ]+")
_AMB = {"حسن", "علي", "هند", "كامل", "أمل", "امل", "منى", "هدى", "ماهر", "كريم", "جهاد", "جواهر", "فاضل", "سحر", "شاكر", "عايد"}  # أسماء ترد كلماتٍ معتادة

_WHO = {"وكيل", "الوكيل", "وكيلة", "المدعي", "المدعية", "المدعو", "للمدعو", "عليه", "عليها", "بن", "من", "حضر", "وحضر", "حضرت", "مكتب", "مواجهة", "شريكه", "مع", "القاضي", "المحامي"} - {"عليه", "عليها", "من", "مع"}


def pairs(t):
    """اسم أول معروف تليه كلمة ليست من لغة الأنظمة (فهد المقبل): اسم فرد لم يُحجب ولا يسبقه وصف."""
    ws = [(m.group(0), m.start(), m.end()) for m in _WD.finditer(t)]
    out, last, i, n = [], 0, 0, 0
    first = lambda w: NM.match(w) or (w[:1] in "ولب" and w[1:4] == "عبد" and NM.match(w[1:]))
    near = lambda a, b: 0 < ws[b][1] - ws[a][2] <= 2 and "\n" not in t[ws[a][2]:ws[b][1]] and not re.search("[.،؛:)(\"]", t[ws[a][2]:ws[b][1]])
    while i < len(ws) - 1:
        w = ws[i][0]
        j = i + 1
        if first(w) and near(i, j) and (NM.match(ws[j][0]) or not common(ws[j][0])):
            co = i and re.search("مؤسس|شرك[ةه]|صاحب|مالك|المدعو|السيد", ws[i - 1][0])
            nm = lambda x: NM.match(x) or not common(x)
            # الاسم المشترك مع كلمة معتادة (حسن، علي): لا يُحجب إلا بقرينة من جواره
            sure = (w not in _AMB or co or NM.match(ws[j][0]) and ws[j][0] not in _AMB
                    or re.match("ال.+ي$", ws[j][0])
                    or i and near(i - 1, i) and (nm(ws[i - 1][0]) or ws[i - 1][0] in _WHO)
                    or i and re.search("(?:" + "|".join(_WHO) + r")\s*[/:]\s*$", t[max(0, ws[i][1] - 25):ws[i][1]])
                    or j + 1 < len(ws) and near(j, j + 1) and nm(ws[j + 1][0]) and not re.match("و", ws[j + 1][0]))
            ctx = re.split("[أا]جمعين", t[max(0, ws[i][1] - 60):ws[i][1]])[-1] + t[ws[i][1]:ws[j][2] + 40]  # التوقيع بعد الصلاة على النبي
            if w in ("أشرف", "اشرف") and ws[j][0] in ("علي", "على"):
                sure = False  # فعل الإشراف
            if w in _AMB and ws[j][0][0] == "و" and not NM.match(ws[j][0]):
                sure = False
            if sure and not HADITH.search(ctx) and not SCHOLAR.search(ctx) and not re.match("و(?:عل|آل)", ws[j][0]) and "نبينا" not in ctx:
                while j + 1 < len(ws) and j - i < 5 and near(j, j + 1) and (NM.match(ws[j + 1][0]) or not common(ws[j + 1][0])):
                    j += 1
                b = i
                while b and i - b < 3 and ws[b - 1][1] >= last and near(b - 1, b) and nm(ws[b - 1][0]) and len(ws[b - 1][0]) > 2:
                    b -= 1
                out.append(t[last:ws[b][1]] + (w[0] if b == i and not NM.match(w) else "") + "(...)")
                last, i, n = ws[j][2], j + 1, n + 1
                continue
        i += 1
    return "".join(out) + t[last:], n


def surnames(t):
    """لقب معروف تسبقه كلمة ليست من لغة الأنظمة (هديل الزهراني)، أو يلي موضع حجب."""
    t, n = re.subn(r"(\(\.\.\.\))((?: +(?:بن|آل|ال))? +(ال[ء-ي]+))(?![ء-ي])", lambda m: m.group(1) if SUR.match(m.group(3)) else m.group(0), t)
    n = 0
    ws = [(m.group(0), m.start(), m.end()) for m in _WD.finditer(t)]
    out, last = [], 0
    for i, (w, a, b) in enumerate(ws):
        if not SUR.match(w) or a < last:
            continue
        j = i
        while j and i - j < 5 and ws[j - 1][1] >= last and re.fullmatch(" {1,2}", t[ws[j - 1][2]:ws[j][1]]) and (ws[j - 1][0] in ("بن", "بنت", "آل") or NM.match(ws[j - 1][0]) or not common(ws[j - 1][0])):
            j -= 1
        while j < i and ws[j][0] in ("بن", "بنت", "آل"):
            j += 1
        ctx = t[max(0, ws[j][1] - 60):b + 40]
        if j == i or HADITH.search(ctx) or SCHOLAR.search(ctx) or re.search("فقه|مذهب|الشافعي|الحنبلي|الحنفي", ctx):
            continue
        out.append(t[last:ws[j][1]] + "(...)")
        last, n = b, n + 1
    return "".join(out) + t[last:], n


# اسم فرد داخل اسم منشأة: «شركة فلان بن فلان الفلاني وشريكه»، أو سطر كله اسم فرد (بيان الأطراف).
# لا يسري فيهما استثناء أسماء الفقهاء (SCHOLAR)، وبه فات pairs كثير منها.
_ENT = re.compile(r"(?<![ء-ي])[وف]?[بلك]?(?:ال|ل)?(?:شرك[ةه]|شركات|مؤسس[ةه]|مؤسسات|مجموع[ةه]|مكتب|مكاتب|مصنع|مصانع|معرض|معارض|محل|محلات|ورش[ةه]|مزرع[ةه]|صيدلي[ةه]|مخبز|مطعم|تضامن|[أا]ولاد|[أا]بناء|ورث[ةه]|[إا]خوان)(?![ء-ي])")
_ENTX = set("شركة شركه مؤسسة مؤسسه مجموعة مجموعه مكتب مصنع معرض أبناء ابناء أولاد اولاد ورثة ورثه تضامن الشيخ الحاج السيد المهندس الدكتور الأستاذ الاستاذ المحامي المحاسب".split())
_MATE = re.compile(r"و(?:شريك(?:ه|ته|ها|يه)|شركا(?:ه|ؤه|ئه|ءه)|[إا]خوان[هة]|[أا]ولاد[هة]|[أا]بنا(?:ؤه|ئه|ءه))\Z")
_LINK = {"بن", "بنت", "ابن", "آل", "ال", "أبو", "ابو", "أبا", "ابا", "با"}
# لا يكون من الاسم: وصف المنشأة ونشاطها. وما ينتهي به الاسم التجاري: للتجارة، وشركاه، القابضة، سجل…
_DESC = re.compile(r"(?:[وب]ال|لل|ل[إا]|و[^ء-ي]*(?!هب).)|(?:ال)?(?:تجاري|صناعي|عقاري|دولي|طبي|هندسي|وطني|سعودي|عربي|قانوني|عالمي|زراعي|فني|غذائي|ثاني|حالي|مالك|مدير|شريك|وكيل|كفيل|[أا]مينا?|أصلي|اصلي|نهائي|قضائي|مالي|سياحي|استشاري|خيري|تعاوني|خليجي|إعلامي|اعلامي|رئيسي|شخصي|فرعي|ابتدائي|حديث|متحد|عصري|قابض|محدود|مهني|عام|خاص)[ةه]?\Z|(?:الذي|التي|الموقر|أوكل|يقول)")
_END = re.compile(r"لل|و(?:شري|شرك|[أا]ولا|[أا]بنا|[إا]خو)|(?:التجاري|القابض|المحدود)[ةه]\Z|سجل\Z|بموجب\Z")


_LINE = re.compile(r"^[ \t\d٠-٩().\-–/]*([ء-يﷲ][ء-يﷲ ]{5,70}?)[ .،]*$", re.M)
_PARTY = re.compile(r"^[ \t\d٠-٩).\-–/]*(?:(?:ضد|المقام[ةه] من)\s*/\s*)?((?:\(\.\.\.\)|[ء-يﷲ])(?:[ء-يﷲ ]|\(\.\.\.\)){2,80}?)[ .،]*(?:(?:رخص[ةه]|هوي[ةه]|سجل|جواز|[إا]قام[ةه]|غير ذلك)(?![ء-ي])[^\n]*)?$", re.M)
_AFTER = re.compile(r"(?<![ء-ي])(?:و?بحضور|و?حضر|المدعو[ةه]?|للمدعو[ةه]?|[أا]مين السر|القاضي(?! عبد الوهاب)|[وف]?ل?صاحب(?:ها|ه|ته|تها)|ل?مالك(?:ها|ه|تها)|المقام[ةه] من|المدع[يى]ين|موكل[يت]ي?|السيد[ةه]?|المواطن[ةه]?|المدع[يى][ةه]?(?: عليه[اام]*)?|(?:ال)?شريك[هة]?[ا]?|وشريكه|(?:ال)?شاهد[ةه]?|(?:ال)?مهندس|(?:ال)?محاسب|(?:ال)?مدير|باسم)[ /:(]{1,4}")
_BODY = re.compile(r"(?<![ء-ي])(?:ال|ل)?(?:شرك|مؤسس|مجموع|مصنع|مكتب|مصرف|بنك|جمعي|وزار|[أا]مان[ةه]|بلدي|هي[ئي]|مستشف|مدرس|مدارس|جامع|معهد|مرك?ز|فرع|صندوق|فندق|صيدلي|مستوصف|مجمع|نادي|غرف|وكال|محل|معرض|دار |بيت |مزرع|مشتل|مخبز|مخابز|حلوي|مطعم|مقاول|تجار|خدم|توري|تأمين|تامين|استثمار|تركة|تصفية|ديوان|إدارة|ادارة|اتحاد|رابطة|مشروع|سجل|هوية|حكم|دعو|محكم|جلس|صندوق|سجن|شرط|[أا]خر)|القابض|المحدود|(?<![ء-ي])لل|وشرك")
_TITLE = set("القاضي قاضي قاضى القاضى استئناف الاستئناف بالاستئناف بديوان المظالم ﷲ المستشار فضيلة الشيخ الدكتور د رئيسا رئيساً رئيسًا عضوا عضواً عضوًا رئيس عضو وعضوية".split())
_ROLES = set("المدعي المدعى المدعية عليه عليها عليهم المستأنف المستأنفة ضده ضدها الخلف السلف المدخل المتدخل المعترض وكيل بصفته بصفتها عضو رئيس القاضي الدائرة العضو والده والدته".split())


# «المدعو فلان»: ما بعده اسم وإن كان اسمًا واحدًا، ما لم يكن من هذه الكلمات أو اسم جهة
_CALLED = re.compile(r"(?<![ء-ي])[وف]?[بلك]?(?:ال|لل)مدعو[ةه]?(?![ء-ي])[ ]*[/:]?[ ]*(?:\\?\")?[ ]*(?=[ء-ي])")
_NOTNAME = set("""المذكور المذكورة المذكورين المشار المشارة سالف سالفة آنفا آنفاً آنف أعلاه اعلاه أدناه هو هي هذا هذه هنا ليس ليست ذكر ذكرت كان كانت قام قامت لم لا ما قد انه أنه إنه متفق مقابل علاقة مهام والمدعى والمدعي المفوض
المتوفى المتوفي المهندس الدكتور السيد السيدة الشيخ الأخ الاخ المحامي الأخر الآخر الاخر الأول الثاني قال أفاد افاد أجاب اجاب حضر أقر اقر بينما كما حيث وقد وهو وهي الموظف المندوب المحاسب أبو ابو بو ابن عبد محامص مطاحن
الشخص مجاز مالك مدير عليه عليها عليهم إليه اليه إليها اليها بها به له لها فيه حيال بشأن لديه لديها طرف مصنع يعمل يدعى صاحب شخص أحد احد نفسه بصفته بصفتها""".split())


_MORE = set("بابو مقبول ربيع فالح غزاي صليب فايد فقيه رضا جمل طالب خضر السعيد فراج رحمة رحمه القاضي الله الدين موسى شاه خان".split())  # كلمات معتادة وردت بقيةً لاسم بعد «المدعو»
_STRICT = re.compile(r"(?<![ء-ي])(?:[وف]?[بلك]?(?:ال|لل)شاهد[ةه]?(?: ال(?:أول|اول|ثاني|ثالث|رابع|أولى|ثانية)[ةى]?)?|[وف]?(?:ي|ت)دعى|[وف]?[اأ]سم[هة]ا?)[ ]*[/:]?[ ]*(?=[ء-ي])")


def _single(ws, i):
    """اسم بعد «المدعو»: ليس حرفًا ولا وصفًا ولا جهة."""
    w = ws[i][0]
    return w[0] != "ـ" and not re.search("(?:ها|هم)\\Z", w) and w not in _NOTNAME and w not in STOPW and (bool(_kin(w)) or not (_ENT.match(w) or _BODY.search(w) or re.match("[وبلف]ال|لل", w) or re.match("[وبلف]", w) and common(w[1:])))


def _called(t, ws, at, cut):
    for m in (*_CALLED.finditer(t), *_STRICT.finditer(t)):
        i = at.get(m.end())
        if m.re is _STRICT and (i is None or not _kin(ws[i][0]) or common(ws[i][0]) or ws[i][0] in _AMB or HADITH.search(t[max(0, m.start() - 40):m.end() + 40])):
            continue
        while i is not None and i + 1 < len(ws) and ws[i][0] in _HON and re.fullmatch(r"[ /]{1,3}", t[ws[i][2]:ws[i + 1][1]]):
            i += 1
        if i is None:
            continue
        e = i
        if ws[i][0] in ("أبو", "ابو", "بو", "ابن", "عبد") and _gap(t, ws, i + 1) and ws[i + 1][0] not in STOPW and ws[i + 1][0] != "الشريك":
            e = i + 1
        elif not _single(ws, i):
            continue
        for _ in range(6):
            if not _gap(t, ws, e + 1):
                break
            w = ws[e + 1][0]
            if w in _MORE or re.fullmatch("ال[ء-ي]{3,}", w) and w not in _NOTNAME and w not in STOPW and w not in _ROLES and not _BODY.search(w) and not re.match("ال(?:ذ|ت|مت|مس|مو|مف|مد|مش|من|مبلغ|عامل|جنسي|ثابت|وارد|صادر|سابق|حالي|واقع|كائن|عائد)", w):
                e += 1
                continue
            if w in _LINK or w == "عبد":
                if not _gap(t, ws, e + 2):
                    break
                e += 2
            elif w not in _NOTNAME and w not in STOPW and not _DESC.match(w) and (_kin(w) or not common(w)):
                e += 1
            else:
                break
        cut[i] = max(cut.get(i, 0), e)


_HON = set("السيد السيدة المهندس الدكتور الشيخ الأخ الاخ الأستاذ المحاسب المندوب الموظف المتوفى".split())


def _kin(w):
    return bool(NM.match(w) or SUR.match(w) or w[-1:] == "ه" and NM.match(w[:-1] + "ة") or re.match("با(?:لبيد|لشرف|عشن|قادر|جنيد|وزير|خشب|حمدان|صالح)\\Z", w))


def _gap(t, ws, i):
    """الكلمتان i-1 وi متجاورتان بمسافة وحدها."""
    return 0 < i < len(ws) and bool(re.fullmatch(r"[ \u0640]{1,3}", t[ws[i - 1][2]:ws[i][1]]))


def _run(t, ws, i):
    """آخر كلمة من اسم فرد كامل (اسمان فأكثر) يبدأ عند ws[i]، أو -1."""
    j, k, last, link = i, 0, -1, False
    if t.startswith("رياض الصالحين", ws[i][1]):
        return -1
    while j < len(ws) and k < 8:
        w = ws[j][0]
        if j > i and (not _gap(t, ws, j) or _MATE.match(w)):
            break
        if w == "عبد" and _gap(t, ws, j + 1) and re.match("ال|رب", ws[j + 1][0]):
            j, k, last, link = j + 2, k + 1, j + 1, False
            continue
        if w in _LINK and j > i:
            j, link = j + 1, True
            continue
        ok = _kin(w) or link and not _DESC.match(w)
        if not ok and k and not _DESC.match(w) and not (w[0] == "ل" and (common(w[1:]) or re.search("(?:هم|ها)\\Z", w))):
            ok = not common(w) or k > 1 and bool(re.fullmatch("ال[ء-ي]{2,}ي", w)) and w not in STOPW
            if not ok and k > 1 and w not in STOPW and w not in NEU:  # خميس، الراشد: كلمة معتادة يليها ما يتم الاسم أو ينهيه
                n = [ws[x][0] for x in (j + 1, j + 2) if x < len(ws) and all(_gap(t, ws, y) for y in range(j + 1, x + 1))]
                ok = bool(n) and (_END.match(n[0]) or n[0] in _LINK or _kin(n[0]) or len(n) > 1 and not _DESC.match(n[0]) and n[0] not in STOPW and not common(n[0]) and bool(_END.match(n[1])))
        if not ok or not k and not NM.match(w):
            break
        k, last, j, link = k + 1, j, j + 1, False
    return last if k > 1 else -1


def firms(t):
    """يحجب اسم الفرد الوارد داخل اسم منشأة أو في بيان الأطراف والدائرة، وتكراره في الحكم نفسه. يعيد (النص، عدد المحجوب)."""
    n = 0
    for _ in range(4):  # ما يكشفه الحجب الأول من بقية الأسماء
        t, k = _firms(t)
        n += k
        if not k:
            break
    t, k = people().hide(t)
    return t, n + k


_PPL = None


def people():
    """قاعدة tools/people.py: ما فات القواعد أعلاه من الأسماء المركبة في المتن."""
    global _PPL
    if _PPL is None:
        import types
        x = importlib.util.spec_from_file_location("people", ROOT / "tools" / "people.py")
        _PPL = importlib.util.module_from_spec(x)
        x.loader.exec_module(_PPL)
        _PPL.bind(types.SimpleNamespace(**globals()))
    return _PPL


def _firms(t):
    ws = [(m.group(0), m.start(), m.end()) for m in _WD.finditer(t)]
    at = {a: i for i, (_, a, _) in enumerate(ws)}
    cut = {}
    for m in _ENT.finditer(t):
        i = next((at[a] for a in range(m.start(), m.end()) if a in at), None)
        if i is None:
            continue
        i += 1
        while i < len(ws) and ws[i][0] in _ENTX and re.fullmatch(r"[\s/:\-–(]{1,3}", t[ws[i - 1][2]:ws[i][1]]):
            i += 1
        if i < len(ws) and re.fullmatch(r"[ /:\-–(\"]{1,4}", t[ws[i - 1][2]:ws[i][1]]):
            e = _run(t, ws, i)
            if e >= 0:
                cut[i] = e
    for i, (w, a, _) in enumerate(ws):  # «فلان الفلاني وشريكه» بلا لفظ شركة
        if _MATE.match(w):
            b = next((b for b in range(max(0, i - 6), i - 1) if (NM.match(ws[b][0]) or ws[b][0] == "عبد") and _run(t, ws, b) == i - 1), None)
            if b is not None:
                cut.setdefault(b, i - 1)
    for m in _LINE.finditer(t):  # سطر كله اسم
        i = at.get(m.start(1))
        if i is not None and (e := _run(t, ws, i)) >= 0 and ws[e][2] == m.end(1):
            cut.setdefault(i, e)
    for m in re.finditer(r"^[^\n]{8,90}?(?=[ ]+(?:عضو|رئيس)[ًاَ ]*(?:$|القاضي))", t, re.M):  # أعضاء الدائرة: القاضي فلان بن فلان عضوًا
        w = [i for a, i in at.items() if m.start() <= a < m.end()] if len(m.group(0)) else []
        while w and ws[w[0]][0] in _TITLE:
            w.pop(0)
        if 1 < len(w) < 9 and w[-1] - w[0] == len(w) - 1 and any(_kin(ws[i][0]) or ws[i][0] in _LINK for i in w) and not _BODY.search(m.group(0)):
            cut[w[0]] = w[-1]
    h = re.search(r"^[ \t(]*(?:ال)?وقائع", t[:6000], re.M)  # بيان الأطراف قبل الوقائع: كل سطر ليس منشأة ولا جهة اسم فرد
    p = re.search(r"^[ \t]*(?:ال)?(?:مدع|مستأنف|معترض|طالب|مستدع|ملتمس)", t[:h.start()], re.M) if h else None
    if p:
        for m in _PARTY.finditer(t, p.end(), h.start()):
            g = [at[a] for a in (m.start(1) + x.start() for x in _WD.finditer(m.group(1))) if a in at]
            w = [ws[i][0] for i in g]
            if not g or _BODY.search(m.group(1)) or any(x in _ROLES or x[0] == "ل" and not _kin(x) and common(x) for x in w):
                continue
            hid = "(...)" in m.group(1)
            if (hid or len(w) > 1) and len(w) < 10 and sum(_kin(x) or x in _LINK or not common(x) for x in w) * 2 >= len(w) + (not hid):
                for k, i in enumerate(g):  # كل قطعة متصلة من الاسم، قبل موضع الحجب وبعده
                    if not k or not _gap(t, ws, i):
                        b = i
                    cut[b] = i
    for m in _AFTER.finditer(t):  # بعد صفة أو فعل حضور: وبحضور فلان الفلاني أمينًا للسر
        i = at.get(m.end())
        if i is not None and (NM.match(ws[i][0]) or ws[i][0] == "عبد") and (e := _run(t, ws, i)) >= 0 and (ws[i][0] != "علي" or _kin(ws[i + 1][0]) or ws[i + 1][0] in _LINK) and not HADITH.search(t[max(0, m.start() - 40):ws[e][2] + 40]):
            cut.setdefault(i, e)
    for i, (w, a, _) in enumerate(ws):  # اسم كامل بلقب أسرة معروف في المتن: فلان بن فلان العتيبي
        if (NM.match(w) or w == "عبد") and (e := _run(t, ws, i)) >= 0:
            q = [ws[k][0] for k in range(i, e + 1)]
            if any(SUR.match(x) for x in q[1:]) and not (re.search("[أا]نصاري", q[-1]) and q[0] in ("جابر", "زيد", "أنس", "انس", "سعد")) and not HADITH.search(t[max(0, a - 60):ws[e][2] + 40]):
                cut.setdefault(i, e)
            # أو ثلاثة أسماء فأكثر، اثنان منها من الأسماء المعروفة: خالد عبدالعزيز العقيل. ويُترك العلماء في سياق النقل عنهم
            f = [x for x in q if x not in _LINK and not (x[:2] == "ال" and x in ("الله", "الرحمن", "العزيز"))]
            if len(f) > 2 and not (f[0] == f[-1] == "علي") and sum(bool(NM.match(x) or x == "عبد") for x in f) > 1 and not HADITH.search(t[max(0, a - 60):ws[e][2] + 40]) and not re.search("سماح|فضيل|الشيخ|العلام|فتوى|كتاب|الحافظ", t[max(0, a - 25):a]):
                cut.setdefault(i, e)
    for m in re.finditer(r"\(\.\.\.\) +(?=[ء-ي])", t):  # بقية اسم حُجب أوله: (...) جزاء الحربي
        i = at.get(m.end())
        for k in range(1, 3):
            if i is None or not _gap(t, ws, i + k) or ws[i + k - 1][0] in STOPW or ws[i + k - 1][0] in NEU or ws[i + k - 1][0] in _ROLES or _DESC.match(ws[i + k - 1][0]) or re.match("[وبلف]", ws[i + k - 1][0]) and common(ws[i + k - 1][0]) or _BODY.search(ws[i + k - 1][0]) or re.match("تسليم|سداد|دفع|[إا]لزام|مطالب|[إا]عاد|يصل|مطابع|خلف مط|الضلع", ws[i + k - 1][0]):
                break
            if SUR.match(ws[i + k][0]) and not (ws[i + k][0] == "الشهري" and (k == 1 or re.match("ال|لل", ws[i + 1][0])) and common(ws[i + k - 1][0])):
                cut.setdefault(i, i + k)
                break
    full = dict(cut)
    _called(t, ws, at, cut)
    if not cut:
        return t, 0
    # اسم واحد لا يُعمَّم على مواضعه الأخرى في الحكم إن كان كلمة معتادة أو اسم عالم
    one = {x for i, e in cut.items() if i not in full and e - i < 2 for x in [re.sub(r"\s+", " ", t[ws[i][1]:ws[e][2]])]
           if x.startswith("عبد ") or i == e and (common(x) or x in _AMB or SCHOLAR.search(x) or x in NEU)}
    names = sorted({re.sub(r"\s+", " ", t[ws[i][1]:ws[e][2]]) for i, e in cut.items()} - one, key=len, reverse=True)
    for m in names and re.finditer(r"(?<![ء-ي])(?:" + "|".join(re.escape(x).replace(r"\ ", r"\s+") for x in names) + r")(?![ء-ي])", t):
        i = at.get(m.start())
        if i is None:
            continue
        b = i  # ما سبقه من الاسم نفسه: عهود عبدالعزيز (سعد العقيل)
        while i - b < 5 and _gap(t, ws, b):
            if ws[b - 1][0] in _LINK and _gap(t, ws, b - 1):
                b -= 2
            elif b > 1 and ws[b - 2][0] == "عبد" and _gap(t, ws, b - 1):
                b -= 2
            elif NM.match(ws[b - 1][0]):
                b -= 1
            else:
                break
        e = i
        while e + 1 < len(ws) and ws[e][2] < m.end():
            e += 1
        while _gap(t, ws, e + 1) and (_kin(ws[e + 1][0]) or ws[e + 1][0] in _LINK and _gap(t, ws, e + 2) and not _DESC.match(ws[e + 2][0])):
            e += 1 if _kin(ws[e + 1][0]) else 2
        cut[b] = max(cut.get(b, 0), e)
    out, last, n = [], 0, 0
    for i, e in sorted(cut.items()):
        if ws[i][1] < last:
            continue
        out += [t[last:ws[i][1]], "(...)"]
        last, n = ws[e][2], n + 1
    return re.sub(r"\(\.\.\.\)(?: *\(\.\.\.\))+", "(...)", "".join(out) + t[last:]), n


def mask(t):
    """حجب ما بقي في النص من أسماء الأفراد وأرقام هوياتهم. يعيد (النص، عدد المحجوب)."""
    n = 0

    def role(m):
        nonlocal n
        ws = m.group(3).split()
        head = " ".join(ws[:2])
        if re.search("صاحب|مالك|مدير|شريك|كفيل|ورث", m.group(1)) and not (NM.match(ws[0]) or NM.match(head)):
            return m.group(0)
        if not (NM.match(ws[0]) or NM.match(head) or (len(ws) > 1 and not common(ws[0]) and (not common(ws[1]) or NM.match(ws[1]) or ws[1] == "بن"))):
            return m.group(0)
        if m.group(1).endswith(("شيخ", "الشيخ")) and SCHOLAR.search(m.group(3)):
            return m.group(0)
        # بلا فاصل، وبلا اسم معروف: قد يكون فعلًا نادرًا (المدعى عليها أحوجت…)، فلا بد من لقب أو نسب
        if not NM.match(ws[0]) and not NM.match(head) and not re.search("[/:]", m.group(2)) and not any(SUR.match(x) or x in ("بن", "بنت") for x in ws[1:4]):
            return m.group(0)
        k = max(1, _grab(ws, 6))
        if k == 1 and (common(ws[0]) and not NM.match(ws[0])):
            return m.group(0)
        n += 1
        return m.group(1) + m.group(2) + "(...)" + (" " + " ".join(ws[k:]) if ws[k:] else "")

    def byid(m):
        nonlocal n
        ws = m.group(1).split()
        k = _grab(ws[::-1], 6)
        if k < 2:
            return m.group(0)
        n += 1
        return (" ".join(ws[:-k]) + " " if ws[:-k] else "") + "(...)" + m.group(2)

    def chain(m):
        nonlocal n
        near = t2[max(0, m.start() - 45):m.end() + 30]
        if HADITH.search(near) or SCHOLAR.search(m.group(0)):
            return m.group(0)
        if common(m.group(1)) and not NM.match(m.group(1)):
            return m.group(0)
        tail = m.group(3).split()
        k = _grab(tail, 2)
        n += 1
        return "(...)" + (" " + " ".join(tail[k:]) if tail[k:] else "")
    t, n = P.nums(untail(unsign(t)))
    t2 = P.IDN.sub(r"\1(...)", t)
    t2 = CHAIN.sub(chain, t2)
    # ما لم يُحجب بعد صفة لا يستهلك ما يليها: «وكيلة عن المدعى عليه فلان»
    out, pos, at = [], 0, 0
    while m := ROLE.search(t2, at):
        x = role(m)
        if x == m.group(0):
            at = m.end(2)
        else:
            out += [t2[pos:m.start()], x]
            pos = at = m.end()
    t2 = "".join(out) + t2[pos:]
    t2 = IDM.sub(byid, t2)
    t2, k2 = pairs(t2)
    t2, k3 = surnames(t2)
    t2, k4 = firms(t2)
    n += k2 + k3 + k4
    return unsign(re.sub(r"\(\.\.\.\)(?:[\s،]*\(\.\.\.\))+", "(...)", t2)), n


# ---------- أقسام الحكم ----------
SEC = re.compile(r"^[\s(\[]*(الوقائع|وقائع الدعوى|الأسباب|الاسباب|أسباب الحكم|نص الحكم|منطوق الحكم|المنطوق|الحكم|لذلك|لهذه الأسباب|لذا)[\s)\]:.،]*$", re.M)
# «الوقائع:» وما بعدها على السطر نفسه
SEC = re.compile(SEC.pattern + r"|^[\s(\[]*(الوقائع|الأسباب|الاسباب|أسباب الحكم|منطوق الحكم|نص الحكم)[\s)\]]*:(?=[^\n]*\S)", re.M)
KIND = {"الوقائع": "f", "وقائع الدعوى": "f", "الأسباب": "s", "الاسباب": "s", "أسباب الحكم": "s"}


def sections(t):
    """[(f|s|j|h, بداية، نهاية)]: الديباجة والوقائع والأسباب والمنطوق، بمواضعها في النص."""
    ms = list(SEC.finditer(t))
    out, last = [], 0
    kind = "h"
    for m in ms:
        k = KIND.get(m.group(1) or m.group(2), "j")
        if k == kind:
            continue
        if t[last:m.start()].strip():
            out.append((kind, last, m.start()))
        kind, last = k, m.end()
    if t[last:].strip():
        out.append((kind, last, len(t)))
    return out


def ruling(t):
    s = [x for x in sections(t) if x[0] == "j"]
    if s:
        return t[s[-1][1]:].strip()
    i = max(t.rfind(x) for x in ("حكمت الدائرة", "حكمت المحكمة", "قررت الدائرة", "قررت المحكمة"))
    return t[i:].strip() if i > len(t) * .4 else ""


def reasons(t):
    s = [x for x in sections(t) if x[0] == "s"]
    if s:
        return s[0][1], len(t)
    i = max(t.rfind(x) for x in ("قفل باب المرافعة", "فبناء على ما تقدم", "فبناءً على ما تقدم", "وبناء على ما تقدم", "وحيث إن المدعي"))
    return (i, len(t)) if i > 0 else (len(t), len(t))


def _n(s):
    return re.sub(" +", " ", re.sub(r"[^ء-ي ]", " ", re.sub("[أإآ]", "ا", re.sub("[\u064B-\u0652\u0640]", "", s)).replace("ة", "ه").replace("ى", "ي")))


def _op(t):
    """المنطوق لقراءة النتيجة: كما في ruling، وإلا فآخر صيغة حكم في نص بلا تشكيل."""
    o = ruling(t)
    if o:
        return o
    u = re.sub("[\u064B-\u0652\u0640]", "", t)
    i = max(max((m.start() for m in re.finditer(r"حكمت الدائرة|حكمت المحكمة|تقرر الدائرة|فقررت الدائرة|قررت الدائرة|نص الحكم|منطوق الحكم|\n\(الأحكام\)|\nحكم:", u)), default=-1), -1)
    return u[i:].strip() if i > len(u) * .3 else ""


def outcome(t):
    """نتيجة الحكم الابتدائي من منطوقه، أو فراغ إذا لم تُقرأ بيقين."""
    op = re.sub(r"(الدائرة|المحكمة)(?=ب)", r"\1 ", re.sub("[\u064B-\u0652\u0640]", "", _op(t)[:450]))[:400]
    n0 = _n(op)
    if re.search(r"(?:اثبات|ثبوت|امضاء|تصديق) (?:هذا )?(?:ال)?صلح", n0[:110]):
        return "صلح"  # ولو تلاه الإلزام بما اصطلحا عليه
    if re.search(r"(?:الدايره|الدائره|المحكمه)[^ء-ي]*(?:\S+ ){0,2}ب?فسخ ", n0[:120]) and "الزام" not in n0 and "رفض" not in n0:
        return "فسخ عقد"
    o = P.outcome({"op": op})
    if o in ("رفض", "عدم قبول أو سماع أو اختصاص") and re.search(r"(?<![ء-ي])و?ثانيا", _n(op)):
        return "منطوق جمع أكثر من نتيجة"  # رفض طلب، ثم قضاء في غيره
    if not o:
        n = _n(op)
        o = ("انقضاء الدعوى" if re.search(r"(?<![ء-ي])ب?(?:انقضاء|انتهاء) (?:هذه )?(?:ال)?(?:دعوي|خصومه)", n) else "رفض" if re.search("صرف(?:ت الداير?ئ?ره)? (?:ال)?نظر عن", n[:140]) or re.match(r"(?:\S+ ){0,6}ب?رد (?:هذه )?(?:ال)?دعوي", n)
             else "صلح" if re.search("(?<![ء-ي])[وب]?الصلح|(?<![ء-ي])ب?صلح (?:ال)?(?:اطراف|طرفين)|(?<![ء-ي])تصالح", n[:250]) else "فسخ عقد" if re.search(r"(?<![ء-ي])ب?فسخ", n[:120])
             else "افتتاح إجراء إفلاس" if re.search(r"(?<![ء-ي])ب?افتتاح (?:ال)?اجراء", n[:120]) else "إثبات حالة أو حق" if re.search(r"(?:الدايره|الدائره|المحكمه|تقدم) (?:\S+ )?(?:ب ?)?(?:اثبات|ثبوت)", n[:120]) else "")
        if not o and re.search(r"(?:ال)?(?:اعتراض|استيناف|استئناف)", n[:90]):
            o = appeal_outcome(t)  # الحكم المنشور قرار في اعتراض
    return o or ""


def appeal_outcome(t):
    """نتيجة الاستئناف من منطوقه. ونص الاستئناف المنشور قد يكون قرارًا لاحقًا (التماس، تفسير، طلب عاجل) لا يدل على مصير الحكم، فيُسمى باسمه."""
    o = _n(_op(t)[:700])
    if not o or re.search(r"بطلان حكم التحكيم|حكم المحكم|(?<![ء-ي])محكما(?![ء-ي])|ايداع حكم التحكيم", o[:250]):
        return ""
    h = o[:260]
    can = re.search(r"(?<![ء-ي])[وب]{0,2}(?:الغاء|نقض)(?: (?:ال)?(?:حكم|قرار|ما))", o)
    yes = re.search(r"(?<![ء-ي])و?ب?(?:تاييد|المصادقه علي)", o)
    mod = re.search(r"(?<![ء-ي])(?:مع (?:ال)?|و)تعديل(?!ات)", o)
    pet = re.search(r"(?<![ء-ي])[بل]?(?:ال)?(?:التماس|التماسات|لتماس)(?![ء-ي])|اعاده النظر", h)
    # قرار في طلب لاحق لا في الاستئناف نفسه: تفسير أو تصحيح أو التماس إعادة نظر
    if re.search(r"(?:طلب|بشان|دعوي) (?:ال)?(?:تفسير|تصحيح)|تصحيح (?:ال)?(?:خطا|رقم|منطوق|حكم|اسم)|تفسير (?:ال)?(?:حكم|منطوق)", h[:170]):
        return "قرار في طلب تفسير أو تصحيح"
    ad = re.search(r"عدول|(?:الغاء|نقض) (?:ال)?(?:حكم|قرار)(?: الصادر من| الصادر عن)? (?:هذه|دايره الاستيناف|دائره الاستئناف)|(?:الغاء|نقض) حكمها", h)
    if ad and not re.search("(?<![ء-ي])(?:و?القاضي|المتضمن|و?المنتهي|[وب]*تاييد|[وب]*الغاء (?:ال)?حكم|[وب]*نقض)", h[:ad.start()]):
        return "عدول محكمة الاستئناف عن حكمها السابق"  # قبول التماس غالبًا، وما قضت به بعده يُقرأ في منطوقه
    if re.search(r"تاييد قرار", h) and re.search(r"عاجل|مستعجل|ايقاف|وقف", o):
        return "قرار في طلب عاجل"
    if pet and not (can and not yes) and re.search(r"عدم (?:ال)?(?:قبول|جواز|سماع)|رفض|رد ", h) and not (yes or can):
        return "عدم قبول التماس إعادة النظر أو رفضه"
    if can and yes and yes.start() < can.start() and re.search("القاضي|المتضمن|المنتهي|ونصه|نصه", o[yes.end():can.start()]):
        can = None
    if can and yes and can.start() < yes.start() and re.search(r"(?:المتضمن|القاضي|المنتهي)(?: \S+){0,3} *$", o[:yes.start()]):
        yes = None  # التأييد من نص الحكم أو القرار الملغى
    if can and not yes:
        u = re.split(r"(?<![ء-ي])(?:والحكم|والقضاء|وحكمت|ثانيا|القاضي|المتضمن|المنتهي|والمنتهي)(?![ء-ي])", o[can.start():])[0]
        return "إلغاء جزئي" if re.search(r"فيما (?:يتعلق|يخص|يختص|تعلق)|(?:ال)?فقر[هات]+ |جزييا|(?:في )?(?:شقه|الشق) ", u) else _full(renewed(t)[0])
    if mod and (not can or yes and yes.start() < mod.start() < can.start()):
        return "تأييد الحكم مع تعديله" if yes else "تعديل الحكم"
    if can and yes:
        return "إلغاء جزئي وتأييد"
    if yes:
        return "تأييد الحكم"
    if re.search(r"رفض (?:طلب )?(?:ال)?(?:استيناف|استئناف|اعتراض)", h):
        return "رفض الاعتراض"
    if re.search(r"عدم (?:ال)?(?:قبول|جواز|سماع)[^ء-ي]*(?:\S+ ){0,3}(?:ال)?(?:استيناف|استئناف|اعتراض|طلب|نظرها)|سقوط (?:ال)?(?:حق|استيناف|اعتراض)", h):
        return "عدم قبول الاعتراض أو عدم نظره"
    return ""


# ---------- المنطوق الجديد بعد إلغاء الحكم ----------
def _nmap(s):
    """كما في _n، ومعه موضع كل حرف في الأصل."""
    o, at = [], []
    for i, c in enumerate(s):
        if "\u064B" <= c <= "\u0652" or c == "\u0640":
            continue
        c = {"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي"}.get(c, c)
        c = c if "ء" <= c <= "ي" else " "
        if c == " " and o and o[-1] == " ":
            continue
        o.append(c)
        at.append(i)
    return "".join(o), at


_B, _Z = "(?<![ء-ي])", "(?![ء-ي])"
_ORD = ["اولا", "ثانيا", "ثالثا", "رابعا", "خامسا", "سادسا"]
_CAN = re.compile(_B + r"[وب]{0,2}(?:الغاء|نقض)(?: (?:ال)?(?:حكم|قرار|ما))")
_ANEW = re.compile(_B + r"و?(?:ال)?(?:حكم|قضاء|فصل|حكمت|قضت|تصدي)(?: \S+){0,3}? (?:مجددا?|من جديد)" + _Z + "|" + _B + r"و?مجددا" + _Z)
_BACK = re.compile(_B + r"و?ب?(?:اعاده|احاله|اعادتها|احالتها)(?: \S+){0,3}? (?:الي|لل?دائره|لل?محكمه|اليها|لها|لذات|لمحكمه|لدائره|للنظر|للفصل)|" + _B + r"و?ب?(?:اعاده|احاله) (?:ملف |اوراق )?(?:هذه )?(?:ال)?(?:قضيه|دعوي|معامله)")
_DIR = re.compile(_B + r"(?:و(?:ال)?(?:حكم|قضاء)(?: غيابيا)? ب ?|وحكمت |وب?)(?=(?:ال)?(?:الزام|رفض (?:هذه )?(?:ال)?دعوي|عدم (?:قبول|اختصاص|الاختصاص|جواز|سماع)|صرف النظر|اثبات|انقضاء|فسخ|رد (?:هذه )?(?:ال)?دعوي))")
_NEW = [(k, re.compile(v)) for k, v in (
    ("الإلزام", _B + r"[وب]{0,2}(?:ال)?الزام(?:ه|ها|هم|هما)?" + _Z + "|" + _B + "ب?ان ي?ت?دفع"),
    ("إثبات الصلح", _B + r"[وب]{0,2}(?:اثبات|ثبوت|انفاذ|تصديق|امضاء|اعتماد) (?:هذا )?(?:ال)?(?:صلح|تصالح|اتفاق)"),
    ("عدم الاختصاص", _B + r"[وب]{0,2}عدم (?:ال)?(?:اختصاص|ولايه)"),
    ("عدم جواز نظر الدعوى", _B + r"[وب]{0,2}عدم (?:ال)?(?:جواز|سماع)"),
    ("عدم قبول الدعوى", _B + r"[وب]{0,2}(?:عدم (?:ال)?قبول|رد (?:هذه )?(?:ال)?دعوي شكلا)"),
    ("رفض الدعوى", _B + r"[وب]{0,2}(?:رفض|رد|صرف (?:ال)?نظر عن) (?:هذه |كامل |جميع |ما |كافه )?(?:ال)?(?:دعوي|دعاوي|طلب|طلبات|مطالبه)|" + _B + "[وب]{0,2}(?:رفضها|ردها)" + _Z),
    ("انقضاء الدعوى", _B + r"[وب]{0,2}(?:انقضاء|انتهاء|ترك|سقوط) (?:هذه )?(?:ال)?(?:دعوي|خصومه)"),
    ("فسخ العقد", _B + r"[وب]{0,2}(?:فسخ|بطلان)"),
    ("إثبات حق", _B + r"[وب]{0,2}(?:اثبات|ثبوت|استحقاق|احقيه)"))]


def renewed(t):
    """(النتيجة الجديدة، المنطوق الجديد بنصه) في حكم استئناف ألغى الحكم. و"إعادة" إذا أُعيدت القضية إلى الدائرة، وفراغ إذا لم يُقرأ بيقين."""
    raw = _op(t)[:4000]
    o, at = _nmap(raw)
    c = _CAN.search(o)
    if not c:
        return "", ""
    a, st = _ANEW.search(o, c.end()), None
    if a:
        st = a.start()
    else:  # أولًا: إلغاء الحكم.. ثانيًا: (الجديد). وقد يحكي منطوقُ الإلغاء الحكمَ الملغى بأولًا وثانيًا، فالجديد آخرها
        k = [i for i, w in enumerate(_ORD) if re.search(_B + w + _Z + r"(?: \S+){0,3} ?$", o[:c.start() + 1])]
        inner = re.search(_B + "اولا" + _Z, o[c.end():])
        n = k[-1] + 1 if k else 1
        for w in _ORD[n:n + (1 if inner else 2)]:
            v = [m.start() for m in re.finditer(_B + w + _Z, o) if m.start() > c.end()]
            if v:
                st = v[-1 if inner else 0]
                break
    if st is None:
        b, d = _BACK.search(o, c.end()), list(_DIR.finditer(o, c.end()))
        q = re.search(_B + r"و?(?:المتضمن|القاضي|المنتهي)", o[c.end():])
        if b:
            return "إعادة", raw[at[b.start()]:]
        if d and not (q and len(d) == 1 and d[0].start() - c.end() - q.end() < 4):
            st = d[-1 if q else 0].start()
    if st is None:
        return "", ""
    rest = o[st:]
    h = sorted((m.start(), k) for k, rx in _NEW for m in [rx.search(rest)] if m)
    b = _BACK.search(rest[:160])
    if b and (not h or b.start() < h[0][0]):
        return "إعادة", raw[at[st]:]
    if not h or h[0][0] > 260 or "التماس" in rest[:140]:
        return "", raw[at[st]:]
    first, ks = h[0][1], [k for _, k in h]
    if first in ("فسخ العقد", "إثبات حق") and "الإلزام" in ks:
        first = "الإلزام"
    if first in ("رفض الدعوى", "عدم قبول الدعوى", "عدم الاختصاص", "عدم جواز نظر الدعوى") and re.search(_B + "(?:ثانيا|ثالثا)" + _Z + r"(?: \S+){0,3} (?:ب?ال)?الزام|" + _B + "وب?الزام", rest[h[0][0]:]):
        first = "أكثر من نتيجة"
    return first, raw[at[st]:]


def anew(r):
    """المنطوق الجديد بنصه للعرض، بلا رقم الفقرة ولا خاتمة الحكم. فراغ إذا لم يُلغَ الحكم أو لم يُقرأ."""
    if not r.get("a") or not r["a"]["r"].startswith("إلغاء الحكم"):
        return ""
    s = re.sub(r"^\s*(?:ثاني|ثالث|رابع|خامس|سادس)[ء-ي\u064B-\u0652]*\s*[:/\-–،.؛]*\s*", "", renewed(r["a"]["t"])[1].replace("\u0640", ""))
    return cut(re.split(r"[،,.؛:]?\s*(?:و?ذلك )?(?:لما هو|لما ورد|للأسباب|و ?(?:الله|ﷲ) (?:ولي|الموفق|أعلم)|وب ?(?:الله|ﷲ) التوفيق|وصل[ىي] )", s)[0], 330)


# حالة الحكم كما تُعرض للقارئ: لا يُقال «نهائي» ولا «نافذ»، فالموقع لا يعلم إلا ما نشرته البوابة
def _full(k):
    return "إلغاء الحكم" + {"": "", "إعادة": " وإعادة القضية إلى الدائرة", "إثبات الصلح": " وإثبات الصلح", "أكثر من نتيجة": " والحكم مجددًا بأكثر من نتيجة"}.get(k, f" والحكم مجددًا ب{k}")


# c: أُلغي وقضت محكمة الاستئناف من جديد بما هو من جنسه (إلزام بعد إلزام، ولو اختلف المبلغ)، فلا يُقال إن الدعوى خسرت
FATE = {"إلغاء الحكم": ("x", "أُلغي في الاستئناف"), **{_full(k): ("c" if k in ("الإلزام", "إثبات الصلح") else "x", v) for k, v in {
        "الإلزام": "أُلغي وحُكم مجددًا بالإلزام", "رفض الدعوى": "أُلغي وحُكم مجددًا برفض الدعوى", "عدم قبول الدعوى": "أُلغي وحُكم مجددًا بعدم قبول الدعوى",
        "عدم الاختصاص": "أُلغي وحُكم مجددًا بعدم الاختصاص", "عدم جواز نظر الدعوى": "أُلغي وحُكم مجددًا بعدم جواز نظر الدعوى", "انقضاء الدعوى": "أُلغي وحُكم مجددًا بانقضاء الدعوى",
        "فسخ العقد": "أُلغي وحُكم مجددًا بفسخ العقد", "إثبات حق": "أُلغي وحُكم مجددًا بإثبات حق", "أكثر من نتيجة": "أُلغي وحُكم مجددًا بأكثر من نتيجة",
        "إثبات الصلح": "أُلغي وأُثبت صلح الطرفين", "إعادة": "أُلغي وأُعيدت القضية إلى الدائرة"}.items()}, "إلغاء جزئي وتأييد": ("p", "أُلغي بعضه في الاستئناف"), "إلغاء جزئي": ("p", "أُلغي بعضه في الاستئناف"), "تأييد الحكم مع تعديله": ("p", "عُدّل في الاستئناف"),
        "تعديل الحكم": ("p", "عُدّل في الاستئناف"), "تأييد الحكم": ("k", "أُيّد في الاستئناف"), "عدم قبول الاعتراض أو عدم نظره": ("n", "لم يُقبل الاستئناف"),
        "رفض الاعتراض": ("n", "رُفض الاستئناف"), "عدم قبول التماس إعادة النظر أو رفضه": ("q", "طُلب إعادة النظر فيه ولم يُقبل الطلب"),
        "عدول محكمة الاستئناف عن حكمها السابق": ("q", "عدلت محكمة الاستئناف عن حكمها السابق فيه")}


def fate(r):
    """(الرمز، العبارة) لحالة الحكم في الاستئناف: x أُلغي، c أُلغي وحُكم من جديد بجنسه، p أُلغي بعضه أو عُدل، k أُيد، n لم يُقبل، q صدر فيه ما لا يُقرأ منه مصيره، - لا نعلم باستئناف. وفراغ لأحكام الاستئناف والعليا نفسها."""
    if r.get("a"):
        c, v = FATE.get(r["a"]["r"], ("q", "صدر فيه حكم استئناف، فراجع منطوقه"))
        return ("x" if c == "c" and v.endswith("بالإلزام") and r.get("r") != "إلزام" else c), v
    return ("", "") if re.search("استئناف|العليا", r["o"]) else ("-", "لا نعلم باستئناف")


def cut(s, size):
    s = re.sub(r"\s+", " ", s).strip(" ،,.؛:")
    if len(s) <= size:
        return s
    e = max(s.rfind(c, int(size * .6), size) for c in ("،", ". ", "؛"))
    return s[:e if e > 0 else s.rfind(" ", 0, size)].rstrip(" ،,.؛") + "…"


# لاختيار سبب التغيير من أسباب الاستئناف: مواضع قطع الجمل، وقول المحكمة في الحكم المستأنف، والاستدراك، والسرد الذي لا يبيّن سببًا، والخاتمة
_SPL = re.compile(r"(?:(?<=[،,؛;.:\n])|(?<=\s))\s*(?=(?:إلا أن|غير أن|بيد أن|و?لكن |فإن ما |ما انتهت إليه|(?:و|ف)?(?:حيث|بما أن|بما ان|لما كان|لما |لأن|بالاطلاع|بالرجوع|بالنظر|بتأمل|بمطالعة|من ثم|هذه الدائرة|دائرة الاستئناف|لئن|إذ )|(?:و|ف)(?:عليه|الدائرة|أما|لا ينال|قد استبان|إن )|أما |وبذلك|وهو ما|لذا|لذلك|الأمر الذي|مما ))")
_HOT = re.compile(r"محل نظر|أخطأ|جانب\S* الصواب|غير (?:صحيح|سديد)|في غير محله|لا (?:تتفق|تتوافق|توافق|تقر|ترى) \S*(?: مع)? ?(?:ما|الدائرة)|خلاف[اًا]* (?:ل?ما|لما) (?:انتهت|انتهى|قررت|قرره|ذهبت|توصلت)|و?ليس كما|عدم (?:صحة|سلامة) ما (?:انتهى|انتهت|ذهبت)")
_TURN = re.compile(r"^\s*(?:إلا أن|غير أن|بيد أن|و?لكن )")
_COLD = re.compile(r"[تي]هدف من|[تي]رمي من|[تي]طلب|[تي]طالب|طلب المدعي|حصر\S* (?:دعوا|طلب|مطالب)|تقدم\S* (?:وكيل|باعتراض|بلائحة)|شكلا|شكل[اً]+|(?:المدة|المهلة|الأجل|الاجل|الأمد) ?(?:النظامي|المحدد|المقرر)|أصدرت|(?:حكمها|والمنتهي|المتضمن)|أقام\S* (?:هذه )?الدعوى|دراسة (?:دائرة|أوراق)|(?:الاطلاع|اطلعت|اطلاع) .{0,25}(?:أوراق|ملف|كامل|القضية)|لا ينال من|لائحة")
_END = re.compile(r"(?:تنتهي|تقضي|تنهي|ينتهي|تخلص|يتعين|تعين|انتهت|تتجه|مضت|رأت|ترى)\S*(?: \S+){0,6} (?:منطوق|أدناه|إلغاء|الغاء|بإلغاء|نقض|بنقض|رفض|بعدم|عدم)|وبه تقضي|لمنطوقها|بالمنطوق|حكمها (?:أدناه|الآتي)|انتهاء الخصومة")
_CAUSE = re.compile(r"لعدم|لأن|لكون|ذلك أن|إذ |حيث|بما أن|لما|لثبوت|لانتفاء|لسبق|بسبب")
_PLEA = re.compile(r"موكل(?:ي|نا|تي|تنا)(?![ء-ي])|فضيلتكم|أصحاب الفضيلة")


def why(r, size=430):
    """ما بيّنت به محكمة الاستئناف سبب تغيير الحكم، بنصه: قولها في الحكم نفسه، وإلا استدراكها، وإلا ما قبل خاتمة أسبابها. وفراغ إذا لم يوجد، فلا يُنقل سرد الدعوى مكانه."""
    f = fate(r)[0]
    if f not in ("x", "c", "p"):
        return ""
    t = r["a"]["t"]
    s = [t[a:b] for k, a, b in sections(t) if k == "s"]
    if not s:
        return ""
    s = s[-1].replace("\u0640", "").strip()
    # في الحكم المؤيَّد مع تعديل: يبدأ بما خالفت فيه محكمة الاستئناف الحكم، لا بما وافقته فيه
    d = re.search(r"محل نظر|غير أن|إلا أن|فيما عدا|ما عدا|باستثناء|تعديل|يتعين إلغاء|عدم صحة", s) if f == "p" else None
    if d and len(s) - d.start() > 80:
        a = max(s.rfind(c, 0, d.start()) for c in ("؛", ". ", "\n", "، و"))
        s = s[a + 1 if 0 <= a and d.start() - a < 260 else max(0, s.rfind(" ", 0, max(1, d.start() - 160))):].lstrip(" ،")
        return cut(s, size)
    s, cs, last = re.sub(r"\s+", " ", s), [], 0
    for m in _SPL.finditer(s):
        if m.end() - last >= 30:
            cs.append((last, m.end()))
            last = m.end()
    cs.append((last, len(s)))
    plea = lambda a, b: _PLEA.search(s, max(0, a - 80), b)
    out = lambda a: cut(re.sub(r"^(?:و|ف)?(?:أما )?(?:(?:من )?حيث|في|عن|(?:فيما|ما) يتعلق ب) ?(?:ال)?موضوع\S*[،:\s]*", "", s[a:].lstrip(" ،,.؛:")), size)
    for a, b in cs:
        m = _HOT.search(s, a, b)
        if m and re.search("الدائرة|حكم", s[a:b]) and not plea(a, b) and not re.search("ولا ينال|دفع|ذكر|[تي]دعي", s[max(a, m.start() - 60):m.start()]) and (len(s) - b > 40 or m.start() - a > 60):
            return out(a)
    e = [m.start() for m in _END.finditer(s)]
    z = e[-1] if e else len(s)
    for a, b in reversed(cs):
        if z - 900 < a < z and _TURN.search(s[a:b]) and not plea(a, b) and not _COLD.search(s, a, b) and re.search("الدائرة|المدعي|المدعى|ثابت|تبين", s[a:b]):
            return out(a)
    st = None
    for a, b in reversed([x for x in cs if x[0] < z]):
        if z - a > size or plea(a, min(b, z)) or _COLD.search(s, a, min(b, z)):
            break
        st = a
    if st is None or z - st < 110 or re.search("[تي]لتفت عن", s[st:z]) or not _CAUSE.search(s, st, z) or re.match(r"[و ف]*(?:لذلك|لجميع|(?:بناءً?|تأسيس\S+) على (?:ذلك|ما)|لما تقدم)", s[st:]) and z - st < 260:
        return ""
    return out(st)


# ---------- المواد المستند إليها ----------
_L = None


def lawtable():
    """[(اسم النظام، ملفه، أعلى مادة، أول تاريخ مقبول، كلمات مستبعدة، المرسوم)] مرتبة بالأطول."""
    global _L
    if _L is not None:
        return _L
    cfg = json.loads((ROOT / "content/precedents/laws.json").read_text(encoding="utf-8"))
    out = {k: (k, v["slugs"][0], v["max"], v.get("minDate", ""), tuple(v.get("not", ())), v.get("decree")) for k, v in cfg.items() if k != "_"}
    for f in sorted((ROOT / "content/laws").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        m = d["law"][0] if isinstance(d["law"], list) else d["law"]
        name = re.sub(r"\s*\(.*?\)\s*", " ", (m.get("titleAr") or "").replace("_", " ")).strip()
        g = re.fullmatch(r"مرسوم ملكي رقم\s*(م/\d+)\s*بتاريخ\s*(\d+)\s*/\s*(\d+)\s*/\s*(1[34]\d\d)", (m.get("boeDecree") or "").strip())
        if not name.startswith("نظام ") or name in out or not g or re.search("ملغ|لاغ", m.get("boeStatus") or "") or re.search(r"\d", name) or len(name.split()) < 2:
            continue
        mx = max([a["articleNumber"] for a in d["getArticles"] if isinstance(a.get("articleNumber"), int)] or [0])
        out[name] = (name, m["slug"], mx, f"{g[4]}-{int(g[3]):02d}-{int(g[2]):02d}", (), g[1])
    _L = sorted(out.values(), key=lambda x: -len(x[0]))
    return _L


CITE = re.compile(r"(?:الماد[ةهّ]+|المواد|المادتين|المادتان|للماد[ةه]|بالماد[ةه]|للمادتين|بالمادتين|المادَّة)\s*(?:رقم\s*)?([^.؛:\n]{1,70}?)\s*من\s*(النظام (?:ذاته|نفسه|المذكور|ذات[هه])|ذات النظام|نظام (?:ذاته|نفسه)|(?:ال)?نظام [^\s،,.؛:()]+(?: [^\s،,.؛:()]+){0,7})")


def cites(t, a, date, part):
    out, last = {}, None
    for m in CITE.finditer(t, a):
        grp, tgt = m.group(1), re.sub(r"^النظام ", "نظام ", m.group(2))
        how = "x"
        if re.match(r"نظام (?:ذاته|نفسه|المذكور|ذات)|ذات النظام", tgt):
            if not last:
                continue
            law, how = last, "r"
        else:
            law = next((L for L in lawtable() if tgt == L[0] or tgt.startswith(L[0] + " ")), None)
            if law and set(tgt[len(law[0]):].split()[:1]) & set(law[4]):
                law = None
            last = law
        if not law or re.search(r"\sمن\s|اللائح", f" {grp} ") or (law[3] and date < law[3]):
            continue
        if law[5] and how == "x":
            after = t[m.end():m.end() + 90].translate(P.AR)
            dm = re.search(r"م\s*/\s*(\d+)", after)
            if dm and "م/" + dm.group(1) != law[5] and not re.search("المعدل|تعديل", after[:dm.start()]):
                last = None
                continue
        g = re.sub(r"(\d+)\s*/\s*(\d+)", lambda x: P._slash(int(x.group(1)), int(x.group(2))), grp.translate(P.AR))
        if re.search(r"فقر[ةه]", grp):
            continue
        nums = [int(x) for x in re.findall(r"\d+", g)]
        if not nums:
            o = P.ordinal(grp)
            nums = [o] if o else []
        for n in nums:
            if 1 <= n <= law[2] and (law[1], n) not in out:
                b = max(t.rfind(c, 0, m.start()) for c in ("،", ". ", "؛", ":", "\n"))
                b = b + 1 if m.start() - b < 160 else max(0, t.rfind(" ", 0, max(1, m.start() - 110)))
                e = min(len(t), m.end() + 190)
                if e < len(t):
                    e = max(m.end(), t.rfind(" ", m.end(), e))
                nl = t.find("\n", m.end(), e)
                out[(law[1], n)] = [law[1], n, how, part, b, nl if nl > 0 else e]
    return list(out.values())


# ---------- مواد اللوائح التنفيذية ----------
_REGS = None


def regs():
    """اللوائح التي تُربط موادها بالأحكام (content/regs-cited.json): [(الاسم، ملفها، أعلى مادة، أول تاريخ، صيغة اسمها، نظامها)]."""
    global _REGS
    if _REGS is None:
        d = json.loads((ROOT / "content/regs-cited.json").read_text(encoding="utf-8"))
        _REGS = [(k, v["slug"], v["max"], v["minDate"], re.compile(v["re"]), v.get("law")) for k, v in d.items() if k != "_"]
    return _REGS


# «المادة (90) من اللائحة …»: لا يُقبل بين الرقم و«من» ذكر مادة أخرى ولا إحالة أخرى
RCITE = re.compile(r"(?:الماد[ةه]ّ?|المواد|المادتين|المادتان|للماد[ةه]|بالماد[ةه]|للمادتين|بالمادتين|والماد[ةه]|المادَّة)\s*(?:رقم\s*)?((?:(?!\sمن\s|الماد)[^.؛:\n]){1,70}?)\s*من\s+(?=((?:ال)?(?:لائح[ةه]|لوائح|لائحته|لوائحه)(?![ء-ي])[^\n؛:]{0,75}|(?:ذات|نفس) اللائح[ةه]))")
SAME = re.compile(r"(?:ذات|نفس) اللائح[ةه]|اللائح[ةه](?: التنفيذي[ةه])? (?:ذاتها|نفسها|المذكور[ةه]|المشار|آنف[ةه]|السالف[ةه]|سالف[ةه])")
OWN = re.compile(r"لائحته|لوائحه|(?:ال)?لائح[ةه](?: التنفيذي[ةه])? (?:لذات|لنفس|ذات|للنظام|النظام(?! ال?[ء-ي]+ي[ةه]?))")
NAMED_LAW = re.compile(r"نظام(?: [ء-ي]+){1,3}")


def regcites(t, a, date, part):
    """مواد اللوائح التي ذكرتها المحكمة: باسمها، أو بإحالة إلى لائحة أو نظام سُمّي قبلها مباشرة. وما لم تُعرف لائحته يُترك."""
    out = {}
    if "لائح" not in t and "لوائح" not in t:
        return []
    for m in RCITE.finditer(t, a):
        grp, tgt = m.group(1), m.group(2)
        reg, how = next((R for R in regs() if R[4].match(tgt)), None), "x"
        if not reg:
            how = "r"
            near = t[max(a, m.start() - 900):m.start()]
            if SAME.match(tgt):  # آخر لائحة سُميت قبلها
                hits = [(x.start(), R) for R in regs() for x in R[4].finditer(near)]
                other = [x.start() for x in re.finditer(r"لائح[ةه] (?:التنفيذي[ةه] )?(?:ل|نظام)|لوائح", near)]
                if hits and max(h[0] for h in hits) >= max(other, default=-1):
                    reg = max(hits, key=lambda h: h[0])[1]
            elif OWN.match(tgt):  # «لائحته التنفيذية» بعد تسمية النظام
                laws = [re.sub("ه(?= |$)", "ة", x.group(0)) for x in NAMED_LAW.finditer(t[max(a, m.start() - 400):m.start()])]
                reg = next((R for R in regs() if laws and R[5] and laws[-1].startswith(R[5])), None)
        if not reg or date < reg[3] or re.search(r"فقر[ةه]", grp):
            continue
        g = re.sub(r"(\d+)\s*/\s*(\d+)", lambda x: P._slash(int(x.group(1)), int(x.group(2))), grp.translate(P.AR))
        nums = [int(x) for x in re.findall(r"\d+", g)]
        if not nums:
            o = P.ordinal(grp)
            nums = [o] if o else []
        for n in nums:
            if 1 <= n <= reg[2] and (reg[1], n) not in out:
                out[(reg[1], n)] = [reg[1], n, how, part, *span(t, m)]
    return list(out.values())


def span(t, m):
    """موضع المقتطف حول الاستناد: من أول الجملة إلى ما بعده بنحو 190 حرفًا في الفقرة نفسها."""
    b = max(t.rfind(c, 0, m.start()) for c in ("،", ". ", "؛", ":", "\n"))
    b = b + 1 if m.start() - b < 160 else max(0, t.rfind(" ", 0, max(1, m.start() - 110)))
    e = min(len(t), m.end() + 190)
    if e < len(t):
        e = max(m.end(), t.rfind(" ", m.end(), e))
    nl = t.find("\n", m.end(), e)
    return [b, nl if nl > 0 else e]


# كلام الخصم المنقول في الأسباب (موكلتي، ندفع، فضيلتكم): لا يُعرض كأنه قول المحكمة. والحد: عبارة ينتقل بها الحكم إلى كلام المحكمة
PARTY = re.compile(r"موكل(?:ي|نا|تي|تنا)(?![ء-ي])|(?<![ء-ي])[وف]?(?:ندفع|نطلب|نلتمس|نفيد|نوضح|نتمسك|ألتمس|أدفع|أطلب|نرد على|نطعن)(?![ء-ي])|فضيلتكم|أصحاب الفضيلة|دائرتكم الموقرة|سعادتكم")
COURT = re.compile(r"الأسباب|الاسباب|اهـ|ا\.هـ|(?:ال)?(?:دائرة|محكمة)|أحيلت|رفعت الجلسة|رُفعت|وبسؤال|جرى سؤال|إعادة السؤال|سؤاله|وحيث أجاب|وأجاب|فأجاب|المدعي(?:ة)? (?:يطالب|تطالب)|(?:مبنيًا|مبنياً) على ما يلي")
INTERP = re.compile(r"مفاد|يستفاد|مؤد[ىي]|يُ?فهم|المراد (?:ب|من)|المقصود|دلت|دلالة|يتبين من|اشترط|المنظم|تفسير|بمفهوم|مفهوم المخالفة|يتضح|لا ينال|(?<![ء-ي])[وفي]*(?:ت|ي)?نطبق|انطباق|مناط|علة|شروط|أركان|لا يسوغ|لا يسلم|تطبيق|يعني|لازم ذلك|يشمل|يدخل في|يخرج")
TURN = re.compile(r"(?:عن|ناحية|حيث|في|بخصوص) (?:ال)?موضوع|نص الحكم|منطوق|(?<![ء-ي])و?أما |وفيما يتعلق|(?:ولما كان|وبما أن|وحيث إن) (?:وكيل(?:ة)? )?المدع|يهدف|تهدف")
_NX = re.compile(r"\n|(?:الماد[ةه]|للماد[ةه])\s*(?:رقم\s*)?\(?[ء-ي\d٠-٩]")
_WS = re.compile(r"[ء-ي]+")
EAST = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def talk(r, c):
    """(من كلام خصم؟، مقدار كلام المحكمة عن المادة بعد ذكرها، بصمة العبارة التالية لتمييز الصيغ المكررة)."""
    t = r["a"]["t"] if c[3] == "a" else r["t"]
    p = t.find("ماد", c[4])
    p = p if 0 <= p < c[5] else c[4]
    before, after = re.split(COURT, t[max(0, p - 300):p])[-1], re.split(COURT, t[p + 40:p + 260])[0]
    q = max(p, t.find("من ", p, p + 90))
    nx = _NX.search(t, min(len(t), q + 30), min(len(t), p + 750))
    reg = t[p:max(nx.start(), p + 60)] if nx else t[p:p + 750]
    z = TURN.search(reg, 40)
    reg = reg[:z.start()] if z else reg
    k = str(c[1])
    n = len(re.findall(rf"الماد[ةه]\s*(?:رقم\s*)?\(?\s*(?:{k}|{k.translate(EAST)})(?![\d٠-٩])", t)) if len(reg) > 200 else 1
    return (bool(PARTY.search(before) or PARTY.search(after)),
            min(max(n - 1, 0), 3) + 1.5 * min(len({x[0] for x in INTERP.finditer(reg)}), 4) + min(len(reg) / 300, 2.5),
            " ".join(_WS.findall(t[q:q + 400])[8:22]))


def allcites(r):
    """المواد المحفوظة في السجل، ومعها مواد اللوائح (تُستخرج عند البناء، فلا يُعاد كتابة المحفوظ)."""
    c = regcites(r["t"], reasons(r["t"])[0], r["d"], "f")
    if r.get("a"):
        have = {(x[0], x[1]) for x in c}
        c += [x for x in regcites(r["a"]["t"], 0, r["a"]["d"] or r["d"], "a") if (x[0], x[1]) not in have]
    r["c"] = r["c"] + c
    return widen(r)


_W = None


def widen(r):
    """يضيف ما أثبته tools/rulaws.py بأداة إصداره أو باسمه، ويحذف مادة رُبطت بنظام المكتبة والحكم إنما سمى نسخة سابقة. وr["o"] ما ذُكر بلا ربط بمادة."""
    global _W
    if _W is None:
        s = importlib.util.spec_from_file_location("rulaws", ROOT / "tools/rulaws.py")
        _W = importlib.util.module_from_spec(s)
        s.loader.exec_module(_W)
    a0 = reasons(r["t"])[0]
    q = _W.resolve([(r["t"][a0:], "f")] + ([(r["a"]["t"], "a")] if r.get("a") else []), r["d"])
    new = _W.arts_of(q)
    ok, named = {(x[0], x[1]) for x in new}, {o["doc"]["id"] for o in q if o["doc"] and o["doc"]["k"] == "L" and o["i"]}
    old = {o["now"]["id"] for o in q if o["now"] and o["i"] and (o["doc"] is None or o["doc"]["k"] != "L")}
    for o in q:  # سمى الحكم نسخة بأداتها، فلا تُنسب مواده إلى نسخة أخرى بالاسم نفسه
        if o["doc"] and o["i"]:
            old |= {e["id"] for n in o["doc"]["names"] for e in _W.index().names.get(_W.nz(n), ()) if e["k"] == "L"}
    old -= named
    c = [x for x in r["c"] if x[0] not in old or (x[0], x[1]) in ok]
    have = {(x[0], x[1]) for x in c}
    for s, n, pt, b, e in new:
        if (s, n) not in have:
            t, k = (r["t"], a0) if pt == "f" else (r["a"]["t"], 0)
            c.append([s, n, "x", pt, *_span(t, b + k, e + k)])
    r["ot"] = _W.others([o for o in q if not (o["now"] and not o["doc"] and not o["i"] and any(x[0] == o["now"]["id"] for x in c))])
    r["ol"] = [(o["doc"]["k"], o["doc"]["id"]) for o in q if o["doc"] and o["doc"]["k"] != "L"]
    return c


def _span(t, b0, e0):
    b = max(t.rfind(c, 0, b0) for c in ("،", ". ", "؛", ":", "\n"))
    b = b + 1 if b0 - b < 160 else max(0, t.rfind(" ", 0, max(1, b0 - 110)))
    e = min(len(t), e0 + 150)
    if e < len(t):
        e = max(e0, t.rfind(" ", e0, e))
    nl = t.find("\n", e0, e)
    return [b, nl if nl > 0 else e]


# موضوع النزاع: كلمات الموضوع في الوقائع والأسباب، ولا يُثبت إلا إذا غلب غيره
TOPICS = [
    ("توريد وبيع بضائع", r"توريد|(?<![ء-ي])بضاع|بضائع|فواتير|مبيعات|(?<![ء-ي])(?:ت|ي|ا)?بيع(?![ء-ي])|(?<![ء-ي])(?:ال)?(?:بيع|مبيع|شراء|ثمن)(?![ء-ي])"), ("مقاولة وإنشاء", r"مقاول|مقاولات|تنفيذ (?:ال)?(?:اعمال|مشروع)|مستخلص|تشطيب|انشاء مبني"),
    ("إيجار", r"ايجار|استيجار|تاجير|المستاجر|الموجر|الماجور"), ("شراكة وشركات", r"الشركاء|(?<![ء-ي])شراكه|عقد التاسيس|الجمعيه العامه|الحصص|تصفيه الشركه|(?<![ء-ي])مضاربه|راس المال"),
    ("نقل وشحن", r"(?<![ء-ي])(?:ال)?نقل (?:ال)?(?:بضاع|بري|بحري|جوي|مواد)|(?<![ء-ي])(?:ال)?شحن|الناقل|بوليصه الشحن"), ("تأمين", r"شركه (?:ال)?تامين|وثيقه (?:ال)?تامين|المومن له|عقد (?:ال)?تامين"),
    ("وساطة وعمولة وتسويق", r"عموله|(?<![ء-ي])(?:ال)?سعي(?![ء-ي])|وساطه|تسويق|سمسره"), ("قرض وتمويل وضمان", r"(?<![ء-ي])(?:ال)?قرض(?![ء-ي])|تمويل|(?<![ء-ي])كفاله|(?<![ء-ي])كفيل|سند لامر"),
    ("خدمات مهنية وتقنية", r"خدمات استشاريه|استشارات|تصميم (?:ال)?(?:موقع|تطبيق)|برمج|تطبيق الكتروني|اتعاب (?:ال)?محاما|تدقيق|محاسبيه"),
    ("تشغيل وصيانة وعمالة", r"تشغيل|صيانه|تاجير عماله|توفير عماله|(?<![ء-ي])اعاره|خدمات عماليه|نظافه|حراسات"), ("إفلاس", r"افتتاح اجراء|(?<![ء-ي])افلاس|اعاده التنظيم المالي|امين الافلاس|التصفيه الاداريه"),
    ("تحكيم", r"حكم التحكيم|هييه التحكيم|(?<![ء-ي])المحكم(?:ين|ون)?(?![ء-ي])|شرط التحكيم"), ("امتياز تجاري", r"امتياز تجاري|عقد (?:ال)?امتياز|الفرنشايز|مانح الامتياز"),
    ("ملكية فكرية وعلامات", r"علامه تجاريه|العلامه التجاريه|حقوق المولف|براءه اختراع"), ("منافسة وأسرار تجارية", r"منافسه غير مشروعه|عدم المنافسه|الاسرار التجاريه"),
]
_T = [(k, re.compile(p)) for k, p in TOPICS]
_nz = lambda s: re.sub("[أإآ]", "ا", re.sub("[\u064B-\u0652\u0640]", "", s)).replace("ة", "ه").replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")


def topic(t):
    t = _nz(t[:9000])
    c = sorted(((len(p.findall(t)), k) for k, p in _T), reverse=True)
    return c[0][1] if c[0][0] >= 3 and c[0][0] >= 1.5 * c[1][0] else ""


def redo(r):
    r["t"], k = mask(r["t"])
    r["m"] += k
    if r.get("a"):
        r["a"]["t"], k = mask(r["a"]["t"])
        r["m"] += k
    r["n"] = re.sub(r"\s+", " ", r["n"]).strip()
    return derive(r)


def renum(r):
    """حجب أرقام الهويات والجوالات وحدها في المحفوظ (آمن للتكرار)."""
    for x in (r, r.get("a") or {}):
        if x:
            x["t"], k = P.nums(x["t"])
            r["m"] += k
            r["_"] = r.get("_", 0) + k
    return derive(r) if r.pop("_") else r


def rename(r):
    """حجب الأسماء داخل أسماء المنشآت وفي بيان الأطراف والدائرة وحدها في المحفوظ (آمن للتكرار)."""
    for x in (r, r.get("a") or {}):
        if x:
            x["t"], k = firms(x["t"])
            r["m"] += k
            r["_"] = r.get("_", 0) + k
    if not r.pop("_"):
        return r
    was = r["r"], r["p"], (r.get("a") or {}).get("r")  # الحجب لا يغير نتيجة ولا موضوعًا، بل مواضع المواد وحدها
    derive(r)
    r["r"], r["p"] = was[:2]
    if r.get("a"):
        r["a"]["r"] = was[2]
    return r


def derive(r):
    up = len(r["t"].strip()) < 60 and bool(r.get("a")) and len(r["a"]["t"].strip()) >= 60
    if up:  # نشرت البوابة حكم الاستئناف وحده: يصير هو النص، ولا يُوصف بأنه ابتدائي
        a = r.pop("a")
        r.update(n=a["n"] or r["n"], d=a["d"] or r["d"], o=a["o"], y=a["y"], t=a["t"])
    r["r"] = "" if "العليا" in r["o"] else appeal_outcome(r["t"]) or outcome(r["t"]) if "استئناف" in r["o"] or up else outcome(r["t"])
    c = cites(r["t"], reasons(r["t"])[0], r["d"], "f")
    if r.get("a"):
        r["a"]["r"] = appeal_outcome(r["a"]["t"])
        have = {(x[0], x[1]) for x in c}
        c += [x for x in cites(r["a"]["t"], 0, r["a"]["d"] or r["d"], "a") if (x[0], x[1]) not in have]
    r["c"] = c
    r["p"] = topic(r["t"])
    return r


def convert(x):
    t, k = mask(x["t"])
    r = {"n": re.sub(r"\s+", " ", x["no"] or "").strip(), "id": x["id"], "d": x["hd"] or "", "o": re.sub(" +", " ", x["court"] or "").strip(), "y": (x["city"] or "").strip(), "t": t}
    if x.get("ap") and x["ap"].get("t"):
        a = x["ap"]
        at, k2 = mask(a["t"])
        k += k2
        r["a"] = {"n": re.sub(r"\s+", " ", a["no"] or "").strip(), "d": a["hd"] or "", "o": (a["court"] or "").strip(), "y": (a["city"] or "").strip(), "t": at}
    r["m"] = k
    return derive(r)


# ---------- الملفات ----------
def shard(r):
    return (r["d"][:7] or "0000") if r["d"][:4] >= "1441" else (r["d"][:4] or "0000")


def load():
    for f in sorted(DIR.glob("*.json.xz")):
        yield from json.loads(lzma.decompress(f.read_bytes()))


def save(recs):
    DIR.mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    for r in recs:
        by[shard(r)].append(r)
    for f in DIR.glob("*.json.xz"):
        if f.name[:-8] not in by:
            f.unlink()
    for k, v in by.items():
        v.sort(key=lambda r: (r["d"], r["n"], r["id"]))
        b = json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode()
        f = DIR / f"{k}.json.xz"
        if not f.exists() or lzma.decompress(f.read_bytes()) != b:
            f.write_bytes(lzma.compress(b, preset=9 | lzma.PRESET_EXTREME))


def read(files):
    parts = defaultdict(dict)
    for fn in files:
        if str(fn).endswith(".gz"):  # ملف واحد من المتصفح: سجل في كل سطر
            with gzip.open(fn, "rt", encoding="utf-8") as fh:
                yield from (json.loads(x) for x in fh if x.strip())
            continue
        d = json.loads(Path(fn).read_text(encoding="utf-8"))
        for p in re.findall(r"@@BEGIN@@(.*?)@@END@@", "".join(x.get("text", "") for x in d), re.S):
            if p.startswith("@P"):
                i, k, c, s = p[2:].split("|", 3)
                parts[i][int(k)] = (int(c), s)
                continue
            for line in p.split("\n"):
                if line.startswith("{"):
                    yield json.loads(line)
    for i, v in parts.items():
        c = next(iter(v.values()))[0]
        if len(v) == c:
            yield json.loads("".join(v[k][1] for k in range(c)))
        else:
            print("ناقص الأجزاء:", i)


if __name__ == "__main__":
    from multiprocessing import Pool
    a = sys.argv[1:]
    if a[:1] == ["import"]:
        have = {r["id"]: r for r in load()}
        raw = {x["id"]: x for x in read(a[1:])}
        with Pool() as pool:
            for r in pool.imap_unordered(convert, raw.values(), 50):
                have[r["id"]] = r
        save(have.values())
        print("وصل", len(raw), "والمجموع", len(have))
    elif a[:1] == ["nums"]:
        with Pool() as pool:
            save(pool.map(renum, list(load()), 200))
    elif a[:1] == ["names"]:
        with Pool() as pool:
            save(pool.map(rename, list(load()), 200))
    elif a[:1] == ["redo"]:
        with Pool() as pool:
            save(pool.map(redo, list(load()), 100))
    else:
        R = list(load())
        print(len(R), "حكمًا،", sum(len(r["t"]) + len(r.get("a", {}).get("t", "")) for r in R) // 10 ** 6, "مليون حرف")
        print(sorted(Counter(r["d"][:4] for r in R).items()))
        print("بلا مواد:", sum(not r["c"] for r in R), "النتيجة:", Counter(r["r"] for r in R).most_common(), "الاستئناف:", Counter(r["a"]["r"] for r in R if r.get("a")).most_common())
        print(Counter(c[0] for r in R for c in r["c"]).most_common(40))
        print("حجب:", sum(r["m"] for r in R), "في", sum(r["m"] > 0 for r in R))
