"""مطابقة الإحالات النظامية في نصوص PDF ذات الخطوط التالفة (ديوان المظالم) بأسماء وثائق المكتبة.

النص المستخرج من هذه الملفات تسقط منه حروف أو تنقلب فيه أجزاء الحروف المركبة (لا، لم، لح...) وتُرمَّز «ص» و«ش» بعلامة تالفة.
فلا يُعتمد على النص في ذاته، بل يُستعمل «هيكل» الاسم: الحروف المميِّزة بعد حذف الألف واللام والياء والهاء وما يشبهها،
وتوحيد السين والشين والصاد والضاد. والأرقام تُستخرج كما هي. ثم يُراجع كل ربط بصورة الصفحة قبل اعتماده.
"""
import difflib, re

DROP = set("اأإآلىيءؤئةهـ")
SAD = str.maketrans("شصض", "سسس")
ARTW = re.compile(r"(?:الماد|ملاد|املاد|ملو\s*�?\s*د|املواد|المواد|ملاد)")
NUMS = re.compile(r"\(\s*(\d{1,3}(?:\s*[،,و]\s*\d{1,3})*)\s*\)\s*من\s+(.*)")
CUT = re.compile(r"(?:�\s*ل\s*�\s*[شص]\s*ادر|ل�\s*[شص]\s*ادر|ال�?صادر|الصادر|باملر|بالمر|بقرار|بالأمر|بالقرار)")


def skel(s):
    s = s.translate(SAD)
    return "".join(c for c in s if "\u0621" <= c <= "\u064a" and c not in DROP)


class Matcher:
    def __init__(self, names):
        """names: {الاسم في المكتبة: slug}"""
        self.cands = [(skel(n), n, s) for n, s in names.items() if len(skel(n)) >= 5]

    def best(self, seg):
        k = skel(seg)
        if len(k) < 5:
            return None
        sc = []
        for ks, n, s in self.cands:
            r = difflib.SequenceMatcher(None, k, ks, autojunk=False).ratio()
            sc.append((r, len(ks), n, s))
        sc.sort(reverse=True)
        top = sc[0]
        nxt = next((x for x in sc[1:] if x[3] != top[3]), (0,))
        return {"name": top[2], "slug": top[3], "score": round(top[0], 3), "gap": round(top[0] - nxt[0], 3), "skel": k}


def refs(lines):
    """lines: نصوص أسطر «مستند الحكم» بالترتيب. يعيد [(أرقام المواد، مقطع اسم الوثيقة)]."""
    out = []
    for i, s in enumerate(lines):
        m = NUMS.search(s)
        if not m or len(s[:m.start()].strip()) > 16 or not ARTW.search(s[:m.start()] + " "):
            continue  # «مستند الحكم» قائمة يبدأ كل سطر فيها بلفظ المادة
        nums = [int(x) for x in re.findall(r"\d{1,3}", m.group(1))]
        seg = m.group(2)
        tail = seg + " " + (lines[i + 1] if i + 1 < len(lines) else "")
        if not CUT.search(seg) and i + 1 < len(lines) and not ARTW.search(lines[i + 1][:20]):
            seg += " " + lines[i + 1]
        c = CUT.search(seg)
        seg = seg[:c.start()] if c else seg
        if re.match(r"\s*(?:�\s*)?(?:ملادة|املادة|المادة|هذا|ذات)", seg):
            continue  # «الفقرة (2) من المادة...» أو «من هذا النظام»: لا اسم وثيقة
        dm = re.search(r"م\s*/\s*(\d{1,3})\s*\)", tail)
        dy = re.search(r"(1[34]\d\d)\s*هـ", tail)
        out.append((nums, seg.strip(), int(dm.group(1)) if dm else None, int(dy.group(1)) if dy else None, i))
    return out
