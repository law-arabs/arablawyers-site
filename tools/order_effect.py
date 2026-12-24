#!/usr/bin/env python3
"""حالة الأوامر والقرارات التي لا تُطابق المركز الوطني برقمها: بالأداة التي صدرت بالوثيقة نفسها، أو بكون القرار محدد الأثر.

  python3 tools/order_effect.py docs.txt tre.txt [--write]   (الملفان مدخلا tools/ncar_validity.py نفسهما)
الناتج content/order-effect.json: {uid: {k, ...}}، ويقرؤه legal_links.order() لما لم تثبت حالته بغيره:
  tool   أداة في المركز تحمل موضوع القرار: المرسوم الملكي الصادر بما وافق عليه مجلس الوزراء (في 60 يومًا من القرار)،
         أو قرار الجهة نفسه إذا نُشر بلا رقم. {n, ty, d, t, valid, same}
         لا يُثبت إلا إذا احتوى عنوان المركز كل كلمات العنوان المميزة أو كاد، واتفقت الدولة، ولم ينافسه عنوان آخر.
  spec   قرار يخص عقارات أو موقعًا أو جهة بعينها (نزع ملكية، تخصيص موقع، ترخيص لشركة، إعلان منطقة تسجيل)، لا قاعدة عامة.
  budget ميزانية سنة مالية. {end}
"""
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from legal_links import APPROVE, Links, clean, date, norm  # noqa: E402
from ncar_validity import day, greg  # noqa: E402

STOP = set("لائحه نظام تنفيذيه تنفيذ تنظيم مواد ماده علي الي في من بين عن مع او ان ان هذا المملكه العربيه السعوديه حكومه حكومتي حكومتا الحكومه جمهوريه الجمهوريه دوله مملكه موافقه موافق اعتماد "
           "مشروع بشان شان لعام مجال مجالي مجالات رقم ورقم بعض عدد اصدار اقرار بموجب صادر مرسوم ملكي قرار تاريخ لسنه وزاره هيئه عامه ما الواردة نص صيغه مرافقه وفق "
           "معدله محدثه تحمل فقره برقم لتكون".split())
ORD = re.compile(r"^(?:اول|حادي|ثاني|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر|عشر|عشره|عشرون|عشرين|ثلاث|اربع|خمس|ست|سبع|ثمان|تسع|مئ|مائ)\w{0,4}$")
KINDS = "نظام تنظيم لائحه اتفاقيه اتفاق مذكره بروتوكول قواعد ضوابط دليل ترتيبات سياسه جدول ملحق".split()
SPEC = re.compile(r"نزع (?:جزئي )?(?:ل?ملكي|الملكي)|إجراءات نزع|تخصيص (?:ال)?موقع|تخصيص المواقع|للطرح للمنافسة|الترخيص (?:ل?شركة|للشركة|للمؤسسة)|"
                  r"إعلان التسجيل العيني|تطبيق نظام التسجيل العيني للعقار|تعيين|تشكيل (?:مجلس|لجنة)|تجديد عضوية")
BUDGET = re.compile(r"للسنة المالية|للعام المالي|الميزانية العامة للدولة")


# مراجعة يدوية على نص القرار: مطابقات صحيحة لم تبلغ الحد، ومطابقة ردّها اختلاف المحتوى (نماذج كراسات لا مواد اللائحة)
ACCEPT = {"4001240": "1448-99-13", "4002236": "394", "4002560": "484", "4002585": "1448/1711", "p17956": "700", "p23891": "02/45-2", "p26605": "4-87-2024"}
DENY = {"4001237"}


def toks(s):
    out = set()
    for w in norm(s).split():
        w = re.sub(r"^(?:وال|بال|لل|ال|و(?=ال))", "", w)
        if len(w) > 2 and w not in STOP and not ORD.match(w) and not w.isdigit():
            out.add(re.sub(r"(?:ات|يه|ين|ان|ه|ا)$", "", w) if len(w) > 4 else w)
    return out


def score(a, b):
    """نصيب كلمات العنوان الأقصر الموجودة في الآخر، بتساهل في اللواصق."""
    ex = lambda x: re.sub(r"^مشروع ", "", norm(APPROVE.sub("", x)))
    if ex(a) == ex(b) and ex(a) not in ("نظام", "تنظيم", ""):
        return 1
    A, B = toks(a), toks(b)
    if min(len(A), len(B)) < 2:
        return 0
    hit = lambda X, Y: sum(1 for x in X if x in Y or any(len(x) > 3 and len(y) > 3 and (x[:5] == y[:5] and abs(len(x) - len(y)) < 3) for y in Y))
    return round(hit(A, B) / len(A), 2)


def rows(files):
    for f in files:
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            v, n, ap, t = line.split("|", 3)
            for one in ap.split(";"):
                ty, _, d = one.partition("@")
                if day(d):
                    yield {"valid": v, "n": n, "ty": ty, "d": day(d), "t": t, "g": greg(day(d))}


SAME = {"قرار وزاري": ("قرار وزاري", "قرار إداري"), "قرار مجالس وهيئات": ("قرار مجالس وهيئات", "قرار إداري", "قرار وزاري"),
        "قرار مجلس الوزراء": ("قرار مجلس الوزراء",), "مرسوم ملكي": ("مرسوم ملكي",), "أمر ملكي": ("أمر ملكي",),
        "أمر سامي": ("أمر سامي", "الموافقات والتوجيهات الكريمة")}


def tool(LL, u, R):
    d = LL.orders[u]
    if not d.get("greg"):
        return None
    pub = datetime.date.fromisoformat(d["greg"])
    own = greg(date(d["docDate"])) if u in LL.okey else None
    title = re.sub(r"\(\s*(?:م/)?\d+\s*\)", " ", d["title"])
    c = []
    for r in R:
        lag = (pub - r["g"]).days
        same = r["ty"] in SAME.get(d["type"], ()) and not own
        royal = d["type"] == "قرار مجلس الوزراء" and r["ty"] == "مرسوم ملكي" and (0 <= (r["g"] - own).days + 2 <= 62 if own else True)
        if -5 <= lag <= 120 and (same or royal):
            s = score(title, r["t"])
            if s >= .5:
                c.append((s, score(r["t"], title), same, r))
    c.sort(key=lambda x: (-x[0], -x[1], abs((pub - x[3]["g"]).days)))
    if u in DENY or not c:
        return None
    for x in c:
        if ACCEPT.get(u) == x[3]["n"]:
            return ("ok", *x[:2], x[3], x[2])
    s, back, same, r = c[0]
    rival = next((x for x in c[1:] if x[0] >= s - .12 and x[1] >= back - .12 and x[3]["n"] != r["n"]), None)
    if rival:
        return ("tie", s, back, r, rival[3])
    k = lambda x: {w for w in KINDS if re.search(rf"(?<![ء-ي])(?:ال|لل|و)?{w}", norm(x))}
    near = own and r["ty"] == "مرسوم ملكي" and -2 <= (r["g"] - own).days <= 15  # المرسوم يصدر عقب قرار المجلس بأيام
    ok = s >= .8 or (s >= .65 and (back >= .6 or near))
    ok = ok and not re.search(r"استثناء مشروع", r["t"]) and (back >= .4 or r["ty"] == "مرسوم ملكي")
    if ok and (not k(title) or k(title) & k(r["t"])):
        return ("ok", s, back, r, same)
    return ("weak", s, back, r, same)


def spec(d):
    t = d["title"]
    if BUDGET.search(t):
        m = re.search(r"\(?(20\d\d)\s*م?\)?", t) or re.search(r"(20\d\d)م", clean(d["body"]))
        h = re.search(r"14\d\d\s*(?:هـ)?\s*[-/]\s*(14\d\d)", t)
        y = m[1] if m else greg((int(h[1]), 3, 1)).year if h else None
        return {"k": "budget", "end": f"{y}-12-31"} if y else None
    if re.search(r"تعديل|لائحة|يجوز", t):
        return None
    if SPEC.search(t) or (re.match(r"^(?:قرار (?:معالي )?وزير|قرار وزاري)", t) and re.search(r"نزع ملكية", clean(d["body"])[:2500])):
        return {"k": "spec"}


def main():
    LL = Links(ROOT)
    LL.effect = {}
    R = list(rows([a for a in sys.argv[1:] if not a.startswith("--")]))
    out, rep = {}, {"tie": [], "weak": [], "none": []}
    for u, d in LL.orders.items():
        if LL.order(u)[0] or LL.order(u)[1]:
            continue
        e = spec(d)
        if e:
            out[u] = e
            print("SPEC", e["k"], u, d["title"][:110])
            continue
        r = tool(LL, u, R)
        if r and r[0] == "ok":
            x = r[3]
            out[u] = {"k": "tool", "n": x["n"], "ty": x["ty"], "d": "/".join(map(str, x["d"])), "t": x["t"], "valid": x["valid"], "same": bool(r[4])}
            print("OK", r[1], r[2], u, d["type"], d["docDate"], d["title"][:120], "\n     ", x["valid"], x["ty"], x["n"], x["d"], x["t"][:150])
        else:
            rep[r[0] if r else "none"].append(u)
            print((r or ["none"])[0].upper(), u, d["type"], d["docDate"], d["greg"], d["title"][:120], *(["\n     ", *r[1:3], r[3]["n"], r[3]["t"][:120]] if r else []))
    print("المجموع", len(out), {k: len(v) for k, v in rep.items()})
    if "--write" in sys.argv:
        (ROOT / "content/order-effect.json").write_text("{\n" + ",\n".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False)}" for k, v in sorted(out.items())) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
