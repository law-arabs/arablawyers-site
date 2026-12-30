"""النماذج الإرشادية المكتوبة نصًّا: content/templates/*.txt (يستدعيها build.py).

كل نموذج يبدأ بسطر «=== slug | أيقونة | عنوان الصفحة | عنوان الوثيقة»، ثم:
  د: وصف الصفحة والبطاقة            ق: السطر التمهيدي (اختياري)
  رأس: لا                           لا يُطبع سطر المدينة والتاريخ (لا يُسأل عنهما)
  ختم: عبارة الختام، أو «-» بلا عبارة   وقع: الصفة:{حقل} | الصفة:{حقل}
  ح: id | التسمية | النوع | القيمة     الأنواع: text (الأصل) area date money number select check
  طرف: a | الطرف الأول | البائع       يضيف حقول الاسم والعنوان والممثل، وتُطبع في النص بـ @a
ثم سطر «---» ثم نص الوثيقة ثم «---» ثم التنبيهات (كل سطر يبدأ بـ«- »).

نص الوثيقة: «## » بند مرقم آليًا، و«# » عنوان، و«+ » فقرة مرقمة، و«* id» كل سطر من الحقل فقرة مرقمة، و«> id» كل سطر فقرة.
السطر «%عام» يضيف بنود الإشعارات والأحكام العامة وتسوية الخلافات والنسخ (GENERAL).
الشرط في أول السطر: «?id » إن مُلئ الحقل، و«!id » إن لم يُملأ، و«?id=قيمة » عند اختيار القيمة.
وفي السطر: {id} قيمة الحقل، و{id|، ورقمه $} تُطبع إن مُلئ الحقل وحده، و**نص** عريض.
الإحالة في التنبيهات: [[نظام 107]] أو [[نظام 79 a79m مكرر]]؛ والاسم من ALIAS أو slug النظام. البناء يتوقف إن لم توجد المادة،
أو ذُكرت في نص الوثيقة مادة لا تحيل إليها التنبيهات.

نظام لم يبدأ العمل به بعد: يُكتب التنبيهان معًا، «- [قبل 2027-01-03] …» و«- [من 2027-01-03] …»، فيظهر كل منهما في وقته (بتاريخ الرياض يوم البناء).
ويُضاف التاريخ إلى جدول cloudflare.yml ليُعاد البناء أول يوم العمل بالنظام. وتُفحص إحالات التنبيهين كليهما في كل بناء.
"""
import datetime
import html
import re
from pathlib import Path

E = html.escape
ALIAS = {
    "عمل": "نظام_العمل", "لعمل": "نظام_العمل_ولائحته_التنفيذية", "مدني": "نظام_المعاملات_المدنية", "مرافعات": "نظام_المرافعات_الشرعية",
    "تجارية": "نظام_المحاكم_التجارية", "شركات": "نظام_الشركات", "إثبات": "نظام_الإثبات", "تنفيذ": "نظام_التنفيذ", "ديوان": "نظام_المرافعات_أمام_ديوان_المظالم",
    "أحوال": "نظام_الأحوال_الشخصية", "جزائية": "نظام_الإجراءات_الجزائية", "إفلاس": "نظام_الإفلاس", "تحكيم": "نظام_التحكيم", "بيانات": "نظام_حماية_البيانات_الشخصية",
    "أوراق": "نظام_الأوراق_التجارية", "معاملات": "نظام_المعاملات_التجارية", "مستهلك": "نظام_حماية_المستهلك", "إلكترونية": "نظام_التجارة_الإلكترونية",
    "مؤلف": "نظام_حقوق_المؤلف", "منافسات": "نظام_المنافسات_والمشتريات_الحكومية", "ل-منافسات": "اللائحة_التنفيذية_لنظام_المنافسات_والمشتريات_الحكومية", "منافسات-سابق": "نظام_المنافسات_و_المشتريات_الحكومية_1440هـ", "محاماة": "نظام_المحاماة", "وساطة": "نظام_الوساطة_العقارية",
    "توثيق": "نظام_التوثيق", "وحدات": "نظام_ملكية_الوحدات_العقارية_وفرزها_وإدارتها", "امتياز": "نظام_الامتياز_التجاري",
}
CATS = [("labor", "👷", "العمل والعمال"), ("civil", "🤝", "العقود المدنية والديون"), ("business", "🏗", "عقود الأعمال والخدمات"), ("tech", "💻", "التقنية والبيانات والملكية الفكرية"),
        ("realestate", "🏠", "العقار والإيجار"), ("company", "🏢", "الشركات والشركاء"), ("litigation", "⚖️", "الدعاوى والمذكرات والطلبات القضائية"), ("appeal", "📑", "الاعتراض على الأحكام"),
        ("execution", "🔨", "التنفيذ والإفلاس"), ("family", "👪", "الأحوال الشخصية والتركات"), ("arbitration", "🕊", "التحكيم والصلح"), ("admin", "🏛", "القضاء الإداري والجهات الحكومية"),
        ("criminal", "🛡", "الجزائي والشكاوى"), ("consumer", "🛒", "المستهلك"), ("proxy", "✍️", "التفويضات والإقرارات")]
ORD = ["الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر", "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر",
       "السادس عشر", "السابع عشر", "الثامن عشر", "التاسع عشر", "العشرون", "الحادي والعشرون", "الثاني والعشرون", "الثالث والعشرون", "الرابع والعشرون", "الخامس والعشرون"]
# السطر «%عام» في نص العقد يُستبدل بهذه البنود، ويضيف حقل تسوية الخلافات وتنبيه شرط التحكيم
GENERAL = """## الإشعارات
تُرسل الإشعارات المتعلقة بهذا العقد كتابة إلى العنوان أو البريد الإلكتروني أو رقم الجوال المدون لكل طرف، وعلى كل طرف إخطار الآخر بأي تغيير فيها، وإلا عُدّ الإشعار على البيانات المدونة صحيحًا.
## أحكام عامة
يمثل هذا العقد كامل اتفاق الطرفين في موضوعه، ولا يُعدّل إلا كتابة بتوقيعهما، ولا يتنازل أحدهما عنه إلى غيره إلا بموافقة كتابية من الآخر. وإذا بطل بند منه بقيت سائر البنود نافذة ما أمكن تنفيذها دونه.
## النظام الواجب التطبيق وتسوية الخلافات
يخضع هذا العقد لأنظمة المملكة العربية السعودية، ويسعى الطرفان إلى حل أي خلاف وديًا خلال ثلاثين يومًا من إشعار أحدهما الآخر به.
?dis=المحكمة_المختصة فإن تعذر الحل الودي فالفصل في الخلاف للمحكمة المختصة في المملكة.
?dis=التحكيم فإن تعذر الحل الودي فيُفصل في كل خلاف ينشأ عن هذا العقد أو يتصل به نهائيًا بالتحكيم وفق نظام التحكيم السعودي، من محكم واحد يتفق عليه الطرفان، ويكون مكان التحكيم مدينة {dis_c} ولغته العربية.
## نسخ العقد
حُرر هذا العقد من نسختين متطابقتين، بيد كل طرف نسخة للعمل بموجبها."""
GEN_F = [["dis", "عند تعذر الحل الودي", "select", "المحكمة المختصة/التحكيم"], ["dis_c", "مكان التحكيم (عند اختياره)", "text", "جدة"]]
GEN_N = "**إن اخترت التحكيم:** يجب أن يكون الاتفاق عليه مكتوبًا وإلا كان باطلًا [[تحكيم 9]]، وأن يكون عدد المحكمين فرديًا [[تحكيم 13]]، ومتى وُجد الاتفاق ودفع به المدعى عليه قبل أي طلب أو دفاع حكمت المحكمة بعدم جواز نظر الدعوى [[تحكيم 11]]."
DATED = re.compile(r"^\[(قبل|من) (\d{4}-\d\d-\d\d)\] ")
TYPES = {"text", "area", "date", "money", "number", "select", "check"}
INL = re.compile(r"\{(\w+)(?:\|([^{}]*))?\}")
COND = re.compile(r"^([?!])(\w+)(?:=([^ ]+))? ")


def riyadh_today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date()


def due(note, today=None):
    """نص التنبيه إن كان هذا وقته، وإلا None."""
    m = DATED.match(note)
    if not m:
        return note
    if ((today or riyadh_today()) >= datetime.date.fromisoformat(m[2])) != (m[1] == "من"):
        return None
    return note[m.end():]


def parse(path):
    """يعيد قائمة نماذج الملف."""
    out = []
    for chunk in re.split(r"^=== ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        head, *rest = chunk.split("\n---\n")
        if len(rest) != 2:
            raise SystemExit(f"{path.name}: {chunk[:40]}: يلزم فاصلان «---»")
        first, *meta = head.split("\n")
        p = [x.strip() for x in first.split("|")]
        if len(p) != 4:
            raise SystemExit(f"{path.name}: سطر عنوان ناقص: {first}")
        t = {"k": p[0], "ic": p[1], "h": p[2], "title": p[3], "cat": path.stem, "f": [], "s": [], "end": None, "head": True, "d": "", "q": ""}
        for ln in filter(str.strip, meta):
            key, _, val = ln.partition(":"); val = val.strip()
            c = [x.strip() for x in val.split(" | ")]
            if key == "د": t["d"] = val
            elif key == "ق": t["q"] = val
            elif key == "رأس": t["head"] = val != "لا"
            elif key == "ختم": t["end"] = "" if val == "-" else val
            elif key == "وقع": t["s"] = [[x.split(":")[0].strip(), (re.findall(r"\{(\w+)\}", x) or [""])[0]] for x in c]
            elif key == "ح": t["f"].append([c[0], c[1], c[2] if len(c) > 2 else "text", c[3].replace("\\n", "\n") if len(c) > 3 else ""])
            elif key == "طرف":
                t.setdefault("p", {})[c[0]] = [c[1], c[2]]
                t["f"] += [[c[0], f"{c[2]}: الاسم كاملًا أو اسم المنشأة", "text", ""], [c[0] + "_ad", f"{c[2]}: العنوان الوطني ووسيلة التواصل (اختياري)", "text", ""],
                           [c[0] + "_rep", f"{c[2]}: يمثله وصفته (للمنشأة أو الوكيل)", "text", ""]]
            else: raise SystemExit(f"{path.name}/{t['k']}: مفتاح غير معروف: {ln}")
        if t["head"]:
            t["f"] = [["city", "المدينة", "text", "جدة"], ["date", "التاريخ", "date", "today"]] + t["f"]
        t["n"] = [x.strip()[2:] for x in rest[1].split("\n") if x.strip().startswith("- ")]
        if "\n%عام" in rest[0]:
            rest[0] = rest[0].replace("%عام", GENERAL); t["f"] += GEN_F; t["n"].append(GEN_N)
        t["b"] = [x.strip() for x in rest[0].split("\n") if x.strip()]
        _check(path, t)
        out.append(t)
    return out


def _check(path, t):
    w = f"{path.name}/{t['k']}: "
    ids = [f[0] for f in t["f"]]
    if len(ids) != len(set(ids)): raise SystemExit(w + "حقل مكرر")
    if not (t["d"] and t["n"] and t["b"] and t["s"]): raise SystemExit(w + "وصف أو نص أو توقيع أو تنبيهات ناقصة")
    if not re.fullmatch(r"[a-z0-9-]+", t["k"]): raise SystemExit(w + "slug")
    for f in t["f"]:
        if f[2] not in TYPES: raise SystemExit(w + f"نوع حقل غير معروف {f}")
    used = {s[1] for s in t["s"]} - {""}
    F = {f[0]: f for f in t["f"]}
    for ln in t["b"]:
        while (m := COND.match(ln)):
            used.add(m[2]); ln = ln[m.end():]
            if m[3] and m[3].replace("_", " ") not in F.get(m[2], ["", "", "", ""])[3].split("/"): raise SystemExit(w + f"شرط بقيمة غير موجودة: {m[0]}")
        if m := re.match(r"^[*>] (\w+)$", ln): used.add(m[1])
        elif m := re.match(r"^@(\w+)$", ln):
            if m[1] not in t.get("p", {}): raise SystemExit(w + f"طرف غير معرف {ln}")
            used |= {m[1], m[1] + "_ad", m[1] + "_rep"}
        used |= {m[1] for m in INL.finditer(ln)}
    if t["head"]: used |= {"city", "date"}
    if used != set(ids): raise SystemExit(w + f"حقول غير متطابقة: {used ^ set(ids)}")
    cited = {x for n in t["n"] for x in re.findall(r"\[\[\S+ (\d+)", n)}
    body = {x for ln in t["b"] for x in re.findall(r"الماد(?:ة|تين) \((\d+)\)", ln)}
    if body - cited: raise SystemExit(w + f"مواد في النص بلا إحالة في التنبيهات: {body - cited}")


def notes_html(t, ref, today=None):
    """ref(slug, n, aid, mk) يعيد (الرابط، النص) ويوقف البناء إن لم توجد المادة."""
    def one(m):
        c = m[1].split()
        u, a = ref(ALIAS.get(c[0], c[0]), c[1], c[2] if len(c) > 2 else None, " " + c[3] if len(c) > 3 else "")
        return f'<a class="lawref" href="{u}">{E(a)}</a>'
    r = []
    for raw in t["n"]:
        n = due(raw, today)
        if n is None:  # تُفحص إحالاته ولا يُعرض
            re.sub(r"\[\[([^\]]+)\]\]", one, raw)
            continue
        h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", E(n, quote=False))
        h = re.sub(r"\[\[([^\]]+)\]\]", one, h)
        h = re.sub(r"\(\(([^|)]+)\|([^)]+)\)\)", r'<a href="\2">\1</a>', h)
        r.append(f"<li>{h}</li>")
    return "<ul>" + "".join(r) + "</ul>"


def spec(t):
    """ما يحتاجه static/tpl.js لبناء النموذج."""
    return {"title": t["title"], "head": t["head"], "end": t["end"], "f": t["f"], "s": t["s"], "b": t["b"], "p": t.get("p", {})}


def blank_html(t):
    """النص فارغًا كما يراه من لا يشغّل السكربت ومحركات البحث؛ يستبدله tpl.js بالمعاينة الحية."""
    F = {f[0]: f for f in t["f"]}
    B = '<span class="tp-b">..........</span>'
    def val(i):
        f = F[i]
        if f[2] == "check": return "1" if f[3] else ""
        return f[3].split("/")[0] if f[2] == "select" else ("" if f[3] == "today" else f[3])
    def inl(s):
        s = E(s, quote=False)
        s = INL.sub(lambda m: (m[2].replace("$", E(val(m[1]))) if val(m[1]) else "") if m[2] is not None else (E(val(m[1])) or B), s)
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    out, ol, n = [], [], 0
    def flush():
        if ol: out.append("<ol>" + "".join(f"<li>{x}</li>" for x in ol) + "</ol>"); ol.clear()
    for ln in t["b"]:
        ok = True
        while (m := COND.match(ln)):
            v = val(m[2]); ok &= (v == m[3].replace("_", " ")) if m[3] else (bool(v) == (m[1] == "?")); ln = ln[m.end():]
        if not ok: continue
        if ln.startswith("+ "): ol.append(inl(ln[2:])); continue
        flush()
        if ln.startswith("* "): out.append(f"<ol><li>{E(val(ln[2:])) or B}</li></ol>")
        elif ln.startswith("> "): out.append(f"<p>{E(val(ln[2:])) or B}</p>")
        elif ln.startswith("@"):
            a, r = t["p"][ln[1:]]; out.append(f"<p><b>{E(a)} ({E(r)}):</b> {B}، رقم الهوية أو السجل التجاري: {B}.</p>")
        elif ln.startswith("## "): out.append(f"<p><b>البند {ORD[n]}: {inl(ln[3:])}</b></p>"); n += 1
        elif ln.startswith("# "): out.append(f"<p><b>{inl(ln[2:])}</b></p>")
        elif inl(ln).strip(): out.append(f"<p>{inl(ln)}</p>")
    flush()
    sg = "".join(f'<div class="tp-sign"><p><b>{E(a)}:</b> {B}</p><p><b>التوقيع:</b> ........................</p></div>' for a, _ in t["s"])
    return f'<article class="tp-letter"><h2 class="tp-t">{E(t["title"])}</h2>{"".join(out)}<div class="tp-signs">{sg}</div></article>'


def load(root: Path):
    """كل النماذج بترتيب الأقسام؛ يوقف البناء عند تكرار slug أو قسم غير معروف."""
    keys, out = {c[0] for c in CATS}, []
    for p in sorted((root / "content/templates").glob("*.txt")):
        if p.stem not in keys: raise SystemExit(f"content/templates/{p.name}: قسم غير معروف")
        out += parse(p)
    ks = [t["k"] for t in out]
    if len(ks) != len(set(ks)): raise SystemExit(f"content/templates: slug مكرر {[k for k in ks if ks.count(k) > 1]}")
    return out
