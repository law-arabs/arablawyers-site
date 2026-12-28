#!/usr/bin/env python3
"""ينقل نظامًا أو لائحة من ملف PDF رسمي إلى خانة «منقولة من ملفات PDF رسمية» في مكتبة الأنظمة.

يُستعمل لما لا يتاح نصه الرسمي إلا ملفًا (لوائح هيئة الزكاة والضريبة والجمارك، الأنظمة الموحدة لمجلس التعاون).
  python3 tools/import_pdf.py extract FILE.pdf OUT.txt      استخراج للمراجعة فقط
  python3 tools/import_pdf.py import FILE.pdf --id 7100001 --title "..." --url رابط_الملف --page صفحة_النشر --publisher "..."
         [--kind نظام|لائحة] [--decree "..."] [--note "..."] [--items] [--until "بداية الملاحق"] [--accept "w1,w2"] [--dry] [--no-ocr]
- الأسطر تُبنى من مواضع الحروف في الصفحة، ولا يمر النص بأي نموذج لغوي، ولا يُضاف حرف ولا يُحذف إلا ما هو أثر إخراج
  (التطويل، الحركة الشبحية المكررة، الحواشي الصغيرة، أرقام الصفحات، فراغ مقحم داخل كلمة تحكم فيه القراءة الضوئية).
- الملف المصوَّر بلا طبقة نص يُرفض (لا تُستعمل القراءة الضوئية مصدرًا للنص).
- يُرفض النقل إذا لم تتسلسل المواد 1..ن، أو وُجدت كلمة لا تطابق استخراج pdftotext المستقل (إلا ما رُئي في صورة الصفحة ومُرِّر في --accept).
- تُحفظ بصمة SHA-256 للملف الأصلي (pdfSha256).
"""
import argparse, datetime, hashlib, json, os, re, sys, unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_law import INDEX, LAWS, build_law, ordinal, parse, validate  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = "منقولة من ملفات PDF رسمية"
ITEM = re.compile(r"^(أولاً|أولًا|ثانياً|ثانيًا|ثالثاً|ثالثًا|رابعاً|رابعًا|خامساً|خامسًا|سادساً|سادسًا|سابعاً|سابعًا|ثامناً|ثامنًا|تاسعاً|تاسعًا|عاشراً|عاشرًا)\s*[:：\-–]?\s*(.*)$")


def norm_line(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"(?<![\u0621-\u064A])هـ(?![\u0621-\u064A])", "ه\uE000", s)  # «هـ» حرف ترقيم أو اختصار للهجري: تبقى
    s = s.replace("ـ", "").replace("\uE000", "ـ")  # التطويل (الكشيدة) أداة إخراج لا حرف
    s = re.sub(r"[\u200c‎‏‪-‮⁦-⁩﻿]", "", s)
    return re.sub(r"[ \t\xa0]+", " ", s).strip()


LTR = re.compile(r"[0-9A-Za-z\u0660-\u0669\u06F0-\u06F9]+(?:[./:,\-%][0-9A-Za-z\u0660-\u0669\u06F0-\u06F9]+)*")
MIRROR = str.maketrans("()[]{}<>«»", ")(][}{><»«")


def logical(vis):
    """الحروف مرتبة من اليمين إلى اليسار تعطي ترتيبًا منطقيًا للعربية؛ تُعكس مقاطع الأرقام واللاتينية، وتُقلب الأقواس (انعكاس العرض)."""
    s = LTR.sub(lambda m: m.group(0)[::-1], vis)
    return s.translate(MIRROR)


NONJOIN = set("اأإآدذرزوؤ")
# رموز تحمل بها بعض خطوط ملفات الهيئة الشدة مع حركتها (تحقق منها بالنظر في صور الصفحات)
GLYPH_FIX = {"\u025C": "\u0651\u064E", "\u025E": "\u0651\u0650", "\uF0B7": "•"}


STREAM_MARKS = False
STRIP_MARKS = False
FIX_MADDA = False
SPLIT_JOINED = False


def is_mark(t):
    return bool(t) and unicodedata.combining(t[0]) > 0


def page_lines(pg, small=0.8, thr=0.15, thr2=0.4, ys=None):
    """يعيد بناء الأسطر من مواضع الحروف في الصفحة (لا من ترتيب طبقة النص الذي يفسده الضبط والمحاذاة)،
    ويُسقط الحروف الأصغر من 80% من الحجم الغالب (الحواشي وأرقام الإحالة إليها)."""
    chars, seen = [], set()  # seen: خط Lotus في مدونات 2025 مرسوم مرتين في الموضع نفسه (تثخين)
    for b in pg.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for sp in l["spans"]:
                pb = None
                for c in sp["chars"]:
                    if c["c"].strip():
                        k = (c["c"], *(round(v, 1) for v in c["bbox"]))
                        if k in seen:
                            continue
                        seen.add(k)
                    t = (*c["bbox"], GLYPH_FIX.get(c["c"], c["c"]), round(sp["size"], 1), (sp.get("color"), sp.get("font")))
                    if STREAM_MARKS and is_mark(c["c"]) and pb is not None:
                        t = t + (pb,)  # الحرف السابق في طبقة النص: حامل الحركة منطقيًا
                    elif c["c"].strip() and not is_mark(c["c"]):
                        pb = tuple(c["bbox"])
                    chars.append(t)
    if not chars:
        return []
    sizes = {}
    for c in chars:
        if c[4].strip():
            sizes[c[5]] = sizes.get(c[5], 0) + 1
    body = max(sizes, key=sizes.get) if sizes else 12
    chars = [c for c in chars if c[5] >= small * body]
    rows, cur, cy = {}, None, None
    for c in sorted(chars, key=lambda c: (c[1] + c[3]) / 2):  # تجميع الأسطر بتقارب المركز الرأسي (لا بتقريب ثابت يقسم السطر)
        y = (c[1] + c[3]) / 2
        if cur is None or y - cy > body * 0.4:
            cur = len(rows); rows[cur] = []; cy = y
        rows[cur].append(c)
        cy = (cy * (len(rows[cur]) - 1) + y) / len(rows[cur]) if c[4].strip() else cy
    out = []
    for k in sorted(rows):
        # شكل حرف بلا ترميز (�) يقع داخله حرف صفري العرض يحمل ترميزه: يُعطى الشكلُ ذلك الحرف
        bad = [c for c in rows[k] if c[4] == "\ufffd"]
        if bad:
            gone, nr = set(), []
            for c in rows[k]:
                if c[4] == "\ufffd":
                    z = [x for x in rows[k] if x[2] - x[0] < 0.3 and x[4].strip() and not is_mark(x[4]) and x[4] != "\ufffd" and c[0] < x[0] < c[2] and id(x) not in gone]
                    if len(z) == 1:
                        gone.add(id(z[0]))
                        c = (c[0], c[1], c[2], c[3], z[0][4], c[5])
                nr.append(c)
            rows[k] = [c for c in nr if id(c) not in gone]
        # في بعض الخطوط تُرمَّز «لا» المركبة فراغًا عريضًا تليه ألف (أو ألفان) صفرية العرض عند حافته اليسرى: تُعاد «لا»
        sps = sorted(c[2] - c[0] for c in rows[k] if c[4] == " ") or [0]
        msp = sps[len(sps) // 2]
        zal = [c for c in rows[k] if c[2] - c[0] < 0.3 and unicodedata.normalize("NFKC", c[4]) in ("ا", "أ", "إ", "آ")]
        used, repl, newrow = set(), {}, []
        for c in rows[k]:
            if c[4] == " " and c[2] - c[0] > 2.5 * msp + 1:
                z = [a for a in zal if abs(a[0] - c[0]) < 0.6 and id(a) not in used]
                if z:
                    for a in z:
                        used.add(id(a))
                    repl[id(c)] = [(c[0], c[1], c[2], c[3], "ل", c[5]), (c[2], z[0][1], c[2], z[0][3], z[0][4], z[0][5])]
        if repl:
            for c in rows[k]:
                if id(c) in repl:
                    newrow.extend(repl[id(c)])
                elif id(c) not in used:
                    newrow.append(c)
            rows[k] = newrow
        # وفي خطوط أخرى تُرمَّز «لا» المركبة ألفًا واحدة عريضة (نحو ثلاثة أضعاف عرض الألف): تُعاد «لا»
        aw = sorted(c[2] - c[0] for c in rows[k] if c[4] in ("ا", "أ", "إ", "آ") and c[2] - c[0] > 0.3) or [0]
        mal = aw[len(aw) // 2]
        if mal and len(aw) >= 3:
            nr = []
            for c in rows[k]:
                if c[4] in ("ا", "أ", "إ", "آ") and c[2] - c[0] > 2.2 * mal:
                    mid = (c[0] + c[2]) / 2
                    nr.append((mid, c[1], c[2], c[3], "ل", c[5]))
                    nr.append((c[0], c[1], mid, c[3], c[4], c[5]))
                else:
                    nr.append(c)
            rows[k] = nr
        # حرف صفري العرض عند الحافة اليمنى لحرف آخر: جزء من حرف مركب (لا، لم، مج...) يأتي منطقيًا بعد ذلك الحرف
        full = [c for c in rows[k] if c[2] - c[0] > 0.5 and c[4].strip() and not is_mark(c[4])]
        lamalef = {}
        for c in rows[k]:
            if c[2] - c[0] < 0.3 and c[4].strip() and not is_mark(c[4]) and unicodedata.normalize("NFKC", c[4]).isalpha():
                l_ = [d for d in full if abs(d[2] - c[0]) < 0.6]
                if l_:
                    host = min(l_, key=lambda d: abs(d[2] - c[0]))
                    # أجزاء الحرف المركب ترد في طبقة النص بعكس ترتيبها المنطقي (ح م ثم ل العريضة = «لمح»): يُقدَّم اللاحق
                    lamalef[id(host)] = unicodedata.normalize("NFKC", c[4]) + (lamalef.get(id(host)) or ""); lamalef[id(c)] = None
        base = [c for c in rows[k] if not is_mark(c[4]) and lamalef.get(id(c), 1) is not None]
        solid = [c for c in base if c[4] != " "]
        # فراغ «مُمدَّد» يغطي حروفًا (أثر الضبط في Word) لا يدل على حدود كلمة
        sw = sorted(c[2] - c[0] for c in base if c[4] == " ") or [0]
        med = sw[len(sw) // 2]
        base = [c for c in base if c[4] != " " or not any(min(c[2], d[2]) - max(c[0], d[0]) > (0.6 if (c[2] - c[0]) > 2.5 * med + 0.5 else 0.75 * (c[2] - c[0])) for d in solid)]
        marks = [c for c in rows[k] if is_mark(c[4])]
        cs = sorted(base, key=lambda c: -(c[0] + c[2]) / 2)
        att = {}
        for m in marks:  # الحركات صفرية العرض تُلحق بالحرف الذي يقع موضعها فوقه
            mx = (m[0] + m[2]) / 2
            cand = [i for i, c in enumerate(cs) if c[4] != " "]
            if not cand:
                continue
            j = min(cand, key=lambda i: 0 if cs[i][0] - 0.5 <= mx <= cs[i][2] + 0.5 else min(abs(cs[i][0] - mx), abs(cs[i][2] - mx)) + 1)
            if len(m) > 7:  # --stream-marks: موضع الحركة في الرسم لا يدل على حاملها في بعض الخطوط
                same = [i for i in cand if tuple(cs[i][:4]) == m[7]]
                if same:
                    att.setdefault(same[0], []).append(m[4])
                    continue
            if m[4] == "\u064B":  # تنوين الفتح يُرسم فوق الألف أو بجوارها، وموضعه المنطقي على الحرف الذي قبلها
                al = [i for i in cand if unicodedata.normalize("NFKC", cs[i][4])[-1:] in ("ا", "ى") and cs[i][0] - 4 <= mx <= cs[i][2] + 0.6]
                if al:
                    a_ = min(al, key=lambda i: abs((cs[i][0] + cs[i][2]) / 2 - mx))
                    if len(unicodedata.normalize("NFKC", cs[a_][4])) > 1:
                        j = a_  # «لا» حرف مركب: التنوين على اللام
                    elif a_ > 0 and cs[a_ - 1][4] != " ":
                        j = a_ - 1
            att.setdefault(j, []).append(m[4])
        t, prev = "", None
        for i, c in enumerate(cs):
            if c[4] == " ":
                t += " "; prev = c; continue
            if prev is not None and prev[4] != " " and prev[0] - c[2] > (thr2 if prev[4] in NONJOIN else thr) * c[5]:
                t += " "
            elif prev is not None and len(prev) > 6 and len(c) > 6 and prev[6] != c[6] and re.match(r"[\d.]", prev[4]) and re.match(r"[\d.]", c[4]):
                t += " "  # رقم البند (بلون أو خط مستقل) ملاصق لرقم في النص: لا يُدمجان في رقم واحد
            mk = "".join(sorted(att.get(i, []), key=lambda x: x != "\u0651"))
            ch = unicodedata.normalize("NFKC", c[4]) + (lamalef.get(id(c)) or "")
            t += (ch[:-1] + mk + ch[-1]) if (len(ch) > 1 and ch.endswith("ا") and "\u064B" in mk) else (ch + mk); prev = c
        t = " ".join(t.split())
        # تنوين فتح وقع على أول حرف من الكلمة التالية: يعاد إلى آخر الكلمة السابقة (قبل ألفها إن وُجدت)
        t = re.sub(r"([^\s\u064B])([اى]?)\s([^\s\d])\u064B", lambda m: m.group(1) + "\u064B" + m.group(2) + " " + m.group(3), t)
        t = norm_line(logical(t))
        t = re.sub(r"([\u064B-\u064D])([^\s\u064B-\u064D]{1,3}?)\1", r"\2\1", t)  # تنوين مكرر في كلمة واحدة (شبح في بعض الخطوط؛ يُرى تنوين واحد)
        t = re.sub(r"([\u064B-\u0652])\1+", r"\1", t)  # حركة مكررة على الحرف نفسه (شبح في بعض الخطوط)
        t = re.sub(r"\u0651([^\s\u064B-\u0652])\u0651", "\\1\u0651", t)  # شدة شبح على الحرف السابق للمشدد (يُرى في الصورة شدة واحدة)
        t = re.sub(r"^\.\s?(\d{1,2})\s?(?=\S)", r"\1. ", t)  # «1.» في أول السطر يُقلب مكانها أحيانًا: «. 1عدم»
        if t:
            out.append(t)
            if ys is not None:
                ys.append((min(c[1] for c in rows[k]), max(c[3] for c in rows[k])))
    return out


def okey(w):
    w = re.sub(r"[\u064B-\u0652\u0640\u0670]", "", unicodedata.normalize("NFKC", w))
    return w.translate(str.maketrans("أإآىة", "ااايه"))


def ocr_page(pg):
    """قراءة ضوئية مستقلة للصفحة (tesseract) تُستعمل حكمًا في الفراغات فقط، لا مصدرًا للنص."""
    import subprocess
    png = pg.get_pixmap(dpi=300).tobytes("png")
    cf = os.path.join(os.environ.get("OCR_CACHE", "/tmp/ocr-cache"), hashlib.sha256(png).hexdigest() + ".txt")
    if os.path.exists(cf):
        out = open(cf, encoding="utf-8").read()
    else:
        out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "ara"], input=png, capture_output=True).stdout.decode("utf-8", "replace")
        os.makedirs(os.path.dirname(cf), exist_ok=True)
        open(cf, "w", encoding="utf-8").write(out)
    ws = [okey(w) for w in re.findall(r"[\u0621-\u0652\u0640\u0670]+", out)]
    return set(ws), set(zip(ws, ws[1:]))


_VOCAB = None


def vocab():
    """مفردات مكتبة الأنظمة المنقولة رسميًا: يُعرف بها أن الجزأين كلمتان حقيقيتان فلا يُضمّان."""
    global _VOCAB
    if _VOCAB is None:
        import collections, glob
        _VOCAB = collections.Counter()
        for f in glob.glob(os.path.join(ROOT, "content", "laws", "*.json")):
            d = json.load(open(f, encoding="utf-8"))
            if d.get("law", {}).get("importedFrom") == "pdf":
                continue
            for a in d.get("getArticles", []):
                for w in re.findall(r"[\u0621-\u0652\u0640\u0670]+", (a.get("contentAr") or "")):
                    _VOCAB[okey(w)] += 1
    return _VOCAB


def fix_spaces(pg, lines, log):
    """فراغ مقحم داخل الكلمة (محاذاة موزعة في ملفات Word): تُضم الكلمتان إذا قرأتهما القراءة الضوئية للصفحة كلمة واحدة
    ولم تقرأهما كلمتين متجاورتين. لا يُضاف حرف ولا يُحذف؛ يُحذف الفراغ وحده."""
    O, P = None, None
    res = []
    for ln in lines:
        ws = ln.split(" ")
        i = 0
        out = []
        while i < len(ws):
            w = ws[i]
            if i + 1 < len(ws) and re.fullmatch(r"[\u0621-\u0652\u0640\u0670]+", w) and re.fullmatch(r"[\u0621-\u0652\u0640\u0670]+", ws[i + 1]) and w != "و":
                a, b = okey(w), okey(ws[i + 1])
                V = vocab()
                frag = len(a) == 1 or len(b) == 1 or a in ("ال", "وال", "بال", "فال", "كال", "لل", "الت", "الم", "الس", "الض", "الش", "الص")
                real = V[a] >= 2 and V[b] >= 2  # الجزآن كلمتان معروفتان في المكتبة
                if (frag or not real) and O is None:
                    O, P = ocr_page(pg)
                if (frag or not real) and (frag or (a, b) not in P) and ((a + b in O and (frag or not real)) or (V[a + b] >= 2 and (frag or not real))):
                    log.append(w + " " + ws[i + 1] + " ← " + w + ws[i + 1])
                    ws[i + 1] = w + ws[i + 1]
                    i += 1
                    continue
            out.append(w)
            i += 1
        res.append(" ".join(out))
    return res


def extract(pdf, ocr=False, log=None):
    import pymupdf
    doc = pymupdf.open(pdf)
    out = []
    for pg in doc:
        ls = [ln for ln in page_lines(pg) if not re.fullmatch(r"[\d\s\-–/]+|صفحة\s*\d+.*|امسح هذا الكود.*", ln)]  # أرقام الصفحات وتذييل رمز الاستجابة
        if ocr:
            ls = fix_spaces(pg, ls, log if log is not None else [])
        out.extend(ls)
    # بعض الملفات تخزن الأقواس بشكلها المرئي لا المنطقي: إذا غلب «)...(» على «(...)» في الملف كله تُقلب الأقواس
    if STRIP_MARKS:
        out = [re.sub(r"[\u064B-\u0652]", "", x) for x in out]
    if SPLIT_JOINED:  # فراغ ضيق لم يُرمَّز بين كلمتين: «حيالهاالمشار» ← «حيالها المشار» متى لم تُعرف الكلمة وعُرف جزآها وكان القسم وحيدًا
        V1 = vocab()
        OW, OP = set(), set()
        for pg in doc:
            a_, b_ = ocr_page(pg); OW |= a_; OP |= b_
        def sp(m):  # يُفصل فقط إذا قرأت القراءة الضوئية الجزأين كلمتين متتاليتين ولم تقرأ الكلمة ملتصقة
            w = m.group()
            if len(w) < 5 or V1[okey(w)] >= 1 or okey(w) in OW:
                return w
            cut = [i for i in range(2, len(w) - 1) if (okey(w[:i]), okey(w[i:])) in OP]
            if not cut and w[-2:] in ("في", "أو") and V1[okey(w[:-2])] >= 3:
                cut = [len(w) - 2]  # حرف جر أو عطف ملتصق بما قبله
            return w[:cut[0]] + " " + w[cut[0]:] if len(cut) == 1 else w
        out = [re.sub(r"[\u0621-\u064A]+", sp, x) for x in out]
    if FIX_MADDA:  # خط تُرمَّز فيه الشدة أو المد الزخرفي «آ» داخل الكلمة: تُحذف متى صارت الكلمة دونها معروفة ولم تكن معروفة بها
        V0 = vocab()
        def fm(m):
            w = m.group()
            if V0[okey(w)] >= 2:
                return w
            c = re.sub(r"(?<=[\u0621-\u064A])آ", "", w)
            c = re.sub(r"آ{2,}", "آ", c)
            return c if V0[okey(c)] >= 2 else w
        out = [re.sub(r"[\u0621-\u064A]*[\u0621-\u064A]آ[\u0621-\u064A]*", fm, x) for x in out]
        out = [re.sub(r"(?<=\S)آآ", "آ", x) for x in out]
        def cands(j):
            return [j, re.sub(r"آ{2,}", "آ", j), re.sub(r"(?<=[\u0621-\u064A])آ", "", j)]
        res = []
        for x in out:  # كلمة قسمها الضبط بفراغ وفيها «آ» زائدة: «الخا صآة» ← «الخاصة» متى عُرفت مجموعة ولم يُعرف جزؤها
            t = x.split(" "); i = 0; o = []
            while i < len(t):
                done = False
                if "آ" in " ".join(t[i:i + 3]):
                    for n in (3, 2):
                        if i + n <= len(t):
                            parts = t[i:i + n]
                            if all(V0[okey(q)] >= 2 for q in parts):
                                continue
                            for c in cands("".join(parts)):
                                if re.fullmatch(r"[\u0621-\u064A]+[،,.:؛]?", c) and V0[okey(c.rstrip("،,.:؛"))] >= 2:
                                    o.append(c); i += n; done = True; break
                        if done:
                            break
                if not done:
                    o.append(t[i]); i += 1
            res.append(" ".join(o))
        out = res
    txt = "\n".join(out)
    rev = len(re.findall(r"\)[^()\s]([^()\n]{0,38}[^()\s])?\(", txt)); nrm = len(re.findall(r"\([^()\s]([^()\n]{0,38}[^()\s])?\)", txt))
    if rev > 2 * nrm:
        out = [x.translate(str.maketrans("()", ")(")) for x in out]
    # رمز البند الحرفي «ج)» ينتقل قوسه إلى أول السطر: «( جنص» أو «( ج نص» ← «ج) نص»، متى كان ما بعد الحرف كلمة معروفة دونه
    V = vocab()
    ABJ = "أبجدهوزحطيكلمنسعفصقرشت"
    last, res = (None, -99), []
    for n, x in enumerate(out):
        m = re.match(r"^[()](\s?)([أبجدهوزحطيكلمنسعفصقرشت])(?![()])(\s)?\s*(.*)$", x)
        if m:
            w = re.match(r"[\u0621-\u0652]+", m.group(4))
            seq = ABJ.index(m.group(2)) == 0 or (last[0] == ABJ[ABJ.index(m.group(2)) - 1] and n - last[1] < 30)
            if m.group(3) or seq or (w and V[okey(w.group())] >= 2 and V[okey(m.group(2) + w.group())] < 2):
                x = m.group(2) + ") " + m.group(4)
                last = (m.group(2), n)
        res.append(x)
    out = res
    if sum(len(x) for x in out) < 200 * max(1, len(doc)) / 4:
        sys.exit("الملف بلا طبقة نص كافية (مصوَّر): لا يُنقل")
    return out


def squash(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).replace("\u0640", "")


AHEAD = re.compile(r"^\(?\s*(?:ال)?مادة\s+(.+?)\s*\)?\s*(?:[:：]\s*(.*))?$")
BIS = re.compile(r"^(.+?)\s*\(?\s*(مكرر(?:ة|اً|ًا)?(?:\s*\(?\s*\S+?\s*\)?)?)\s*\)?$")
SECH = re.compile(r"^(الباب|القسم|باب)\s+\S+")
CHAPH = re.compile(r"^(الفصل|الفرع)\s+\S+")
ITEMS = "أولاً|أولًا|ثانياً|ثانيًا|ثالثاً|ثالثًا|رابعاً|رابعًا|خامساً|خامسًا|سادساً|سادسًا|سابعاً|سابعًا|ثامناً|ثامنًا|تاسعاً|تاسعًا|عاشراً|عاشرًا"
PARA = re.compile(r"^(\d+\s*[-–.)/]|\(\d+\)|[أ-ي]\s?[)(\-–]\s|\([أ-ي]\)|(" + ITEMS + r")\b|[•▪●\-–]\s|\d+\s*$)")


def head(ln):
    """«المادة الثانية والثلاثون (مكرر): العنوان» ← (الرقم، مكرر أو None، العنوان أو None)، وإلا None."""
    m = AHEAD.match(ln)
    if not m or len(ln) > 160:
        return None
    h, title = m.group(1).strip(), (m.group(2) or "").strip() or None
    bis = None
    mb = BIS.match(h)
    if mb and "مكرر" in mb.group(2):
        h, bis = mb.group(1).strip().strip("()-– ").strip(), mb.group(2).strip("() ")
    n = ordinal(h)
    if not n:  # فراغ زائد داخل كلمة في الملف الأصلي: «الس ادسة»
        w = h.split()
        n = next((ordinal(" ".join(w[:j]) + " ".join(w[j:]).replace(" ", " ", 0)) for j in range(1, len(w)) if ordinal(" ".join(w[:j - 1] + [w[j - 1] + w[j]] + w[j + 1:]))), None)
        n = n and next(ordinal(" ".join(w[:j - 1] + [w[j - 1] + w[j]] + w[j + 1:])) for j in range(1, len(w)) if ordinal(" ".join(w[:j - 1] + [w[j - 1] + w[j]] + w[j + 1:])))
    if not n:
        w = h.split()
        for k in range(len(w) - 1, 0, -1):
            if ordinal(" ".join(w[:k])) and not title:
                if len(w) - k > 8:  # إحالة داخل النص لا عنوان مادة
                    return None
                n, title = ordinal(" ".join(w[:k])), " ".join(w[k:]).strip(" -–:")
                return (n, bis, title, True)
    return (n, bis, title, False) if n else None


def body_lines(lines):
    """يحذف الغلاف والفهرس: يبدأ من آخر ظهور لعنوان أول مادة (الفهرس يسبق النص)، ويُسقط أسطر النقاط."""
    lines = [l for l in lines if not re.search(r"\.{6,}", l)]
    firsts = [i for i, l in enumerate(lines) if (h := head(l)) and h[0] == 1 and not h[1]]
    if not firsts:
        return lines
    i = firsts[-1]
    while i > 0 and (SECH.match(lines[i - 1]) or CHAPH.match(lines[i - 1])) and len(lines[i - 1]) < 120:
        i -= 1
    return lines[i:]


def parse_pdf(lines):
    secs, chaps, arts = [], [], []
    cs = cc = None
    for ln in body_lines(lines):
        h = head(ln)
        if h and h[3] and arts and arts[-1]["paras"] and not arts[-1]["paras"][-1].endswith((".", ":", "؛")):
            h = None  # سطر يكمل جملة سابقة ويبدأ بإحالة إلى مادة
        if h:
            arts.append({"n": h[0], "bis": h[1], "title": h[2], "paras": [], "s": cs, "c": cc}); continue
        if SECH.match(ln) and len(ln) < 120 and not ln.endswith((".", "،", "؛")):
            secs.append(ln); cs = len(secs) - 1; cc = None; continue
        if CHAPH.match(ln) and len(ln) < 120 and not ln.endswith((".", "،", "؛")):
            chaps.append((ln, cs)); cc = len(chaps) - 1; continue
        if not arts:
            continue
        P = arts[-1]["paras"]
        if not P or PARA.match(ln) or P[-1].endswith((".", ":", "؛", "!", "؟", ":")):
            P.append(ln)
        else:
            P[-1] += " " + ln
    return secs, chaps, arts


def check_seq(arts):
    nums = [a["n"] for a in arts if not a["bis"]]
    if len(nums) < 3:
        return "عدد المواد أقل من 3"
    if nums != list(range(1, len(nums) + 1)):
        bad = next((i for i, n in enumerate(nums, 1) if n != i), None)
        return f"تسلسل المواد غير سليم عند الموضع {bad}: {nums[max(0, bad - 3):bad + 2]}"
    empty = [a["n"] for a in arts if not "".join(a["paras"]).strip()]
    return f"مواد بلا نص: {empty[:5]}" if empty else None


def words(s):
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"[\u064B-\u0652\u0640\u0670]", "", s)
    s = re.sub(r"\s+ا(?=\s|$)", "ا", s)  # pdftotext يفصل ألف تنوين الفتح عن كلمتها
    return re.findall(r"[\u0621-\u064A]+|\d+", s)


def ckey(w):
    """مفتاح المقارنة بين المحركين: تُحذف الألفات لأن pdftotext يعكس ترتيب حرفي «لا» المركبة في بعض الخطوط."""
    return re.sub("[اأإآ]", "", w)


def crosscheck(pdf, text):
    """تحقق مستقل: كل كلمة (وكل رقم) في النص المنقول يجب أن توجد في استخراج pdftotext (محرك آخر) للملف نفسه؛
    فيُكشف بها الدمج أو الفصل الخاطئ للكلمات وانعكاس الأرقام."""
    import collections, subprocess
    ref = subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", pdf, "-"], capture_output=True).stdout.decode("utf-8", "replace")
    rw = [ckey(w) for w in words(ref)]
    R = collections.Counter(rw)
    R.update(a + b for a, b in zip(rw, rw[1:]))  # كلمة فصلها pdftotext إلى جزأين متجاورين
    # pdftotext يكسر بعض الكلمات عند الحركات المنفصلة؛ نقبل الكلمة إذا وُجدت ملتصقة في النص المرجعي
    flat = re.sub(r"\s+", "", " ".join(words(ref)))
    miss = [w for w in collections.Counter(words(text)) if ckey(w) and not R[ckey(w)]]
    if miss:  # تنوين أو فراغ مقحم في استخراج pdftotext: تُقبل الكلمة إن وُجدت حروفها متتابعة يفصلها حرفان غير عربيين على الأكثر
        flat = re.sub("[اأإآ]", "", re.sub(r"[\u064B-\u0652\u0640\u0670]", "", unicodedata.normalize("NFKC", ref)))
        miss = [w for w in miss if not re.search(r"(?<![\u0621-\u064A])" + r"[^\u0621-\u064A\d]{0,2}".join(map(re.escape, ckey(w))) + r"(?![\u0621-\u064A])", flat)]
    return miss


ITEM_WORDS = ["أول", "ثاني", "ثالث", "رابع", "خامس", "سادس", "سابع", "ثامن", "تاسع", "عاشر", "حادي عشر", "ثاني عشر", "ثالث عشر",
              "رابع عشر", "خامس عشر", "سادس عشر", "سابع عشر", "ثامن عشر", "تاسع عشر", "عشرون"]
ITEMH = re.compile(r"^(أول|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر|حادي عشر|ثاني عشر|ثالث عشر|رابع عشر|خامس عشر|سادس عشر|سابع عشر|ثامن عشر|تاسع عشر|عشرون)(?:اً|ًا|ا)?\s*[:：\-–]\s*(.*)$")


def items_parse(lines):
    """وثيقة مرتبة بالبنود «أولًا: ... ثانيًا: ...» (لا بالمواد): كل بند مادة موسومة باسمه، والفهرس قبل النص يُتخطى."""
    lines = [l for l in lines if not re.search(r"\.{6,}", l)]
    def num(l):
        m = ITEMH.match(l)
        return (ITEM_WORDS.index(m.group(1)) + 1, m) if m else (None, None)
    firsts = [i for i, l in enumerate(lines) if num(l)[0] == 1]
    if not firsts:
        return [], [], []
    fake, labels = [], {}
    for l in lines[firsts[-1]:]:
        n, m = num(l)
        if n:
            labels[n] = re.match(r"^\S+(?:\s+عشر)?", l).group().rstrip(":：-–")
            rest = m.group(2).strip()
            if rest and len(rest.split()) <= 7 and not re.search(r"[.:،؛]$", rest):
                fake.append(f"المادة {ordinal_word(n)}: {rest}")  # عنوان البند
            else:
                fake.append(f"المادة {ordinal_word(n)}:")  # البند يبدأ بنصه مباشرة
                if rest:
                    fake.append(rest)
        else:
            fake.append(l)
    secs, chaps, arts = parse_pdf(fake)
    for x in arts:
        x["label"] = labels.get(x["n"])
    return secs, chaps, arts


def ordinal_word(n):
    W = ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة", "السابعة", "الثامنة", "التاسعة", "العاشرة", "الحادية عشرة",
         "الثانية عشرة", "الثالثة عشرة", "الرابعة عشرة", "الخامسة عشرة", "السادسة عشرة", "السابعة عشرة", "الثامنة عشرة", "التاسعة عشرة", "العشرون"]
    return W[n - 1]


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("extract"); e.add_argument("pdf"); e.add_argument("out")
    i = sp.add_parser("import"); i.add_argument("pdf")
    for k in ("--title", "--url", "--page", "--publisher"):
        i.add_argument(k, required=True)
    i.add_argument("--id", type=int, required=True); i.add_argument("--kind", default="لائحة"); i.add_argument("--decree", default="")
    i.add_argument("--note", default=""); i.add_argument("--items", action="store_true"); i.add_argument("--desc", default="")
    i.add_argument("--folder", default=FOLDER); i.add_argument("--dry", action="store_true")
    i.add_argument("--accept", default="", help="كلمات فاتت المحرك الثاني وتحقق منها بالنظر في صورة الصفحة، مفصولة بفاصلة")
    i.add_argument("--until", help="نص سطر يتوقف عنده النقل (بداية الملاحق/الجداول)")
    i.add_argument("--no-ocr", action="store_true", help="دون مطابقة الفراغات بالقراءة الضوئية")
    i.add_argument("--ocr-check", action="store_true", help="الملف يعكس فيه pdftotext الحروف المركبة: تُقبل الكلمة التي تطابق القراءة الضوئية، ويُرى الباقي في الصورة")
    for x in (e, i):
        x.add_argument("--strip-marks", action="store_true", help="تُحذف الحركات كلها (خطوط لا يدل فيها موضع الحركة على حاملها)؛ الحروف لا تتغير")
        x.add_argument("--split-joined", action="store_true", help="فصل كلمتين ملتصقتين لفراغ ضيق لم يُرمَّز (يُتحقق بالمفردات ثم بالمطابقة)")
        x.add_argument("--fix-madda", action="store_true", help="«آ» زائدة داخل الكلمة (رمز شدة أو زخرفة في بعض الخطوط)")
        x.add_argument("--stream-marks", action="store_true", help="تُلحق الحركة بالحرف السابق لها في طبقة النص (خطوط يقع رسم الحركة فيها على أول الكلمة)")
    a = ap.parse_args()
    global STREAM_MARKS, STRIP_MARKS, FIX_MADDA, SPLIT_JOINED
    STREAM_MARKS = a.stream_marks; STRIP_MARKS = a.strip_marks; FIX_MADDA = a.fix_madda; SPLIT_JOINED = a.split_joined

    if a.cmd == "extract":
        lines = extract(a.pdf)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{len(lines)} سطرًا ← {a.out}")
        return

    log = []
    lines = extract(a.pdf, ocr=not a.no_ocr, log=log)
    for x in log:
        print("ضمّ:", x)
    annex = False
    if a.until:
        k = next((j for j, l in enumerate(lines) if l.startswith(a.until) and j > len(lines) // 3), None)
        if k is None:
            sys.exit("لم يوجد سطر --until")
        lines, annex = lines[:k], True
    secs, chaps, arts = items_parse(body_lines(lines)) if a.items else parse_pdf(lines)
    err = check_seq(arts)
    if err:
        sys.exit(f"رُفض: {err}")
    full = "\n".join(p for x in arts for p in [x.get("title") or ""] + x["paras"])
    miss = [w for w in crosscheck(a.pdf, full) if w not in a.accept.split(",")]
    if miss and a.ocr_check:
        import pymupdf
        O = set()
        for pg in pymupdf.open(a.pdf):
            O |= ocr_page(pg)[0]
        miss = [w for w in miss if okey(w) not in O]
    if miss:
        sys.exit(f"رُفض: {len(miss)} كلمة لا تطابق الاستخراج المستقل: {miss}")
    lid = a.id
    sha = hashlib.sha256(Path(a.pdf).read_bytes()).hexdigest()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    S = [{"id": lid * 1000 + j, "lawId": lid, "sectionNumber": j + 1, "titleAr": t, "titleEn": None, "sortOrder": j} for j, t in enumerate(secs)]
    C = [{"id": lid * 1000 + 500 + j, "sectionId": (lid * 1000 + s_) if s_ is not None else None, "lawId": lid, "chapterNumber": j + 1,
          "titleAr": t, "titleEn": None, "sortOrder": j} for j, (t, s_) in enumerate(chaps)]
    seen, A = set(), []
    for x in arts:
        aid = lid * 10000 + x["n"] + (5000 if x["bis"] else 0)
        while aid in seen:
            aid += 100
        seen.add(aid)
        A.append({"id": aid, "lawId": lid, "sectionId": (lid * 1000 + x["s"]) if x["s"] is not None else None,
                  "chapterId": (lid * 1000 + 500 + x["c"]) if x["c"] is not None else None, "articleNumber": x["n"],
                  "articleTitleAr": x.get("title"), **({"bis": x["bis"]} if x["bis"] else {}), **({"label": x["label"]} if x.get("label") else {}),
                  "articleTitleEn": None, "contentAr": "\n".join(x["paras"]), "notesAr": None})
    slug = re.sub(r"\s+", "_", re.sub(r"[^\w\s\u0600-\u06FF]", "", a.title)).strip("_")
    while len(slug.encode()) > 180 and "_" in slug:
        slug = slug.rsplit("_", 1)[0]
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    if any(x["slug"] == slug and x["id"] != lid for x in idx):
        slug += "_" + a.publisher.split()[0]
    meta = {"id": lid, "slug": slug, "titleAr": a.title, "titleEn": None,
            "descriptionAr": a.desc or f"نص {a.title} كما في الملف الرسمي المنشور في {a.publisher}، مرتبًا بالمواد ({len(A)} {'مواد' if 3 <= len(A) <= 10 else 'مادة'}).",
            "sourceUrl": a.page, "pdfUrl": a.url, "pdfPublisher": a.publisher, "pdfSha256": sha, "importedFrom": "pdf",
            "boeFolder": a.folder, "boeKind": a.kind, "sortOrder": 100 + len(idx), "updatedAt": now,
            **({"boeDecree": a.decree} if a.decree else {}), **({"pdfNote": a.note} if a.note else {}), **({"hasAnnex": True} if annex else {}),
            "textStatus": {"text": "النص المعروض هو نص الملف الرسمي كما نشرته الجهة (بما فيه من تعديلات أدرجتها في الملف حتى تاريخ نشره)، دون حواشي التعديل.", "url": a.url, "urlTitle": "الملف الرسمي (PDF)"}}
    if a.dry:
        for x in A[:3] + A[-2:]:
            print(x["articleNumber"], x.get("bis") or "", x["articleTitleAr"], "|", x["contentAr"][:300].replace("\n", " ⏎ "))
        print(f"[تجربة] {a.title}: {len(A)} مادة، {len(S)} باب، {len(C)} فصل")
        return
    (LAWS / f"{lid}.json").write_text(json.dumps({"law": meta, "getSections": S, "getChapters": C, "getArticles": A, "getAttachments": []}, ensure_ascii=False, indent=1), encoding="utf-8")
    idx = [x for x in idx if x["id"] != lid] + [meta]
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"تم: {a.title} — {len(A)} مادة")


if __name__ == "__main__":
    main()
