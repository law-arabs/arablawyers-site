#!/usr/bin/env python3
"""قرارات لجان الفصل والاستئناف في منازعات الأوراق المالية (crsd.gov.sa، قسم «البيانات المفتوحة») ← content/crsd/*.json.gz.
الاستعمال: python3 tools/crsd.py fetch a 4330 1300 DIR | python3 tools/crsd.py build DIR
الملفات PDF من Word أو Acrobat، وجدول ToUnicode فيها معيب في خط Calibri: الحروف المركبة (في، ير، لى…) مرسومة بشكل بلا نقط ونقطها
علامات مستقلة، فيخرج النص مبتورًا. لذلك يُقرأ رقم الشكل (GID) نفسه، وهو ثابت في كل الملفات، ثم تُركّب الحروف من الشكل ونقطه.
ويُرتَّب السطر من مواضع الحروف على الصفحة لا من ترتيبها في الملف. لا يُستعمل التعرّف الضوئي، ولا يُصحَّح لفظ في النص إلا «تر» و«نز»
المرسومتين بشكل واحد في Traditional Arabic (الدالة _nz).
"""
import collections
import json
import pathlib
import re
import sys
import unicodedata

BASE = {"a": "https://crsd.gov.sa/ar/OpenData/AppealDecisions/Documents/", "r": "https://crsd.gov.sa/ar/OpenData/ResolutionDecisions/Documents/"}

# أشكال Calibri غير المعرّفة في ملفات Acrobat (قُرئت من صورها)
GID = {5677: "ي", 5611: "ي", 5644: "ي", 5842: "ي", 5875: "ي", 5809: "ي", 5678: "ي", 5876: "ي", 5645: "ي", 5612: "ي", 5524: "و", 5590: "ب", 5821: "ب", 5788: "ب", 5505: "ر",
       5506: "ز", 5947: "ك", 5927: "ك", 5987: "ك", 5967: "ك", 5691: "ت", 5711: "ن", 6043: "إ", 6045: "إ", 5523: "ؤ", 6157: "ً", 6158: "ٌ", 6159: "ٍ", 6160: "َ", 6161: "ُ",
       6162: "ِ", 6163: "ّ", 6164: "ْ", 4625: "ً", 4626: "ٌ", 4627: "ٍ", 4628: "َ", 4629: "ُ", 4630: "ِ", 4631: "ّ", 4632: "ْ", 4697: "َّ", 6224: "َّ", 4698: "ُّ", 6225: "ُّ", 4699: "ِّ", 6226: "ِّ",
       4701: "ًّ", 6228: "ًّ", 4696: "ٍّ", 4695: "ٌّ", 6330: "لا", 6331: "لا", 6334: "لا", 6335: "لا", 5458: "لآ", 5459: "لأ", 5460: "لإ", 5461: "لا", 5462: "لآ", 5463: "لأ", 5464: "لإ", 5465: "لا",
       5466: "الله", 5469: "لله", 4815: "خ", 4465: "", 5311: "ه", 894: "(", 895: ")", 896: "[", 897: "]", 872: "«", 873: "»",
       5740: "ت", 5741: "ث", 5623: "ب", 5656: "ب", 5739: "ب", 5854: "ب", 5775: "ي", 5760: "ن", 5721: "ئ", 5887: "ك", 5907: "ك", 6239: "ه", 4719: "آ", 5467: "لله", 877: "/", 849: "!", 6242: "٬"}
TABLES = {k: {int(g): t for g, t in v.items()} for k, v in json.loads((pathlib.Path(__file__).parent / "crsd_gid.json").read_text(encoding="utf-8")).items()}
DOT1 = {6247: 1, 6248: 2, 6251: 3, 6261: 3, 6292: -1, 6293: -2, 6301: -2, 6269: "ء"}
TOOTH = {1: "ن", 2: "ت", 3: "ث", -1: "ب", -2: "ي", "ء": "ئ"}
LIG = {}  # الشكل ← (الحرف الأول بحسب نقطه، نوع الثاني)
for ids, first, second in [((6338,), TOOTH, "ر"), ((6339, 6340), {0: "س", 3: "ش"}, "ر"), ((6341, 6342), {0: "ص", 1: "ض"}, "ر"), ((6348,), TOOTH, "ن"), ((6349, 6350), TOOTH, "ى"),
                           ((6352, 6353), {0: "ح", 1: "خ", -1: "ج"}, "ى"), ((6354, 6355), {0: "س", 3: "ش"}, "ى"), ((6356, 6357), {0: "ص", 1: "ض"}, "ى"), ((6358, 6359), {0: "ط", 1: "ظ"}, "ى"),
                           ((6360, 6361), {0: "ع", 1: "غ"}, "ى"), ((6362, 6363), {1: "ف", 2: "ق"}, "ى"), ((6364, 6365, 6366, 6367), {0: "ك"}, "ى"), ((6368, 6369, 6370, 6371), {0: "ل"}, "ى"),
                           ((6372, 6373), {0: "م"}, "ى"), ((6374, 6375), {0: "ه"}, "ى")]:
    for g in ids:
        LIG[g] = (first, second)
MIRROR = str.maketrans("()[]{}«»<>", ")(][}{»«><")
SKIP = {6247, 6248, 6251, 6261, 6292, 6293, 6301, 6269}


def lig(g, ds):
    """يركّب الحرفين من الشكل ونقطه (من اليمين إلى اليسار)؛ ويعيد None إن لم تطابق النقط حرفًا."""
    first, second = LIG[g]
    ds = [DOT1[d] for d in ds]
    ds = [d for i, d in enumerate(ds) if i == 0 or d != ds[i - 1] or second in "رن"]
    if second == "ى" and ds == ["ء"] and 0 in first:
        return first[0] + "ئ"
    if ds and ds[0] in first and not (second == "ى" and ds[0] == -2 and len(ds) == 1 and 0 in first):
        a, ds = first[ds[0]], ds[1:]
    elif 0 in first:
        a = first[0]
    elif first is TOOTH and second == "ى" and ds == [-2]:
        return None
    else:
        return None
    if second == "ر":
        return a + ("ز" if ds == [1] else "ر") if ds in ([], [1]) else None
    if second == "ن":
        return a + "ن" if ds in ([], [1]) else None
    return a + {(): "ى", (-2,): "ي", ("ء",): "ئ"}[tuple(ds)] if tuple(ds) in {(), (-2,), ("ء",)} else None


def calibri(font_chars):
    """الخط بلا اسم أو باسم مستعار: هل أرقام أشكاله هي أشكال Calibri؟"""
    known = {4712: "ا", 5218: "ل", 5247: "م", 4722: "ا", 5273: "ن", 4900: "د", 5335: "و", 5318: "و", 5043: "ع", 4915: "ر"}
    hit = [unicodedata.normalize("NFKC", chr(u)) == known[g] for g, u in font_chars if g in known]
    return len(hit) > 3 and sum(hit) / len(hit) > .8


CALNUM = {**{b + i: d for b, ds in ((1004, "0123456789"), (4466, "٠١٢٣٤٥٦٧٨٩")) for i, d in enumerate(ds)}, 853: ",", 855: ":", 856: ".", 876: "/", 882: "-", 884: "–"}


def digits(font, v, alm):
    """أرقام الخطوط اللاتينية والعربية في مواضع ثابتة من كل خط؛ فإن خالفها ترميز الملف قُدّم الموضع عليه، لأن المبلغ والتاريخ
    المقروءين خطأً أسوأ من قرار غير منشور."""
    if alm or re.search("Mohanad|Calibri", font):
        return {b + i: str(i) for b in ((48,) if alm or "Mohanad" in font else (1004, 4466)) for i in range(10)}
    if not re.search("Traditional|Times New|TimesNew|Arial", font):
        return {}
    ok = {b: sum(n for i in range(10) for t, n in v.get(b + i, {}).items() if t == str(i)) for b in (17, 19)}
    n = sum(sum(v.get(g, {}).values()) for g in range(17, 29))
    shifted = sum(v.get(17 + i, {}).get(str(i), 0) for i in range(2, 10))
    # الفاصلة والنقطة والمائلة قد تُقرأ رقمًا فيزيد المبلغ خانة: (1,557,680) ← 15557,680
    sep = {g: t for g, t in ((15, ","), (16, "-"), (17, "."), (18, "/")) if (g < 17 or shifted < 3) and any(x.isdigit() for x in v.get(g, {}))}
    if "Traditional" not in font and sum(ok.values()) > .9 * n:  # ترميز سليم، وقد تجتمع في الملف نسختان من الخط باسم واحد
        return sep
    more = (205,) if "Traditional" in font else (761,)
    return {**sep, **{b + i: str(i) for b in (19, *more) for i in range(10)}}


def families(doc):
    """خط الملف ← جدول أشكاله. أرقام الأشكال ثابتة في كل خط، وجدول ToUnicode يختل في بعض الملفات (التطويل يُقرأ حرفًا)، فيُعتمد
    الجدول المستخلص بالأغلبية من ملفات القسم كلها (crsd_gid.json) لكل خط يوافقه في أكثر أشكاله."""
    seen = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for p in doc:
        for s in p.get_texttrace():
            g0 = None
            for u, g, *_ in s["chars"]:
                t = unicodedata.normalize("NFKC", chr(u)) if u else ""
                if g < 0 and g0:
                    g0[1] += t
                    continue
                if g0:
                    seen[s["font"]][g0[0]][g0[1]] += 1
                g0 = [g, t]
            if g0:
                seen[s["font"]][g0[0]][g0[1]] += 1
    out = {}
    for f, v in seen.items():
        # بلا ترميز صالح: يُعرف الخط من مدى أرقام أشكاله (AL-Mohanad دون 256، وTraditional Arabic دون 620)
        n = sum(sum(c.values()) for c in v.values())
        lost = sorted(g for g, c in v.items() if any(t[:1] == "\ufffd" or "\uf200" <= t[:1] <= "\uf2ff" for t in c))
        if sum(sum(v[g].values()) for g in lost) > .5 * n:
            out[f] = TABLES["alm" if lost[-1] < 256 else "trad" if lost[len(lost) // 2] < 620 else "tnr"]
            continue
        best = .35
        for tab in TABLES.values():
            ks = [g for g in v if re.match("[ء-ي]", tab.get(g, ""))]
            fit = sum(v[g].most_common(1)[0][0] == tab[g] for g in ks) / len(ks) if len(ks) > 7 else 0
            if fit > best:
                best, out[f] = fit, tab
        out[f] = {**{g: t for g, t in out.get(f, {}).items() if not t.isdigit()}, **digits(f, v, out.get(f) is TABLES["alm"])}
    return {f: t for f, t in out.items() if t}


def lines(page, bad, fam={}):
    """سطور الصفحة: قائمة (y، يمين، يسار، نص، غامق)."""
    spans = page.get_texttrace()
    byfont = collections.defaultdict(set)
    for s in spans:
        byfont[s["font"]] |= {(c[1], c[0]) for c in s["chars"]}
    cal = {f for f, v in byfont.items() if calibri(v)}
    G, M = [], []
    for s in spans:
        isc = s["font"] in cal or s["font"].startswith("Calibri") and "Light" not in s["font"]
        tab = {} if isc else fam.get(s["font"], {})
        pg = None
        for u, g, org, box in s["chars"]:
            if g < 0:
                if not isc and pg not in tab and G and abs(G[-1]["x0"] - box[0]) < 1.5:  # بقية حرف مركب معرّف في غير Calibri
                    G[-1]["t"] += unicodedata.normalize("NFKC", chr(u))
                continue
            x0, x1, y, pg = box[0], box[2], org[1], g
            if isc and g in SKIP:
                M.append((x0, y, g))
                continue
            t = unicodedata.normalize("NFKC", chr(u)) if u else ""
            if isc and (g in GID or t.isdigit() and g in CALNUM):
                t = GID[g] if g in GID else CALNUM[g]
            if g in tab:
                t = tab[g]
            elif u == 0xFFFD and not (isc and (g in GID or g in LIG)):
                bad["gid"] += 1
                bad[("gid", s["font"], g)] += 1
                t = "�"
            if t in ("\u00ad", "\u200f", "\u200e", "\u200b", "\ufeff"):
                continue
            sh = isc and g in (894, 895, 896, 897, 872, 873)
            G.append({"x0": x0, "x1": x1, "y": y, "t": t, "g": g if isc else -1, "sh": sh, "b": "Bold" in s["font"], "s": s["size"]})
    seen, U = {}, []  # الغامق المصطنع يُرسم مرتين في الموضع نفسه
    for c in G:
        k = (c["t"], c["g"], round(c["y"] / 2))
        if c["t"].strip() and any(abs(c["x0"] - a) < max(.7, (c["x1"] - c["x0"]) * .45) and abs(c["y"] - b) < .7 for d in (-1, 0, 1) for a, b in seen.get((k[0], k[1], k[2] + d), [])):
            continue
        seen.setdefault(k, []).append((c["x0"], c["y"]))
        U.append(c)
    G = U
    # العلامات تتبع السطر الأقرب، وحرف المسافة قرينة على فراغ ضيق
    gaps = [(c["x0"], c["x1"], c["y"]) for c in G if c["t"] == " "]
    dia = lambda c: c["x1"] - c["x0"] <= .05 or bool(re.fullmatch("[ً-ْ]+", c["t"]))
    base = [c for c in G if not dia(c)]
    marks = [c for c in G if dia(c) and c["t"].strip()]
    for m in marks:
        m["x0"] = (m["x0"] + m["x1"]) / 2
    rows = []
    for c in sorted(base, key=lambda c: c["y"]):
        for r in rows[-4:]:
            if abs(r["y"] - c["y"]) < max(3.2, c["s"] * .28):
                r["c"].append(c)
                break
        else:
            rows.append({"y": c["y"], "c": [c]})
    def host(x, y, ok=lambda c: True):
        best = None
        for r in rows:
            if abs(r["y"] - y) > 14:
                continue
            for c in r["c"]:
                if c["x0"] - .4 <= x <= c["x1"] + .4 and c["t"] != " " and ok(c):
                    k = abs(r["y"] - y) + (0 if c["x0"] <= x <= c["x1"] else 3)
                    if best is None or k < best[0]:
                        best = (k, c)
        return best and best[1]
    for x, y, g in M:
        c = host(x, y, lambda c: c["g"] in LIG)
        if c:
            c.setdefault("d", []).append((-x, g))
    for m in marks:
        below = m["t"].strip() in ("ِ", "ٍ")
        c = host(m["x0"], m["y"], lambda c: "\u0621" <= c["t"][:1] <= "\u064a" and (c["y"] <= m["y"] + 2 if below else c["y"] >= m["y"] - 2))
        if c:
            c.setdefault("m", []).append((-m["x0"], m["t"].strip()))
    out = []
    for r in rows:
        cs = sorted(r["c"], key=lambda c: -(c["x0"] + c["x1"]))
        toks, cells = [], [[None, None, []]]
        prev = None
        for c in cs:
            t = c["t"]
            if c["g"] in LIG:
                ds = [g for _, g in sorted(c.get("d", []))]
                t = lig(c["g"], ds)
                if t is None:
                    bad["lig"] += 1
                    bad[("lig", c["g"], tuple(ds))] += 1
                    t = "�"
            if c.get("m") and c["g"] in LIG and len(t) == 2:
                mid = (c["x0"] + c["x1"]) / 2
                t = t[0] + "".join(x for a, x in sorted(c["m"]) if -a > mid) + t[1] + "".join(x for a, x in sorted(c["m"]) if -a <= mid)
            elif c.get("m"):
                mk = "".join(x for _, x in sorted(c["m"]))
                t = t[0] + mk + t[1:] if t in ("لا", "لأ", "لإ", "لآ") and "ً" in mk else t + mk
            if t == " ":
                continue
            # المسافة من هندسة السطر لا من حرف المسافة: Word يكرره متداخلًا مع الحروف
            gap = prev["x0"] - c["x1"] if prev is not None else 0
            if toks and (gap > c["s"] * .11 or gap > c["s"] * .02 and any(abs(y - c["y"]) < 1 and min(b, prev["x0"] + .3) - max(a, c["x1"] - .3) > gap * .6 and a > c["x0"] - .5 and b < prev["x1"] + .5 for a, b, y in gaps)):
                toks.append((" ", False))
            if gap > 7:
                cells.append([None, None, []])
            elif toks and toks[-1][0] == " " and cells[-1][2]:
                cells[-1][2].append((" ", False))
            prev = c
            if not t:
                continue
            toks.append((t, c["sh"]))
            q = cells[-1]
            q[0], q[1] = max(q[0] or 0, c["x1"]), min(q[1] or 9999, c["x0"])
            q[2].append((t, c["sh"]))
        txt = logical(toks)
        if txt:
            vis = [c for c in cs if c["t"].strip()]
            out.append((r["y"], max(c["x1"] for c in vis), min(c["x0"] for c in vis), txt, sum(c["b"] for c in vis) > len(vis) * .6, vis[0]["s"],
                        [((q[0] + q[1]) / 2, logical(q[2])) for q in cells if q[2]]))
    return sorted(out, key=lambda r: r[0])


def logical(toks):
    """يعكس الأرقام واللاتينية إلى اليسار فاليمين، ويضبط الأقواس بحسب اتجاه ما حولها."""
    out, i, n = [], 0, len(toks)
    lt = lambda t: bool(re.fullmatch(r"[0-9A-Za-z٠-٩À-ÿ]+", t))
    while i < n:
        if lt(toks[i][0]):
            j = i
            k = i + 1
            while k < n:
                if lt(toks[k][0]):
                    j = k
                    k += 1
                elif toks[k][0] == "/" and re.fullmatch(r"\d", toks[j][0]) and k + 1 < n and re.fullmatch(r"\d", toks[k + 1][0]):
                    break  # المائلة بين الأرقام تُقرأ من اليمين: 19/10/1447
                elif toks[k][0] in ".,/:-%&'@_+’" and k + 1 < n and lt(toks[k + 1][0]):
                    k += 1
                elif toks[k][0] == " " and k + 1 < n and re.fullmatch("[A-Za-z]", toks[k + 1][0]) and re.fullmatch("[A-Za-z]", toks[j][0]):
                    k += 1
                else:
                    break
            out += [t for t, _ in toks[i:j + 1][::-1]]
            i = j + 1
        else:
            t, sh = toks[i]
            out.append(t.translate(MIRROR) if sh else t)
            i += 1
    s = re.sub(r"\s+", " ", "".join(out)).strip()
    return s


HEADS = ("الوقائع", "الأسباب", "لجنة الاستئناف", "فلهذه الأسباب", "منطوق قرار لجنة الفصل", "المنطوق", "منطوق القرار", "منطوق الحكم")
bare = lambda t: re.sub("[\u064B-\u0652\u0640]", "", t)


# خط Traditional Arabic يرسم «نز» و«تر» بشكل واحد، فتُردّ الكلمات التي لا تكون إلا بالنون والزاي
NZ = re.compile(r"(?<![ء-ي])((?:[وفبلك]|[وفبك]?ال|ولل|لل|فلل)?)(ترا[عه](?:ات|ه|هم|هما|ها|ا|ي|ة)?|ترول|مترلة|مترله|مترل|[يتن]ترل|تراهة|متراه)(?![ء-ي])")
_nz = lambda m: m[0] if m[0] in ("بترول", "البترول", "وبترول", "والبترول", "للبترول", "تراه", "وتراه", "فتراه", "تراها", "وتراها", "تراهم", "وتراهم", "تراهما") else m[1] + m[2].replace("تر", "نز", 1)


# الهللات بعد الريالات كما تظهر في الأصل: 12.622/80
_N = r"[0-9٠-٩]"
SUM = re.compile(rf"(?<![0-9٠-٩/.,])({_N}{{1,2}})/({_N}{{1,3}}(?:[.,]{_N}{{3}})+)(?![0-9٠-٩/]|[.,]{_N})")
SUM2 = re.compile(rf"((?:قدر\S*|مبلغ\S*|البالغ\S*|قيمت\S*|بقيمة) ?\(?)({_N}{{1,2}})/({_N}+)(?=\)| ?ريال)")

WEST = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _date(t):
    """أول تاريخ هجري في النص ← 1447-10-19."""
    for a, b, c in re.findall(r"(?<!\d)(\d{1,4}) ?/ ?(\d{1,2}) ?/ ?(\d{1,4})(?!\d)", t):
        y, d = (a, c) if len(a) == 4 else (c, a)
        if len(y) == 4 and 1400 < int(y) < 1500 and 1 <= int(b) <= 12 and 1 <= int(d) <= 30:
            return f"{y}-{int(b):02}-{int(d):02}"
    return ""


def parse(pages, kind, n):
    """سطور الصفحات ← سجل القرار: بيانات الجدول الأول ثم الفقرات."""
    L = []
    for p in pages:
        for l in p:
            t = l[3]
            if re.fullmatch(r"\d{1,3}", t) and (l[0] > 780 or l[0] < 60) or re.search(r"ternal|Confidential|Public|^\W*داخ", t) and l[0] > 745:
                continue
            L.append(l)
    i = next((i for i, l in enumerate(L) if bare(l[3]).strip(" :()") == "الوقائع"), None)
    if i is None:  # بعض القرارات بلا عنوان «الوقائع»
        i = next((i for i, l in enumerate(L) if re.match("تتلخص وقائع|تتلخص الدعوى|تتلخص هذه", re.sub("[\u064B-\u0652\u0640]", "", l[3]))), None)
    if i is None:
        return None
    head, body = L[:i], L[i:]
    rec = {"id": f"{kind}{n}", "k": kind, "n": n}
    lab = lambda w: next((l[0] for l in head if w in bare(l[3])), None)
    y1 = lab("رقم القضية")
    y2 = lab("رقم قرار لجنة الاستئناف") if kind == "a" else lab("نوع الدعوى")
    y3 = lab("التصنيف") if kind == "a" else None
    if y1 is None or y2 is None:
        return None
    rec["res"] = " ".join(l[3] for l in head if l[0] < y1 - 12 and len(l[3]) < 90).strip()
    col = lambda x: "R" if x > 375 else ("M" if x > 212 else "L")

    def zone(a, b):
        z = collections.defaultdict(list)
        for l in head:
            if a <= l[0] < b:
                for x, t in l[6]:
                    z[col(x)].append(t)
        return {k: " ".join(v).translate(WEST) for k, v in z.items()}
    z1 = zone(y1 - 12, y2 - 12)
    a1 = " ".join(z1.values())
    m = re.search(r"(\d{1,4}) ?/ ?(\d{2})(?![\d/])", z1.get("R", ""))
    rec["case"] = f"{m[1]}/{m[2]}" if m else ""
    m = re.search(r"(\d{1,5}) ?/ ?ل ?/ ?(د ?\d ?)/ ?(\d{4})", a1)
    rec["dec"] = f"{m[1]}/ل/{m[2].replace(' ', '')}/{m[3]}" if m else ""
    rec["dd"] = _date(z1.get("L", "")) or _date(a1)
    if kind == "a":
        z2 = zone(y2 - 12, (y3 or 9999) - 12)
        a2 = " ".join(z2.values())
        m = re.search(r"(\d{1,5}) ?/ ?ل ?\.? ?س ?/ ?(\d{4})", a2)
        rec["ap"] = f"{m[1]}/ل.س/{m[2]}" if m else ""
        rec["ad"] = _date(z2.get("M", "")) or _date(a2)
        m = re.search(r"(مدنية|جزائية|إدارية|جنائية)", bare(a2))
        rec["type"] = m[1] if m else ""
        rec["sub"] = re.sub(r"\s+", " ", bare(" ".join(l[3] for l in head if y3 and l[0] >= y3 - 3)).replace("التصنيف الموضوعي", "").replace("التصنيف", "")).strip()
    else:
        z2 = zone(y2 + 8, 9999)
        m = re.search(r"(مدنية|جزائية|إدارية|جنائية)", bare(" ".join(z2.values())))
        rec["type"] = m[1] if m else ""
        rec["sub"] = re.sub(r"\s+", " ", bare(z2.get("M", ""))).strip()
        rec["fin"] = re.sub(r"\s+", " ", bare(z2.get("L", ""))).strip()
    R = max((l[1] for l in body), default=0)
    P, prev = [], None
    for l in body:
        y, x1, x0, t, b = l[:5]
        h = bare(t).strip(" :()")
        if h in HEADS:
            P.append("## " + h)
            prev = None
        elif prev is None or prev[2] > 60 + min(60, R - x1 + 30) or x1 < prev[1] - 6 and prev[1] > R - 5 or b != prev[4]:
            P.append(t)
            prev = l
        else:
            P[-1] += " " + t
            prev = l
    rec["text"] = [tidy(p) for p in P]
    rec = {k: tidy(v) if isinstance(v, str) else v for k, v in rec.items()}
    if kind == "a":
        rec["out"] = next((o for o in ("تأييد", "تعديل", "إلغاء") if o in rec["res"]), "")
    return rec


_PPL = None


def _people():
    global _PPL
    if _PPL is None:
        import importlib.util
        x = importlib.util.spec_from_file_location("people", pathlib.Path(__file__).parent / "people.py")
        _PPL = importlib.util.module_from_spec(x)
        x.loader.exec_module(_PPL)
    return _PPL


def tidy(t):
    """يحذف التطويل (ضبط عرض السطر) ويبقيه في «هـ»، ويوحّد علامة الحجب."""
    t = re.sub(r"(?<=[ء-يً-ْ])ـ+(?=[ء-يً-ْ])", "", t)
    t = re.sub(r"(?<![ء-ي])هـ+", "هـ", re.sub(r"(?<!ه)ـ+|(?<=[ء-ي]ه)ـ+", "", t))
    t = re.sub(r"(?<=\d) ?ه(?![ء-يـ])", "هـ", t)
    t = NZ.sub(_nz, t)
    t = SUM2.sub(r"\1\3/\2", SUM.sub(r"\2/\1", t))
    t = re.sub(r"(?<!\d)(?:[12١٢]\d{9}|[0٠]?[5٥]\d{8})(?!\d)", lambda m: m[0] if re.search(r"(?:بالغ|قدر|مبلغ|قيم|إجمال|رأس مال)\S* ?\(?$", t[:m.start()]) else "حُجب الرقم", t)  # رقم هوية أو سجل أو محفظة أو جوال فات الأمانة حجبه، لا مبلغ
    t = re.sub("(موكلي|موكلتي|المدعو|المدعوة) [ء-ي]+ (?:بن|بنت) [ء-ي]+ ال[ء-ي]+", r"\1 (--)", t)  # واسم فاتها
    t = _people().hide(t, "(--)")[0]
    return re.sub(r"\s+", " ", re.sub(r"\(\s*-\s?-\s*\)", "(--)", t)).strip()


def read(path, kind, n):
    """ملف القرار ← (السجل، سبب الاستبعاد). يُستبعد الملف الذي لا يُقرأ نصه كاملًا ولا يُنشر ناقصًا."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False)
    doc, bad = pymupdf.open(path), collections.Counter()
    fam = families(doc)
    pages = [lines(p, bad, fam) for p in doc]
    words = re.findall("[ء-ي]+", " ".join(l[3] for p in pages for l in p))
    if len(words) < 80 * len(doc) and len(words) < 250:
        return None, "نص غير مقروء"
    rec = parse(pages, kind, n)
    if not rec:
        return None, "بنية غير معروفة"
    # مؤشر الجودة: نسبة الكلمات التي لا ترد في نصوص الموقع الأخرى
    w = re.findall("[ء-ي]+", re.sub("[ً-ْـ]", "", " ".join(rec["text"])))
    odd = sum(x not in LEX and PRE.sub("", x) not in LEX for x in w) / max(1, len(w))
    if odd > LIMIT or sum(x in ("تاري", "بتاري", "وتاري", "حت", "غي", "موكلى", "إجمالى", "الناف") for x in w) > 1:
        return None, f"حروف مختلة ({odd:.0%})"
    if any("�" in t for t in rec["text"]) and sum(t.count("�") for t in rec["text"]) > 3:
        return None, "أشكال مجهولة"
    return rec, ""


LIMIT = .06
LEX = set()
PRE = re.compile("^(وال|بال|فال|ولل|كال|ال|لل|و|ف|ب|ل|ك)")


def lexicon():
    """كلمات الأنظمة والأحكام المنشورة في الموقع، للقياس لا للتصحيح."""
    import gzip
    c, root = collections.Counter(), pathlib.Path(__file__).resolve().parent.parent / "content"
    for f in [*(root / "moj-ahkam").glob("*.json.gz"), *(root / "laws").glob("*.json")]:
        raw = f.read_bytes()
        t = (gzip.decompress(raw) if f.suffix == ".gz" else raw).decode("utf-8")
        c.update(re.findall("[ء-ي]+", re.sub("[ً-ْـ]", "", t)))
    LEX.update(w for w, n in c.items() if n > 1)


def seq(stem):
    """رقم القرار من اسم الملف. قبل 1440هـ: 30-179 و267-31 و703-34-5 و1-2006، والرقم فيها متسلسل عبر السنين."""
    p = [x for x in stem.split("-") if x]
    if len(p) == 1:
        return int(p[0])
    return int(p[1] if re.fullmatch("2[6-9]|30", p[0]) and not (len(p[1]) == 2 and 30 < int(p[1]) < 40 and int(p[0]) > 40) and len(p[1]) < 4 else p[0])


def _job(a):
    path, kind, n = a
    try:
        rec, why = read(path, kind, n)
    except Exception as e:
        rec, why = None, repr(e)[:80]
    stem = pathlib.Path(path).stem
    if rec and stem != str(n):
        rec["f"] = stem
    return f"{kind}{n}", rec, why


def build(src):
    """DIR/{a,r}/*.pdf بأرقامها، وDIR/{ao,ro}/*.pdf بأسمائها القديمة (179-30.pdf) ← content/crsd/NN.json.gz (250 قرارًا في الملف) وcontent/crsd/skipped.json."""
    import gzip
    from multiprocessing import Pool
    out = pathlib.Path(__file__).resolve().parent.parent / "content" / "crsd"
    out.mkdir(parents=True, exist_ok=True)
    jobs = sorted((str(f), k, seq(f.stem)) for k in "ar" for d in (k, k + "o") for f in (pathlib.Path(src) / d).glob("*.pdf"))
    jobs = list({(j[1], j[2]): j for j in reversed(jobs)}.values())  # الاسم الحديث أولى إن تكرر الرقم
    jobs.sort(key=lambda j: (j[1], j[2]))
    lexicon()
    with Pool() as p:
        got = p.map(_job, jobs, 8)
    recs, skip = [r for _, r, _ in got if r], {i: w for i, r, w in got if not r}
    for f in out.glob("*.json.gz"):
        f.unlink()
    for i in range(0, len(recs), 250):
        raw = json.dumps(recs[i:i + 250], ensure_ascii=False, separators=(",", ":")).encode()
        (out / f"{i // 250:02}.json.gz").write_bytes(gzip.compress(raw, 9, mtime=0))
    (out / "skipped.json").write_text(json.dumps(skip, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(len(recs), "قرارًا،", len(skip), "مستبعدًا", collections.Counter(skip.values()))


def fetch(kind, hi, lo, dst):
    """ينزّل الملفات المنشورة بأرقامها تنازليًا، بطلب واحد في المرة وفاصل بينها، ويستأنف من سجله."""
    import time
    import requests
    d = pathlib.Path(dst) / kind
    d.mkdir(parents=True, exist_ok=True)
    log = pathlib.Path(dst) / f"log-{kind}.txt"
    done = {l.split()[0] for l in log.read_text().splitlines() if l.split()[1] in ("200", "404")} if log.exists() else set()
    s, fail = requests.Session(), 0
    for n in range(hi, lo - 1, -1):
        if str(n) in done:
            continue
        code = 0
        for t in range(4):
            try:
                r = s.get(BASE[kind] + f"{n}.pdf", timeout=60)
                code = r.status_code
                if code in (200, 404):
                    break
            except requests.RequestException:
                pass
            time.sleep(5 * (t + 1))
        if code == 200 and r.content[:4] == b"%PDF":
            (d / f"{n}.pdf").write_bytes(r.content)
        with log.open("a") as f:
            f.write(f"{n} {code}\n")
        fail = 0 if code in (200, 404) else fail + 1
        if fail > 15:
            sys.exit("توقف: الموقع لا يجيب")
        time.sleep(.25)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["fetch"] and len(a) == 5:
        fetch(a[1], int(a[2]), int(a[3]), a[4])
    elif a[:1] == ["build"] and len(a) == 2:
        build(a[1])
    else:
        sys.exit(__doc__)
