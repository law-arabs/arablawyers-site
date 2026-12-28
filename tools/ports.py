"""مركز الموانئ /ports/ (يستدعيه build.py): لوائح الهيئة العامة للموانئ وتعاميمها من content/ports.json.

لكل وثيقة بطاقة تعريف ورابط إلى نصها في المكتبة (tools/import_mawani.py) ما دام موجودًا فيها. وإذا حُذفت نصوص الهيئة
(import_mawani.py --remove) عادت الصفحة فهرسًا بلا نصوص ولا روابط إلى موقعها (links: false). يتوقف البناء إذا غاب نظام
أو أمر مذكور في الملف، إلا ما نُقل من موقع هيئة ثم حُذف بطلبها.
"""
import html
import json
from itertools import groupby

E = html.escape
MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()


def count(n, one, two, few, many):
    return one if n == 1 else two if n == 2 else f"{n} {few}" if 3 <= n % 100 <= 10 else f"{n} {many}"


def card(d, text=None, src=None):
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
    return f"""<section id="{d["id"]}"><h3>{E(d["t"])}</h3><p>{E(d["about"])}</p>{f'<p><a class="btn sm" href="{text}">اقرأ النص كاملًا</a>' + (f' <a href="{E(src)}" rel="nofollow noopener" target="_blank">الملف الأصلي (PDF)</a>' if src else "") + "</p>" if text else ""}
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
    J["laws"] = [[t, [i for i in ids if i in by or i < 7300000]] for t, ids in J["laws"]]
    need = [i for _, ids in J["laws"] for i in ids] + J["old"]
    texts = {m["portsId"]: m for m in by.values() if m.get("importedFrom") == "mawani"}
    link = lambda d: f'/saudi-laws/{cx["enc"](texts[d["id"]]["slug"])}' if d["id"] in texts else None
    missing = [i for i in need if i not in by] + [u for u in J["orders"] if u not in orders]
    if missing:
        raise SystemExit(f"tools/ports.py: غير موجود في الموقع: {missing}")
    law = lambda i, s="": f'<li><a href="/saudi-laws/{cx["enc"](by[i]["slug"])}">{E(cx["law_title"](by[i]["titleAr"]))}{s}</a></li>'
    libh = "".join(f'<h3>{E(t)}</h3><ul class="mref hub">{"".join(map(law, ids))}</ul>' for t, ids in J["laws"])
    oldh = "".join(law(i, " <small>حلّ محله تنظيم الهيئة العامة للموانئ</small>") for i in J["old"])
    ordh = "".join(f'<li><a href="/orders/{u}">{E(t)}</a></li>' for u, t in orders.items())
    files = lambda c: "".join(f' <a class="pdfl" href="https://mawani.gov.sa{E(f)}" rel="nofollow noopener" target="_blank">{f"التعميم رقم {E(n)} لعام {c['y']}م" if n else "الملف الرسمي"} (PDF)</a>' for n, f in c.get("f", [])) if J["links"] else ""
    circ = ""
    for y, g in groupby(J["circulars"], key=lambda c: c["y"]):
        g = list(g)
        circ += (f'<details class="hsec"><summary>تعاميم {y}م <small>{count(len(g), "تعميم واحد", "تعميمان", "تعاميم", "تعميمًا")}</small></summary>'
                 f'<ol class="olist" id="c{y}">{"".join(f"<li>{E(c["t"])}{files(c)}</li>" for c in g)}</ol></details>')
    toc = "".join(f'<li><a href="{link(d) or "#" + d["id"]}">{E(d["t"])}<small>{E(d["k"])}</small></a></li>' for d in J["docs"])
    y, m, dd = map(int, J["checked"].split("-"))
    day = f"{dd} {MONTHS[m - 1]} {y}م"
    path, h1 = "/ports/", "مركز الموانئ"
    title = "لوائح الهيئة العامة للموانئ: اللائحة التشغيلية والأجور والتراخيص"
    cr, crld = cx["crumbs"]([("الرئيسية", "/"), (h1, None)])
    nd, nc = len(J["docs"]), len(J["circulars"])
    nf = sum(len(c.get("f", [])) for c in J["circulars"])
    lead = (f"نصوص لوائح الهيئة العامة للموانئ كاملة، ومعها {nc} تعميمًا، والأنظمة واللوائح البحرية، ولكل وثيقة رقم قرارها وتاريخها ومصدرها الرسمي." if texts else
            "لوائح الهيئة العامة للموانئ وتعاميمها في فهرس واحد: رقم قرار الاعتماد وتاريخه وإصداراته وعناوين المواد، ومعها نصوص الأنظمة البحرية المتاحة في المكتبة.")
    note = ("منقولة كما نُشرت في موقع الهيئة، ولا تُظهر صفحاته أرقام كثير من البنود، فيُرجع فيها إلى الملف الأصلي المرفق بكل وثيقة." if texts else "هذه الصفحة فهرس تعريفي لا نص.")
    body = f"""{cr}<h1>{h1}</h1>
<p class="lead">{lead}</p>
<ul class="pfacts"><li><b>{nd}</b> وثيقة للهيئة</li><li><b>{nc}</b> تعميمًا</li><li><b>{len(need)}</b> نظامًا ولائحة بنصها</li></ul>
<h2>لوائح الهيئة وتعليماتها</h2>
<ul class="mref hub">{toc}</ul>
{"".join(card(d, link(d), texts[d["id"]]["pdfUrl"] if d["id"] in texts else None) for d in J["docs"])}
<h2>الأنظمة واللوائح البحرية بنصوصها</h2>{libh}
<h3>قرارات واتفاقيات</h3><ul class="mref hub">{ordh}</ul>
<h3>أنظمة سابقة</h3><ul class="mref hub">{oldh}</ul>
<h2 id="tamim">تعاميم الهيئة</h2>
<p>عناوين التعاميم كما وردت في موقع الهيئة، مرتبة بالسنة، وما تكرر عنوانه في السنة نفسها ذُكر مرة واحدة.{f" ومع {nf} ملفًا رسميًا رابطه في موقع الهيئة؛ وأكثر الملفات صور ممسوحة لا نص فيها، وما بقي من التعاميم لم تنشر الهيئة ملفه." if J["links"] else ""} لا يبيّن الموقع في قائمته سريان التعميم، فيُتحقق من بقائه قبل الاستناد إليه.</p>
{circ}
<h2>ما لم يتوافر نصه</h2><ul>{"".join(f"<li>{E(t)}: {E(w)}.</li>" for t, w in J["missing"])}</ul>
<p class="note">المصدر: قسم «الأنظمة واللوائح» في الموقع الرسمي للهيئة العامة للموانئ، وروجع في {day}. {note} والموقع غير تابع للهيئة، والعبرة بالنص المنشور لديها وبآخر إصدار منه.</p>
{cx["share"](cx["site"] + path, title, "شارك الصفحة:")}"""
    cx["write"](path, cx["page"](path, title, body, f"{'نصوص' if texts else 'فهرس'} لوائح الهيئة العامة للموانئ: اللائحة التشغيلية، ورسوم وأجور الموانئ، والتخزين، والتراخيص، والوكلاء الملاحيون، بأرقام القرارات وتواريخها، و{nc} تعميمًا.", jsonld=[crld]), cx["today"])
