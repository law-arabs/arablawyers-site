#!/usr/bin/env python3
"""نصوص أحكام ديوان المظالم من ملفات PDF الرسمية (المدونات القضائية) ← أسطر كل حكم بحروفها وأحجام خطها.
الاستعمال: python3 tools/bog_text.py lines DIR OUT [الأجزاء الجزء]   (DIR فيه <رقم الملف في content/bog-ahkam.json.xz>.pdf)

جدول ToUnicode في هذه الملفات معيب (يقلب وصلات الحروف ويسقط بعضها)، لكن المجموعات كلها مكتوبة بخط واحد (AXtManal وBold، ومجموعة 1428 بخط Muna)
أشكاله ثابتة الأرقام، فيُقرأ رقم الشكل (CID) نفسه من الجدول MANAL المستخلص من صور الأشكال، وتُرتب الحروف من مواضعها على الصفحة.
لا يُستعمل التعرّف الضوئي، ولا يُصحح لفظ. وما فيه شكل غير معروف يُرد «\ufffd» فيُستبعد ملفه ولا يُنشر ناقصًا.
"""
import collections, json, lzma, multiprocessing, pathlib, re, sys, unicodedata

import pdfminer.pdffont
from pdfminer.encodingdb import name2unicode
from pdfminer.pdfdevice import PDFTextDevice
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import resolve1
from pdfminer.utils import apply_matrix_pt, mult_matrix, translate_matrix

MANAL = {i: chr(i + 29) for i in range(3, 36)}
MANAL.update({11: ")", 12: "(", 15: "،", 30: "؛", 34: "؟"})  # القوس بحسب جهة الكتابة
MANAL.update(zip(range(36, 62), "ءآأؤإئابةتثجحخدذرزسشصضطظعغ"))
MANAL.update({62: ",", 64: "", **dict(zip(range(65, 75), "فقكلمنهوىي")), **dict(zip(range(75, 83), "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652"))})
MANAL.update({93: "د", 95: "ئ", 96: "ئ", 97: "ئ", 98: "ا", 99: "ب", 100: "ب", 101: "ب", 102: "ة", 103: "ت", 104: "ت", 105: "ت", 106: "ث", 107: "ث", 108: "ث", 109: "ج", 110: "ج", 111: "ج",
              112: "ح", 113: "ح", 114: "ح", 115: "خ", 116: "خ", 117: "خ", 118: "د", 119: "ذ", 120: "ر", 121: "ز", 122: "س", 123: "ش", 124: "ص", 125: "ض", 126: "", 127: "", 128: "ط", 129: "ط", 130: "ط", 131: "ظ", 132: "ظ",
              134: "ع", 135: "ع", 136: "ع", 137: "غ", 138: "غ", 140: "ف", 141: "ف", 142: "ف", 143: "ق", 144: "ق", 145: "ق", 146: "ك", 147: "ك", 148: "ك", 149: "ل", 150: "ل", 151: "ل", 152: "م", 153: "م",
              154: "م", 155: "ن", 156: "ن", 157: "ن", 158: "ه", 159: "ه", 160: "ه", 161: "و", 162: "ى", 163: "ي", 164: "ي", 165: "ي", 166: "ض", 167: "بم", 169: "تج", 170: "تج", 171: "تح", 173: "تم",
              174: "تم", 175: "في", 176: "لا", 177: "لج", 178: "لح", 179: "لخ", 180: "لم", 181: "لم", 182: "لى", 183: "لي", 184: "مج", 185: "مح", 186: "مخ", 187: "مم", 191: "نم", 193: "ني", 194: "يم",
              133: "ظ", 139: "غ", 188: "مم", 189: "نج", 195: "يم", 196: "بر", 197: "بن", 198: "تر", 199: "تن", 202: "نر", 200: "ثر", 201: "لا", 204: "ير", 205: "ين", 209: "لله",
              168: "بم", 172: "تح", 190: "نج", 192: "نم", 203: "نن"})  # صورها الأخيرة، من سياقها: وبم، الفاتح، سامسونج، دونم، السنن
MANAL.update({83: "\u0651\u064e", 84: "\u0651\u064f", 85: "\u0651\u0650", 86: "\u0651\u064b", 87: "\u0651\u064c", 88: "\u0651\u064d", 89: "»", 90: "«", 91: "﴾", 92: "﴿"})
# مجموعة 1428هـ بخط Muna: لأشكالها أسماء لاتينية ثابتة في Encoding/Differences، فيُقرأ الاسم
MUNA = dict(x.split("=", 1) for x in """guillemotleft=ا DC3=ل L=م U=ا O=ي g=ش one=يم W=ة Edieresis=و d=ر K=ل twosuperior=ت emdash=ر u=و Eth=ب onesuperior=ي DLE=ف eth=ت F=ع N=ه radical=أ s=ن t=ه I=ق M=ن DC1=ق r=م threesuperior=ب oe=د v=ى Ecircumflex=ن onequarter=ه onehalf=ن DC2=ك multiply=ح US=س ellipsis=ة Acircumflex=م Yacute=س Scaron=ح approxequal=إ plusminus=1 nbspace=ت J=ك q=ل lslash=ج H=ف AE=. lessequal=2 c=ذ B=ص yen=4 scaron=خ minus=ج dieresis=، ocircumflex=لا Oslash=/ D=ط odieresis=لا A=ش z=ئ C=ض perthousand=ل braceleft=ض V=ب DEL=ص E=ظ X=ت underscore=لأ exclamdown=ء RS=خ endash=ذ p=ك Aacute=ه Q=أ o=ق greaterequal=3 Iacute=ي notequal=- l=ع product=8 Thorn=ط registered=( copyright=) Egrave=ى summation=7 brokenbar=ث partialdiff=6 quotedblleft=ز yacute=ش mu=5 mu1=5 infinity=0 e=ز guillemotright=ب a=خ ugrave=لإ pi=9 Lslash=ث R=ؤ Ydieresis=ع integral=: h=ص S=إ quotesinglbase=ق Y=ث middot=ف periodcentered=ف i=ض m=غ n=ف grave=ح zcaron=غ G=غ f=س threequarters=ئ quoteright=ص divide=ض quotedblright=س lozenge=ط logicalnot=آ j=ط thorn=ظ Atilde=ج Otilde=ح Z=ج Agrave=ث OE=خ fraction=غ florin=ؤ ydieresis=ظ quoteleft=ش T=ش Delta=ئ increment=ئ k=ظ quotedblbase=ك b=د w=ي DC4=م P=آ parenleft=لح quotesingle=لج asterisk=لم parenright=لخ less=لمخ ampersand=تج quotedbl=تج percent=تح uacute=لأ ucircumflex=لإ udieresis=لآ five=ين bracketleft=, backslash=, oslash=؛ ordfeminine=؛ ograve=« aring=» bullet=% currency=ﷺ Zcaron=ع Icircumflex=ً Idieresis=ٌ Igrave=ٍ Oacute=َ Ocircumflex=ُ apple=ِ Ograve=ّ bracketright=َّ asciicircum=ُّ Uacute=ْ question= daggerdbl= ring= g127=% g149=% g140=خ""".split())
MUNA.update({"space": " ", "y": "\u0651\u064c"})
# أشكال مجلدات 1428 الكاملة، من سياقها: بما، المحكمة، تقويم، تمديد، مملوك، للآخرين، المجلس، غير، إنما، المفوِّض
MUNA.update({"zero": "بم", "semicolon": "لمح", "period": "يم", "nine": "تم", "two": "مم", "x": "لآ", "colon": "لمج", "six": "ير", "slash": "نم", "equal": "\u0651\u0650",
             "Omega": "=", "trademark": "×", "acute": "+", "degree": "!", "questiondown": "•", "guilsinglright": "رضي الله عنه", "hungarumlaut": "˝"})
MUNA_CODE = {120: "لآ", 141: "%", 144: "%", 145: "ش", 148: "س", 152: "«", 153: "×"}  # رموز بلا أسماء: المهندس، 30%، الحوش

HAMZA = {37: {"ا": "آ"}, 38: {"ا": "أ"}, 39: {"و": "ؤ"}, 40: {"ا": "إ"}}
MARK = {37, 38, 39, 40, *range(75, 89)}
NUM = re.compile(r"[0-9]")


_init = pdfminer.pdffont.PDFSimpleFont.__init__


def _names(self, d, w, spec):
    """يحفظ أسماء أشكال الخط (رمز ← اسم)."""
    e, self.gn, n = resolve1(spec.get("Encoding")), {}, 0
    for x in resolve1(e.get("Differences", [])) if isinstance(e, dict) else ():
        if isinstance(x, int):
            n = x
        else:
            self.gn[n], n = x.name, n + 1
    _init(self, d, w, spec)


pdfminer.pdffont.PDFSimpleFont.__init__ = _names


def muna(font, cid):
    n = font.gn.get(cid)
    if n is None:
        if cid in (127, 140, 149):
            return MUNA["g%d" % cid]
        c = chr(cid)
        return next((v for k, v in MUNA.items() if _uni(k) == c), MUNA_CODE.get(cid, "\ufffd"))
    return MUNA.get(n, "\ufffd")


def _uni(k):
    try:
        return name2unicode(k)
    except Exception:
        return None


SIGN = {"\uf067": "ﷺ", "\uf068": "رضي الله عنه", "\uf069": "رضي الله عنها", "\uf06a": "رضي الله عنهم", "\uf06b": "رضي الله عنهما", "\uf072": "رحمه الله"}  # خط رموز مجمع الملك فهد


def mushaf(font, cid):
    """خط مصحف المدينة: لكل صفحة من المصحف خط ولكل كلمة رمز. لا تُقرأ الكلمة من رتبة رمزها: جُرّب ذلك فانزاحت الآيات في صفحات (29 و83 و93)، فتُترك لنصها في الملف الرسمي."""
    try:
        return " " if ord(font.to_unichr(cid)) & 0xFF == 0x20 else "¤"
    except Exception:
        return "¤"


class Dev(PDFTextDevice):
    def begin_page(self, page, ctm):
        self.g, self.im, self.bar, self.pv = [], 0, [], None

    def end_page(self, page):
        pass

    def paint_path(self, gstate, stroke, fill, evenodd, path):
        """شريط عنوان القسم مرسومًا في المجلدات: شكل من 16 نقطة يليه شكل من 13 أسفله بأربعين نقطة."""
        m = self.ctm
        v = (len(path), m[4], m[5]) if fill else None
        if v and self.pv and v[0] == 13 and self.pv[0] == 16 and abs(self.pv[2] - v[2] - 40) < 3 and 0 < v[1] < self.pw:
            self.bar.append(round(v[2] + 20))
        self.pv = v

    def render_image(self, name, stream):
        m = self.ctm
        self.im += 1
        if abs(m[0]) > 440 and 30 < abs(m[3]) < 60 and abs(m[4] + min(m[0], 0)) < 40:  # شريط عنوان القسم (صورة)
            self.bar.append(round(m[5] + abs(m[3]) / 2))

    def render_char(self, matrix, font, fontsize, scaling, rise, cid, ncs, graphicstate):
        w = font.char_width(cid) * fontsize * scaling
        m = mult_matrix((1, 0, 0, 1, 0, rise), matrix)
        x, y = apply_matrix_pt(m, (0, 0))
        x1, y1 = apply_matrix_pt(m, (w, 0))
        _, h = apply_matrix_pt(m, (0, fontsize))
        n = re.sub(r"^[A-Z]{6}\+", "", str(font.fontname or ""))
        if n.startswith("AXtManal") and isinstance(font, pdfminer.pdffont.PDFSimpleFont):  # الأرقام والعلامات بخط أحادي البايت في مجلدات 1435 وما حولها
            try:
                t = {0x60: "", 0x7C: "﴾", 0x7D: "﴿"}.get(cid) if cid in (0x60, 0x7C, 0x7D) else font.to_unichr(cid)
            except Exception:
                t = "\ufffd"
            if cid == 71 and t == "\ufffd":  # ألف منفصلة بلا مقابل في ToUnicode (مجلدات 1434)
                t = "ا"
            # همزة فوق الألف أو تحتها: علامة بلا عرض تُركَّب على الحرف المجاور
            cid = {"أ": 38, "إ": 40}[t] if t in ("أ", "إ") and not w else 71 if t == "ه" else -1
        elif n.startswith("AXtManal"):
            t = MANAL.get(cid, "\ufffd")
        elif n.startswith("Muna"):
            t = muna(font, cid)
            cid = 75 if t and "\u064b" <= t[0] <= "\u0652" else 71 if t == "ه" and font.gn.get(cid) == "onequarter" else -1
        elif n.startswith("QCF_P"):
            t, cid = mushaf(font, cid), -1
        else:
            try:
                t = font.to_unichr(cid)
            except Exception:
                t = "\ufffd"
            t, cid = SIGN.get(t, t), -1
        self.g.append((x, x1, y, abs(h - y), cid, t, n))
        return w


def order(gl):
    """أشكال السطر ← نصه بالترتيب المنطقي."""
    base, marks = [], []
    for q in gl:
        if q[5]:
            (marks if q[4] in MARK else base).append(q)
    base.sort(key=lambda q: -(q[0] + q[1]) / 2)
    cells = [[q, q[5], "", []] for q in base]
    for q in marks:
        c = q[0] + .12 * q[3]
        best = min(cells, key=lambda z: (abs((z[0][0] + z[0][1]) / 2 - c) - (z[0][1] - z[0][0]) / 2 + (0 if q[4] not in HAMZA or any(k in z[1] for k in HAMZA[q[4]]) else 1e3) + (50 if not z[1].strip() else 0)), default=None)
        if best is None:
            continue
        if q[4] in HAMZA:
            a = HAMZA[q[4]]
            k = next((k for k in a if k in best[1]), None)
            if k:
                best[1] = best[1].replace(k, a[k])
            else:
                best[1] += "\ufffd"
        else:
            best[2] += q[5]
            best[3].append((q[0], q[5]))
    for c in cells:  # وصلة من حرفين عليها حركتان: اليمنى للأول (بِمَا، تَمَّ، مُمَثِّل)
        v = sorted((m for m in c[3] if m[1] != "\u0651" and not (len(c[3]) == 2 and "\u0651" in m[1])), reverse=True)
        if len(c[3]) > 1 and v and (len(v) > 1 or len(c[3]) == 2 and "\u0651" in "".join(m[1] for m in c[3] if len(m[1]) > 1)) and re.fullmatch("[ء-ي]{2}", c[1]) and c[1] != "لا":
            c[3].remove(v[0])
            c[1], c[2] = c[1][0] + v[0][1] + c[1][1], "".join(m[1] for m in c[3])
    # الأرقام وما يصلها تُقرأ من اليسار
    out, i = [], 0
    T = [c[1] + "".join(sorted(c[2], reverse=True)) for c in cells]
    lat = lambda t: bool(re.fullmatch(r"[0-9A-Za-z]+", t))
    while i < len(T):
        if lat(T[i]):
            j = i
            while j + 1 < len(T) and (lat(T[j + 1]) or (T[j + 1] in ("/", ".", ",", "-", ":", "،") and j + 2 < len(T) and lat(T[j + 2]))):
                j += 1
            out += T[i:j + 1][::-1]
            i = j + 1
        else:
            out.append("هـ" if cells[i][0][4] == 71 and (i + 1 == len(T) or not re.match("[ء-ي]", T[i + 1])) else T[i])
            i += 1
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", "".join(out))).strip()


def page(g):
    """أسطر الصفحة من أعلاها: [النص، حجم الخط، أول x، آخر x، y، الخط]."""
    L = []
    for q in sorted((q for q in g if q[3] > 1), key=lambda q: -q[2]):
        if L and abs(L[-1][0] - q[2]) < .35 * q[3]:
            L[-1][1].append(q)
        else:
            L.append([q[2], [q]])
    out = []
    for y, gl in L:
        t = order(gl)
        if t:
            v = [q for q in gl if q[5].strip()] or gl
            s = collections.Counter(round(q[3], 1) for q in v).most_common(1)[0][0]
            f = collections.Counter(q[6] for q in v).most_common(1)[0][0]
            out.append([t, s, round(min(q[0] for q in v)), round(max(q[1] for q in v)), round(y, 1), f])
    return out


NOTE = re.compile("Hacen|GESST")
RULE = re.compile(r"حكمت|قررت|لذلك|ولكل ما تقدم|لهذه الأسباب|من أجل ذلك|والله الموفق|وبالله|وصلى الله")


def blocks(P):
    """أسطر الصفحات ← أقسام الحكم بين أشرطة العناوين: [[فقرات]]، ولكل فقرة [النص، عريض؟]."""
    B, prev = [[]], None
    size = collections.Counter(l[1] for p in P for l in p["l"]).most_common(1)
    size = size[0][0] if size else 0
    for n, p in enumerate(P):
        L = [l for l in p["l"] if not NOTE.search(l[5]) and l[4] > 45]
        while L and L[0][1] > 1.15 * size and L[0][4] > 600 and not re.search(r"\d", L[0][0]):  # اسم الباب في رأس الصفحة
            L.pop(0)
        if not L:
            continue
        body = [l for l in L if l[3] - l[2] > 200] or L
        left = collections.Counter(round(l[2] / 3) for l in body).most_common(1)[0][0] * 3
        y = 1e4
        for i, l in enumerate(L):
            cut = any(l[4] < h < y for h in p["h"]) or (i and y - l[4] > 3.1 * l[1])
            bold = "Bold" in l[5]
            if cut and prev and prev[0] < left0 + 14 and prev[1] == bold and not re.search(r"[.:؟»)\d]$", B[-1][-1][0] if B[-1] else "."):
                cut = False  # شريط رأس الصفحة أو فراغه في وسط الجملة
            if cut and B[-1]:
                B.append([])
            if B[-1] and prev and prev[0] < left0 + 14 and len(B) > 1 and (prev[1] == bold or not (RULE.search(l[0][:60]) or re.search(r"[.:؟؛]$|هـ$", B[-1][-1][0]))):
                B[-1][-1][0] += " " + l[0]
            else:
                B[-1].append([l[0], bold])
            prev, left0, y = (l[2], bold), left, l[4]
        # هامش الصفحة التالية يختلف عن هذه، فيُقاس قصر السطر بهامش صفحته
    return [b for b in B if b]


def read(path, part=0, of=1):
    """صفحات الملف، أو جزؤها part من of للمجلدات الكبيرة."""
    with open(path, "rb") as fh:
        doc = PDFDocument(PDFParser(fh))
        rm = PDFResourceManager()
        dev = Dev(rm)
        it = PDFPageInterpreter(rm, dev)
        P = []
        pg = list(PDFPage.create_pages(doc))
        for p in pg[len(pg) * part // of:len(pg) * (part + 1) // of]:
            dev.g, dev.im, dev.bar = [], 0, []
            x0, _, x1, _ = (float(v) for v in p.cropbox or p.mediabox)
            dev.pw = x1
            it.process_page(p)
            dev.g = [q for q in dev.g if x0 - 2 <= (q[0] + q[1]) / 2 <= x1 + 2]  # صفحتان متقابلتان في ملف واحد
            L = page(dev.g)
            dev.bar += [l[4] for l in L if "BLac" in l[5] and len(l[0]) < 3]  # عنوان قسم بخط زخرفي لا يُقرأ منه إلا النقطتان
            P.append({"l": [l for l in L if not ("BLac" in l[5] and len(l[0]) < 3)], "i": dev.im, "h": sorted(set(dev.bar), reverse=True), "b": [round(float(v)) for v in p.mediabox], "u": sorted({q[4] for q in dev.g if q[5] == "\ufffd"})})
    return P


def one(f):
    try:
        return int(f.stem), read(f)
    except Exception as e:
        return int(f.stem), repr(e)[:200]


if __name__ == "__main__" and sys.argv[1] == "lines":
    fs = sorted(pathlib.Path(sys.argv[2]).glob("*.pdf"))
    with multiprocessing.Pool(4) as pool, open(sys.argv[3], "w", encoding="utf-8") as o:
        for k, P in pool.imap_unordered(one, fs, 8):
            o.write(json.dumps([k, P], ensure_ascii=False) + "\n")
