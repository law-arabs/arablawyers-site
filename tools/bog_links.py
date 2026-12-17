"""مبادئ المحكمة الإدارية العليا: «مستند الحكم» ← أنظمة المكتبة وموادها (يستدعيه tools/doc_links.py).

لكل مبدأ: مقطع «مستند الحكم» (موضعه من فراغات الصفحة)، واسم الوثيقة من القراءة الضوئية لصورة المقطع،
وأرقام المواد ورقم أداة الإصدار وسنتها من طبقة نص PDF. الربط بالنظام: متى طابق الاسم وثيقة في المكتبة.
الربط بالمادة: متى اتفق المصدران في ترتيب المدخلات وعدد الأرقام، ووافق إصدارُ النظام في المكتبة رقمَ الأداة وسنتها.
"""
import difflib, re
import bog_ocr as O
import garbled_ref as G


def _canon(s):
    s = re.sub(r"[\u064b-\u0652\u0640]", "", s)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


class Names:
    def __init__(self, I):
        self.c = sorted(((_canon(n), s) for n, s in I.names.items()), key=lambda x: -len(x[0]))

    def match(self, seg):
        seg = _canon(seg)
        best = (0, None, "")
        for n, s in self.c:
            if not n.startswith(seg[:4]):
                continue
            head = seg[:len(n) + 2]
            r = difflib.SequenceMatcher(None, head[:len(n)], n, autojunk=False).ratio()
            # يجب ألا يتبع الاسمَ في المقطع كلمةٌ تجعله اسمًا آخر أطول (إلا الصادر ونحوها)
            rest = seg[len(n):].strip()
            if rest and not re.match(r"(الصادر|بالمرسوم|بقرار|وتعديلاته|ولائحته|[،.(]|$)", rest):
                r -= 0.2
            if r > best[0]:
                best = (r, s, n)
        return best[1] if best[0] >= 0.92 else None


def run(I, laws, dump, ocrres):
    import doc_links as D
    meta = {d["meta"]["slug"]: d["meta"] for d in laws}
    N = Names(I)
    out, stats = {}, {"blocks": 0, "named": 0, "aligned": 0}
    for i, r in (ocrres or {}).items():
        if not r or not r.get("B"):
            continue
        stats["blocks"] += 1
        pn, yT, yB, H = r["B"]
        rows = [s for p, y, s in sorted(dump.get(str(i), {}).get("l", []), key=lambda x: (x[0], -x[1])) if p == pn and yB <= y <= yT]
        eo = O.ocr_entries(r["ocr"])
        ep = O.pdf_entries(rows)
        blk = " ".join(O.dec(s) for s in rows)
        nums_in = {int(x) for x in re.findall(r"\d{1,5}", blk)}
        years = {int(x) for x in re.findall(r"1[34]\d\d", blk)}
        lw, arts = [], []
        slugs = [N.match(e["name"]) for e in eo]
        for s in slugs:
            # لا يُربط بنظام إذا ذكر المقطع سنوات إصدار ليس بينها سنة الإصدار الذي في المكتبة (نسخة سابقة من النظام)
            y = D.lib_decree(meta[s])[1] if s else None
            if s and s not in lw and (y is None or not years or any(abs(y - x) <= 1 for x in years)):
                lw.append(s)
        if lw:
            stats["named"] += 1
        # تقابل المدخلات بالترتيب؛ وعدد أرقام كل مدخل في القراءة الضوئية يطابق طبقة النص (إلا إذا لم تقرأ الضوئية أرقامه)
        num_eo = list(zip(eo, slugs))
        if num_eo and len(num_eo) == len(ep) and all(p is None or e["count"] in (0, len(p)) for (e, _), p in zip(num_eo, ep)):
            stats["aligned"] += 1
            for (e, s), p in zip(num_eo, ep):
                if p is None or not s or e["para"] or not D.version_in(meta[s], nums_in, years):
                    continue
                for n in p:
                    if n in I.by_slug[s]["nums"] and [s, n] not in arts:
                        arts.append([s, n])
        if lw:
            out[int(i)] = {"laws": lw, "arts": arts}
    print("bog", stats)
    return out
