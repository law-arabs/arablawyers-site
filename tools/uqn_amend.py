#!/usr/bin/env python3
"""يثبت تعديلات الأنظمة المنقولة من أم القرى أو المركز الوطني للوثائق تحت موادها (حقل amendAr)، فتُدمج بـconsolidate كأنظمة هيئة الخبراء.

  python3 tools/uqn_amend.py            تجربة: يعرض حالة كل مادة بعد الدمج
  python3 tools/uqn_amend.py --write    يكتب amendAr في content/laws/<id>.json (نص المادة contentAr لا يُمس)
  python3 tools/uqn_amend.py --fetch p21670   يحفظ نص صفحة تعديلات في أم القرى ليست في content/orders إلى content/amend-src/
القائمة content/uqn-amendments.json: [{law, src, cite}] بترتيب الصدور. src ملف في content/orders أو content/amend-src، وcite أداة التعديل كما في مصدرها.
وأنظمة هيئة الخبراء تتأخر حواشيها أو تنقص، فما صدر ولم تورده يُكتب في حقل مستقل (amendLater وamendLaterSrc) ولا تُمس حاشيتها amendAr. ولها في القائمة:
  arts [أرقام] المواد المقصودة من قرار يعدّل أكثر من وثيقة، وbetween «أوله…آخره» جزء القرار الخاص بالوثيقة، وpick {رقم المادة: [«أوله…آخره»]} لبند لا تفهمه القواعد،
  وeach «أوله…آخره» مع arts لإحلال كلمة أينما وردت، وrepeal «أوله…آخره» مع arts لإلغاء مواد بعبارة واحدة، وnotice لتعديل لا يُدمج (لم يُنشر ملحقه مثلًا) فيُذكر في «حالة النص» وحدها.
  والمادة التي صارت حاشية الهيئة تذكر الأداة نفسها تُترك (تُعاد كتابة الحقل كله في كل تشغيل)، ولا يُثبت ما هو أقدم من آخر حاشية على مادته إلا المواد المذكورة في old (روجعت فلا تداخل بينهما).
وfrom (اختياري) أول عبارة التعديل في قرار من فقرة واحدة بلا بنود.
يُقسم نص المصدر بنودًا (تعديل/إضافة/حذف/إحلال ... المادة ...)، ويُنقل كل بند حرفيًا تحت مادته، ولا يتغير فيه إلا:
رقم البند، و«المادة (كذا)» التي تصير «هذه المادة»، وإدراج أداة التعديل بعدها. والمادة المضافة (مكرر) لا تُدمج بل تُذكر تحت سابقتها.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from import_law import fetch, ordinal, page_meta  # noqa: E402

SRC = ROOT / "content/amend-src"
VERB = r"(?:تعديل|إضافة|حذف|إلغاء|إحلال|استبدال)"
LEAD = r"(?:(?:\d+\s*[-–.)]\s*[-–]?|[أ-ي]\s*[-–.)]|(?:أول[اً]+|ثاني[اً]+|ثالث[اً]+|رابع[اً]+)\s*:|[-–])\s*)?"
ITEM = re.compile(rf"^\s*{LEAD}(?={VERB}\s)")


def text(body):
    t = html.unescape(re.sub("<[^>]+>", "", re.sub(r"<br[^>]*>|</p>|</li>|</tr>|</div>|</h\d>", "\n", body)))
    t = re.sub("[\u200b-\u200f\u202a-\u202e\ufeff]", "", t).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", t)).strip()


def source(u):
    f = SRC / f"{u}.txt"
    if f.exists():
        return f.read_text(encoding="utf-8")
    t = text(json.loads((ROOT / f"content/orders/{u}.json").read_text(encoding="utf-8"))["body"])
    if u.startswith("n"):  # نص المركز مقطع بأسطر الصفحة: السطر الذي لا يبدأ فقرة يُوصل بسابقه
        t = re.sub(r"\n(?!\s*(?:\d+\s*[-–.)]|[أ-ي]\s*[-–.)]|أول|ثاني|ثالث|رابع|يقرر|-))", " ", t)
    return re.sub(r" +", " ", t).translate(str.maketrans("یک", "يك"))  # الياء والكاف الفارسيتان من أخطاء الطباعة


def art_no(s):
    """رقم المادة من «(الثالثة والأربعين)» أو «الثالثة والأربعين من» أو «(14)»، و(الرقم، مكرر)."""
    s = s.strip(" ()")
    rep = "مكرر" in s
    m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", s)
    if m:  # «المادة (5/17) من اللائحة»: الفقرة الخامسة من لائحة المادة 17، ويبقى اسمها كما ورد
        return int(m[2]), True
    s = re.sub(r"[()«»\"]|مكرر", " ", s).strip()
    if re.fullmatch(r"\d+", s):
        return int(s), rep
    return ordinal(re.sub(r"\s+", " ", s)), rep


def items(t):
    """بنود التعديل في نص المصدر: يبدأ البند بفعل تعديل يذكر المادة، وينتهي ببداية التالي أو ببند ختامي (ثانيًا: ينشر ...)."""
    out, cur, last, ctx = [], None, 0, ""
    for ln in t.split("\n"):
        h = re.match(rf"\s*(\d+)[-–.)\s]*تعديل (المادة \([^()]+\))[^:«\"]*على النحو الآتي\s*:\s*$", ln)
        if h:  # «13- تعديل المادة (كذا)، وذلك على النحو الآتي: أ- تعديل الفقرة (1) من المادة ...»
            ctx, last, cur = h[2], int(h[1]), None
            continue
        if ctx and re.match(r"\s*\d+", ln) and not (cur and _open(cur)):
            ctx = ""
        if ctx and ITEM.match(ln):
            ln = re.sub(r"المادة(?! \()", ctx, ln, count=1)
        m = ITEM.match(ln)
        k = int((re.match(r"\s*(\d+)", ln) or [0, 0])[1])
        if m and re.search(r"الماد[ةه]|ترتيبها \(", ln[:260]) and not re.search(r"على النحو الآتي\s*:?\s*$|وفق[اً]* للصيغة", ln) and not (cur and _open(cur) and k != last + 1):
            last = k or last
            cur = [ln[m.end():]]
            out.append(cur)
        elif cur is not None and m and k == last + 1:
            last, cur = k, None  # بند في جدول أو ملحق لا في مادة
        elif cur is not None and not _open(cur) and re.match(r"\s*\([أ-ي]\)\s*(?:تعديل|إعلان)|\s*(?:أول|ثاني|ثالث|رابع|خامس|سادس)[اً]+\s*:|\s*والله الموفق|\s*(?:رئيس|وزير)\s|\s*[أ-ي][-–.)]\s*إعلان|\s*سلمان بن", ln):
            cur = None
        elif cur is not None:
            cur.append(ln)
    return ["\n".join(x).strip() for x in out]


def _open(cur):
    s = "\n".join(cur)
    return s.count("«") > s.count("»") or (s.count('"') + s.count("“") + s.count("”")) % 2 == 1


ART = re.compile(r"(?P<w>من |إلى |في |الواردة في |على )?(?:الماد[ةه]|(?:مادة )?(?:إلى اللائحة )?(?:يكون )?ترتيبها)\s*(?P<n>\([^()]*(?:\([^()]*\))?[^()]*\)|ال[ء-ي]+(?: و?ال[ء-ي]+| بعد ال[ء-ي]+| عشرة)*)(?P<of>\s+من (?:اللائحة|النظام|التنظيم|نظام|لائحة|تنظيم)[^:«\"]*?(?=\s*[،؛]?\s*(?:وذلك|لتكون|لتصبح|ليكون|بإضافة|تحمل|بالنص|وإعادة|والتي|يكون نص|[:«\"]|$)))?")


def note(it, cite):
    """(رقم المادة، نص الحاشية) لبند، أو None."""
    it = re.sub(r"\(المادة ([ء-ي ]+)\)", r"المادة (\1)", it)
    af = re.search(r"\n[^\n]*\n?نص المادة بعد التعديل\s*\nالمادة [^\n:]+:\s*\n", it)
    if af:  # صيغة «تعديل الفقرة (كذا) من المادة (كذا) ... نص المادة بعد التعديل»: المنشور نص المادة كلها
        it = it[:af.start()] + "، لتكون المادة بالنص الآتي:\n" + it[af.end():]
    cut = re.search(r"[:：«\"]", it)
    head, body = (it[:cut.start()], it[cut.start():]) if cut else (it, "")
    ms = [m for m in ART.finditer(head) if art_no(m["n"])[0]]
    if not ms:  # العبارة قبل ذكر المادة: إحلال «س» محل «ص» الواردة في المادة (كذا)
        head, body = it.split("\n")[0], "\n".join([""] + it.split("\n")[1:])
        ms = [m for m in ART.finditer(head) if art_no(m["n"])[0]]
        if not ms:
            return None
    m = ms[-1]
    n, rep = art_no(m["n"])
    if not n:
        return None
    if rep or re.match(r"إضافة مادة", head):
        head = head[:m.end()] + f" بموجب {cite}" + head[m.end():]
    else:
        head = head[:m.start()] + (m["w"] or "") + f"هذه المادة بموجب {cite}" + head[m.end():]
    if head.startswith("إحلال"):
        head = "تم " + head
    s = re.sub(r"(بالنص (?:التالي|الآتي)\s*:\s*)\(([^()]+)\)\.?$", r"\1«\2»", (head + body).strip())  # النص البديل بين قوسين هلاليين
    w = re.search(r"[»\"”)](?=[\s،,.]*و?يُ?عمل بها? من تاريخ نشر)", s)
    if w:
        s = s[:w.end()]
    s = re.sub(r"(?<=[.»\"])\s*(?:نائب )?رئيس مجلس الوزراء\s*$", "", s)
    return n, s


def cut(src, ref):
    """النص الحرفي من «أوله…آخره» في المصدر، ويلزم أن يكون أوله وحيدًا."""
    a, _, b = ref.partition("…")
    if src.count(a) != 1:
        raise SystemExit(f"العبارة ليست وحيدة في المصدر ({src.count(a)}): {a}")
    i = src.index(a)
    if b and b not in src[i + len(a):]:
        raise SystemExit(f"آخر العبارة ليس في المصدر: {b}")
    return src[i:src.index(b, i + len(a)) + len(b)].strip() if b else src[i:].strip()


BAND = re.compile(r"البند \([^()]+\) من [^:«\"]*?(?=\s*،?\s*(?:وذلك|ليكون|لتكون))")  # الترتيبات التنظيمية بنود لا مواد


def clauses(a):
    """[(رقم المادة، الحاشية)] من عنصر في القائمة."""
    src, out = source(a["src"]), []
    if a.get("between"):
        src = cut(src, a["between"])
    if a.get("each"):  # إحلال كلمة أينما وردت في الوثيقة كلها: يُذكر تحت كل مادة وردت فيها
        s = "تم " + cut(src, a["each"]) + f" بموجب {a['cite']}."
        return [(n, s) for n in a["arts"]]
    if a.get("repeal"):  # إلغاء مواد بعبارة واحدة («إلغاء المادتين (كذا) و(كذا)»): يلزم أن تكون العبارة في المصدر
        cut(src, a["repeal"])
        return [(n, f"تم إلغاء هذه المادة بموجب {a['cite']}.") for n in a["arts"]]
    if a.get("notice"):  # تعديل لم يُنشر نصه أو يتناول اسم الوثيقة: يُذكر في «حالة النص» (legal_links.Links.later)
        return []
    pick = {int(k): v for k, v in a.get("pick", {}).items()}
    for n, refs in pick.items():
        for ref in refs:
            it = cut(src, ref)
            r = note(it, a["cite"]) or (n, BAND.sub(f"هذا البند بموجب {a['cite']}", it, count=1)) if ART.search(it) or BAND.search(it) else None
            if not r:
                raise SystemExit(f"لم تُعرف مادته: {a['law']} {ref}")
            out.append((n, r[1]))
    if pick and "arts" not in a:
        return out
    for it in [src[src.index(a["from"]):].strip()] if a.get("from") else items(src):
        r = note(it, a["cite"])
        if not r:
            print("  لم تُعرف مادته:", a["law"], it[:120].replace("\n", " "))
        elif ("arts" not in a or r[0] in a["arts"]) and r[0] not in pick:
            out.append(r)
    return out


def notes(x, boe):
    return x["amendLater"] if boe else x["amendAr"]


CITE = re.compile(r"رقم\s*:?\s*\(?\s*([^\s()][^()]{0,24}?)\s*\)?\s*(?:و\s*تاريخ|بتاريخ)\s*:?\s*\(?\s*(\d{1,4}\s*/\s*\d{1,2}\s*/\s*\d{1,4})")


def fresh(x, s, u, law, old=False):
    """هل التعديل لم تورده حاشية الهيئة، وهو أحدث من كل ما فيها؟ (old: أقدم منها ولا يتداخل معها بعد المراجعة)"""
    from legal_links import approx, clean, date, num
    cites = lambda t: [(num(m[1]), date(m[2])) for m in CITE.finditer(t) if date(m[2])]
    am = clean(x.get("amendAr"))
    flat = lambda t: re.sub(r"[^ء-ي0-9]", "", clean(t))
    q = flat(re.split(r"[:«\"“]", s, maxsplit=1)[-1])
    mine = cites(clean(s))[:1]
    ks = cites(am)
    if mine and mine[0] in ks or len(q) > 25 and q in flat(am):
        print("  أوردته الهيئة:", law, x["articleNumber"], u)
        return False
    d = json.loads((ROOT / f"content/orders/{u}.json").read_text(encoding="utf-8")).get("greg") if (ROOT / f"content/orders/{u}.json").exists() else None
    own = approx(mine[0][1]).isoformat() if mine else d
    if own and not old and any(approx(k[1]).isoformat() > own for k in ks):
        print("  أقدم من آخر حاشية للهيئة:", law, x["articleNumber"], u)
        return False
    return True


def main():
    if "--fetch" in sys.argv:
        u = sys.argv[sys.argv.index("--fetch") + 1]
        url = f"https://www.uqn.gov.sa/details?p={u[1:]}" if u[0] == "p" else f"https://www.uqn.gov.sa/decisions-and-regulations/{u}"
        t, _, body = page_meta(fetch(url))
        SRC.mkdir(exist_ok=True)
        (SRC / f"{u}.txt").write_text(text(body) + "\n", encoding="utf-8")
        print(t, len(body))
        return
    from consolidate import _fp, consolidate
    lst = json.loads((ROOT / "content/uqn-amendments.json").read_text(encoding="utf-8"))
    boe = {x["id"] for x in json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")) if x.get("importedFrom") == "boe"}
    todo = {}
    for a in lst:
        for n, s in clauses(a):
            todo.setdefault(a["law"], {}).setdefault(n, []).append((s, a["src"], n in a.get("old", ())))
    for law, arts in todo.items():
        p = ROOT / f"content/laws/{law}.json"
        D = json.loads(p.read_text(encoding="utf-8"))
        by = {}
        for x in D["getArticles"]:
            by.setdefault(x["articleNumber"], x)
            if law in boe:
                x.pop("amendLater", None), x.pop("amendLaterSrc", None)
        for n, ns in sorted(arts.items()):
            if n not in by:
                print("  لا مادة:", law, n)
                continue
            x = by[n]
            if law in boe:
                ns = [r for r in ns if fresh(x, r[0], r[1], law, r[2])]
                if not ns:
                    continue
                x["amendLater"], x["amendLaterSrc"] = "\n".join(s for s, *_ in ns), list(dict.fromkeys(u for _, u, _ in ns))
            else:
                x["amendAr"] = "\n".join(s for s, *_ in ns)
            c = consolidate(x, law)
            bad = c.get("pend") or c["state"] not in ("merged", "repealed")
            print(law, n, c["state"], c.get("why", ""), "" if not bad else f'@{_fp(notes(x, law in boe))} | ' + ns[0][0][:160].replace("\n", " "))
        if "--write" in sys.argv:
            p.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
