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
            "plan-office-m": ["وحده، دون استشارات"], "plan-office-y": ["وحده، دون استشارات", "اثني عشر شهرًا بسعر عشرة"],
            "plan-yearly": ["اثني عشر شهرًا بسعر عشرة", "ومراجعة عقد واحد حتى 15 صفحة دون مقابل"]}
    for k, xs in need.items():
        for x in xs:
            if x not in p[k]["desc"]:
                raise SystemExit(f"tools/home.py: تغيّر نص الاشتراك {k} في services.json ولم تُحدَّث رسالة الرئيسية: {x}")
    if set(p) != set(need):
        raise SystemExit("tools/home.py: تغيّرت خطط الاشتراك في services.json، فحدّث رسالة الرئيسية")
    if of and of["trial_hours"] != 24:
        raise SystemExit("tools/home.py: تغيّرت مدة التجربة في office.json، فراجع عبارات الرئيسية وصفحة الاشتراك")


def trial_box(of, for_client=False):
    """بيان التجربة: متى تنتهي، وما الذي يحدث بعدها. تستعمله الرئيسية وصفحة الاشتراك."""
    seats = {x["id"]: x["seats"] for x in of["plans"]}
    what = (f'يفتح لك {E(of["name"])} كامل، حتى {of["trial_seats"]} مستخدمين.' if not for_client
            else "يفتح لك برنامج متابعة القضايا والمواعيد، وهو نفسه اللي تستعمله المكاتب.")
    return ('<ul class="pk-tr">'
            f'<li><b>وش تعطيك:</b> {what} والاستشارات والخصم ومراجعة العقد تبدأ مع الاشتراك اللي يشملها.</li>'
            '<li><b>متى تنتهي:</b> بعد 24 ساعة من فتح مكتبك في البرنامج، ولكل حساب تجربة وحدة. ووقت انتهائها مكتوب لك داخله.</li>'
            '<li><b>الدفع:</b> ما نطلب منك بيانات دفع، ولا ينخصم منك شي.</li>'
            '<li><b>بياناتك بعدها:</b> تبقى لك تقراها وتصدّرها وتحذفها، وترجع تضيف وتعدّل عليها متى ما اشتركت.</li></ul>'), seats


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
        card("/tools/deadlines", "clock", "حاسبة المهل النظامية", "تحسب لك آخر يوم للاعتراض والتظلم والتنفيذ، ومعه مادته."),
        card("/templates/", "form", "النماذج والصيغ", "صحف دعاوى ومذكرات وعقود، تعبّيها وتنزّلها Word.", f"{num(n['tpl'])} نموذجًا"),
        *([card("/assistant", "ask", "المساعد النظامي", "اسأل بكلامك، وتجيك المواد اللي تخص سؤالك وروابطها.")] if ask else []),
        card("/account", "folder", "ملفات القضايا والتنبيهات", "اجمع مواد القضية وأحكامها، وننبّهك إذا تغيّر نص تتابعه.", rel=nf),
        card("/commercial/", "target", "المراكز المتخصصة", "التجاري والإثبات والعمالي: المواد والأحكام والمهل في مكان واحد."),
        card("/services", "pen", "خدمات تساند مكتبك", "نصيغ لك مذكرة أو نراجع لك عقد، وأتعابها معلنة.")]

    def svc(i, ic, t, d):
        pr = S[i]["price"].split("،")[0]
        return card(f"/request?s={i}", ic, t, d, pr[:1].upper() + pr[1:], nf)
    cl_cards = [
        svc("representation", "office", "توكيل محامٍ يمثلك", "محامي يترافع عنك قدام المحاكم والجهات المختصة، بعقد أتعاب مكتوب."),
        svc("opinion", "mail", "استشارة مكتوبة", "نكتب لك رأي واضح في مسألتك، بالنظام والمادة والتوصية."),
        svc("consult-call", "ask", "استشارة مرئية أو هاتفية", "نتفق معك على موعد، ونناقش وضعك وخياراتك."),
        svc("contract-draft", "form", "صياغة عقد", "نكتب لك عقد على الأنظمة السعودية، يناسب اتفاقك وبياناتك."),
        svc("contract-review", "target", "مراجعة عقد", "نوضّح لك مخاطر العقد، ووش تعدّل فيه عشان تحمي مصلحتك."),
        svc("pleading", "pen", "مذكرة أو لائحة دعوى", "نجهّز مذكرتك بالوقائع والأسانيد والطلبات."),
        svc("notice-letter", "scroll", "إنذار أو خطاب قانوني", "خطاب رسمي للطرف الثاني، بالوقائع والسند والمطلوب."),
        svc("asaneed", "list", "تجهيز الأسانيد", "نجمع لك مواد الأنظمة والأحكام المنشورة في مسألتك، بمصادرها وحالة سريانها."),
        card("/request", "list", "طلباتك السابقة", "شوف وين وصل طلبك، ووافق على عقده.", rel=nf),
        card("/tools/", "calc", "احسب حقك بنفسك", "مكافأة نهاية الخدمة والمواريث والمهل، تعرفها قبل ما تسأل.")]
    rs_cards = lib + [
        card("/circulars/", "list", "فهرس التعاميم", "تعاميم البنك المركزي ووزارة العدل وغيرهما بأرقامها."),
        card("/bog-ahkam/", "target", "أحكام ديوان المظالم", "أحكامه بنصوصها أو بروابطها الرسمية، ومبادئ المحكمة الإدارية العليا."),
        card("/law-projects/", "pen", "مشاريع الأنظمة", "وش انطرح لأخذ المرئيات، ومتى ينتهي استطلاعه."),
        *([card("/assistant", "ask", "المساعد النظامي", "اسأل بكلامك، وتجيك المواد اللي تخص سؤالك وروابطها.")] if ask else []),
        card("/en/laws", "globe", "الأنظمة بالإنجليزية", "روابط الترجمات الرسمية لدى هيئة الخبراء."),
        card("/account", "folder", "حساب مجاني للباحث", "احفظ المواد وظلّلها واكتب عليها، وتابع تعديلها.", rel=nf)]

    seats = {x["id"]: x["seats"] for x in of["plans"]}
    AR = {3: "ثلاثة", 6: "ستة"}
    def gives(first, last):
        return "".join(f"<li>{x}</li>" for x in first + [
            "<b>استشارتين مكتوبتين قصيرتين كل شهر،</b> حتى صفحة لكل وحدة",
            "<b>استشارة هاتفية كل شهر،</b> مدتها 30 دقيقة",
            "<b>خصم 15%</b> على بقية الخدمات القانونية"] + last)
    prog = f"<b>{E(of['name'])}</b> كامل، ومعه صفحة يتابع منها كل عميل مواعيد جلساته"
    yearly = "<b>وفي السنوي:</b> اثنا عشر شهرًا بسعر عشرة، ومراجعة عقد حتى 15 صفحة دون مقابل"

    def plans(m, y):
        def one(i, nm):
            return (f'<a class="pk-p" href="/request?s={i}" rel="nofollow"><span>{nm}</span><b>{E(P[i]["price"])}</b><small>حتى {AR[seats[i]]} مستخدمين في البرنامج</small></a>')
        return '<div class="pk-ps">' + one(m, "شهري") + one(y, "سنوي") + "</div>"

    how = (f'<details class="pk-how"><summary>كيف أشترك اليوم؟</summary><ol><li>تختار المدة وترسل طلبك من حسابك.</li>'
           f'<li>نرد عليك خلال {E(sv["reply_days"])}.</li><li>تقرا العقد وتوافق عليه من صفحة طلبك.</li>'
           '<li>توصلك طريقة السداد، ونفعّل الاشتراك على حسابك نفسه.</li></ol>'
           '<p>الدفع داخل الموقع ما تفعّل إلى الآن.</p></details>')

    def offer(k, title, lead, inner, client):
        tb, _ = trial_box(of, client)
        trial = '<a class="btn pk-go" href="/office" rel="nofollow">ابدأ تجربة 24 ساعة</a><p class="pk-fine">ما نطلب بيانات دفع، ولا فيه خصم تلقائي.</p>'
        if client:  # من يطلب خدمة لا يعنيه البرنامج أولًا، فالزر للاشتراك والتجربة رابط
            trial = ('<a class="btn pk-go" href="/request?s=plan-monthly" rel="nofollow">اطلب الاشتراك</a>'
                     f'<p class="pk-fine"><a href="/office" rel="nofollow">جرّب البرنامج 24 ساعة</a> بدون بيانات دفع ولا خصم تلقائي.</p>')
        return (f'<aside class="pk-of" aria-labelledby="{k}-of"><h3 id="{k}-of">{title}</h3><p>{lead}</p>{inner}{trial}'
                f'<details class="pk-how"><summary>وش تشمل التجربة، ووش يصير بعدها؟</summary>{tb}</details>{how}</aside>')

    office_plans = (f'<h4 class="pk-pt">البرنامج وحده</h4><ul class="pk-gv"><li>{prog}</li><li>بدون استشارات، والسنوي بسعر عشرة أشهر</li></ul>{plans("plan-office-m", "plan-office-y")}'
                    f'<h4 class="pk-pt">البرنامج مع الاستشارات</h4><ul class="pk-gv">{gives(["<b>البرنامج نفسه</b> بكل مزاياه"], [yearly])}</ul>{plans("plan-monthly", "plan-yearly")}')
    client_plans = f'<ul class="pk-gv">{gives([], [yearly, "<b>برنامج متابعة القضايا والمواعيد،</b> إذا عندك قضايا تتابعها"])}</ul>{plans("plan-monthly", "plan-yearly")}'

    paths = [("lawyers", "للمحامين ومكاتب المحاماة"), ("clients", "للأفراد والمنشآت"), ("research", "للباحثين والمهتمين")]

    def panel(k, title, lead, inner, off, cta=""):
        sw = "".join(f'<a href="#{i}" data-path="{i}"{" aria-current=true" if i == k else ""}>{t}</a>' for i, t in paths)
        return (f'<section class="pk-w" id="{k}" aria-labelledby="{k}-t"><nav class="pk-sw" aria-label="تغيير المسار">{sw}</nav>'
                f'<div class="pk-g"><div class="pk-m"><header><h2 id="{k}-t" tabindex="-1">{title}</h2><p>{lead}</p>{cta}'
                + (f'<a class="pk-jump" href="#{k}-of">وش يعطيك الاشتراك وكيف تجرّبه {ARROW}</a>' if off else "") + f'</header>{inner}</div>{off}</div></section>')

    feat = (f'<div class="pk-f"><div><h3>{E(of["name"])}</h3><p>قضاياك وعملاؤك وجلساتك ومهلك وأتعابك في مكان واحد، وبياناتك معمّاة ما يقراها غير مكتبك.</p>'
            f'<p class="pk-fl"><a class="btn" href="/office" rel="nofollow">ابدأ تجربة 24 ساعة</a><a class="pk-l" href="/office?demo=1" rel="nofollow">شوفه ببيانات افتراضية {ARROW}</a><a class="pk-l" href="/static/video/offices-w.mp4" data-tour="offices">شرح مصوّر {ARROW}</a><a class="pk-l" href="/law-office">تفاصيل البرنامج {ARROW}</a></p></div>'
            '<a class="pk-shot" href="/office?demo=1" rel="nofollow" tabindex="-1" aria-hidden="true"><img src="/static/img/office/dash.webp" alt="" width="1280" height="800" loading="lazy" decoding="async"></a></div>')
    steps = (f'<ol class="pk-st"><li><b>ترسل طلبك</b><span>تختار الخدمة وتكتب لنا وش صار، من حسابك.</span></li><li><b>نرد عليك</b><span>بالقبول أو الاعتذار خلال {E(sv["reply_days"])}.</span></li>'
             '<li><b>توافق على العقد</b><span>عقد أتعاب مكتوب يوضّح الشغل والمقابل.</span></li><li><b>نبدأ الشغل</b><span>بعد السداد، وتتابعه من صفحة طلبك.</span></li></ol>'
             f'<p class="pk-v"><a class="pk-l" href="/static/video/clients-w.mp4" data-tour="clients">شرح مصوّر: كيف تطلب خدمة {ARROW}</a></p>')
    who = (f'<p class="pk-who">يقدم هذه الخدمات {E(c["company"])}، والمحامي المسؤول {E(c["lawyer"])}، ترخيص رقم {E(c["lic"])}. '
           'وما يلزمك تشترك عشان تطلب خدمة وحدة. ولا تقوم علاقة التوكيل إلا بعد قبول الطلب وتوقيع العقد.</p>')
    body = panel("lawyers", "للمحامين ومكاتب المحاماة", "برنامج يرتّب شغل مكتبك، ومكتبة تسند مذكراتك، وأدوات تحسب لك المهل.",
                 feat + f'<ul class="pk-cs">{"".join(law_cards)}</ul>',
                 offer("lawyers", "اشتراك على قد مكتبك", "خذ البرنامج وحده، أو ضيف عليه استشارات كل شهر.", office_plans, False))
    body += panel("clients", "للأفراد والمنشآت", "اختر اللي تحتاجه. الأتعاب مكتوبة قدامك، واللي يحتاج دراسة يوصلك فيه عرض سعر قبل ما تلتزم بشي.",
                  f'<ul class="pk-cs">{"".join(cl_cards)}</ul>{steps}{who}',
                  offer("clients", "محامي ترجع له كل شهر", "للفرد والمنشأة اللي تحتاج رأي قانوني قريب منها طول الشهر.", client_plans, True),
                  '<p class="pk-cta"><a class="btn" href="/request?s=opinion" rel="nofollow">اطلب استشارة مكتوبة</a><a class="btn ghost" href="/request?s=representation" rel="nofollow">وكّل محامي</a></p>')
    body += panel("research", "للباحثين والمهتمين بالأنظمة", "دوّر في النصوص والأحكام على طول. القراءة مفتوحة، والحساب المجاني يفتح لك النص كامل ويحفظ شغلك.",
                  f'<ul class="pk-cs">{"".join(rs_cards)}</ul>', "")

    def door(k, ic, t, d, tags):
        return (f'<a class="pk-d" href="#{k}" data-path="{k}"><span class="pk-di">{ico(ic, 30)}</span><span class="pk-dt">{t}</span><span class="pk-dd">{d}</span>'
                f'<span class="pk-dl">{"".join(f"<i>{x}</i>" for x in tags)}</span><span class="pk-dg"><span>تفضّل من هنا</span>{ARROW}</span></a>')
    hero = f"""<section class="pk" aria-labelledby="pk-h"><div class="pk-in">
<h1 id="pk-h"><span class="pk-b">{(f'<span class="pk-logo"><img src="{E(c["logo"])}" alt="{E(c["brand"])}" width="800" height="602" fetchpriority="high"></span>') if c.get("logo") else E(c["brand"])}</span> <span class="pk-s">منصة عمل لمكاتب المحاماة، وخدمات قانونية للأفراد والمنشآت، ومكتبة للأنظمة السعودية وأحكام القضاء</span></h1>
<div class="pk-fc"><div class="pk-ped" aria-hidden="true"><svg viewBox="0 0 1000 120" preserveAspectRatio="none"><path d="M4 117L500 5l496 112z" /></svg></div>
<p class="pk-q" id="pk-q">وش تحتاج اليوم؟</p>
<nav class="pk-ds" aria-labelledby="pk-q">
{door("lawyers", "office", "للمحامين ومكاتب المحاماة", "رتّب قضايا مكتبك، ودوّر في الأنظمة والأحكام، وتابع مهلك أول بأول.", ["برنامج المكتب", "الأنظمة والأحكام", "المهل", "النماذج"])}
{door("clients", "person", "للأفراد والمنشآت", "عندك قضية أو عقد؟ اسأل محامي، أو وكّله يمسك قضيتك.", ["توكيل محامٍ", "استشارة", "العقود", "المذكرات"])}
</nav>
<div class="pk-base"><p><a href="#research" data-path="research">للباحثين والمهتمين</a><span>دوّر على طول في الأنظمة والأحكام والأوامر</span></p>
<form class="hsearch" action="/search" role="search"><input type="search" name="q" data-ls placeholder="نظام العمل 77، فسخ العقد، رقم حكم" aria-label="ابحث في الأنظمة والأحكام والأوامر"><button>بحث</button></form></div>
<i class="pk-step" aria-hidden="true"></i></div>
</div></section>"""
    # يُعرف المسار قبل الرسم حتى لا تقفز الصفحة: من العنوان ثم من آخر اختيار على هذا الجهاز
    early = "<script>(function(){var h=document.documentElement,p='';try{p=localStorage.getItem('al_path')||''}catch(e){}var m=/^#(lawyers|clients|research)/.exec(location.hash);h.classList.add('pk-js');p=m?m[1]:p;if(/^(lawyers|clients|research)$/.test(p))h.setAttribute('data-path',p)})()</script>"
    head = f'<link rel="stylesheet" href="/static/home.css?v={c["ver"]}">{early}'
    return head, f'{hero}\n<div class="pk-ws">{body}</div>\n'
