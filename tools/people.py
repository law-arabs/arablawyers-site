#!/usr/bin/env python3
"""حجب ما فات قواعد moj_full من أسماء الأفراد في متن الأحكام: الاسم المركب من جزأين فأكثر، والجزء الباقي بجوار موضع حجب.

المعجم tools/people.json: g أسماء أولى لا ترد كلمات معتادة، a أسماء ترد كلمات معتادة، s ألقاب. استُخرج من أحكام البوابة القانونية بنسبة ورود الكلمة
في مواضع الحجب، ثم روجع. ليس فيه اسم مركب لأحد.

تستدعيها moj_full.firms فتسري على كل استيراد (الأحكام والديوان والسوابق و/ahkam/)، وcrsd.tidy. وللمحفوظ (آمن للتكرار):
  python3 tools/people.py apply && python3 tools/precedents.py scrub

لا تُحجب: أسماء الفقهاء والرواة والمؤلفين، وولاة الأمر، والأماكن والمدارس والشوارع المسماة بأشخاص، والاسم الأول وحده.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_L = json.loads((ROOT / "tools/people.json").read_text(encoding="utf-8"))
G, A, S = map(set, (_L["g"], _L["a"], _L["s"]))
F = None  # moj_full، يضبطه من يستدعي bind

_W = re.compile("[ء-يﷲ\u064B-\u0652ـ]+")
_D = re.compile("[\u064B-\u0652\u0640]")
LINK = {"بن", "بنت", "ابن", "آل", "ال", "أبو", "ابو", "أبا", "ابا", "با"}
KIN = ("بن", "بنت", "آل", "ال")
# كلمات معتادة هي أيضًا أسماء: لا يبدأ بها الاسم إلا بقرينة مما يليها
PFX = set("""باسم كامل أسماء اسماء شهد رفعت ملاك سفير مساعد أمير أمين مبرد حزام غصن دينا دينه عادل ثابت مقبول مسلم مشهور راجح غالب جهز نشأت نجاح شعاع سامية قاعد عقاب مهني مهل ملفي مسند منار مؤمن
هلا جبار طلعت سماح رضا عيد نهار رمضان شعبان شباب بدور الشيخ السيد العبد هبة غريب خريف ربيع نور موسى حبيب الحبيب صديق خلف سهل الشريف وعد وفاء هدى نهى بسمة جنى أمل امل خان آيات ايات مرضي""".split())
NOTSUR = set("باسم كامل أسماء اسماء شهد رفعت ملاك الشيخ السيد رمضان شعبان نهار عيد العبد آيات ايات مرضي".split())
WITHG = set("نور رضا ربيع رمضان خلف موسى وفاء صديق حبيب سهل وعد عيد شعبان نهى عادل راجح شباب هبة أمين كامل أمل غالب هدى مرضي".split())
MID = {"السيد", "العبد", "خلف", "رمضان", "شعبان", "ربيع", "نور", "رضا", "أمين", "موسى", "سهل", "حبيب", "صديق", "عيد", "عادل", "كامل", "غالب", "مرضي"}
VERB = set("يزيد عمر زهرة زهره مبرد دايل مؤمن مينا هلال".split())
HARD = PFX | set("علي حسن كريم سيف شعيب مطلق هندي سحر عقل منى عوض جمال رائد حصة حصه سفر يزيد عمر زهرة زهره دايل عمار منسي نافع هادي سعيد زين حميد سامي جواد".split())
NOHID = VERB | {"رفيق", "زكى", "محمد", "الشهري", "العلمي", "الشمالي", "الشافي", "تركي", "هندي"}
PLACE = re.compile("(?:الملك|الأميرة?|الاميرة?|الإمام|الامام|سماحة|العلامة|الحافظ|شارع|طريق|مدرسة|مدارس|مسجد|جامع|جامعة|مستشفى|حي|قرية|ثانوية|متوسطة|ابتدائية|قاعة|مجمع|وادي|شعيب|جزيرة|معالي|السمو|سمو|سيدنا|نبينا|النبي|"
                   "أبي|أبو|أبا|ابي|القيم|بلاد|بني|مخطط|كأس|بطولة|هجرة|خليج|سعود|للكاتب|للباحث|للمؤلف|الصحابي|الحمد|ولاية)\\Z")
CITED = re.compile("(?:قال|يقول|ذكر|قرر|أفتى|اختيار|اختاره|مكتبة|هيئة|طبعة|كتاب|فتوى|فتاوى|شرح|والقانون|تأليف|نبه|رجح)[^\\n]{0,40}\\Z")
TITLED = re.compile("(?:الشيخ|للشيخ|والشيخ|الدكتور|للدكتور|والدكتور|القاضي|العلامة)[\\s/]{1,3}\\Z")
SCH = re.compile("تيمي[ةه]|حنبل|راهويه|المسيب|[عا]ثيمين|بن باز|السنهوري|الشثري|الخفيف|بن سعدي\\Z|أبو زيد|أبو زهرة|أبو غدة|البهوتي|الشنقيطي|قدامة|الخطاب|عفان|الخدري|الجزيري|الزرقا|الطماوي|عبد ?البر|بن شعيب|بن حزم|بن العاص|"
                 "بن عمرو|بن مسعود|بن عباس|بن حجر|بن جبل|بن ثابت|بن أسلم|بن الوليد|الأشعري|ثعلبة|بن [أا]مية|بن الصامت|بن قيس|الأنصاري\\Z|بن سعد\\Z|بن حزام|بن عازب|بن النضر|بن منصور|بن سيرين|البغدادي|القيرواني|خليل المالكي|"
                 "الطرابلسي|الطيالسي|علي حيدر|الدردير|البصري|القرافي|الذهبي|بن عوف|بن عبد ?العزيز|الفوزان|آل سعود|ال سعود|بن حصين|بن الحصين|بن سمرة|بن جعفر|بن وائل|بن أرقم|بن زيد|بن سهل|فاطمة بنت محمد\\Z|بنت قيس|بنت عتبة|"
                 "بنت [أا]بي|بن [أا]ب[يى]|الجمحي|بن الحكم|جعفر بن محمد|محمد ا?بن [إا]براهيم\\Z|بن الحسن\\Z|بن داود|الشيباني\\Z|(?:خالد|سعود) الفيصل|بن سلمان|بن يزيد|صفوان بن|آل خنين|بن جبرين|أحمد شاكر|حسني عباس|مصطفى كمال|"
                 "الكاساني|السرخسي|المقدسي|الخرقي|الشوكاني|الصنعاني|بن عتبة|الشوارب[يى]|عبد ?الله بن عمر\\Z|بن المنذر|بن شبرمة|الخولي|بن أنس|رياض الصالحين|سعد بن معاذ|الحبيب محمد|الجوهرة النيرة|بن مضرس|بن عبد ?الله التستري|"
                 "بن الشريد|بن أرطاه|بن شقيق|شيخ السلامية|الأندلسي|نعيم ياسين|نزيه حماد|يحيى ا?بن سعيد|بن منيع\\Z|عبد ?الله بن حميد|محمد بن عبد ?الله\\Z|بن عبد ?المطلب|بن سليم\\Z|بن عبدالرحمن المخزومي")
REL = re.compile("وتطبيقا|رضي الله|رضي ﷲ|رضى الله|رحمه|رواه|رواية|أخرج|صلى الله عليه|صلى ﷲ عليه|ﷺ|فتاو|فتوى|المغني|الشافعي|حنيفة|الفقه|كشاف|المبسوط|المحلى|عليه السلام|عليهما السلام|الصحاب|الترمذي|البخاري|رسول الله|أفتى|سننه|"
                 "صحيح مسلم|لحديث|وحديث|في كتابه|للمؤلف|تأليف|سورة|الدارقطني|البيهقي|النسائي|مرفوع[اًا]|وسلم على نبيه")
CIVIL = re.compile("هوي[ةه]|سجل|وكال|أصالة|مؤسس|أمين[اًا]* *(?:لل|ال)?سر")
# وصف أو مضاف بعد كلمة هي اسم أيضًا، فليس لقبًا
NOTU = re.compile("(?:.*(?:ات|تين|ين|ون|وص[ةه]|ادع[ةه]|مي[ةه]|شرع)|المخيخ|القصع[ةه]|الخصال|السكري|المبكي|الحصباء|الماكر[ةه]|الجزيئات|قرآني[ةه]|مرفوعا?|المكافي|الحجاز)\\Z")
PARTY = re.compile("(?:(?:ال|لل)مدع[يى](?: عليه[ما]*)?|موكل(?:ي|ه|ته|تي|نا)|والد|والدة|زوج|الشاهد|وابنه|لتركة|تركة|ورثة|مدير الشركة|المدين)[\\s/:(]{1,4}\\Z")
# ليست أسماء أشخاص، أو أسماء مؤلفين وأعلام وجهات ومواضع لا يخفى أمرها
NEVER = re.compile("النخاع|جلاجل|شعيب السكران|شعيب الحمر|المحاذي|هلال رمضان|وليد نزعة|التنفأ|اًوبتاه|تلقا|[أم]حمد حسني\\Z|حسني عباس|راهويه|الحنبلي|بكر بن عبد ?الله\\Z|سلطان بن عبد ?العزيز\\Z|سعد بن عبد\\Z|بن سعود|محمد وحيد|"
                   "القشعمي|الزومان|النفيعي|رياض الصالحين|المحروس|برب هارون|جعفر بن محمد\\Z|المذاق|اللطيف جميل|يزيد (?:فيصل|عمر)|مطابع|بن عبد ?المطلب|[أا]مية بن خلف|سالم بن عبد ?الله\\Z|المدخلين\\Z|إيهاب إبراهيم\\Z|بن سعنة|جبران مسعود|الخويطر|راهوية|بن معاوية|عاصم بن عمر\\Z|علي الزين\\Z|شافي ا|رضا المقبل|نصر الجندي|الزحيلي|عبد ?الله أبو زيد|برهان الدين|شداد كامل")
NEXT = re.compile(r" ?(?:التستري|فيض الله|أبو زيد)|[،,]? ?\(?ص ?[\d٠-٩]| ?[\d٠-٩]+/[\d٠-٩]+\)")  # تمام اسم المؤلف بعد ما قُرئ منه
KEEP2 = re.compile("(?:الجنسي[ةه]|للجنسي[ةه])")
# لقب بعد الاسم مما يرد كلمة معتادة
TAIL = set("فلاته فلاتة فلمبان بخاري بخارى متولي زينه زينة مؤمنة مؤمنه المدني المدنى بكري شعار عسيري عسيرى بيومي مراد نايته كارو غلام مصطفي تاج مراد الدين الله ﷲ مصري".split()) - {"مصري"}
NOPRE = set("تركي شداد صفية عايش فايز صالح حسن سعد كامل زيادة علي عوض شهد ملاك أمين مساعد عقاب جمال رضا سلامة وفاء نور فضل شعاع كريم هادي عادل ثابت مقبول أمل امل حق سند مسند سفر حصة حصه".split())  # «لصالح» و«بحسن» و«وثابت» كلمات معتادة
FAM = "العيسى البليهد الراجح الراجحي الحمود السلطان الرشيد الفايز الصالح الزمامي العلوي الحسني الجندي الجودي الحكمي الزمزمي الخمشي الصيدلاني الحقباني العساف العوض الخطيب الصائغ الطيار المرشد الوابل المبيض النمري".replace(" ", "|") + "|الحمد(?! لله| ﷲ)"  # ألقاب ترد كلمات معتادة، فلا تُحجب إلا بعد موضع محجوب
HIDL = re.compile(r"\((?:\.{3,}|…|--)\) ?\Z")
HIDR = re.compile(r" ?\((?:\.{3,}|…|--)\)")


MAIL = re.compile(r"[\w.\-]+@(?:gmail|hotmail|yahoo|outlook|live|icloud|msn|ymail|windowslive)\.[\w.]+", re.I)  # بريد شخصي، لا بريد دوائر المحاكم


def bind(m=None):
    """moj_full يسلّم نفسه، ومن استدعى هذه الوحدة وحدها تُحمّله له."""
    global F
    if m is None:
        import importlib.util
        x = importlib.util.spec_from_file_location("moj_full", ROOT / "tools" / "moj_full.py")
        m = importlib.util.module_from_spec(x)
        x.loader.exec_module(m)
    F = m


_C = {}


def cls(w):
    """g اسم أول، a اسم ملتبس، s لقب، l رابط نسب، c كلمة معتادة، u غير معروفة."""
    if w not in _C:
        _C[w] = _cls(w)
    return _C[w]


def _cls(w):
    if w in G:
        return "g"
    if w in A:
        return "a"
    if w in S or F.SUR.match(w):
        return "s"
    if w in LINK:
        return "l"
    if w[-1:] == "ه" and w[:-1] + "ة" in G or re.match("عبد(?:ال|رب).{2,}|عبدﷲ", w):
        return "g"
    if w in F.STOPW or w in F.NEU or w in F._NOTNAME or w in F._ROLES or F._DESC.match(w) or F.common(w):
        return "c"
    return "c" if w[:2] != "ال" and re.search("(?:هم|ها|هما|نا|كم|ون|ات|ته|تم)\\Z", w) else "u"


def spans(t):
    """[(بداية، نهاية)] لمواضع أسماء الأفراد."""
    ws = [x for x in ((_D.sub("", m[0]), m.start(), m.end()) for m in _W.finditer(t)) if x[0]]
    # «وخالد السبيعي» و«لفهد (...)»: تُفصل أداة العطف أو الجر عن الاسم وتبقى في النص
    for k, (w, a, b) in enumerate(ws):
        if len(w) > 3 and w[0] in "ولب" and w not in F.STOPW and cls(w) not in "gas":
            c = 2 if w[:2] in ("ول", "وب") and (w[2:] in G or w[2:] in A) else 1
            x, y = w[c:], ws[k + 1][0] if k + 1 < len(ws) else ""
            if x in ("علي", "سعد", "حسن") and y[-1:] == "ي" and F.SUR.match(y):
                ws[k] = (x, a + c, b)
                continue
            if x in NOPRE or x in ("فيصل", "فتحي") and not (y in KIN or y and cls(y) in "gs"):
                continue
            if x in G or x == "عبد" or re.match("عبد(?:ال|رب).{2,}|عبدﷲ", x) or x in A and (y in KIN or y and cls(y) == "s"):
                ws[k] = (x, a + t[a:b].index(x[0], c), b)
    n, out, last = len(ws), [], 0

    def gap(j):
        return 0 < j < n and ws[j][1] - ws[j - 1][2] < 4 and not t[ws[j - 1][2]:ws[j][1]].strip(" ")

    for a in range(n):
        w = ws[a][0]
        if a < last or w != "عبد" and cls(w) not in "gas":
            continue
        # أطول سلسلة كلمات متصلة يصلح كل منها جزءًا من اسم
        b = a
        while b < n and (b == a or gap(b)) and b - a < 12:
            x = ws[b][0]
            if x == "عبد" and gap(b + 1) and re.match("ال(?!مدع)|رب|ﷲ", ws[b + 1][0]):
                b += 2
                continue
            k = cls(x)
            if x in KIN + ("ابن",) and gap(b + 1) and ws[b + 1][0] not in F.STOPW and ws[b + 1][0] not in F._ROLES and (x not in ("ال", "آل") or cls(ws[b + 1][0]) != "c"):
                b += 1 if cls(ws[b + 1][0]) != "c" else 2
                continue
            if k == "l" and not (gap(b + 1) and cls(ws[b + 1][0]) not in "cl") or k in "cl" and k != "l":
                break
            b += 1
        while b > a and ws[b - 1][0] in LINK:
            b -= 1
        last = max(a + 1, b)
        i = a
        while i < b and ws[i][0] in PFX:
            w = ws[i][0]
            x = ws[i + 1][0] if i + 1 < b else ""
            if x and (w not in NOTSUR and (cls(x) == "s" or x in KIN) or w in WITHG and cls(x) == "g" and x not in VERB):
                break
            i += 1
        if i >= b:
            continue
        # ما بعد الكلمة الثانية لا يكون كلمة مجهولة بلا «ال»، إلا إذا انتهى عندها السياق
        k = i + (2 if ws[i][0] == "عبد" else 1)
        for j in range(k + 1, b):
            if cls(ws[j][0]) == "u" and ws[j][0][:2] != "ال" and ws[j - 1][0] not in LINK and gap(b) and not (b < n and re.match("هوي|سجل|صاحب|رقم|رخص|بصفت|بموجب|غير", ws[b][0])):
                b = j
                break
        if b < n and ws[b - 1][0] == "أمين" and re.match("ال?سر|الدائر", ws[b][0]):
            b -= 1
        if b < n and b - i > 1 and KEEP2.match(ws[b][0]) and re.match("هندي|تركي|سعودي|مصري|يمني", ws[b - 1][0]):
            b -= 1
        if i >= b:
            continue
        w = ws[i][0]
        q, j = [], i
        while j < b:
            q.append("g" if ws[j][0] == "عبد" else cls(ws[j][0]))
            j += 2 if ws[j][0] == "عبد" else 1
        x0, x1 = ws[i][1], ws[b - 1][2]
        first, ok = q[0], False
        if sum(x != "l" for x in q) > 1:
            k = q[1]
            x = ws[i + (2 if w == "عبد" else 1)][0]
            sur = bool(re.fullmatch("ال[ء-ي]{2,}[يى]", x)) and not NOTU.match(x)
            party = bool(PARTY.search(t[max(0, x0 - 22):x0]))
            if k == "u" and NOTU.match(x) and not (party and re.search("[وي]ن\\Z", x)) or k == "a" and x in PFX - MID or k in "gu" and x in VERB - {"عمر"}:
                ok = False
            elif first == "s":
                ok = k in "gs" and w not in ("الشهري", "الشمالي", "الغربي", "المفرح", "الياقوت")
            elif w in HARD:
                ok = k in "sg" or k == "l" and x in KIN or k == "u" and sur
            elif first == "g":
                ok = k != "u" or not re.match("[لبوفي]", x)
            else:
                ok = k != "u" or sur
        elif w not in NOHID and (first == "g" and (HIDL.search(t, max(0, x0 - 8), x0) or HIDR.match(t, x1)) or first == "s" and HIDL.search(t, max(0, x0 - 8), x0)):
            ok = not (b < n and gap(b) and KEEP2.match(ws[b][0]))
        if not ok:
            continue
        prev = ws[i - 1][0] if gap(i) else ""
        if prev and PLACE.search(re.sub("^لل", "ال", re.sub("^[وفبك](?=ال)|^[وبل](?=[مشطجحقث])", "", prev))):
            continue
        name = _D.sub("", re.sub(r"\s+", " ", t[x0:x1])).replace("ﷲ", "الله")
        near, civil = t[max(0, x0 - 45):x1 + 40], CIVIL.search(t, max(0, x0 - 30), x1 + 40) or PARTY.search(t[max(0, x0 - 22):x0])
        if NEVER.search(name) or re.search(r"(?:سماحة|معالي) الشيخ[\s/]*\Z", t[max(0, x0 - 20):x0]):
            continue
        if not civil and (SCH.search(name) or REL.search(near) or TITLED.search(t[max(0, x0 - 12):x0]) and CITED.search(t[max(0, x0 - 60):x0])) or re.search("آل سعود|ال سعود|محمد بن سلمان\\Z|\\Aنبيه محمد|بن تيمي[ةه]|بن حنبل|بن باز\\Z", name):
            continue
        # أول الاسم إن لم يكن في المعجم: «مزيد بن صالح…»، «ضحى بنت راشد…»
        if gap(i) and prev in ("بن", "بنت") and gap(i - 1) and ws[i - 2][0] not in F.STOPW and not F._ENT.match(ws[i - 2][0]) and not re.search("الشيخ|مجموع|أبناء|ابناء|الأمير|السيد", ws[i - 2][0]):
            i -= 2
        elif gap(i) and prev and cls(prev) == "u" and len(prev) > 2 and first != "s" and not re.match("[وفلبيتنأما]", prev):
            i -= 1
        # وآخره: لقب معروف في الأسماء، أو كلمة بـ«ال» ليست معتادة
        while gap(b) and b - i < 9 and (ws[b][0] in TAIL or re.fullmatch("ال[ء-ي]{3,}", ws[b][0]) and cls(ws[b][0]) in "us"):
            b += 1
        x0, x1 = ws[i][1], ws[b - 1][2]
        name = _D.sub("", re.sub(r"\s+", " ", t[x0:x1])).replace("ﷲ", "الله")
        if NEVER.search(name) or NEXT.match(t, x1) or not civil and SCH.search(name) or t[x1:x1 + 3] == " ي ":
            continue
        out.append((x0, x1))
        last = max(last, b)
    return out


_X = r"(?<![ء-يﷲ])"
_IDW = re.compile(r"[ ،,\-(]{1,4}(?:رقم )?(?<![ء-ي])(?:ب?ال)?(?:هوي[ةه]|سجل مدني|السجل المدني|[إا]قام[ةه] رقم)(?![ء-ي])")
_TAILW = re.compile(r"[ء-يﷲ]+(?: [ء-يﷲ]+){1,5}\Z")


def _edges(t, mark):
    """أول الاسم أو آخره إذا بقي بجوار موضع حجب بلفظ نسب: «فلان بن (...)»، «(...) آل فلان»، والاسم قبل رقم الهوية مباشرة."""
    m, n = re.escape(mark), 0

    def one(x):
        nonlocal n
        if cls(x[1]) not in "ga" or re.search("رضي|حديث|رواه|ابن |أبي ", t[max(0, x.start() - 30):x.start()]):
            return x[0]
        n += 1
        return mark

    def two(x):
        nonlocal n
        if x[1] == "سعود" or cls(x[1]) in "cl" or NOTU.match(x[1]):
            return x[0]
        n += 1
        return mark

    t = re.sub(_X + r"([ء-يﷲ]{3,}) (?:بن|بنت) ?" + m, one, t)
    t = re.sub(m + r" (?:بن|بنت|آل|[أا]بو) ([ء-يﷲ]{3,})(?![ء-يﷲ])", two, t)
    t, k = re.subn(m + r" (?:" + FAM + r")(?![ء-يﷲ])(?! " + m + ")", mark, t)
    n += k
    out, p = [], 0
    for x in _IDW.finditer(t):
        h = _TAILW.search(t, max(p, x.start() - 45), x.start())
        if not h:
            continue
        ws = h[0].split()
        k = len(ws)
        while k and cls(ws[k - 1]) != "c" and ws[k - 1] not in ("سعودي", "سعودية"):
            k -= 1
        q = ws[k:]
        if len(q) < 2 or q[-1] in LINK or not any(cls(w) in "gas" for w in q) or q[0] == "باسم" and len(q) < 3:
            continue
        out += [t[p:x.start() - len(" ".join(q))], mark]
        p, n = x.start(), n + 1
    return "".join(out) + t[p:], n


def _once(t, mark):
    out, p, n = [], 0, 0
    for a, b in spans(t):
        if a < p:
            continue
        out += [t[p:a], mark]
        p, n = b, n + 1
    t, k = _edges("".join(out) + t[p:], mark)
    if not n + k:
        return t, 0
    m = re.escape(mark)
    return re.sub(m + r"(?: *(?:بن|بنت)? *" + m + ")+", mark, t), n + k


def hide(t, mark="(...)"):
    """يعيد (النص، عدد المحجوب)."""
    if F is None:
        bind()
    t, n = MAIL.subn(mark, t or "")
    for _ in range(4):  # ما يكشفه الحجب الأول: اسم أول أو لقب صار بجوار موضع محجوب
        t, k = _once(t, mark)
        n += k
        if not k:
            break
    return t, n


# ---------- المحفوظ ----------
def _bog(v):
    n = 0
    for sec in v["s"]:
        if sec[0] in "fsna":
            for i, q in enumerate(sec[1]):
                sec[1][i], k = hide(q)
                n += k
    if n:
        v["x"] = v.get("x", 0) + n
    return v, n


def _xz(f):
    d = json.loads(lzma.decompress(f.read_bytes()))
    n = 0
    for k in d:
        d[k], c = _bog(d[k])
        n += c
    if n:
        f.write_bytes(lzma.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    return n


def _hukm(f):
    """أحكام البوابة: تُعاد مواضع المواد وحدها، وتبقى النتيجة والموضوع كما كانا (كما في moj_full.rename)."""
    if F is None:
        bind()
    R = json.loads(lzma.decompress(f.read_bytes()))
    n = 0
    for r in R:
        k = 0
        for x in (r, r.get("a") or {}):
            if x:
                x["t"], c = hide(x["t"])
                k += c
        if k:
            r["m"] += k
            was = r["r"], r["p"], (r.get("a") or {}).get("r")
            F.derive(r)
            r["r"], r["p"] = was[:2]
            if r.get("a"):
                r["a"]["r"] = was[2]
            n += k
    if n:
        f.write_bytes(lzma.compress(json.dumps(R, ensure_ascii=False, separators=(",", ":")).encode(), preset=9))
    return n


def _gz(f):
    d = json.loads(gzip.decompress(f.read_bytes()))
    mark, n = "(--)" if f.parent.name == "crsd" else "(...)", 0
    for r in d if isinstance(d, list) else []:
        for i, q in enumerate(r.get("text") or []):
            r["text"][i], k = hide(q, mark)
            n += k
    if n:
        f.write_bytes(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    return n


if __name__ == "__main__":
    import gzip
    import lzma
    from multiprocessing import Pool
    if sys.argv[1:] != ["apply"]:
        sys.exit(__doc__)
    C = ROOT / "content"
    with Pool() as pool:
        print("hukm", sum(pool.imap_unordered(_hukm, sorted((C / "moj-full").glob("*.json.xz"), key=lambda f: -f.stat().st_size))))
        print("bog", sum(pool.imap_unordered(_xz, sorted((C / "bog-text").glob("*.json.xz")))))
        print("ahkam", sum(pool.imap_unordered(_gz, sorted((C / "moj-ahkam").glob("*.json.gz")))))
        print("crsd", sum(pool.imap_unordered(_gz, sorted((C / "crsd").glob("[0-9]*.json.gz")))))
