"""الصفحة الرئيسية بحسب نوع الزائر: واجهة يختار منها مساره، ثم أقسام المسار، ثم رسالة بما يمنحه الاشتراك.

يستدعيها build.py بالدالة build(ctx)، وأسلوبها static/home.css وسلوكها static/home.js.
- بلا JavaScript تظهر المسارات الثلاثة متتابعة، والاختيار روابط داخل الصفحة (#lawyers و#clients و#research).
- ما يُذكر عن الاشتراك مأخوذ من content/services.json وcontent/office.json، ويتوقف البناء إذا تغيّر الاشتراك ولم تُحدَّث الرسالة (check).
- لا يُذكر هنا إلا ما يعمل. ومسار العملاء إلى خدمات الشركة نفسها، ولا يُحال فيه عميل إلى مكتب آخر (المادة 19 من لائحة نظام المحاماة).
"""
import html

E = html.escape
I = {  # أيقونات خطية بمقاس 24
    "office": "M3 21h18M5 21V9M9 21V9M15 21V9M19 21V9M3 9h18L12 3z",
    "person": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M4 21c0-4 3.5-6 8-6s8 2 8 6",
    "book": "M4 5a2 2 0 0 1 2-2h13v15H6a2 2 0 0 0-2 2zM4 20a2 2 0 0 0 2 2h13v-4M9 7h6",
    "gavel": "M14 4l6 6M11 7l6 6M12.5 5.5l-4 4 6 6 4-4M10.500 11.500L3 19l2 2 7.500-7.500M13 21h8",
    "scroll": "M7 3h11v14a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-1h9v1a3 3 0 0 0 3 3M7 3v13M10 8h5M10 12h5",
    "clock": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M12 7v5l3 2",
    "form": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "ask": "M4 5h16v11H9l-5 4zM9 9h6M9 12h4",
    "folder": "M3 6h6l2 3h10v11H3z",
    "target": "M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM9 12l2 2 4-4",
    "pen": "M4 20l1-5L16 4l4 4L9 19zM13 7l4 4",
    "mail": "M3 6h18v12H3zM3 7l9 6 9-6",
    "calc": "M6 3h12v18H6zM9 7h6M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01",
    "list": "M4 6l1.500 1.500L8 5M4 13l1.500 1.500L8 12M4 19.500h.01M12 6h8M12 13h8M12 19.500h8",
    "globe": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "plan": "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4M9 15l2 2 4-4",
}
ARROW = '<svg class="pk-ar" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>'


def ico(k, n=24):
    return f'<svg viewBox="0 0 24 24" width="{n}" height="{n}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{I[k]}"/></svg>'


def check(sv, of):
    """رسالة الاشتراك مكتوبة أدناه بنودًا؛ يتوقف البناء إذا خالفت نص الاشتراك المعتمد."""
    p = {x["id"]: x for x in sv["plans"]}
    need = {"plan-monthly": ["استشارتان مكتوبتان قصيرتان (حتى صفحة لكل منهما)", "استشارة هاتفية 30 دقيقة كل شهر", "خصم 15% على بقية الخدمات", "ولا يُرحَّل ما لم يُستعمل"],
            "plan-yearly": ["اثني عشر شهرًا بسعر عشرة", "ومراجعة عقد واحد حتى 15 صفحة دون مقابل"]}
    for k, xs in need.items():
        for x in xs:
            if x not in p[k]["desc"]:
                raise SystemExit(f"tools/home.py: تغيّر نص الاشتراك {k} في services.json ولم تُحدَّث رسالة الرئيسية: {x}")
    if set(p) != {"plan-monthly", "plan-yearly"}:
        raise SystemExit("tools/home.py: تغيّرت خطط الاشتراك في services.json، فحدّث رسالة الرئيسية")
    if of and of["trial_hours"] != 24:
        raise SystemExit("tools/home.py: تغيّرت مدة التجربة في office.json، فراجع عبارات الرئيسية وصفحة الاشتراك")


def trial_box(of, for_client=False):
    """بيان التجربة: متى تنتهي، وما الذي يحدث بعدها. تستعمله الرئيسية وصفحة الاشتراك."""
    seats = {x["id"]: x["seats"] for x in of["plans"]}
    what = (f'تفتح لك {E(of["name"])} حتى {of["trial_seats"]} مستخدمين، وهو الجزء الرقمي من الاشتراكين.' if not for_client
            else "تفتح لك برنامج متابعة القضايا والمواعيد المشمول في الاشتراكين، وهو نفسه الذي تستعمله المكاتب.")
    return ('<ul class="pk-tr">'
            f'<li><b>ما تفتحه:</b> {what} أما الاستشارات والخصم ومراجعة العقد فتبدأ مع الاشتراك.</li>'
            '<li><b>متى تنتهي:</b> بعد 24 ساعة من إنشاء حساب البرنامج، ولكل حساب تجربة واحدة. وترى وقت انتهائها داخله.</li>'
            '<li><b>السداد:</b> لا نطلب بيانات دفع، ولا يُخصم منك شيء من تلقاء نفسه.</li>'
            '<li><b>بياناتك بعدها:</b> تبقى للقراءة والتصدير والحذف، وتعود الإضافة والتعديل على البيانات نفسها متى اشتركت.</li></ul>'), seats


def build(c):
    sv, of, n = c["sv"], c["of"], c["n"]
    check(sv, of)
    P = {x["id"]: x for x in sv["plans"]}
    S = {x["id"]: x for x in sv["services"]}
    num = lambda x: f"{x:,}"
    ask = c["ask"]

    def card(h, ic, t, d, tag="", rel=""):
        return (f'<li><a class="pk-c" href="{h}"{rel}><span class="pk-i">{ico(ic)}</span><b>{E(t)}</b><span>{E(d)}</span>'
                + (f'<small>{E(tag)}</small>' if tag else "") + "</a></li>")

    nf = ' rel="nofollow"'
    lib = [card("/saudi-laws/", "book", "الأنظمة واللوائح", "النص بالمواد وبآخر صيغة، وأصله وتعديلاته بتواريخها.", f"{num(n['laws'])} نظامًا ولائحة"),
           card("/hukm/", "gavel", "أحكام المحاكم", "أحكام بنصوصها، مرتبطة بالمواد التي طبّقتها.", f"{num(n['hukm'])} حكمًا بنصه الكامل"),
           card("/orders/", "scroll", "الأوامر والتعاميم", "المراسيم والأوامر والقرارات بنصها وحالة سريانها.", f"{num(n['orders'])} وثيقة")]
    law_cards = lib + [
        card("/tools/deadlines", "clock", "حاسبة المهل النظامية", "آخر يوم للاعتراض والتظلم والتنفيذ، ومعه مادته."),
        card("/templates/", "form", "النماذج والصيغ", "صحف دعاوى ومذكرات وعقود تُملأ وتُنزّل بصيغة Word.", f"{num(n['tpl'])} نموذجًا"),
        *([card("/assistant", "ask", "المساعد النظامي", "تسأل بلغتك، فتصلك المواد المتصلة بسؤالك وروابطها.")] if ask else []),
        card("/account", "folder", "ملفات القضايا والتنبيهات", "تجمع مواد القضية وأحكامها، وتُنبَّه إذا تغيّر نص تتابعه.", rel=nf),
        card("/commercial/", "target", "المراكز المتخصصة", "التجاري والإثبات والعمالي: المواد والأحكام والمهل معًا."),
        card("/services", "pen", "خدمات تساند مكتبك", "صياغة مذكرة أو مراجعة عقد بأتعاب معلنة.")]

    def svc(i, ic, t, d):
        pr = S[i]["price"].split("،")[0]
        return card(f"/request?s={i}", ic, t, d, pr[:1].upper() + pr[1:], nf)
    cl_cards = [
        svc("representation", "office", "توكيل محامٍ يمثلك", "يترافع عنك أمام المحاكم والجهات المختصة بعقد أتعاب مكتوب."),
        svc("opinion", "mail", "استشارة مكتوبة", "رأي في مسألتك يذكر النظام والمادة والتوصية."),
        svc("consult-call", "ask", "استشارة مرئية أو هاتفية", "جلسة في موعد يُتفق عليه لمناقشة خياراتك."),
        svc("contract-draft", "form", "صياغة عقد", "عقد وفق الأنظمة السعودية بحسب بياناتك ونطاق اتفاقك."),
        svc("contract-review", "target", "مراجعة عقد", "بيان مخاطر العقد والتعديلات التي تحمي مصلحتك."),
        svc("pleading", "pen", "مذكرة أو لائحة دعوى", "إعداد المذكرة بالوقائع والأسانيد والطلبات."),
        svc("notice-letter", "scroll", "إنذار أو خطاب قانوني", "خطاب إلى الطرف الآخر بالوقائع والسند والمطلوب."),
        card("/request", "list", "طلباتك السابقة", "تتابع حالة كل طلب أرسلته، وتوافق على عقده.", rel=nf),
        card("/tools/", "calc", "احسب حقك بنفسك", "مكافأة نهاية الخدمة، والمواريث، والمهل النظامية.")]
    rs_cards = lib + [
        card("/circulars/", "list", "فهرس التعاميم", "تعاميم البنك المركزي ووزارة العدل وغيرهما بأرقامها."),
        card("/bog-principles/", "target", "المبادئ والمدونات", "مبادئ المحكمة الإدارية العليا بروابطها الرسمية."),
        card("/law-projects/", "pen", "مشاريع الأنظمة", "ما طُرح لأخذ المرئيات، وموعد انتهاء استطلاعه."),
        *([card("/assistant", "ask", "المساعد النظامي", "تسأل بلغتك، فتصلك المواد المتصلة بسؤالك وروابطها.")] if ask else []),
        card("/en/laws", "globe", "الأنظمة بالإنجليزية", "روابط الترجمات الرسمية لدى هيئة الخبراء."),
        card("/account", "folder", "حساب مجاني للباحث", "تحفظ المواد وتظلّلها وتدوّن عليها، وتتابع تعديلها.", rel=nf)]

    seats = {x["id"]: x["seats"] for x in of["plans"]}
    AR = {3: "ثلاثة", 6: "ستة"}
    gives = lambda first, last: "".join(f"<li>{x}</li>" for x in first + [
        "<b>استشارتان مكتوبتان قصيرتان كل شهر،</b> حتى صفحة لكل منهما",
        "<b>استشارة هاتفية كل شهر،</b> مدتها 30 دقيقة",
        "<b>خصم 15%</b> على بقية الخدمات القانونية"] + last)
    prog = f"<b>{E(of['name'])}،</b> وصفحة يتابع منها كل عميل مواعيد جلساته"
    yearly = "<b>في الاشتراك السنوي:</b> اثنا عشر شهرًا بسعر عشرة، ومراجعة عقد حتى 15 صفحة دون مقابل"

    def plans(users):
        def one(i, nm, note):
            return (f'<a class="pk-p" href="/request?s={i}" rel="nofollow"><span>{nm}</span><b>{E(P[i]["price"])}</b><small>{note}</small></a>')
        return ('<div class="pk-ps">' + one("plan-monthly", "شهري", f'حتى {AR[seats["plan-monthly"]]} مستخدمين في البرنامج')
                + one("plan-yearly", "سنوي", f'حتى {AR[seats["plan-yearly"]]} مستخدمين في البرنامج') + "</div>")

    how = (f'<details class="pk-how"><summary>كيف يتم الاشتراك اليوم؟</summary><ol><li>تختار المدة وترسل الطلب من حسابك.</li>'
           f'<li>يصلك الرد خلال {E(sv["reply_days"])}.</li><li>تقرأ العقد وتوافق عليه من صفحة طلبك.</li>'
           '<li>تصلك بعد موافقتك طريقة السداد، ثم يُفعَّل اشتراكك على حسابك نفسه.</li></ol>'
           '<p>السداد المباشر داخل الموقع لم يُفعَّل بعد.</p></details>')

    def offer(k, title, lead, first, last, client):
        tb, _ = trial_box(of, client)
        trial = '<a class="btn pk-go" href="/office" rel="nofollow">ابدأ تجربة 24 ساعة</a><p class="pk-fine">لا بيانات دفع، ولا خصم تلقائي.</p>'
        if client:  # من يطلب خدمة لا يعنيه البرنامج أولًا، فالزر للاشتراك والتجربة رابط
            trial = ('<a class="btn pk-go" href="/request?s=plan-monthly" rel="nofollow">اطلب الاشتراك</a>'
                     f'<p class="pk-fine"><a href="/office" rel="nofollow">جرّب البرنامج 24 ساعة</a> دون بيانات دفع ولا خصم تلقائي.</p>')
        return (f'<aside class="pk-of" aria-labelledby="{k}-of"><h3 id="{k}-of">{title}</h3><p>{lead}</p><ul class="pk-gv">{gives(first, last)}</ul>'
                f'{plans(k)}{trial}'
                f'<details class="pk-how"><summary>ما الذي تشمله التجربة، وماذا بعدها؟</summary>{tb}</details>{how}</aside>')

    paths = [("lawyers", "للمحامين ومكاتب المحاماة"), ("clients", "للأفراد والمنشآت"), ("research", "للباحثين والمهتمين")]

    def panel(k, title, lead, inner, off, cta=""):
        sw = "".join(f'<a href="#{i}" data-path="{i}"{" aria-current=true" if i == k else ""}>{t}</a>' for i, t in paths)
        return (f'<section class="pk-w" id="{k}" aria-labelledby="{k}-t"><nav class="pk-sw" aria-label="تغيير المسار">{sw}</nav>'
                f'<div class="pk-g"><div class="pk-m"><header><h2 id="{k}-t" tabindex="-1">{title}</h2><p>{lead}</p>{cta}'
                + (f'<a class="pk-jump" href="#{k}-of">ما يمنحه الاشتراك وكيف تجرّبه {ARROW}</a>' if off else "") + f'</header>{inner}</div>{off}</div></section>')

    feat = (f'<div class="pk-f"><div><h3>{E(of["name"])}</h3><p>القضايا والعملاء والجلسات والمهل والأتعاب في مكان واحد، وبياناتك معمّاة لا يقرؤها غير مكتبك.</p>'
            f'<p class="pk-fl"><a class="btn" href="/office" rel="nofollow">ابدأ تجربة 24 ساعة</a><a class="pk-l" href="/office?demo=1" rel="nofollow">شاهده ببيانات افتراضية {ARROW}</a><a class="pk-l" href="/static/video/offices-w.mp4" data-tour="offices">شرح مصوّر {ARROW}</a><a class="pk-l" href="/law-office">تفاصيل البرنامج {ARROW}</a></p></div>'
            '<a class="pk-shot" href="/office?demo=1" rel="nofollow" tabindex="-1" aria-hidden="true"><img src="/static/img/office/dash.webp" alt="" width="1280" height="800" loading="lazy" decoding="async"></a></div>')
    steps = (f'<ol class="pk-st"><li><b>ترسل طلبك</b><span>تختار الخدمة وتكتب الوقائع من حسابك.</span></li><li><b>يصلك الرد</b><span>بالقبول أو الاعتذار خلال {E(sv["reply_days"])}.</span></li>'
             '<li><b>توافق على العقد</b><span>عقد أتعاب مكتوب يحدد النطاق والمقابل.</span></li><li><b>يبدأ العمل</b><span>بعد السداد، وتتابع حالته من صفحة طلبك.</span></li></ol>'
             f'<p class="pk-v"><a class="pk-l" href="/static/video/clients-w.mp4" data-tour="clients">شرح مصوّر: كيف تطلب خدمة {ARROW}</a></p>')
    who = (f'<p class="pk-who">يقدم هذه الخدمات {E(c["company"])}، والمحامي المسؤول {E(c["lawyer"])}، ترخيص رقم {E(c["lic"])}. '
           'ولا يلزمك الاشتراك لطلب خدمة واحدة، ولا تقوم علاقة التوكيل إلا بعد قبول الطلب وتوقيع العقد.</p>')
    body = panel("lawyers", "للمحامين ومكاتب المحاماة", "برنامج يدير مكتبك، ومكتبة تسند مذكراتك، وأدوات تضبط مهلك.",
                 feat + f'<ul class="pk-cs">{"".join(law_cards)}</ul>',
                 offer("lawyers", "ما يمنحه الاشتراك لمكتبك", "اشتراك واحد يجمع البرنامج والمساندة القانونية.", [prog], [yearly], False))
    body += panel("clients", "للأفراد والمنشآت", "اختر ما تحتاج إليه. الأتعاب معلنة، وما يتوقف منها على دراسة الطلب يصلك به عرض سعر قبل أي التزام.",
                  f'<ul class="pk-cs">{"".join(cl_cards)}</ul>{steps}{who}',
                  offer("clients", "ما يمنحك إياه الاشتراك", "لمن يحتاج إلى محامٍ يرجع إليه كل شهر، فردًا كان أو منشأة.", [], [yearly, "<b>برنامج متابعة القضايا والمواعيد،</b> إن كانت لك قضايا تتابعها"], True),
                  '<p class="pk-cta"><a class="btn" href="/request?s=opinion" rel="nofollow">اطلب استشارة مكتوبة</a><a class="btn ghost" href="/request?s=representation" rel="nofollow">وكّل محاميًا</a></p>')
    body += panel("research", "للباحثين والمهتمين بالأنظمة", "ابحث في النصوص والأحكام مباشرة. القراءة متاحة، والحساب المجاني يفتح لك النص كاملًا ويحفظ عملك.",
                  f'<ul class="pk-cs">{"".join(rs_cards)}</ul>', "")

    def door(k, ic, t, d, tags):
        return (f'<a class="pk-d" href="#{k}" data-path="{k}"><span class="pk-di">{ico(ic, 30)}</span><span class="pk-dt">{t}</span><span class="pk-dd">{d}</span>'
                f'<span class="pk-dl">{"".join(f"<i>{x}</i>" for x in tags)}</span><span class="pk-dg"><span>ادخل من هنا</span>{ARROW}</span></a>')
    hero = f"""<section class="pk" aria-labelledby="pk-h"><div class="pk-in">
<h1 id="pk-h"><span class="pk-b">{E(c["brand"])}</span> <span class="pk-s">منصة عمل لمكاتب المحاماة، وخدمات قانونية للأفراد والمنشآت، ومكتبة للأنظمة السعودية وأحكام القضاء</span></h1>
<div class="pk-fc"><div class="pk-ped" aria-hidden="true"><svg viewBox="0 0 1000 120" preserveAspectRatio="none"><path d="M4 117L500 5l496 112z" /></svg></div>
<p class="pk-q" id="pk-q">من أين تبدأ؟</p>
<nav class="pk-ds" aria-labelledby="pk-q">
{door("lawyers", "office", "للمحامين ومكاتب المحاماة", "أدِر قضايا مكتبك، وابحث في الأنظمة والأحكام، واضبط مهلك.", ["برنامج المكتب", "الأنظمة والأحكام", "المهل", "النماذج"])}
{door("clients", "person", "للأفراد والمنشآت", "اطلب استشارة أو صياغة عقد، أو وكّل محاميًا يدافع عنك.", ["توكيل محامٍ", "استشارة", "العقود", "المذكرات"])}
</nav>
<div class="pk-base"><p><a href="#research" data-path="research">للباحثين والمهتمين</a><span>ابحث مباشرة في الأنظمة والأحكام والأوامر</span></p>
<form class="hsearch" action="/search" role="search"><input type="search" name="q" data-ls placeholder="نظام العمل 77، فسخ العقد، رقم حكم" aria-label="ابحث في الأنظمة والأحكام والأوامر"><button>بحث</button></form></div>
<i class="pk-step" aria-hidden="true"></i></div>
</div></section>"""
    # يُعرف المسار قبل الرسم حتى لا تقفز الصفحة: من العنوان ثم من آخر اختيار على هذا الجهاز
    early = "<script>(function(){var h=document.documentElement,p='';try{p=localStorage.getItem('al_path')||''}catch(e){}var m=/^#(lawyers|clients|research)/.exec(location.hash);h.classList.add('pk-js');p=m?m[1]:p;if(/^(lawyers|clients|research)$/.test(p))h.setAttribute('data-path',p)})()</script>"
    head = f'<link rel="stylesheet" href="/static/home.css?v={c["ver"]}">{early}'
    return head, f'{hero}\n<div class="pk-ws">{body}</div>\n'
