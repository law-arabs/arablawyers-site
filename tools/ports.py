"""مركز الموانئ /ports/ (يستدعيه build.py): لوائح الهيئة العامة للموانئ وتعاميمها من content/ports.json.

بطاقات تعريف وعناوين مواد وتعاميم، بلا نصوص وبلا روابط إلى موقع الهيئة: شروطه تقيّد إعادة إنتاج مواده وتمنع الربط
إليه دون موافقة خطية. يتوقف البناء إذا غاب نظام أو أمر مذكور في الملف.
"""
import html
import json
from itertools import groupby

E = html.escape
MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()


def count(n, one, two, few, many):
    return one if n == 1 else two if n == 2 else f"{n} {few}" if 3 <= n % 100 <= 10 else f"{n} {many}"


def card(d):
    rows = "".join(f"<li>{E(v)}: {E(by + ' رقم ' if by else '')}{f'<bdi>({E(no)})</bdi> وتاريخ ' if no else ''}<bdi>{E(dt)}</bdi></li>" for v, by, no, dt in d["v"])
    facts = "".join(filter(None, [
        f'<p><b>الأداة:</b> {E(d["dec"])}</p>' if d.get("dec") else "",
        f"<p><b>{'سجل التعديلات' if d.get('dec') else 'الاعتماد والإصدارات'}:</b></p><ul>{rows}</ul>" if rows else "",
        f'<p><b>تاريخ النشر في موقع الهيئة:</b> {E(d["pub"])}</p>' if d.get("pub") else "",
        f'<p><b>النفاذ:</b> {E(d["eff"])}</p>' if d.get("eff") else "",
        f'<p><b>تنبيه:</b> {E(d["note"])}</p>' if d.get("note") else ""]))
    if d.get("al"):
        toc = f'<p><b>{E(d["al"])}:</b></p><ul>' + "".join(f"<li>{E(a)}</li>" for a in d["a"]) + "</ul>"
    elif d["a"]:
        items = "".join(f'<li value="{i}">{E(a)}</li>' for i, a in enumerate(d["a"], 1) if a)
        toc = f"<p><b>عناوين المواد:</b></p><ol>{items}</ol>"
    else:
        toc = ""
    if d.get("x"):
        toc += "<ul>" + "".join(f"<li>{E(a)}</li>" for a in d["x"]) + "</ul>"
    n = sum(1 for a in d["a"] if a)
    tag = d["k"] + (f" · {count(n, 'مادة', 'مادتان', 'مواد', 'مادة')}" if n and not d.get("al") else "")
    return f"""<section id="{d["id"]}"><h3>{E(d["t"])}</h3><p>{E(d["about"])}</p>
<details class="hsec"><summary>بيانات الوثيقة{" وعناوينها" if d["a"] else ""} <small>{E(tag)}</small></summary>{facts}{toc}</details></section>"""


def build(cx, root):
    """cx: laws، law_title، enc، crumbs، share، page، write، today، site"""
    J = json.loads((root / "content/ports.json").read_text(encoding="utf-8"))
    by = {d["meta"]["id"]: d["meta"] for d in cx["laws"]}
    orders = {}
    for u in J["orders"]:
        f = root / "content/orders" / f"{u}.json"
        if f.exists():
            orders[u] = json.loads(f.read_text(encoding="utf-8"))["title"]
    need = [i for _, ids in J["laws"] for i in ids] + J["old"]
    missing = [i for i in need if i not in by] + [u for u in J["orders"] if u not in orders]
    if missing:
        raise SystemExit(f"tools/ports.py: غير موجود في الموقع: {missing}")
    law = lambda i, s="": f'<li><a href="/saudi-laws/{cx["enc"](by[i]["slug"])}">{E(cx["law_title"](by[i]["titleAr"]))}{s}</a></li>'
    libh = "".join(f'<h3>{E(t)}</h3><ul class="mref hub">{"".join(map(law, ids))}</ul>' for t, ids in J["laws"])
    oldh = "".join(law(i, " <small>حلّ محله تنظيم الهيئة العامة للموانئ</small>") for i in J["old"])
    ordh = "".join(f'<li><a href="/orders/{u}">{E(t)}</a></li>' for u, t in orders.items())
    uqn = "".join(f'<li><a href="https://www.uqn.gov.sa/details?p={p}" rel="noopener" target="_blank">{E(t)}<small>النص في جريدة أم القرى</small></a></li>' for t, p in J["uqn"])
    circ = ""
    for y, g in groupby(J["circulars"], key=lambda c: c["y"]):
        g = list(g)
        circ += (f'<details class="hsec"><summary>تعاميم {y}م <small>{count(len(g), "تعميم واحد", "تعميمان", "تعاميم", "تعميمًا")}</small></summary>'
                 f'<ol class="olist" id="c{y}">{"".join(f"<li>{E(c["t"])}</li>" for c in g)}</ol></details>')
    toc = "".join(f'<li><a href="#{d["id"]}">{E(d["t"])}<small>{E(d["k"])}</small></a></li>' for d in J["docs"])
    y, m, dd = map(int, J["checked"].split("-"))
    day = f"{dd} {MONTHS[m - 1]} {y}م"
    path, h1 = "/ports/", "مركز الموانئ"
    title = "لوائح الهيئة العامة للموانئ: اللائحة التشغيلية والأجور والتراخيص"
    cr, crld = cx["crumbs"]([("الرئيسية", "/"), (h1, None)])
    nd, nc = len(J["docs"]), len(J["circulars"])
    body = f"""{cr}<h1>{h1}</h1>
<p class="lead">لوائح الهيئة العامة للموانئ وتعاميمها في فهرس واحد: رقم قرار الاعتماد وتاريخه وإصداراته وعناوين المواد، ومعها نصوص الأنظمة البحرية المتاحة في المكتبة.</p>
<ul class="pfacts"><li><b>{nd}</b> وثيقة للهيئة</li><li><b>{nc}</b> عنوان تعميم</li><li><b>{len(need)}</b> نظامًا ولائحة بنصها</li></ul>
<h2>لوائح الهيئة وتعليماتها</h2>
<ul class="mref hub">{toc}</ul>
{"".join(map(card, J["docs"]))}
<h2>النصوص الكاملة في المكتبة</h2>{libh}
<h3>قرارات واتفاقيات</h3><ul class="mref hub">{ordh}</ul>
<h3>أنظمة سابقة</h3><ul class="mref hub">{oldh}</ul>
<h2>تعاميم الهيئة</h2>
<p>عناوين التعاميم كما وردت في موقع الهيئة، مرتبة بالسنة، وما تكرر عنوانه في السنة نفسها ذُكر مرة واحدة. لا يبيّن الموقع في قائمته سريان التعميم، فيُتحقق من بقائه قبل الاستناد إليه.</p>
{circ}
<h2>لوائح بحرية نصها خارج الموقع</h2><ul class="mref hub">{uqn}</ul>
<p>ومن التشريعات التي تعدّها الهيئة ذات صلة ولا يتوافر نصها في مكتبتنا: {E("؛ ".join(J["missing"]))}.</p>
<p class="note">المصدر: قسم «الأنظمة واللوائح» في الموقع الرسمي للهيئة العامة للموانئ، وروجع في {day}. هذه الصفحة فهرس تعريفي لا نص، والموقع غير تابع للهيئة. لا تُنشر هنا نصوص لوائحها ولا روابطها، لأن شروط موقعها تقيّد ذلك بموافقة خطية. والعبرة بالنص المنشور لدى الهيئة وبآخر إصدار منه.</p>
{cx["share"](cx["site"] + path, title, "شارك الصفحة:")}"""
    cx["write"](path, cx["page"](path, title, body, f"فهرس لوائح الهيئة العامة للموانئ: اللائحة التشغيلية، ورسوم وأجور الموانئ، والتخزين، والتراخيص، والوكلاء الملاحيون، بأرقام القرارات وعناوين المواد، و{nc} تعميمًا.", jsonld=[crld]), cx["today"])
