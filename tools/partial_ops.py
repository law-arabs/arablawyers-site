"""دمج التعديلات الجزئية (عبارة، فقرة، حذف، إضافة) من حواشي هيئة الخبراء في نص المادة.

المبدأ: لا يُكتب حرف من خارج النص الرسمي. كل حاشية تُفكك إلى أوامر (إحلال، حذف، إضافة، تعديل فقرة...)، وكل نص بديل
مأخوذ حرفيًا من الحاشية. ويُرفض الدمج كله (يرجع None وسببه) إذا:
  - بقي في الحاشية بعد نزع الأوامر المفهومة كلام غير معروف؛ أو
  - لم توجد العبارة المستبدلة في الموضع المذكور مرة واحدة بالضبط (إلا إذا قال النص «أينما وردت»)؛ أو
  - لم يُعرف حد الفقرة بيقين لاضطراب الترقيم؛ أو
  - كان للتعديل تاريخ نفاذ لم يحل.
"""
import datetime
import functools
import html
import json
import re
from pathlib import Path

DIA = "\u064b-\u0652\u0670\u0640"
NUM_AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
AR = "\u0621-\u064a"
LET = "أ ب ج د هـ و ز ح ط ي ك ل م ن س ع ف ص ق ر ش ت ث خ ذ ض ظ غ".split()
ORD = {w: i + 1 for i, w in enumerate("الأولى الثانية الثالثة الرابعة الخامسة السادسة السابعة الثامنة التاسعة العاشرة".replace("أ", "ا").replace("ى", "ي").split())}
ITEMS = "اولا ثانيا ثالثا رابعا خامسا".split()


class Stop(Exception):
    """سبب عدم الدمج."""


def let_i(s):
    s = re.sub(f"[{DIA}]", "", s)
    s = {"ه": "هـ", "ا": "أ", "إ": "أ", "ى": "ي"}.get(s, s)
    return LET.index(s) + 1 if s in LET else None


def label(s):
    """(نوع الترقيم، رتبته) من تسمية فقرة: 3 أو أ أو الأولى."""
    s = s.strip(" ()\"").translate(NUM_AR)
    if s in ITEMS:
        return "n", ITEMS.index(s) + 1
    if s.isdigit():
        return "n", int(s)
    if s in ORD:
        return "n", ORD[s]
    if let_i(s):
        return "l", let_i(s)
    return None


MARK = re.compile(r"^\s*(\(?\s*(?:(\d{1,2})|(هـ|[أ-ي]))\s*(?:ـ|[-–—)./=:])\s*[-–)]?\s*)(?=\S)")


def mark(ln):
    ln = ln.translate(NUM_AR)
    m = MARK.match(ln)
    if not m:
        return None
    if m.group(2):
        if re.match(r"\s*\d+\s*[./]\s*\d", ln):
            return None
        return "n", int(m.group(2)), m.end(1)
    i = let_i(m.group(3))
    return ("l", i, m.end(1)) if i else None


def children(lines, s, e):
    """فقرات المستوى الأعلى في المدى [s,e): قائمة (النوع، الرتبة، البداية، النهاية)، بشرط تسلسلها 1..ن."""
    first = next(((i, mark(lines[i])) for i in range(s, e) if mark(lines[i])), None)
    if not first:
        return []
    kind = first[1][0]
    out, want = [], 1
    for i in range(first[0], e):
        m = mark(lines[i])
        if not m or m[0] != kind:
            continue
        if m[1] == want:
            out.append([kind, want, i, e])
            if len(out) > 1:
                out[-2][3] = i
            want += 1
        else:
            raise Stop("ترقيم الفقرات غير متسلسل")
    return out


def tail_ok(lines, c):
    """هل يُعرف حد الفقرة الأخيرة بيقين: لا كلام غير مرقم بعد سطرها إلا ضمن فروعها."""
    other = "l" if c[0] == "n" else "n"
    prev_marked = True
    for i in range(c[2] + 1, c[3]):
        m = mark(lines[i])
        if not m or m[0] != other:
            prev_marked = False
    return prev_marked


def locate(lines, path):
    """مدى الفقرة ذات المسار [(نوع، رتبة)، ...] من الأعلى إلى الأدنى."""
    s, e = 0, len(lines)
    c = None
    for depth, lb in enumerate(path):
        ch = children(lines, s + (1 if depth else 0), e)
        c = next((x for x in ch if (x[0], x[1]) == tuple(lb)), None)
        if c is None and depth and mark(lines[s]):
            c = None
        if c is None:
            raise Stop("الفقرة المذكورة غير موجودة بترقيمها")
        last = c is ch[-1]
        s, e = c[2], c[3]
        if last and not tail_ok(lines, c):
            raise Stop("حد الفقرة الأخيرة غير مؤكد")
    return s, e


def words_rx(p):
    p = re.sub(f"[{DIA}]", "", p).strip(" .،؛:")
    toks = re.findall(rf"[{AR}\w]+|[^\s{AR}\w]", p)
    if not toks:
        raise Stop("عبارة فارغة")
    esc = [f"[{DIA}]*".join("[أإآا]" if c in "أإآا" else "[ىي]" if c in "ىي" else re.escape(c) for c in t) + f"[{DIA}]*" for t in toks]
    return r"\s*".join(esc) if len(toks) > 1 and any(not re.match(rf"[{AR}\w]", t) for t in toks) else r"\s+".join(esc)


def find(text, phrase):
    rx = words_rx(phrase)
    pre = rf"(?<![{AR}{DIA}\w])" + ("(?P<px>[وفبك]?)" if re.match(r"\s*ال", phrase) else "(?P<px>[و]?)")
    return list(re.finditer(pre + f"(?P<b>{rx})" + rf"(?![{AR}\w])", text))


def seg_sub(lines, rng, fn):
    s, e = rng
    txt = fn("\n".join(lines[s:e]))
    txt = re.sub(r"[ \t]{2,}", " ", txt)
    txt = re.sub(r" +([،؛.])", r"\1", txt)
    txt = re.sub(r"[،؛]+\s*(?=[.،؛])", "", txt)
    txt = re.sub(r"(?<!\.)\.\s*\.(?!\.)", ".", txt)
    return lines[:s] + txt.split("\n") + lines[e:]


def one(text, phrase, many):
    ms = find(text, phrase)
    if not ms:
        raise Stop("العبارة المستبدلة غير موجودة في النص بلفظها")
    if len(ms) > 1 and not many:
        raise Stop("العبارة المستبدلة مكررة في الموضع")
    if re.search(r"وزارة|وزير|هيئة|مؤسسة", phrase) and any(re.match(rf"\s+وال[{AR}]+", text[m.end():]) for m in ms):
        raise Stop("اسم الجهة في نص المادة أطول من المذكور في الحاشية")  # «وزارة المالية» في «وزارة المالية والاقتصاد الوطني»
    if many and re.match(r"\s*ال", phrase):
        if re.search(rf"(?<![{AR}])[وف]?لل" + words_rx(phrase.strip()[2:]), text):
            raise Stop("العبارة واردة أيضًا بصيغة متصلة (لل...)")
    return ms


def clean_new(t):
    return re.sub(r"[ \t]+", " ", t).strip()


def norm(t):
    """تطبيع كلام الحاشية خارج التنصيص: بلا حركات، وتوحيد الألف والياء. لا يمس النصوص المقتبسة."""
    t = re.sub(f"[{DIA}]", "", t)
    return re.sub("[أإآٱ]", "ا", t).replace("ى", "ي").translate(NUM_AR)


LEADIN = re.compile(r"(?:(?:بالنص|بنص|بلنص|نصها|نصه|النحو|على)\s*(?:الآتي|التالي|الآتى|التالى|الاتي|لآتي)|كالآتي|كالتالي|كالآتى|كالتالى|كما\s+(?:يلي|يلى))\s*[:：]\s*")


def quotes(note):
    """يستبدل بكل نص بين علامتي تنصيص رمزًا ⟦i⟧."""
    q = []

    def add(m):
        q.append(m.group(1).strip())
        return f" ⟦{len(q) - 1}⟧ "
    t = re.sub("[“”«»]|\'\'", '"', note)
    if t.count('"') % 2:
        raise Stop("علامات التنصيص غير متزاوجة")
    if '"' not in t:
        ms = list(LEADIN.finditer(t))
        if len(ms) == 1 and len(t) - ms[0].end() > 15:  # نص بديل غير منصص يمتد إلى آخر الحاشية
            rest = t[ms[0].end():].strip()
            if re.search(r"بموجب|المرسوم الملكي رقم|\bحذف|إحلال|\bإضافة (?:فقرة|عبارة)|تعديل (?:الفقرة|عبارة)", rest):
                raise Stop("النص البديل غير منصص ومعه كلام آخر")
            if rest[0] == "(" and rest.rstrip(" .")[-1] == ")" and not mark(rest):
                rest = rest.rstrip(" .")[1:-1]
            t = t[:ms[0].end()] + '"' + rest + '"'
    t = re.sub(r'"([^"]*)"', add, t)

    def addp(m):
        q.append(m.group(2).strip())
        return f"{m.group(1)} ⟦{len(q) - 1}⟧ "
    pw = r"((?:عبار(?:ة|تي)|كلم(?:ة|تي)|جملة|تعريف|مسمى|اسم|محل|إلى|⟧\s*و)\s*)\(\s*((?!\d+\s*\)|هـ\s*\)|[أ-ي]\s*\)|مادة)[^()⟦⟧\n]+?)\s*\)"
    t = re.sub(pw, addp, t)
    return norm(t), q


class Ctx:
    def __init__(self, text):
        text = re.sub("[\u200f\u200e\u200c\u200b\ufeff]", "", text)
        self.lines = [x.rstrip() for x in text.split("\n") if x.strip()]
        self.trunc = "تعديلات المادة" in [x.strip() for x in self.lines]  # عنوان زر في صفحة الهيئة: النص المنقول مبتور
        self.q, self.ctx, self.last, self.lastsc, self.n, self.info, self.silent = [], [], [], "", 0, 0, False


def new_para(lines, rng, txt):
    """نص الفقرة الجديد بترقيم الأصل إن لم يحمل ترقيمًا، ويُرفض إن حمل ترقيمًا مخالفًا."""
    old = mark(lines[rng[0]])
    nl = [x.strip() for x in txt.split("\n") if x.strip()]
    m = mark(nl[0])
    if m and m[:2] == old[:2]:
        return nl
    if m and not (m[0] != old[0] and m[1] == 1):
        raise Stop("ترقيم النص البديل يخالف الفقرة")
    pre = lines[rng[0]].translate(NUM_AR)[:old[2]].strip()
    return [pre + " " + nl[0]] + nl[1:]


def do_edit(c, path, txt):
    if re.search(r"\.{3,}|…|إلخ", txt):
        raise Stop("النص البديل مختصر في الحاشية")
    r = locate(c.lines, path)
    c.lines = c.lines[:r[0]] + new_para(c.lines, r, txt) + c.lines[r[1]:]


def render(kind, i):
    return f"{i}- " if kind == "n" else f"{LET[i - 1]}- "


def do_add(c, parent, lb, txt, renum):
    if re.search(r"\.{3,}|…|إلخ", txt):
        raise Stop("النص المضاف مختصر في الحاشية")
    s, e = (0, len(c.lines)) if not parent else locate(c.lines, parent)
    ch = children(c.lines, s + (1 if parent else 0), e)
    if len(ch) < 1:
        raise Stop("لا فقرات مرقمة تُضاف إليها")
    nl = [x.strip() for x in txt.split("\n") if x.strip()]
    m = mark(nl[0])
    if m and lb and m[:2] != tuple(lb):
        raise Stop("رقم الفقرة المضافة يخالف نصها")
    lb = lb or (m and m[:2])
    if not lb:
        lb = (ch[0][0], len(ch) + 1)
    if lb[0] != ch[0][0]:
        raise Stop("نوع ترقيم الفقرة المضافة يخالف المادة")
    if not m:
        nl[0] = render(*lb) + nl[0]
    elif sum(1 for x in nl if mark(x) and mark(x)[0] == m[0]) > 1:
        raise Stop("النص المضاف أكثر من فقرة")
    n = len(ch)
    if lb[1] == n + 1:
        if not tail_ok(c.lines, ch[-1]):
            raise Stop("حد الفقرة الأخيرة غير مؤكد")
        at = ch[-1][3]
        c.lines = c.lines[:at] + nl + c.lines[at:]
    elif lb[1] <= n:
        if not renum:
            raise Stop("رقم الفقرة المضافة مشغول ولم يُذكر إعادة الترتيب")
        at = ch[lb[1] - 1][2]
        old = c.lines[:]
        for k in ch[lb[1] - 1:]:
            mm = mark(old[k[2]])
            old[k[2]] = render(k[0], k[1] + 1) + old[k[2]][mm[2]:]
        c.lines = old[:at] + nl + old[at:]
    else:
        raise Stop("رقم الفقرة المضافة لا يلي آخر فقرة")


def do_del(c, paths, renum):
    rngs = sorted((locate(c.lines, p) for p in paths), reverse=True)
    parent = paths[0][:-1]
    kind = paths[0][-1][0]
    s, e = (0, len(c.lines)) if not parent else locate(c.lines, parent)
    n = len(children(c.lines, s + (1 if parent else 0), e))
    gone = sorted(p[-1][1] for p in paths)
    is_tail = gone == list(range(n - len(gone) + 1, n + 1))
    old = c.lines[:]
    if renum and not is_tail:
        k = 0
        for x in children(old, s + (1 if parent else 0), e):
            if x[1] in gone:
                continue
            k += 1
            mm = mark(old[x[2]])
            old[x[2]] = render(kind, k) + old[x[2]][mm[2]:]
    for a, b in rngs:
        repl = [] if (renum or is_tail) else [render(kind, mark(c.lines[a])[1]) + "(أُلغيت)."]
        old = old[:a] + repl + old[b:]
    c.lines = old


def future(note):
    """تاريخ نفاذ مستقبلي في الحاشية؟ التحويل الهجري التقريبي بهامش 30 يومًا."""
    t = note.translate(NUM_AR)
    for m in re.finditer(r"(?:يُ?عمل|يسري|تسري|نفاذ|اعتبار)[^\n]{0,60}?(\d{1,4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,4})", t):
        a, mo, b = map(int, m.groups())
        y, d = (a, b) if a > 1300 else (b, a)
        if y > 1900:
            greg = datetime.date(y, mo, min(d, 28))
        elif y > 1300:
            greg = datetime.date(1900, 4, 30) + datetime.timedelta(days=int((y - 1318) * 354.367 + (mo - 1) * 29.53 + d))
        else:
            continue
        if greg > datetime.date.today() - datetime.timedelta(days=30):
            return True
    return False


def _q(c, i):
    return clean_new(c.q[int(i)])


def op_replace(c, new, old, sc, many):
    ps = scope(c, sc)
    o, n = _q(c, old), _q(c, new)

    def fn(txt):
        ms = one(txt, o, bool(many and many.strip()))
        for m in reversed(ms):
            txt = txt[:m.start("b")] + n.strip(" .،؛") + txt[m.end("b"):]
        return txt
    c.lines = seg_sub(c.lines, ps, fn)


def op_delete(c, idx, sc, many):
    ps = scope(c, sc)
    for i in idx:
        o = _q(c, i)

        def fn(txt):
            for m in reversed(one(txt, o, bool(many and many.strip()))):
                end = m.end("b")
                if o.strip()[-1:] in "،؛" and txt[end:end + 1] in "،؛":
                    end += 1
                txt = txt[:m.start("b")] + txt[end:]
            return txt
        before = "\n".join(c.lines[ps[0]:ps[1]])
        n0 = len(c.lines)
        c.lines = seg_sub(c.lines, ps, fn)
        ps = (ps[0], ps[1] + len(c.lines) - n0)
        if before == "\n".join(c.lines[ps[0]:ps[1]]):
            raise Stop("لم يتغير النص")


def op_insert(c, new, side, ref, sc):
    ps = scope(c, sc)
    n, r = _q(c, new).strip(), _q(c, ref)

    def fn(txt):
        m = one(txt, r, False)[0]
        if side == "بعد":
            e = m.end("b")
            return txt[:e] + ("" if n[0] in "،؛" else " ") + n.rstrip(".") + txt[e:]
        return txt[:m.start("b")] + n.rstrip(".") + " " + txt[m.start("b"):]
    c.lines = seg_sub(c.lines, ps, fn)


def op_append(c, new, sc):
    s, e = scope(c, sc)
    p = eff(c, sc)
    if not p and children(c.lines, 0, len(c.lines)):
        raise Stop("موضع الإضافة في آخر المادة غير محدد")
    if e - s != 1:
        raise Stop("موضع الإضافة في آخر الفقرة غير محدد")
    n = _q(c, new).strip()
    ln = c.lines[s].rstrip()
    end = ""
    if ln[-1] in ".؛،":
        ln, end = ln[:-1], ln[-1]
    c.lines[s] = ln + ("" if n[0] in "،؛." else " ") + (n if n[-1] in ".؛،" else n + end)


def _qml(c, i):
    if re.search(r"تم تعديل هذه|ع[ُّ]*دلت هذه|هذه الفقرة بموجب قرار", c.q[int(i)]):
        raise Stop("النص البديل تتخلله حاشية")
    t = "\n".join(re.sub(r"[ \t]+", " ", x).strip() for x in c.q[int(i)].split("\n")).strip()
    if t[:1] == "(" and t.count("(") == t.count(")") + 1 and mark(t[1:]):
        t = t[1:].strip()
    return t


def split_paras(txt, labels):
    nl = [x.strip() for x in txt.split("\n") if x.strip()]
    pos = []
    k = 0
    for i, x in enumerate(nl):
        m = mark(x)
        if m and k < len(labels) and m[:2] == labels[k]:
            pos.append(i)
            k += 1
    if k != len(labels) or pos[0] != 0:
        raise Stop("النص البديل لعدة فقرات غير مرقم بترقيمها")
    pos.append(len(nl))
    return ["\n".join(nl[pos[j]:pos[j + 1]]) for j in range(len(labels))]


Q = r"⟦\d+⟧"
INSTR = (r"(?:المرسوم(?:ين)?|الامر|قرار|القرار|امر|للمرسوم)\s*(?:الملكي|ملكي|السامي|سامي|الوزاري|وزير\s+\w+|مجلس\s+الوزراء)?(?:\s+الكريم)?\s*(?:ذي\s+الرقم|رقم)?\s*:?\s*"
         r"\(?\s*(?:[ا-ي]\s*/\s*)?\d*(?:\s*/\s*[\dا-ي]+)*\s*\)?\s*(?:و\s*)?(?:تاريخ|بتاريخ)\s*:?\s*\(?\d+\s*/\s*\d+\s*/\s*\d+\s*\)?\s*ه*"
         r"|قرار\s+(?:مجلس|وزير)[^⟦⟪:\n]{2,70}?(?:رقم\s*\([^()]*\)(?:\s*وتاريخ\s*\d+/\d+/\d+\s*ه*)?|المنشور\s+في\s+ام\s+القر[يى])")


def QN(n):
    return r"⟦(?P<%s>\d+)⟧" % n


K = r"(?:\d{1,2}|ه|[ا-ي]|الاولي|الثانية|الثالثة|الرابعة|الخامسة|السادسة|السابعة|الثامنة|التاسعة|العاشرة|اولا|ثانيا|ثالثا|رابعا|خامسا)"
LBX = r"(?:\(\s*" + K + r"\s*\)|" + K + r")(?![\w" + AR + r"])"
FQ = r"(?:الفقرة\s+الفرعية|الفقرة|البند|الفقره)\s*(?:رقم\s*)?"
ART = r"(?:هذه\s+المادة|هذا\s+البند|هذا\s+النظام|المادة(?:\s*\(\s*(?:[ا-ي]{4,}\s*){1,4}\)|\s+نفسها|\s+ذاتها)?|النظام|التنظيم|هذا\s+التنظيم)"
PLACE = r"(?:(?:نهاية|عجز|صدر|اخر|ديباجة)\s+)?(?:" + FQ + LBX + "|" + ART + r"|هذه\s+الفقرة)"
SC = r"(?:\s*،?\s*(?:(?:الواردة?|واردة|الواردتين|الوارد|المذكورة|المشار\s+اليها)\s*)?(?:في|من|الي|ل|ضمن|ب)\s*" + PLACE + ")*"
MANY = r"(?:\s*،?\s*(?:اينما|حيثما|اين\s*ما)\s+(?:وردت|وردتا|ورد|وجدت)(?:\s*(?:في|من)\s*" + PLACE + ")?)?"
BY = r"(?:\s*[،.]?\s*(?:وذلك\s*)?(?:بموجب|ب)\s*(?:صدور\s+)?⟪\d+⟫)?"
BE = r"(?:و?ل?(?:تكون|تصبح|يكون|يصبح|تكونا|تصبحا)|و?بحيث\s+(?:يكون|تكون)|و?(?:يكون|يصبح)|و?ي?نصت?\s+علي|تنص\s+علي)"
WHAT = r"(?:\s*(?:الفقرة|المادة|التعريف|الفقرتان|نص\s+الفقرة|نص\s+المادة|نص\s+" + ART + "|" + ART + "|نصها|نصه|" + FQ + LBX + "))?"
AS = r"(?:\s*(?:بال?نص(?:وص)?|النص|بنص|نصها|نصه|بلنص|علي\s+النحو|علي|بالصيغة|وفقا?\s+للنص)?\s*(?:الاتي|التالي|الاتية|لاتي|كالاتي|كالتالي|كما\s+يلي|كما\s+ياتي)?)"
TXT = r"\s*[،.]?\s*(?:وذلك\s*)?(?:" + BE + ")?" + WHAT + AS + r"\s*:?\s*"
RNM = r"\s*[،.]?\s*و?\s*(?:يعاد|اعادة|اعيد)\s+(?:ترتيب|ترقيم)\s+(?:بقية\s+|باقي\s+)?(?:ال)?فقرات(?:ها)?(?:\s+الفرعية)?(?:\s*(?:من|في|ل)?\s*(?:" + ART + r"|(?:ل)?" + FQ + LBX + r"|للفقرة\s*" + LBX + r"))?(?:\s*(?:وفقا?|تبعا|بناء)\s*(?:لذلك|علي\s+ذلك))?"
RN = "(?P<rn>" + RNM + ")?"
WD = r"(?:عبارة|كلمة|جملة|لفظ|عبارتي|كلمتي|مسمي|اسم)?\s*"
WD1 = r"(?:عبارة|كلمة|جملة|عبارتي|كلمتي|عبارات)\s*"
ADD = r"(?:ب|و)?(?:اضافة|اضيفت|اضيف|يضاف|تضاف|الاضافة)\s*"
DEL = r"(?:ب|و)?(?:حذفت|حذف|الغيت|الغاء|تحذف)\s*"
EDIT = r"(?:ب|و)?(?:تعديل|عدلت|عدل|تعدل|يعدل|اعادة\s+صياغة|تصحيح|استبدال|احلال)\s*(?:نص\s+)?"
SWAP = r"(?:ب|و)?(?:احلال|حلت|تحل|يحل|حل|استبدال)\s*"


def labels_in(sc):
    out = []
    for x in re.findall(FQ + "(" + LBX + ")", sc or ""):
        lb = label(x)
        if lb is None:
            raise Stop("تسمية فقرة غير مفهومة")
        out.append(lb)
    return list(reversed(out))


def eff(c, sc):
    """المسار المذكور في الأمر، وإلا سياق «تعديل الفقرة (ك) وذلك بـ...»."""
    p = labels_in(sc)
    if not p or (c.ctx and "الفرعية" in (sc or "") and len(p) == 1):
        return (c.ctx or []) + p
    return p


def scope(c, sc):
    p = eff(c, sc)
    if re.search(r"صدر|ديباجة", sc or ""):
        return lead_range(c, p)
    return locate(c.lines, p) if p else (0, len(c.lines))


def lead_range(c, p):
    s, e = locate(c.lines, p) if p else (0, len(c.lines))
    ch = children(c.lines, s + (1 if p else 0), e)
    if not ch:
        if e - s == 1:
            return s, e
        raise Stop("الصدر غير محدد")
    return s, ch[0][2]


def qi(m, name="q"):
    return re.search(r"\d+", m.group(name)).group()


def defline(c, name):
    name = re.sub(r"\s*[:：]\s*$", "", name.strip(" .")).split(":")[0].strip()
    rx = re.compile(r"^\s*(?:(?:\(?\s*(?:\d{1,2}|هـ|[أ-ي])\s*[-–)./]+|[-–•*])\s*)?[\"(«]?\s*" + words_rx(name) + r"\s*[\")»]?\s*[:：]")
    hit = [i for i, x in enumerate(c.lines) if rx.match(x)]
    if len(hit) != 1:
        raise Stop("التعريف المذكور غير موجود بلفظه في سطر مستقل")
    i = hit[0]
    if i + 1 < len(c.lines) and not re.search(r"^[^:：\n]{2,60}[:：]", c.lines[i + 1]) and i + 1 != len(c.lines):
        raise Stop("حد التعريف غير مؤكد")
    return i, name


def def_new(c, i, name, txt):
    if re.search(r"\.{3,}|…|إلخ", txt):
        raise Stop("النص البديل مختصر في الحاشية")
    m = re.match(r"^\s*(?:\(?\s*(?:\d{1,2}|هـ|[أ-ي])\s*[-–)./]+|[-–•*])\s*", c.lines[i]) if i is not None else None
    pre = m.group(0).strip() + " " if m else ""
    if not re.match(r"^[^:\n]{2,60}[:：]", txt):
        if name is None:
            raise Stop("التعريف المضاف بلا مصطلح")
        txt = name + ": " + txt
    return [pre + txt.split("\n")[0]] + txt.split("\n")[1:]


def r_defedit(c, m):
    i, name = defline(c, _q(c, m.group("a")))
    c.lines[i:i + 1] = def_new(c, i, name, _qml(c, qi(m)))


def r_defswap(c, m):
    i, name = defline(c, _q(c, m.group("b")))
    c.lines[i:i + 1] = def_new(c, i, None, _qml(c, qi(m, "a")))


def r_defdel(c, m):
    for x in [m.group("a")] + re.findall(r"⟦(\d+)⟧", m.group("more")):
        i, _ = defline(c, _q(c, x))
        if mark(c.lines[i]):
            raise Stop("حذف تعريف مرقم")
        del c.lines[i]


def r_defadd(c, m):
    for x in re.findall(r"\d+", m.group("qs")):
        txt = def_new(c, None, None, _qml(c, x))
        if any(mark(y) for y in c.lines if ":" in y):
            raise Stop("إضافة تعريف إلى تعريفات مرقمة")
        if not re.search(r"^[^:\n]{2,60}[:：]\s*\S", c.lines[-1]):
            raise Stop("موضع التعريف المضاف غير محدد")
        c.lines += txt


def r_insert(c, m):
    if m.group("res"):
        return result(c, eff(c, m.group("sc") + m.group("sc2")), _qml(c, qi(m, "res")), m.group("sc") + m.group("sc2"))
    op_insert(c, m.group("a"), m.group("side"), m.group("b"), m.group("sc") + m.group("sc2"))


def sim(a, b):
    import difflib
    f = lambda t: re.findall(rf"[{AR}\d]+", norm(t))
    return difflib.SequenceMatcher(None, f(a), f(b), autojunk=False).ratio()


def result(c, path, txt, sc=""):
    """النص النهائي الذي تورده الحاشية بعد أمر جزئي («لتكون بالنص الآتي»)."""
    if re.search("صدر|ديباجة", sc):
        return do_lead(c, path, txt)
    if path:
        return do_edit(c, path, txt)
    cur = "\n".join(c.lines)
    if sim(cur, txt) >= 0.6 and 0.5 < len(txt) / max(1, len(cur)) < 2:
        return set_full(c, txt)
    raise Stop("موضع النص النهائي بعد التعديل غير محدد")


def set_full(c, txt):
    if re.search(r"\.{3,}|…|إلخ", txt):
        raise Stop("النص البديل مختصر في الحاشية")
    m = mark(txt.split("\n")[0])
    if m and sum(1 for x in txt.split("\n") if (mark(x) or [0])[0] == m[0]) == 1:
        if sum(1 for x in c.lines if (mark(x) or [0])[0] == m[0]) > 1:
            return do_edit(c, [m[:2]], txt)  # النص المورد فقرة واحدة مرقمة لا المادة كلها
    c.silent = c.trunc = False
    c.lines = [x.strip() for x in txt.split("\n") if x.strip()]
    m = re.match(r"^[\s(]*(?:ال)?مادة\s+[^:\n]{3,45}[:：]\s*(.*)$", c.lines[0])
    if m:
        c.lines = ([m.group(1)] if m.group(1) else []) + c.lines[1:]
    if not c.lines:
        raise Stop("نص بديل فارغ")


def do_lead(c, path, txt):
    s, e = lead_range(c, path)
    whole = re.search(r"\.{3,}|…", txt)
    txt = re.sub(r"\s*[(\"]?(?:\.{2,}|…)[.…\s)]*$", "", txt).strip()
    if re.search(r"\.{3,}|…|إلخ", txt):
        raise Stop("النص البديل مختصر في الحاشية")
    nl = [x.strip() for x in txt.split("\n") if x.strip()]
    if not whole and s == 0 and e == len(c.lines):
        raise Stop("الصدر غير محدد")
    if any(mark(x) for x in nl[(1 if path else 0):]):
        raise Stop("نص الصدر البديل يتضمن فقرات")
    if path:
        nl = new_para(c.lines, (s, e), "\n".join(nl))
    c.lines = c.lines[:s] + nl + c.lines[e:]


def do_tail(c, path, txt):
    s, e = locate(c.lines, path) if path else (0, len(c.lines))
    ch = children(c.lines, s + (1 if path else 0), e)
    if not ch:
        raise Stop("العجز غير محدد")
    k = [i for i in range(ch[-1][2] + 1, e) if not mark(c.lines[i])]
    if len(k) != 1 or k[0] != e - 1 or re.search(r"\.{3,}|…", txt):
        raise Stop("العجز غير محدد")
    c.lines[k[0]:e] = [x for x in txt.split("\n") if x.strip()]


def r_lead(c, m):
    p = eff(c, m.group("in"))
    (do_lead if re.search("صدر|ديباجة", m.group("w")) else do_tail)(c, p, _qml(c, qi(m)))


def r_ctx(c, m):
    p = eff(c, m.group("in"))
    locate(c.lines, p) if p else None
    c.ctx = p


def r_be(c, m):
    """«لتكون بالنص الآتي» بعد «عُدلت هذه المادة» أو بعد أمر جزئي."""
    sc = m.group("w") or ""
    p = labels_in(sc) or c.ctx or c.last
    txt = _qml(c, qi(m))
    if not p and not c.n:
        return set_full(c, txt)
    if not p and "الفقرة" in sc and not mark(txt):
        raise Stop("الفقرة المعدلة غير مسماة")
    if not p and "المادة" in sc:
        return set_full(c, txt)
    result(c, p or [], txt, c.lastsc)


def r_edit2(c, m):
    lbs = [label(x) for x in re.findall(r"\(\s*(" + K + r")\s*\)", m.group("ls"))]
    par = eff(c, m.group("in"))
    qs = re.findall(r"\d+", m.group("qs"))
    parts = split_paras(_qml(c, qs[0]), lbs) if len(qs) == 1 else [_qml(c, x) for x in qs]
    if len(parts) != len(lbs):
        raise Stop("عدد النصوص لا يطابق عدد الفقرات")
    for lb, t in zip(lbs, parts):
        do_edit(c, par + [lb], t)


def r_edit1(c, m):
    do_edit(c, eff(c, m.group("in")), _qml(c, qi(m)))


def r_del(c, m):
    lbs = [label(x) for x in re.findall(r"\(\s*(" + K + r")\s*\)", m.group("ls"))]
    if not lbs or None in lbs or len({x[0] for x in lbs}) > 1:
        raise Stop("الفقرات المحذوفة غير محددة")
    par = eff(c, m.group("in"))
    do_del(c, [par + [x] for x in lbs], bool(m.group("rn")))


def r_add(c, m):
    lb = label(m.group("lb")) if m.group("lb") else None
    do_add(c, eff(c, (m.group("in") or "") + " " + (m.group("in2") or "")), lb, _qml(c, qi(m)), bool(m.group("rn")))


def r_addn(c, m):
    par = eff(c, m.group("in"))
    lbs = [label(x) for x in re.findall(r"\(\s*(" + K + r")\s*\)", m.group("ls") or "")]
    qs = re.findall(r"\d+", m.group("qs"))
    if len(qs) == 1:
        nl = [x.strip() for x in _qml(c, qs[0]).split("\n") if x.strip()]
        k0 = mark(nl[0])
        if not k0:
            raise Stop("الفقرات المضافة غير مرقمة")
        parts, want = [], k0[1]
        for x in nl:
            y = mark(x)
            if y and y[0] == k0[0] and y[1] == want:
                parts.append(x)
                want += 1
            elif parts:
                parts[-1] += "\n" + x
    else:
        parts = [_qml(c, x) for x in qs]
    if lbs and len(lbs) != len(parts):
        raise Stop("عدد الفقرات المضافة لا يطابق المذكور")
    for i, t in enumerate(parts):
        do_add(c, par, lbs[i] if lbs else None, t, bool(m.group("rn")))


def r_append(c, m):
    op_append(c, m.group("a"), m.group("sc"))


def r_info(c, m):
    c.info += 1


def r_silent(c, m):
    c.silent = True


INL = "(?P<in>" + SC + ")"
OPS = [(re.compile(rx), fn) for rx, fn in [
    (SWAP + r"تعريف\s*" + QN("a") + SC + r"\s*محل\s*تعريف\s*" + QN("b") + SC, r_defswap),
    (EDIT + r"(?:ال)?تعريف\s*" + QN("a") + SC + BY + TXT + "(?P<q>" + Q + ")", r_defedit),
    (DEL + r"تعريف(?:ي)?\s*" + QN("a") + r"(?P<more>(?:\s*و\s*(?:تعريف)?\s*⟦\d+⟧)*)" + SC, r_defdel),
    (ADD + r"(?:ال)?تعريف(?:ات|ين)?\s*(?:جديد)?\s*" + SC + BY + r"\s*،?\s*(?:الاتي|التالي|الاتية|الاتيين)?" + SC + TXT + "(?P<qs>" + Q + r"(?:\s*[،.]?\s*و?\s*" + Q + ")*)", r_defadd),
    (SWAP + WD + QN("a") + r"\s*[،.]?\s*(?:محل|بدلا\s+من|بدلا\s+عن)\s*" + WD + QN("b") + "(?P<sc>" + SC + ")(?P<mn>" + MANY + ")(?P<sc2>" + SC + ")",
     lambda c, m: op_replace(c, m.group("a"), m.group("b"), m.group("sc") + m.group("sc2"), m.group("mn"))),
    (r"(?:ب|و)?استبدال\s*" + WD + QN("a") + "(?P<sc>" + SC + r")\s*،?\s*(?:بعبارة|بكلمة|لتكون|لتصبح|ب)\s*" + QN("b") + "(?P<mn>" + MANY + ")",
     lambda c, m: op_replace(c, m.group("b"), m.group("a"), m.group("sc"), m.group("mn"))),
    (EDIT + r"(?:عبارة|كلمة|مسمي|اسم)\s*" + QN("a") + "(?P<sc>" + SC + r")(?P<mn>" + MANY + ")" + BY + "(?:" + TXT + r"|\s*الي\s*)" + QN("b") + BY + "(?P<mn2>" + MANY + ")",
     lambda c, m: op_replace(c, m.group("b"), m.group("a"), m.group("sc"), m.group("mn") + m.group("mn2"))),
    (ADD + WD1 + QN("a") + "(?P<sc>" + SC + r")\s*،?\s*(?P<side>بعد|قبل)\s*" + WD + QN("b") + "(?P<sc2>" + SC + ")(?:" + BY + r"\s*[،.]?\s*" + BE + WHAT + AS + r"\s*:?\s*(?P<res>⟦\d+⟧))?", r_insert),
    (ADD + r"(?:عبارة|كلمة|جملة|النص\s+(?:الاتي|التالي)|العبارة\s+(?:الاتية|التالية))\s*" + QN("a") + r"\s*(?:الي|في)\s+(?P<sc>(?:نهاية|عجز|اخر)\s*(?:" + ART + "|" + FQ + LBX + SC + "|ها))", r_append),
    (ADD + r"(?:عبارة|كلمة|جملة|النص\s+(?:الاتي|التالي)|العبارة\s+(?:الاتية|التالية))\s*(?:الي|في)\s+(?P<sc>(?:نهاية|عجز|اخر)\s*(?:" + ART + "|" + FQ + LBX + SC + r"|ها))" + BY + TXT + QN("a"), r_append),
    (DEL + WD1 + QN("a") + r"(?P<more>(?:\s*،?\s*و\s*(?:عبارة|كلمة)?\s*⟦\d+⟧)*)(?P<sc>" + SC + ")(?P<mn>" + MANY + ")(?P<sc2>" + SC + ")",
     lambda c, m: op_delete(c, [m.group("a")] + re.findall(r"⟦(\d+)⟧", m.group("more")), m.group("sc") + m.group("sc2"), m.group("mn"))),
    (EDIT + r"(?P<w>صدر|ديباجة|عجز|نهاية)\s*(?P<in>" + "(?:" + ART + "|" + FQ + LBX + ")" + SC + ")" + BY + TXT + "(?P<q>" + Q + ")", r_lead),
    (EDIT + r"(?:الفقرتين|الفقرتان|الفقرات)\s*(?P<ls>(?:\(\s*" + K + r"\s*\)\s*،?\s*و?\s*){2,})" + INL + BY + TXT + "(?P<qs>" + Q + r"(?:\s*[،.]?\s*و?\s*" + Q + ")*)", r_edit2),
    (EDIT + r"(?P<in>" + FQ + LBX + SC + ")" + BY + TXT + "(?P<q>" + Q + ")", r_edit1),
    (DEL + r"(?:الفقرات\s+الفرعية|الفقرتين\s+الفرعيتين|الفقرة\s+الفرعية|الفقرتين|الفقرات|الفقرتان|الفقرة|البندين|البند)\s*(?:رقم\s*)?(?P<ls>(?:\(\s*" + K + r"\s*\)\s*،?\s*و?\s*)+)" + INL + BY + RN, r_del),
    (ADD + r"(?:فقرة|بند|فقره)\s*(?:فرعية\s*)?(?:جديدة|جديد)?\s*(?P<in>" + SC + r")\s*،?\s*(?:(?:تحمل|يحمل|رقمها|برقم|بالرقم|بترتيب|ترتيبها|يكون\s+ترتيبها|يكون\s+رقمها|رقم|هي)?\s*(?:الرقم|رقم|الترتيب|التسلسل)?\s*(?P<lb>" + LBX + "))?(?P<in2>" + SC + ")" + BY + SC + TXT + "(?P<q>" + Q + ")" + BY + RN, r_add),
    (ADD + r"(?:ثلاث|اربع|\(\s*\w+\s*\))?\s*(?:فقرتين|فقرات|الفقرتين|الفقرات|بندين)\s*(?:فرعيتين|جديدتين|جديدة|فرعية)?\s*(?:(?:تحملان|تحمل|برقمي|يكون\s+ترتيبهما|بالارقام|ترتيبها|ترتيبهما)?\s*(?:الرقمين|الارقام|الترتيبين|الرقم|الترتيب)?\s*(?P<ls>(?:\(\s*" + K + r"\s*\)\s*،?\s*و?\s*)+))?" + r"\s*(?:الاتية|الاتيتين|التالية|التاليتين)?" + INL + BY + r"\s*(?:اليها)?" + TXT + "(?P<qs>" + Q + r"(?:\s*[،.]?\s*و?\s*" + Q + ")*)" + BY + RN, r_addn),
    # تعديل ذكرته الحاشية ولم تورد نصه: لا يُدمج شيء ما لم يتبعه نص كامل للمادة
    (EDIT + "(?:نص )?" + r"(?:(?:صدر|عجز)\s+)?" + ART + r"\s*[،.]?\s*(?:وذلك\s*)?بموجب\s*(?:صدور\s+)?⟪\d+⟫\s*[.]?\s*(?=\n|$)", r_silent),
    # ما لا يغيّر نص هذه المادة
    (ADD + r"مادة\s+الي\s+اللائحة[^⟦]{0,200}⟦\d+⟧", r_info),
    (r"(?:و?تم\s+)?" + ADD + r"\(?\s*مادة\s*(?:جديدة)?\s*\)?(?:[^⟦\n]{0,200}?)(?:⟦\d+⟧|(?=\n|$))", r_info),
    (ADD + r"المادة\s*\([^()\n]*(?:مكرر|⟦\d+⟧)[^()\n]*\)[^⟦\n]{0,120}⟦\d+⟧", r_info),
    (r"الموافقة\s+علي\s+اعمال\s+احكام\s+هذه\s+المادة[^⟦]*", r_info),
    (r"صدر\s+بشان\s+هذه\s+المادة\s*⟪\d+⟫", r_info),
    (r"تم\s+تغيير\s+ترتيب\s+هذه\s+المادة\s+الي[^⟦]*", r_info),
    # سياق: «تعديل الفقرة (ك) وذلك بـ<أمر>»
    (EDIT + r"(?P<in>(?:(?:صدر|عجز)\s+)?(?:" + FQ + LBX + "|" + ART + ")" + SC + ")" + BY + r"\s*[،.]?\s*(?:وذلك)?\s*:?\s*(?=ب(?:احلال|اضافة|حذف|استبدال|تعديل|الغاء))", r_ctx),
    (EDIT + ART + BY + TXT + "(?P<q>" + Q + ")", lambda c, m: set_full(c, _qml(c, qi(m)))),
    (r"\s*[،.]?\s*" + BE + "(?P<w>" + WHAT + ")" + AS + r"\s*:?\s*(?P<q>" + Q + ")", r_be),
]]

FILL = re.compile(r"(?:⟪\d+⟫|و?(?:تم|جري|كان\s+اخرها)(?!\w)|(?:و?صدر|و?تضمن(?:\s+ما\s*يلي|\s+الاتي)?|المتضمن|القاضي|بالموافقة\s+علي|والمتضمن|و?نص\s+علي)(?!\w)|(?:و?وذلك\s*)?(?:بموجب|ب)(?:\s+صدور)?(?=\s*⟪)|وذلك(?!\w)|علي\s+النحو\s+(?:الاتي|التالي)|كما\s*(?:يلي|ياتي)|ما\s*يلي|وفقا\s+(?:للاتي|لما\s+يلي)|كالاتي|الاتي(?=\s*:)"
                  r"|(?:ب|و)?(?:تعديل|عدلت|عدل|يعدل|اعادة\s+صياغة|التعديل)\s+(?:علي\s+)?(?:احكام\s+)?" + ART + r"|(?:•\s*)?(?:المادة\s+(?:[ا-ي]+\s*){1,4}|الفقرة\s*\(\s*\w+\s*\)(?:\s*من\s+المادة\s*\(?[ا-ي\s]+\)?)?)(?=\n|:|-)|(?:و?يعمل\s+(?:به|بهذا\s+التعديل|بالتعديل|بها)?\s*(?:اعتبارا\s+)?من\s+تاريخ\s*\d+/\d+/\d+\s*ه*)"
                  r"|(?:(?<=[\n\s:])|^)(?:\d{1,2}|ه|[ا-ي])\s*[-–)](?=\s)|[-–•*،؛.:\s\u200c]|(?<=\s)و(?=\s))")


ROOT = Path(__file__).resolve().parent.parent
ROLE = re.compile(r"^(?:رئيسا?ً?ا?|عضوا?ً?ا?|عضوين|أعضاء|نائبا?ً?ا? للرئيس|عضوا?ً?ا? ونائبا?ً?ا? للرئيس)\s*\.?$")


def relay(t):
    """يعيد أسطرًا كسرها إخراج المصدر: صفة العضو في سطر مستقل، وتسمية الفقرة في سطر مستقل («أ-» ثم نصها). لا يغيّر حرفًا."""
    out = []
    for x in (y.strip() for y in t.split("\n")):
        if out and x and (ROLE.match(re.sub(f"[{DIA}]", "", x)) or re.fullmatch(r"(?:\d{1,2}|جـ|هـ|[أ-ي])\s*[-–]", out[-1])):
            out[-1] += " " + x
        elif x:
            out.append(x)
    return "\n".join(out)


@functools.lru_cache(None)
def order_text(uid):
    """نص الأداة المنشور في content/orders (المركز الوطني أو أم القرى): (النص بلا وسوم، رقم الأداة، سنتها الهجرية)."""
    d = json.loads((ROOT / f"content/orders/{uid}.json").read_text(encoding="utf-8"))
    b = re.sub(r"<br\s*/?>|</(?:p|div|li|tr|h\d)>", "\n", d.get("body") or "")
    b = re.sub("[\u200c\ufeff\u200f\u200e\u200b]", "", html.unescape(re.sub("<[^>]+>", "", b))).replace("\xa0", " ")
    b = re.sub(rf"ـ+(?=[{AR}])", "", b)  # تطويل الكتابة داخل الكلمة
    b = re.sub(r"(?m)^(\s*\W?(?:\d{1,2}|هـ|[أ-ي]))\s*_\s*", r"\1- ", re.sub("ـ{2,}", "ـ", b))
    b = "\n".join(x for x in (re.sub(r"[ \t]+", " ", y).strip() for y in b.split("\n")) if x)
    return b, str(d.get("number") or ""), str(d.get("hijri") or "")[:4]


def from_order(c, ref):
    """{المعرف:أوله…آخره}: نص حرفي من الأداة نفسها حين لا تورده الحاشية، بشرط أن تذكر الحاشية رقم الأداة وسنتها
    (والمعرف! حيث خلت الحاشية من الرقم وثبت بالقراءة أن الأداة هي التي عدّلت هذه المادة). المعرف#2 للموضع الثاني."""
    uid, _, rest = ref.strip("{}").partition(":")
    uid, sure, k = re.fullmatch(r"(\w+)(!?)(?:#(\d))?", uid).groups()
    txt, num, year = order_text(uid)
    nt = norm(c.note)
    if not sure and not re.search(r"(?<!\d)" + r"\s*/\s*".join(map(re.escape, norm(num).split("/"))) + r"(?!\d)", nt) or not sure and year not in nt:
        raise Stop("الأداة المنقول منها غير مذكورة في الحاشية: " + uid)
    a, _, b = rest.partition("…")
    i = -1
    for _ in range(int(k or 1)):
        i = txt.find(a, i + 1)
        if i < 0:
            raise Stop("مرجع الوصفة غير موجود في الأداة: " + ref)
    j = txt.find(b, i) if b else i
    if j < 0:
        raise Stop("مرجع الوصفة غير موجود في الأداة: " + ref)
    got = txt[i:j + len(b or a)]
    if len(re.findall(r"رسمنا بما|يقرر(?: ما يلي)?\s*:?\n|تعديل المادة|تعدل المادة", got)):
        raise Stop("مرجع الوصفة يتجاوز نص المادة: " + ref)
    lines = []
    for x in got.split("\n"):  # أسطر كسرها إخراج المصدر داخل الجملة
        if lines and not mark(x) and not re.match(r"[-–•]", x) and not re.search(r"[.:؛]$", lines[-1]):
            lines[-1] += " " + x
        else:
            lines.append(x)
    if uid not in c.src:
        c.src.append(uid)
    got = "\n".join(lines).strip(' \n"“”«»')
    if len(re.findall('["“”]', got)) % 2:  # إغلاق التنصيص قبل النقطة: ...".
        got = re.sub(r'["”]\s*(\.?)$', r"\1", got).replace("..", ".")
    c.q.append(got)
    return str(len(c.q) - 1)


def span(c, ref):
    """مرجع نص في الوصفة: رقم التنصيص في الحاشية، أو {أوله…آخره} أو {أوله…} إلى آخر الحاشية، لنص غير منصص (يؤخذ حرفيًا من الحاشية)،
    أو {م240:أوله…آخره} من حاشية مادة أخرى في النظام نفسه، أو {المعرف:أوله…آخره} من نص الأداة في content/orders."""
    if ref.isdigit():
        return ref
    m = re.match(r"\{(م\d+|[np\d][0-9a-f]{4,}!?(?:#\d)?):", ref)
    if m and m.group(1)[0] != "م":
        return from_order(c, ref)
    if m:
        c.src.append(m.group(1))
        keep, c.note = c.note, next(re.sub("[\u200f\u200e\u200c]", "", x["amendAr"]).replace("\xa0", " ") for x in
                                    json.loads((ROOT / f"content/laws/{c.lid}.json").read_text(encoding="utf-8"))["getArticles"]
                                    if x.get("articleNumber") == int(m.group(1)[1:]) and x.get("amendAr"))
        try:
            return span(c, "{" + ref[m.end():])
        finally:
            c.note = keep
    if ref[0] == "<":  # عبارة من نص المادة نفسها (للمستبدل والمحذوف والمرجع، لا للنص المدرج)
        a, _, b = ref.strip("<>").partition("…")
        cur = "\n".join(c.lines)
        i = cur.find(a)
        j = cur.find(b, i)
        if i < 0 or j < 0 or cur.count(a) != 1 and b:
            raise Stop("مرجع الوصفة غير موجود في المادة: " + ref)
        c.q.append(cur[i:j + len(b)] if b else a)
        return str(len(c.q) - 1)
    if "…" not in ref and ref.strip("{}") in c.note:
        c.q.append(ref.strip("{}"))
        return str(len(c.q) - 1)
    a, _, b = ref.strip("{}").partition("…")
    i = c.note.find(a)
    j = c.note.find(b, i) if b else (len(c.note) if "…" in ref else i)
    if i < 0 or j < 0 or c.note.count(a) != 1:
        raise Stop("مرجع الوصفة غير موجود في الحاشية مرة واحدة: " + ref)
    c.q.append(relay(re.sub(r'["”»]\s*\.?\s*$', "", c.note[i:j + len(b or a)]).strip(' \n"“”«»')))
    return str(len(c.q) - 1)


def rpath(s):
    out = [label(x) for x in s.split("/")] if s != "-" else []
    if None in out:
        raise Stop("مسار غير مفهوم في الوصفة: " + s)
    return [tuple(x) for x in out]


def psc(p):
    """صيغة الموضع التي تفهمها الدوال من مسار «1/ب»."""
    return "" if p == "-" else norm(" من ".join("الفقرة (%s)" % x for x in reversed(p.split("/"))))


def lit_sub(c, new, ref, last=False, nl=""):
    """إحلال أو حذف لعبارة <...> مأخوذة حرفيًا من المادة: تُعيَّن مرة واحدة بالضبط (أو آخر موضع مع last)."""
    cur, old = "\n".join(c.lines), nl + c.q[int(span(c, ref))]
    if cur.count(old) != 1 and not last:
        raise Stop("مرجع الوصفة مكرر في المادة: " + ref)
    i = cur.rfind(old)
    cur = cur[:i] + new + cur[i + len(old):]
    c.lines = [x for x in (re.sub(r" +([،؛.])", r"\1", re.sub(r"[ \t]{2,}", " ", y)).strip() for y in cur.split("\n")) if x]


def recipe(text, note, rec, lid=None, out=None):
    """ينفذ وصفة مكتوبة يدويًا لحاشية لا تفهمها القواعد. الأوامر (تفصلها ;):
    full ن | edit مسار ن | edits م1,م2 ن | add مسار|- ن [رقم] [renum] | del م1,م2 [renum] | rep جديد قديم [مسار|-] [all] | ins نص after|before مرجع [مسار]
    rm ن [مسار|-] [all] | lead مسار|- ن | tail مسار|- ن | app مسار ن | def اسم ن | defadd ن | defdel اسم | info | repeal (إلغاء المادة)
    cut ن (فصل آخر ن أسطر خاتمةً للمادة) | foot نص (بديل الخاتمة) | after مسار نص [تسمية] (فقرة مكررة)
    <نص> أو <أوله…آخره> عبارة من المادة نفسها للمستبدل أو المحذوف (تُعيَّن حرفيًا مرة واحدة)
    sub جديد <قديم> [last] | cutx <قديم> [last]: إحلال أو حذف حرفي بلا حدود كلمات (لوزارة...) | end نص (فقرة تُضاف في آخر المادة) | br <عبارة> (سطر جديد قبلها حيث التصق سطران في المصدر) وعكسه join <عبارة> | wrap (نص المادة كله يصير الفقرة 1)
    lin نص before|after <عبارة> [{تسمية}] (سطر غير مرقم، أو مكرر بتسميته) | heir (العبارة في المادة باسم الجهة السابق) | gone كلام (لم يعد للمادة نص مستقل، وكلامه يظهر للقارئ)
    lst نص <عبارة> (رمز فقرة يُضاف إلى قائمة إحالات) | lam جديد القديم (إحلال «للقديم» المتصل بلام الجر) | every الجديد القديم (كلمة معرفة أينما وردت) | hold سبب (لا يُدمج) | by معرف (أداة وسيطة يستند إليها الدمج ولم تذكرها الحاشية)
    out (dict): via الأدوات الوسيطة، وsrc معرفات الأدوات التي أُخذ منها النص، وheir، وgone.
    والنصوص المدرجة كلها بمراجع إلى الحاشية نفسها، وتخضع لشروط الدمج ذاتها.
    """
    if future(note):
        raise Stop("للتعديل تاريخ نفاذ لم يحل أو يتعذر التثبت منه")
    out = {} if out is None else out
    c = Ctx(text)
    c.src, c.lid = out.setdefault("src", []), lid
    c.note = re.sub("[\u200f\u200e\u200c\u200b\ufeff]", "", note).replace("\xa0", " ")
    try:
        c.q = quotes(c.note)[1]
    except Stop:
        c.q = []
    n = info = 0
    foot = []
    for op in [x.strip() for x in rec.split(";") if x.strip()]:
        a = re.findall(r"\{[^}]*\}|<[^>]*>|\S+", op)
        k, a = a[0], a[1:]
        if k == "info":
            info += 1
            continue
        if k == "repeal":
            return "", 1, 0
        if k == "gone":
            out["gone"] = op[5:].strip()
            return "", 1, 0
        if k == "heir":
            out["heir"] = True
            continue
        if k == "by":
            out.setdefault("via", []).append(a[0])
            order_text(a[0])
            continue
        if not c.lines:
            raise Stop("لا نص أصلي للمادة")
        opt = [x for x in a if x in ("all", "renum", "last")]
        a = [x for x in a if x not in opt]
        if k == "cut":  # آخر ن أسطر خاتمة للمادة مستقلة عن فقرتها الأخيرة
            foot = c.lines[-int(a[0]):] + foot
            c.lines = c.lines[:-int(a[0])]
            continue
        n += 1
        if k == "foot":  # نص بديل للخاتمة المقطوعة بـcut
            foot = [_qml(c, span(c, a[0]))]
        elif k == "after":  # فقرة «مكرر» بعد الفقرة المذكورة
            e = locate(c.lines, rpath(a[0]))[1]
            c.lines[e:e] = [(" ".join(a[2:]).strip("{}") + "- " if len(a) > 2 else "") + _qml(c, span(c, a[1]))]
        elif k == "full":
            set_full(c, _qml(c, span(c, a[0])))
        elif k == "edit":
            do_edit(c, rpath(a[0]), _qml(c, span(c, a[1])))
        elif k == "edits":
            lbs = [rpath(x)[-1] for x in a[0].split(",")]
            for lb, t in zip(lbs, split_paras(_qml(c, span(c, a[1])), lbs)):
                do_edit(c, rpath(a[0].split(",")[0])[:-1] + [lb], t)
        elif k == "add":
            do_add(c, rpath(a[0]), label(a[2]) if len(a) > 2 else None, _qml(c, span(c, a[1])), "renum" in opt)
        elif k == "adds":
            nl = [x for x in _qml(c, span(c, a[1])).split("\n") if x.strip()]
            k0, parts = mark(nl[0]), []
            for x in nl:
                y = mark(x)
                if y and y[:2] == (k0[0], k0[1] + len(parts)):
                    parts.append(x)
                else:
                    parts[-1] += "\n" + x
            for t in parts:
                do_add(c, rpath(a[0]), None, t, "renum" in opt)
        elif k == "del":
            do_del(c, [rpath(x) for x in a[0].split(",")], "renum" in opt)
        elif k == "end":
            c.lines += [x for x in _qml(c, span(c, a[0])).split("\n") if x.strip()]
        elif k == "br":
            lit_sub(c, "\n" + a[0].strip("<>"), a[0])
        elif k == "join":  # عكس br: سطر كسره إخراج المصدر داخل الجملة
            lit_sub(c, " " + a[0].strip("<>"), a[0], nl="\n")
        elif k == "wrap":
            if mark(c.lines[0]):
                raise Stop("أول المادة مرقم أصلًا")
            c.lines[0] = "1- " + c.lines[0]
        elif k == "lin":
            t = (a[3].strip("{}") + "- " if len(a) > 3 else "") + _qml(c, span(c, a[0]))
            i = next((j for j, x in enumerate(c.lines) if c.q[int(span(c, a[2]))] in x), None)
            c.lines[i + (a[1] == "after"):i + (a[1] == "after")] = [t]
        elif k in ("sub", "cutx"):  # sub جديد <قديم>: إحلال حرفي ولو اتصلت بالعبارة أداة جر أو امتدت أسطرًا؛ cutx <قديم>: حذفه
            k = {"sub": "rep", "cutx": "rm"}[k]
            lit_sub(c, _qml(c, span(c, a[0])).rstrip(".") if k == "rep" else "", a[k == "rep"], "last" in opt)
        elif k == "lam":  # العبارة المستبدلة متصلة بلام الجر: للوزارة ⟵ للهيئة
            w = _q(c, span(c, a[0])).strip()
            o = " ".join(a[1:]).strip("{}<>")
            if o[:2] != "ال":
                raise Stop("lam لعبارة معرفة فقط")
            w = "لل" + w[2:] if w[:2] == "ال" else "ل" + w
            now = re.sub(rf"(?<![{AR}{DIA}])([وف]?)لل" + words_rx(o[2:]) + rf"(?![{AR}])", lambda m: m.group(1) + w, "\n".join(c.lines))
            if now == "\n".join(c.lines):
                raise Stop("لم يتغير النص")
            c.lines = now.split("\n")
        elif k == "every":  # every الجديد القديم: إحلال كلمة معرفة أينما وردت في المادة، ومعها حروف الجر والعطف المتصلة
            w, o = (_qml(c, span(c, x)).strip() if x[0] in "{<" or x.isdigit() else x for x in a)
            if w[:2] != "ال" or o[:2] != "ال" or w not in c.note:
                raise Stop("every لكلمتين معرفتين من الحاشية")
            now = re.sub(rf"(?<![{AR}{DIA}])([وف]?(?:[بك]?ال|لل))" + words_rx(o[2:]) + rf"(?![{AR}])", lambda m: m[1] + w[2:], "\n".join(c.lines))
            if now == "\n".join(c.lines):
                raise Stop("لم يتغير النص")
            c.lines = now.split("\n")
        elif k == "hold":  # يُترك غير مدمج لسبب مراجَع
            raise Stop(" ".join(a).strip("{}"))
        elif k == "lst":  # إضافة رمز فقرة إلى قائمة إحالات: (ج،د،ز) ⟵ (ج،د،ز،ح)
            old = c.q[int(span(c, a[1]))]
            lit_sub(c, old + "،" + _qml(c, span(c, a[0])), a[1])
        elif k == "rep":
            op_replace(c, span(c, a[0]), span(c, a[1]), psc(a[2]) if len(a) > 2 else "", "all" if "all" in opt else "")
        elif k == "ins":
            op_insert(c, span(c, a[0]), {"after": "بعد", "before": "قبل"}[a[1]], span(c, a[2]), psc(a[3]) if len(a) > 3 else "")
        elif k == "rm":
            op_delete(c, [span(c, a[0])], psc(a[1]) if len(a) > 1 else "", "all" if "all" in opt else "")
        elif k == "lead":
            do_lead(c, rpath(a[0]), _qml(c, span(c, a[1])))
        elif k == "tail":
            do_tail(c, rpath(a[0]), _qml(c, span(c, a[1])))
        elif k == "app":
            op_append(c, span(c, a[1]), psc(a[0]))
        elif k == "def":
            i, name = defline(c, _q(c, span(c, a[0])))
            c.lines[i:i + 1] = def_new(c, i, name, _qml(c, span(c, a[1])))
        elif k == "defswap":
            i, name = defline(c, _q(c, span(c, a[1])))
            c.lines[i:i + 1] = def_new(c, i, None, _qml(c, span(c, a[0])))
        elif k == "defdel":
            i, _ = defline(c, _q(c, span(c, a[0])))
            if mark(c.lines[i]):
                raise Stop("حذف تعريف مرقم")
            del c.lines[i]
        elif k == "defadd":
            c.lines += def_new(c, None, None, _qml(c, span(c, a[0])))
        else:
            raise Stop("أمر غير معروف في الوصفة: " + k)
    if c.trunc and n:
        raise Stop("نص المادة المنقول من الهيئة مبتور")
    return "\n".join(x for x in c.lines + foot if x.strip(" .،؛")), n, info


def apply(text, note):
    """يرجع (النص بعد التعديل، عدد الأوامر المغيّرة للنص، عدد الملاحظات غير المغيّرة)؛ أو يرفع Stop بالسبب."""
    if future(note):
        raise Stop("للتعديل تاريخ نفاذ لم يحل أو يتعذر التثبت منه")
    c = Ctx(text)
    if not c.lines:
        raise Stop("لا نص أصلي للمادة")
    t, c.q = quotes(re.sub("[\u200f\u200e\u200c]", "", note).replace("\xa0", " "))
    inst = []

    def ins(m):
        inst.append(m.group(0))
        return f" ⟪{len(inst) - 1}⟫ "
    t = re.sub(INSTR, ins, t)
    t = re.sub(r"[ \t]+", " ", t)
    pos = 0
    while pos < len(t):
        for rx, fn in OPS:
            m = rx.match(t, pos)
            if m and m.end() > pos:
                before = c.info
                fn(c, m)
                g = m.groupdict()
                if fn is not r_ctx:
                    c.n += c.info == before and fn is not r_silent
                    c.lastsc = (g.get("sc") or "") + (g.get("sc2") or "") + (g.get("in") or "")
                    c.last = eff(c, c.lastsc)
                    c.ctx = []
                pos = m.end()
                break
        else:
            m = FILL.match(t, pos)
            if not m or m.end() == pos:
                raise Stop("كلام غير مفهوم آليًا: " + t[pos:pos + 90].replace("\n", " "))
            pos = m.end()
    if c.silent:
        raise Stop("الحاشية تذكر تعديلًا ولا تورد نصه")
    if not c.n and not c.info:
        raise Stop("الحاشية تذكر التعديل ولا تورد نصه")
    if c.trunc and c.n:
        raise Stop("نص المادة المنقول من الهيئة مبتور")
    return "\n".join(c.lines), c.n, c.info
