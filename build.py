#!/usr/bin/env python3
"""يبني الموقع الثابت arablawyers.xyz من مجلد content إلى _site.

الاستخدام: python3 build.py
إضافة مقال جديد: أنشئ ملفًا في content/articles/<slug>.md بالرأس نفسه المستخدم في بقية المقالات.
"""
import collections, gzip, html, importlib.util, json, lzma, os, re, shutil, datetime
from itertools import groupby
from pathlib import Path
from urllib.parse import quote, unquote
import markdown
import yaml
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from consolidate import consolidate, notes_of, status as art_status  # noqa: E402
import legal_links as LLK  # noqa: E402
import project_links as PLK  # noqa: E402

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://arablawyers.xyz"
SEM_URL = "https://altalhi-search.arablawyers-com.workers.dev"  # عامل البحث بالمعنى (search/)
BRAND = "دليل الحقوق"  # اعتمده المستخدم 28 ديسمبر 2026 (اسم تجاري محجوز TN-9483515 باسم سامي)
NAME = BRAND  # الاسم الظاهر (21 ديسمبر 2026 بعد صدور السجل التجاري)
OLD_NAME = "كبسولات قانونية"  # اسم سلسلة المحتوى اليومي والاسم السابق، يظهر سطرًا فرعيًا صغيرًا
# الشعار من موضع واحد: لتغيير الاسم والشعار عند اعتماد البراند عدّل BRAND أعلاه وهذه المسارات فقط (الصور في static/img/)
BRAND_SUB = "الأنظمة والأحكام والخدمات القانونية"  # السطر الصغير تحت الاسم في الرأس والتذييل
def _vimg(p):
    """رابط صورة بمعامل إصدار من بصمتها، حتى لا تبقى النسخة القديمة في ذاكرة المتصفح بعد تغيير الشعار."""
    import hashlib
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), p.lstrip("/"))
    return p + "?v=" + hashlib.md5(open(f, "rb").read()).hexdigest()[:8] if os.path.exists(f) else p
LOGO_SM, LOGO_MD, LOGO = _vimg("/static/img/logo-104.png"), _vimg("/static/img/logo-300.png"), _vimg("/static/img/logo.png")
# الشعار الكامل الفاتح (طلب المستخدم 28 ديسمبر 2026: الواجهة بلون الحجر والميزان كحلي وذهبي والاسم تحتها)
EMBLEM = _vimg("/static/img/emblem.webp")  # الشعار الكامل داخل قرص فاتح بإطار ذهبي، في الدائرة التي كانت تحمل صورة المحامي
LOGO_H = _vimg("/static/img/logo-h.webp")  # الشعار الأفقي الفاتح للرأس والتذييل
# بيانات الشركة من السجل التجاري وعقد التأسيس (صدر السجل 20/12/2026)
COMPANY = "شركة سامي شاكر الطلحي للمحاماة والاستشارات القانونية"
COMPANY_KIND = "شركة مهنية ذات مسؤولية محدودة من شخص واحد"
CR_NO = "7055757129"
CITY = "جدة"
PHONE = "0533349886"
PHONE_INTL = "+966533349886"
# الهوية العامة (17 ديسمبر 2026): المحتوى يُنسب إلى فريق المنصة، ويشرف عليه المحامي المرخص بصفته الفردية
# وتدير المنصة الشركة المهنية. لا يُنشر رقم هوية ولا تاريخ ميلاد ولا عنوان وطني ولا صورة ترخيص.
AUTHOR = f"فريق {BRAND}"
AUTHOR_TITLE = "منصة توعية قانونية بالأنظمة السعودية"
AUTHOR_FULL = AUTHOR
EG_NAME = AUTHOR
EG_TITLE = AUTHOR_TITLE
LAWYER = "المحامي سامي شاكر الطلحي"
LAWYER_FULL = "المحامي سامي شاكر عواض الطلحي"
LAWYER_LIC = "45232"
NOTARY_LIC = "47/110382"  # ترخيص توثيق صادر من وزارة العدل للمحامي (لا للشركة)
LAWYER_LINE = f"مرخص بمزاولة مهنة المحاماة برقم {LAWYER_LIC}، وترخيص توثيق رقم {NOTARY_LIC}"
COMPANY_LINE = f"{COMPANY}، {COMPANY_KIND}، سجل تجاري (الرقم الوطني الموحد) {CR_NO}، {CITY}"
CONTACT_LINE = f"{COMPANY} · {LAWYER}، ترخيص {LAWYER_LIC} · للتواصل {PHONE}"
CONTACT_HTML = (f'<p class="note contact-line">{html.escape(COMPANY)} · {LAWYER}، ترخيص {LAWYER_LIC} · للتواصل '
                f'<a href="tel:{PHONE_INTL}" dir="ltr">{PHONE}</a>. محتوى توعوي عام، لا يُغني عن استشارة.</p>')  # لا تظهر على المقالات المصرية
_S = json.loads((Path(__file__).parent / "content/settings.json").read_text(encoding="utf-8"))
DESC_DEFAULT = f"{BRAND} ({COMPANY}) منصة قانونية بالأنظمة السعودية، يشرف على محتواها {LAWYER}، {LAWYER_LINE}."
DESC = _S.get("description") or DESC_DEFAULT
HERO = _S.get("hero_text") or "معلومة قانونية مختصرة كل يوم عن الأنظمة السعودية، مع ذكر النظام ورقم المادة والمصدر الرسمي، بلغة واضحة يفهمها الجميع."
WHATSAPP = _S.get("whatsapp") or ""  # رقم الأعمال المعتمد يُضاف في content/settings.json عند اعتماده
SOCIAL = [(n, _S[k]) for n, k in (("فيسبوك", "facebook"), ("X", "x"), ("إنستغرام", "instagram"), ("يوتيوب", "youtube"), ("تيك توك", "tiktok"), ("تيليجرام", "telegram"), ("لينكدإن", "linkedin")) if _S.get(k)]
DISCLAIMER = _S.get("disclaimer") or "المحتوى للتوعية القانونية العامة، ولا يُعد استشارة قانونية في حالة بعينها، ولا يغني عن مراجعة النص النظامي الرسمي."
E = html.escape
# الحساب والتسجيل: يُفعَّل بإدخال إعداد تطبيق الويب من Firebase في content/auth.json (firebase.apiKey ...)
_AF = Path(__file__).parent / "content/auth.json"
_A = json.loads(_AF.read_text(encoding="utf-8")) if _AF.exists() else {}
AUTH_CFG = _A.get("firebase") or {}
AUTH_ON = bool(AUTH_CFG.get("apiKey"))
AUTH_GATE = (_A.get("gate") or "none") if AUTH_ON else "none"   # none | partial | full
AUTH_FREE = int(_A.get("free_articles") or 10)
AUTH_JS = ('<script>window.ALAUTH=' + json.dumps({"firebase": AUTH_CFG, "facebook": bool(_A.get("facebook")), "tools": bool(_A.get("gate_tools")), "owners": _A.get("owners") or [], "news": _A.get("newsletter") or "off", "ver": "{VER}"}, ensure_ascii=False) + '</script>'
           '<script src="/static/auth.js?v={VER}" defer></script>') if AUTH_ON else ""
_FOLLOW_ORDER = ("تيليجرام", "يوتيوب", "X", "إنستغرام", "تيك توك", "فيسبوك")
FOLLOW = ('<aside class="follow"><p><strong>كل يوم كبسولة قانونية تهمك.</strong> تابع "' + BRAND + '" على منصتك المفضلة (<a href="/follow">كل الحسابات</a>):</p><div class="fl">'
          + "".join(f'<a href="{u}" rel="noopener" target="_blank">{n}</a>' for k in _FOLLOW_ORDER for n, u in SOCIAL if n == k)
          + (f'<a class="wa" href="{WHATSAPP}" rel="noopener" target="_blank">واتساب للتواصل</a>' if WHATSAPP else "") + '</div></aside>')
TOOLS_HTML = ('<section class="tools" aria-label="الحاسبات القانونية">'
    '<a class="tool" href="/tools/mawarith"><span class="ti">⚖</span><span><b>حاسبة المواريث الشرعية</b>'
    '<small>نصيب كل وارث بالكسر والنسبة والمبلغ، مع الحجب والعول والرد والحمل وحل مفصل، وفق نظام الأحوال الشخصية.</small></span><i>احسبها الحين ←</i></a>'
    '<a class="tool" href="/tools/end-of-service"><span class="ti">💼</span><span><b>الحاسبة العمالية</b>'
    '<small>مكافأة نهاية الخدمة وأجر الإجازات والأجور المتأخرة والأجر الإضافي والتعويضات، وفق نظام العمل.</small></span><i>احسبها الحين ←</i></a>'
    '<a class="tool" href="/tools/deadlines"><span class="ti">⏳</span><span><b>حاسبة المهل النظامية</b>'
    '<small>آخر يوم للاستئناف والنقض والتظلم ودعوى بطلان التحكيم والدعوى العمالية وغيرها، بالتاريخين، مع المادة وحفظ الموعد والتذكير به.</small></span><i>احسبها الحين ←</i></a>'
    '<a class="tool" href="/tools/bankruptcy-distribution"><span class="ti">🏛</span><span><b>حاسبة توزيع حصيلة التصفية</b>'
    '<small>نصيب كل دائن بحسب ترتيب أولوية الديون في نظام الإفلاس، مع الرهن وأجور العمال وقسمة الغرماء. ومعها أداة اختيار إجراء الإفلاس المناسب.</small></span><i>احسبها الحين ←</i></a>'
    '<a class="tool" href="/tools/bankruptcy-vote"><span class="ti">🗳</span><span><b>حاسبة نتيجة تصويت الدائنين</b>'
    '<small>هل قبل الدائنون مقترح التسوية أو إعادة التنظيم؟ نصاب الثلثين لكل فئة، وشرط غير ذوي العلاقة، وحالة التصديق رغم رفض فئة.</small></span><i>احسبها الحين ←</i></a>'
    '<a class="tool" href="/tools/bankruptcy-claim"><span class="ti">📝</span><span><b>أداة تجهيز مطالبة الدائن</b>'
    '<small>آخر موعد لتقديم مطالبتك في إجراء الإفلاس، وفحص اكتمال بياناتها ومستنداتها، وملخص قابل للطباعة.</small></span><i>جهّز مطالبتك ←</i></a>'
    '</section>')
TOOLS_LIST = [("/tools/mawarith", "حاسبة المواريث الشرعية"), ("/tools/end-of-service", "الحاسبة العمالية"),
              ("/tools/deadlines", "حاسبة المهل النظامية"),
              ("/tools/bankruptcy-distribution", "حاسبة توزيع حصيلة التصفية"), ("/tools/bankruptcy-vote", "حاسبة نتيجة تصويت الدائنين"),
              ("/tools/bankruptcy-claim", "أداة تجهيز مطالبة الدائن")]
tools_faq = [
    ("هل الحاسبات مجانية؟", "إي نعم، كل الحاسبات والنماذج مجانية. وعشان تطلع لك نتيجة الحاسبة تسجّل دخولك بحساب مجاني."),
    ("على أي نظام تعتمد حاسبة المواريث؟", "على أحكام الميراث في نظام الأحوال الشخصية السعودي، وتوضّح لك نصيب كل وارث وسببه ومادته."),
    ("وش تحسب الحاسبة العمالية؟", "مكافأة نهاية الخدمة بحسب سبب انتهاء العلاقة، وأجر الإجازة، والأجور المتأخرة، والأجر الإضافي، وتعويض الإشعار، وفق نظام العمل."),
    ("هل تنحفظ بياناتي؟", "لا، الحساب داخل متصفحك، وما ينحفظ شي إلا في رابط المسألة إذا اخترت تشاركه، أو في حسابك إذا حفظتها بنفسك."),
    ("هل نتيجة الحاسبة ملزمة؟", "لا، النتيجة تقدير إرشادي مبني على النص النظامي. والفصل في الحق عند الجهة المختصة، حسب وقائع كل حالة ومستنداتها."),
]
MIN_CAT = 3  # أقل عدد مقالات ليُفهرس التصنيف ويظهر في شرائح الرئيسية
YEAR = datetime.date.today().year
TODAY = datetime.date.today().isoformat()
# إحصاءات الزيارات: Cloudflare Web Analytics (بلا ملفات ارتباط)، حساب المالك، أُعدّ 15 ديسمبر 2026
# إحصاءات Cloudflare: لا تُحمَّل في متصفح المالك (al_owner) حتى لا تُحتسب زياراته، إلا إذا اختار احتسابها (al_owner_track)
CF_BEACON = ("<script>(function(){try{if(localStorage.getItem('al_owner')&&!localStorage.getItem('al_owner_track'))return}catch(e){}"
             "var s=document.createElement('script');s.defer=true;s.src='https://static.cloudflareinsights.com/beacon.min.js';"
             "s.setAttribute('data-cf-beacon','{\"token\": \"99dda48d87cf45c1a0d54f5f9b76bb68\"}');document.head.appendChild(s)})()</script>")
# ---------- الأمان (17 ديسمبر 2026) ----------
# GitHub Pages لا يسمح برؤوس HTTP مخصصة، فما أمكن منها يُضبط بوسوم meta: منع الإضافات (object)، وتثبيت base،
# وترقية أي طلب http إلى https، وسياسة المُحيل. ومنع تأطير الموقع داخل مواقع أخرى (clickjacking) بسكربت مبكر لأن
# frame-ancestors لا يعمل من meta.
SEC_HEAD = ('<meta http-equiv="Content-Security-Policy" content="object-src \'none\'; base-uri \'self\'; upgrade-insecure-requests">\n'
            '<meta name="referrer" content="strict-origin-when-cross-origin">\n'
            "<script>if(self!==top){document.documentElement.style.display='none';try{top.location=self.location.href}catch(e){}}</script>")
_iadx = __import__("importlib.util").util
_spa = _iadx.spec_from_file_location("agency_docs", Path(__file__).parent / "tools/agency_docs.py"); AD = _iadx.module_from_spec(_spa); _spa.loader.exec_module(AD)
CHECKED_DOCS = "2026-12-28"  # تاريخ نقل وثائق الجهات من مواقعها
VER = __import__("hashlib").md5(b"".join((ROOT / "static" / f).read_bytes() for f in sorted(["style.css", "report.css", "eos.js", "mawarith.js", "mawarith-engine.js", "calc-tools.js", "bk.js", "law.js", "tpl.js", "lib.js", "orders.js", "docs.js", "projects.js", "lsearch.js", "dsearch.js", "auth.js", "desk.js", "docx.js", "deadlines.js", "pwa.js", "owner.js", "request.js", "redact.js", "redact-vocab.txt", "assistant.js", "assistant-doc.js", "assistant.css", "fx.js", "about-motion.js", "office.js", "office-pro.js", "office-lib.js", "deadline-core.js", "office-core.js", "office-ui.js", "file-core.js", "office-files.js", "client.js", "office.css", "home.css", "office-page.css", "home.js", "tour.js", "support.js", "support-ui.js", "support-core.js", "support.css", "support-model.json", "img/logo-104.png"]) if (ROOT / "static" / f).exists())).hexdigest()[:8]
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
urls = []
images = {}


def enc(path):
    return quote(path, safe="/#")


def write(path, content, lastmod=None):
    urls.append((path, lastmod))
    rel = path.strip("/")
    f = (OUT / rel / "index.html") if path.endswith("/") else (OUT / f"{rel}.html")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")


UI_JS = r"""<script>(function(){var b=document.querySelector('.prog i');if(!b||!document.querySelector('.post'))return;var f=function(){var h=document.documentElement,m=h.scrollHeight-h.clientHeight;b.style.transform='scaleX('+(m>0?h.scrollTop/m:0)+')';};addEventListener('scroll',f,{passive:true});f();})();
document.addEventListener('click',function(e){var t=e.target.closest('.ddb');document.querySelectorAll('.dd.open').forEach(function(d){if(!t||d!==t.parentNode)d.classList.remove('open');});if(t)t.parentNode.classList.toggle('open');});
(function(){var l=[].slice.call(document.querySelectorAll('.stoc a'));if(!l.length)return;
var hs=l.map(function(a){return document.getElementById(decodeURIComponent(a.hash.slice(1)));});
var f=function(){var k=-1;hs.forEach(function(h,i){if(h&&h.getBoundingClientRect().top<140)k=i;});l.forEach(function(a,i){a.classList.toggle('on',i===k);});};
addEventListener('scroll',f,{passive:true});f();})();</script>"""

LANG_JS = r"""<script>
(function(){var b=document.getElementById('langbtn');if(!b)return;var h=location.hostname;
if(/translate\.goog$/.test(h)||/[?&]_x_tr_tl=/.test(location.search)){
 document.documentElement.setAttribute('dir','ltr');document.documentElement.setAttribute('lang','en');document.body.classList.add('is-en');
 b.textContent='عربي';b.setAttribute('lang','ar');b.href='https://arablawyers.xyz'+location.pathname;b.setAttribute('translate','no');b.classList.add('notranslate');
 var n=document.createElement('div');n.className='mt-note notranslate';n.setAttribute('translate','no');
 n.textContent='Machine translation for convenience. The Arabic text prevails.';document.querySelector('main').prepend(n);}
else{var p=location.pathname.replace(/\.html$/,'').replace(/\/$/,'')||'/';
 if(/^\/en\//.test(p)){b.textContent='عربي';b.setAttribute('lang','ar');b.removeAttribute('hreflang');b.href=p=='/en/laws'?'/saudi-laws/':p.slice(3);}
 else if({'/privacy':1,'/terms':1,'/disclaimer':1,'/about':1}[p]){b.href='/en'+p;}
 else{b.href='https://arablawyers-xyz.translate.goog'+location.pathname+'?_x_tr_sl=ar&_x_tr_tl=en&_x_tr_hl=en';}}
})();
</script>"""


NAV = [("/", "الرئيسية"), ("/articles/", "الكبسولات"), ("/saudi-laws/", "الأنظمة السعودية"), ("/orders/", "الأوامر والتعاميم"), ("/law-projects/", "مشاريع الأنظمة"),
       ("/tools/", "الحاسبات"), ("/bankruptcy/", "الإفلاس"), ("/categories/", "التصنيفات"), ("/about", "عن المحامي"), ("/contact", "تواصل")]
# القائمة العلوية مجمّعة: (رابط، اسم) أو (اسم المجموعة، [(رابط، اسم، وصف)])
NAV_MENU = [("/", "الرئيسية"),
            ("المكتبة النظامية", [("/saudi-laws/", "الأنظمة السعودية", "نصوص الأنظمة واللوائح بالمواد"),
                                  ("/hukm/", "أحكام المحاكم", "بنصوصها الكاملة ونتيجة استئنافها ومواد الأنظمة التي طبقتها"),
                                  ("/ahkam/", "مجموعات الأحكام 1434 و1435هـ", "أحكام جزائية وحقوقية وأحوال شخصية"),
                                  ("/crsd/", "قرارات الأوراق المالية", "قرارات لجان الفصل والاستئناف بنصوصها"),
                                  ("/orders/", "الأوامر والتعاميم", "الأوامر الملكية والمراسيم والقرارات"),
                                  ("/circulars/", "فهرس التعاميم", "تعاميم البنك المركزي ووزارة العدل وهيئة السوق"),
                                  ("/docs/", "وثائق الجهات الحكومية", "لوائح وقواعد وتعاميم وأدلة كما نشرتها الجهات"),
                                  ("/law-projects/", "مشاريع الأنظمة", "المشروعات المطروحة لأخذ المرئيات"),
                                  ("/bog-ahkam/", "أحكام ديوان المظالم", "إدارية وتجارية وجزائية، بنصوصها أو روابطها الرسمية"),
                                  ("/bog-principles/", "مبادئ الإدارية العليا", "مبادئ ديوان المظالم بروابطها الرسمية"),
                                  ("/gstc-codices/", "مدونات اللجان الضريبية", "مبادئ وقرارات اللجان الزكوية والضريبية والجمركية"),
                                  ("/bfc-codex/", "المبادئ المصرفية والتمويلية", "مدونة لجان المنازعات المصرفية والتمويلية"),
                                  ("/templates/", "النماذج الإرشادية", "نماذج خطابات وطلبات جاهزة")]),
            ("الأدوات", [("/tools/", "كل الحاسبات", "حاسبات قانونية دقيقة ومجانية"),
                         ("/tools/mawarith", "حاسبة المواريث", "نصيب كل وارث مع الحل المفصل"),
                         ("/tools/end-of-service", "الحاسبة العمالية", "مكافأة نهاية الخدمة والمستحقات"),
                         ("/tools/deadlines", "حاسبة المهل", "مواعيد الاعتراض والتظلم والدعاوى"),
                         ("/bankruptcy/", "دليل الإفلاس", "الإجراءات والأدوات ونص النظام"),
                         ("/commercial/", "المركز التجاري", "المواد والأحكام والمهل والنماذج"),
                         ("/evidence/", "مركز الإثبات", "مواد الإثبات وتطبيقاتها القضائية"),
                         ("/labor/", "المركز العمالي", "نظام العمل والمهل والحاسبات"),
                         ("/ports/", "مركز الموانئ", "نصوص لوائح الموانئ وتعاميمها")]),
            ("عن المحامي", [("/about", "عن المحامي", "الشركة والمحامي المسؤول والترخيص"),
                            ("/articles/", "الكبسولات القانونية", "مقالات توعوية من إعداد الفريق"),
                            ("/categories/", "التصنيفات", "الكبسولات مرتبة بالموضوع")])]

# المساعد النظامي (content/assistant.json): روابطه في القائمة والواجهة والتذييل تظهر مع live=true وحده
ASK = json.loads((Path(__file__).parent / "content/assistant.json").read_text(encoding="utf-8"))
ASK_LIVE = bool(ASK["live"])
if ASK_LIVE:
    next(x for x in NAV_MENU if x[0] == "الأدوات")[1].insert(0, ("/assistant", "المساعد النظامي", "اسأل عن الأنظمة وتصلك النصوص بروابطها"))

# ---------- الخدمات المدفوعة (content/services.json) ----------
# live=false: صفحات /services و/subscription و/request مخفية (noindex، خارج القوائم وخريطة الموقع، ونموذج الطلب معطّل).
# live=true: تظهر في القائمة وخريطة الموقع ويعمل نموذج الطلب. والبناء يرفض live=true ما دام في الملف حقل بين معقوفين [ ]
# (السجل التجاري، الأسعار، مدد التسليم، اسم المنصة...) حتى لا يُطلق الموقع ببيانات ناقصة.
_SVF = Path(__file__).parent / "content/services.json"
SV = json.loads(_SVF.read_text(encoding="utf-8")) if _SVF.exists() else None
if SV:  # on=false يخفي الخدمة كليًا (الصفحات ونموذج الطلب والدردشة)
    SV["services"] = [x for x in SV["services"] if x.get("on", True)]
SV_LIVE = bool(SV and SV.get("live"))
# دردشة خدمة العملاء (tools/support.py، docs/SUPPORT.md): زرها في كل صفحة، وأجوبتها من بيانات الموقع
SUP = json.loads((Path(__file__).parent / "content/support.json").read_text(encoding="utf-8"))
SUP_ON = bool(SUP["on"] and SV_LIVE)
if SV_LIVE:
    _LG = json.loads((Path(__file__).parent / "content/legal.json").read_text(encoding="utf-8")).get("privacy_services") or []
    if not _LG:
        raise SystemExit("services.json: live=true مرفوض قبل إضافة privacy_services في legal.json")
    _LGE = json.loads((Path(__file__).parent / "content/legal_en.json").read_text(encoding="utf-8")).get("privacy_services") or []
    _todo = sorted(set(re.findall(r"\[[^\]\n]{1,40}\]", json.dumps([{k: v for k, v in SV.items() if k != "_note"}, _LG, _LGE], ensure_ascii=False))))
    if _todo:
        raise SystemExit("services.json: live=true مرفوض قبل استكمال: " + "، ".join(_todo))
    NAV_MENU.insert(len(NAV_MENU) - 2, ("الخدمات", [("/services", "الخدمات القانونية", "استشارات وصياغة ومراجعة بأتعاب مكتوبة قدامك"),
                                                   ("/request", "اطلب خدمة", "أرسل طلبك والمحامي يتواصل معك"),
                                                   ("/subscription", "الاشتراك", "البرنامج وحده، أو مع استشارات كل شهر")]))


# ---------- برنامج إدارة مكاتب المحاماة (content/office.json): الاسم في موضع واحد ----------
OF = json.loads((Path(__file__).parent / "content/office.json").read_text(encoding="utf-8")) if AUTH_ON and SV_LIVE else None
if OF:
    OF["terms"] = [(h, t.replace("{name}", OF["name"])) for h, t in OF["terms"]]
    OF["ver"] = __import__("hashlib").md5(json.dumps(OF["terms"], ensure_ascii=False).encode()).hexdigest()[:10]
    OF["line"] = {x["id"]: x["line"].replace("{name}", OF["name"]) for x in OF["plans"]}
    NAV_MENU[-3][1].append(("/law-office", OF["name"], "قضاياك ومواعيدك وأتعابك، وصفحة لعملائك"))


TICKER = ""  # شريط الأخبار أعلى كل صفحة، يُبنى في main()


def news_items(arts, n=14, caps=True):
    """أحدث المستجدات للعمود الجانبي المتحرك: الكبسولات والأوامر والتعاميم ومشاريع الأنظمة المفتوحة، الأحدث أولًا."""
    it = [(a["date"], "كبسولة", f"/articles/{enc(a['slug'])}", a["title"]) for a in arts[:8]] if caps else []
    for f in (ROOT / "content/orders").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        it.append((d.get("greg") or "", d["type"], f"/orders/{d['uid']}", d["title"]))
    pj = ROOT / "content/projects.json"
    if pj.exists():
        for x in json.loads(pj.read_text(encoding="utf-8")).get("projects", []):
            if (x.get("ends") or "") >= TODAY:
                it.append((x.get("starts") or x.get("published") or TODAY, "مرئيات", "/law-projects/", f"{x['name']}: الاستطلاع مفتوح حتى {ardate(x['ends'])}"))
    it.sort(key=lambda x: (str(x[0]), x[2]), reverse=True)
    return it[:n]


def build_ticker(arts):
    """شريط متحرك من أحدث الكبسولات والأوامر والتعاميم ومشاريع الأنظمة المفتوحة للمرئيات (كله من محتوى الموقع)."""
    items = [("كبسولة", f"/articles/{enc(a['slug'])}", a["title"]) for a in arts[:4]]  # تُحذف من شريط الرئيسية (tk-cap)
    od = []
    for f in (ROOT / "content/orders").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        od.append((d.get("greg") or "", d["uid"], d["type"], d["title"]))
    od.sort(reverse=True)
    items += [(t, f"/orders/{u}", ti) for _, u, t, ti in od[:4]]
    pj = ROOT / "content/projects.json"
    if pj.exists():
        pr = [x for x in json.loads(pj.read_text(encoding="utf-8")).get("projects", []) if (x.get("ends") or "") >= TODAY]
        pr.sort(key=lambda x: x["ends"])
        items += [("مرئيات", "/law-projects/", f"{x['name']}: الاستطلاع مفتوح حتى {ardate(x['ends'])}") for x in pr[:3]]
    if not items:
        return ""
    # ترتيب متداخل حتى لا تتوالى عناصر النوع الواحد
    mixed = [x for grp in __import__("itertools").zip_longest(items[:4], items[4:8], items[8:]) for x in grp if x]
    one = "".join('<a ' + ('class="tk-cap" ' if k == "كبسولة" else '') + f'href="{h}"><i>{E(k)}</i>{E(t)}</a>' for k, h, t in mixed)
    dup = one.replace("<a ", '<a tabindex="-1" ')
    return (f'<div class="tick" role="region" aria-label="آخر المستجدات"><div class="wrap tk"><b class="tk-l"><span></span>آخر المستجدات</b>'
            f'<div class="tk-v"><div class="tk-t"><div class="tk-g">{one}</div><div class="tk-g" aria-hidden="true">{dup}</div></div></div></div></div>')



# ---------- التذييل الشامل ----------
SOC_ID = {"فيسبوك": "fb", "X": "x", "إنستغرام": "ig", "يوتيوب": "yt", "تيك توك": "tt", "تيليجرام": "tg", "لينكدإن": "li"}
ico = lambda i, n=18: f'<svg width="{n}" height="{n}" aria-hidden="true"><use href="/static/img/social.svg#{i}"/></svg>'
EXT = '<svg class="ext" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>'
FOOT_EXPLORE = [("/", "الرئيسية"), ("/articles/", "الكبسولات القانونية"), ("/categories/", "التصنيفات"), ("/about", "عن المحامي المشرف"), ("/search", "البحث في الموقع"), ("/follow", "تابعنا على المنصات"), ("/contact", "تواصل معنا")]
FOOT_LIB = [("/saudi-laws/", "الأنظمة واللوائح"), ("/citing/", "الأحكام بحسب النظام والمادة"), ("/hukm/", "أحكام المحاكم"), ("/ahkam/", "مجموعات الأحكام 1434 و1435هـ"), ("/crsd/", "قرارات لجان الأوراق المالية"), ("/orders/", "الأوامر والتعاميم"), ("/circulars/", "فهرس التعاميم"), ("/docs/", "وثائق الجهات الحكومية"), ("/law-projects/", "مشاريع الأنظمة"),
            ("/bog-ahkam/", "أحكام ديوان المظالم"), ("/bog-principles/", "مبادئ الإدارية العليا"), ("/gstc-codices/", "مدونات اللجان الضريبية"), ("/bfc-codex/", "المبادئ المصرفية والتمويلية"), ("/templates/", "النماذج الإرشادية"), ("/en/laws", "الأنظمة بالإنجليزية")]
FOOT_TOOLS = [("/tools/", "كل الحاسبات"), ("/tools/mawarith", "حاسبة المواريث"), ("/tools/end-of-service", "الحاسبة العمالية"), ("/tools/deadlines", "حاسبة المهل النظامية"),
              ("/commercial/", "المركز التجاري"), ("/evidence/", "مركز الإثبات"), ("/labor/", "المركز العمالي"), ("/ports/", "مركز الموانئ"),
              ("/bankruptcy/", "دليل الإفلاس"), ("/tools/bankruptcy-distribution", "توزيع حصيلة التصفية"), ("/tools/bankruptcy-vote", "تصويت الدائنين")] + ([("/law-office", OF["name"])] if OF else []) + ([("/assistant", "المساعد النظامي")] if ASK_LIVE else [])
# روابط رسمية (مواقع الجهات نفسها؛ الموقع غير تابع لأي منها)
FOOT_OFFICIAL = [("https://laws.boe.gov.sa/", "هيئة الخبراء بمجلس الوزراء"), ("https://uqn.gov.sa/", "جريدة أم القرى"),
                 ("https://laws.moj.gov.sa/", "البوابة القانونية لوزارة العدل"), ("https://najiz.sa/", "منصة ناجز"),
                 ("https://www.bog.gov.sa/", "ديوان المظالم"), ("https://my.gov.sa/", "المنصة الوطنية الموحدة")]
# شارات التوثيق: تُضاف في content/settings.json بالمفتاح trust_badges = [{"img": "/static/img/badges/..", "alt": "..", "url": "رابط التحقق"}]
# لا تُضاف شارة إلا بعد صدور التوثيق فعلًا ومن رابط التحقق الرسمي لدى الجهة المانحة.
TRUST_BADGES = [b for b in (_S.get("trust_badges") or []) if b.get("img") and b.get("url")]
A11Y_HEAD = ("<script>try{var _a=JSON.parse(localStorage.getItem('al_a11y')||'{}'),_h=document.documentElement;"
             "if(_a.z)_h.style.setProperty('--a11y-z',_a.z);if(_a.hc)_h.classList.add('a11y-hc');if(_a.ul)_h.classList.add('a11y-ul')}catch(e){}</script>")
A11Y_JS = r"""<script>(function(){var K='al_a11y',h=document.documentElement,g=function(){try{return JSON.parse(localStorage.getItem(K)||'{}')}catch(e){return{}}},
s=function(a){try{localStorage.setItem(K,JSON.stringify(a))}catch(e){}},ap=function(a){if(a.z&&a.z!=1)h.style.setProperty('--a11y-z',a.z);else h.style.removeProperty('--a11y-z');
h.classList.toggle('a11y-hc',!!a.hc);h.classList.toggle('a11y-ul',!!a.ul);document.querySelectorAll('.a11y button[data-a]').forEach(function(b){var k=b.dataset.a;
if(k=='hc'||k=='ul')b.setAttribute('aria-pressed',a[k]?'true':'false')});};ap(g());
document.addEventListener('click',function(e){var b=e.target.closest('.a11y button[data-a]');if(!b)return;var a=g(),k=b.dataset.a,z=+(a.z||1);
if(k=='zi')a.z=Math.min(1.4,Math.round((z+.1)*10)/10);else if(k=='zo')a.z=Math.max(.9,Math.round((z-.1)*10)/10);else if(k=='hc'||k=='ul')a[k]=!a[k];else a={};
s(a);ap(a);var m=document.getElementById('a11y-st');if(m)m.textContent=k=='rs'?'أُعيد الضبط الافتراضي':'تم التطبيق';});})();</script>"""


def footer():
    li = lambda xs: "".join(f'<li><a href="{enc(h)}">{E(n)}</a></li>' for h, n in xs)
    soc = "".join(f'<a href="{u}" rel="noopener" target="_blank" aria-label="{E(n)}" title="{E(n)}">{ico(SOC_ID.get(n, "x"))}</a>' for n, u in SOCIAL)
    soc += f'<a href="{WHATSAPP}" rel="noopener" target="_blank" aria-label="واتساب" title="واتساب">{ico("wa")}</a>' if WHATSAPP else ""
    off = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{E(n)}{EXT}<span class="vh">(يفتح في نافذة جديدة)</span></a></li>' for u, n in FOOT_OFFICIAL)
    badges = "".join(f'<a href="{E(b["url"])}" rel="noopener" target="_blank"><img src="{E(b["img"])}" alt="{E(b.get("alt", ""))}" height="56" loading="lazy"></a>' for b in TRUST_BADGES)
    btn = lambda a, t, svg, p="": f'<button type="button" data-a="{a}" title="{t}" aria-label="{t}"{p}>{svg}</button>'
    sv = lambda d: f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">{d}</svg>'
    a11y = (btn("zi", "تكبير الخط", sv('<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M11 8v6M8 11h6"/>'))
            + btn("zo", "تصغير الخط", sv('<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4M8 11h6"/>'))
            + btn("hc", "تباين عالٍ", sv('<circle cx="12" cy="12" r="9"/><path d="M12 3v18" /><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/>'), ' aria-pressed="false"')
            + btn("ul", "إبراز الروابط", sv('<path d="M6 4v7a6 6 0 0 0 12 0V4M4 21h16"/>'), ' aria-pressed="false"')
            + btn("rs", "إعادة الضبط", sv('<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>')))
    return f"""<footer class="foot">
<div class="wrap fcta"><div><b>عندك سؤال عن حقك في النظام السعودي؟</b><span>اطلب استشارتك من <a href="/services">صفحة الخدمات</a>، أو اتصل بنا على طول.</span></div>
<div class="fsoc">{f'<a class="wa" href="{WHATSAPP}" rel="noopener" target="_blank">{ico("wa", 16)} كلّمنا على واتساب</a>' if WHATSAPP else f'<a class="wa" href="tel:{PHONE_INTL}">اتصل بنا {PHONE}</a>'}</div></div>
<div class="wrap fgrid">
<div class="fcol fabout"><a class="brand brand-h" href="/" aria-label="{BRAND}"><img src="{LOGO_H}" alt="{BRAND}" width="800" height="602" loading="lazy"></a><small class="fsub">{BRAND_SUB}</small>
<p>{E(DESC)}</p><p class="fby"><a href="/about"><span><strong>{LAWYER}</strong><small>{LAWYER_LINE}، يشرف على المحتوى</small></span></a></p>
<p class="fco"><small>{E(COMPANY_LINE)}</small><br><a href="tel:{PHONE_INTL}" dir="ltr">{PHONE}</a></p>
<div class="fbadges" id="trust-badges">{badges}</div></div>
<nav class="fcol" aria-label="استكشف"><h3>استكشف</h3><ul>{li(FOOT_EXPLORE)}</ul></nav>
<nav class="fcol" aria-label="المكتبة النظامية"><h3>المكتبة النظامية</h3><ul>{li(FOOT_LIB)}</ul></nav>
<nav class="fcol" aria-label="الأدوات"><h3>الأدوات</h3><ul>{li(FOOT_TOOLS)}<li><button type="button" class="pwa-i" hidden>📲 ثبّت الموقع على جهازك</button></li></ul></nav>
<nav class="fcol" aria-label="روابط رسمية هامة"><h3>روابط رسمية هامة</h3><ul class="foff">{off}</ul></nav>
<div class="fcol"><h3>تابعنا على</h3><div class="ficons">{soc}<a href="/feed.xml" aria-label="خلاصة RSS" title="خلاصة RSS">{ico("rss")}</a></div>
<h3 class="fa11y-h">أدوات الإتاحة والوصول</h3><div class="a11y" role="group" aria-label="أدوات الإتاحة والوصول">{a11y}</div><p id="a11y-st" class="vh" aria-live="polite"></p></div>
</div>
<div class="wrap legal"><p>{DISCLAIMER}</p>
<div class="fbot"><p>جميع الحقوق محفوظة © {datetime.date.today().year} {NAME}</p>
<nav aria-label="روابط قانونية"><a href="/terms">الشروط والأحكام</a><a href="/privacy">سياسة الخصوصية</a><a href="/disclaimer">إخلاء المسؤولية</a><a href="/sitemap">خريطة الموقع</a><a href="/feed.xml">RSS</a></nav></div></div>
</footer>"""


def clip(t, n=158):
    """يختصر الوصف عند آخر علامة ترقيم أو كلمة قبل الحد الذي يعرضه محرك البحث."""
    t = " ".join(str(t or "").split())
    if len(t) <= n:
        return t
    cut = t[:n]
    for sep in ("، ", "؛ ", ". ", ": "):
        i = cut.rfind(sep)
        if i > n * 0.6:
            return cut[:i].rstrip("،؛:") + "."
    return cut[:cut.rfind(" ")].rstrip("،؛:") + "…"


SUP_JS = f'<script src="/static/support.js?v={VER}" defer></script>' if SUP_ON else ""


def page(path, title, body, description=DESC, image=None, jsonld=None, og_type="website", full_title=False, index=True,
         extra_head="", wide=False):
    t = title if (full_title or len(title) + len(NAME) + 3 > 65) else f"{title} | {NAME}"
    description = clip(description)
    canonical = SITE + enc(path)
    img = SITE + (image or "/static/img/og-default.jpg")
    ld = "".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>\n' for b in (jsonld or []))
    cur = lambda h: ' aria-current="page"' if (h == path or (h != "/" and path.startswith(h))) else ""
    navh = ""
    for h, n in NAV_MENU:
        if isinstance(n, list):
            on = any(cur(x[0]) for x in n)
            items = "".join(f'<a href="{enc(x[0])}"{cur(x[0])}><b>{E(x[1])}</b><small>{E(x[2])}</small></a>' for x in n)
            navh += (f'<div class="dd{" on" if on else ""}"><button type="button" class="ddb" aria-haspopup="true">{E(h)}'
                     f'<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button>'
                     f'<div class="ddm">{items}</div></div>')
        else:
            navh += f'<a href="{enc(h)}"{cur(h)}>{E(n)}</a>'
    navh += f'<a class="cta" href="/contact"{cur("/contact")}>تواصل</a>'
    if AUTH_ON:  # «حسابي» داخل قائمة المكتبة النظامية (لا يضيف عرضًا إلى الرأس)
        navh = navh.replace('<small>نصوص الأنظمة واللوائح بالمواد</small></a>', '<small>نصوص الأنظمة واللوائح بالمواد</small></a><a class="acct" href="/account" rel="nofollow"><b>حسابي</b><small>ملفات القضايا والمواعيد والمحفوظات</small></a>', 1)
    robots = "index,follow,max-image-preview:large" if index else "noindex,follow"
    body, ph = page_hero(body)
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl" data-brand="{BRAND}" data-logo="{LOGO_SM}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{SEC_HEAD}
<title>{E(t)}</title>
<meta name="description" content="{E(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#0B1B33">
<meta name="author" content="{AUTHOR}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="ar_SA">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{E(t)}">
<meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@ArabLawyersCom">
<meta name="twitter:title" content="{E(t)}">
<meta name="twitter:description" content="{E(description)}">
<meta name="twitter:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
{extra_head}{A11Y_HEAD}
<link rel="icon" href="{_vimg('/static/img/favicon.png')}">
<link rel="apple-touch-icon" href="{_vimg('/static/img/apple-touch-icon.png')}">
<link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#0A2350"><meta name="apple-mobile-web-app-title" content="{BRAND}">
<link rel="preload" href="/static/fonts/ibm-plex-sans-arabic-arabic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/static/fonts/noto-kufi-arabic-arabic-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/static/fonts/ibm-plex-sans-arabic-arabic-700-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/static/style.css?v={VER}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<meta name="google-site-verification" content="lOFS8F8Ys7OqE767OKuILuRWJnfN8XkNqvr3vDgUnZY">
{ld}</head>
<body{' data-ask' if ASK_LIVE else ''}>
<a class="skip" href="#main">تخطَّ إلى المحتوى</a>
<div class="prog" aria-hidden="true"><i></i></div>
{TICKER}
<header class="top"><div class="wrap bar">
<a class="brand brand-h" href="/" aria-label="{BRAND}"><img src="{LOGO_H}" alt="{BRAND}" width="800" height="602"></a>
<input type="checkbox" id="mnav" class="mnav-t" aria-label="القائمة"><label for="mnav" class="mnav-b" aria-hidden="true"><i></i><i></i><i></i></label>
<nav class="mainnav" aria-label="القائمة الرئيسية">{navh}</nav>
<div class="tbtns"><a class="srch" href="/search" aria-label="بحث" title="بحث"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg></a>
{'<a class="acct" href="/account" rel="nofollow" aria-label="الحساب"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg><span>دخول</span></a>' if AUTH_ON else ''}<a class="lang" id="langbtn" href="https://arablawyers-xyz.translate.goog{enc(path)}?_x_tr_sl=ar&amp;_x_tr_tl=en&amp;_x_tr_hl=en" hreflang="en" lang="en" rel="nofollow">EN</a></div>
</div></header>
<main id="main" class="wrap{' wide' if wide else ''}{' hasph' if ph else ''}">
{body}
</main>
{footer()}
{A11Y_JS}
{UI_JS}
<script src="/static/fx.js?v={VER}" defer></script><script src="/static/pwa.js?v={VER}" defer></script>{SUP_JS}
{LANG_JS}
{SHARE_JS}
{AUTH_JS.replace("{VER}", VER)}
{CF_BEACON}
</body>
</html>
"""


_PH_POST = re.compile(r'\s*(<nav class="crumbs">.*?</nav>)?\s*(<div class="read">\s*<article class="post[^"]*">)\s*(<header class="ph-head">.*?</header>)', re.S)
_PH_GEN = re.compile(r'\s*(<nav class="crumbs">.*?</nav>)?\s*(<article class="(?:post|order)[^"]*">)?\s*(<h1[^>]*>.*?</h1>)\s*(<p class="lead">.*?</p>)?\s*(<div class="dmeta">.*?</div>)?', re.S)


def page_hero(body):
    """شريط عنوان بعرض الشاشة كاملة: مسار التنقل والعنوان والتمهيد في شريط ملون أعلى الصفحة."""
    if body.lstrip().startswith(('<section class="profile-hero"', '<section class="op-h"')):
        return body, True
    m = _PH_POST.match(body)
    if m:
        return (f'<section class="phero"><div class="phi">{m.group(1) or ""}{m.group(3)}</div></section>\n'
                f'{m.group(2)}' + body[m.end():]), True
    m = _PH_GEN.match(body)
    if m:
        return (f'<section class="phero"><div class="phi">{m.group(1) or ""}<header class="ph-head">{m.group(3)}{m.group(4) or ""}{m.group(5) or ""}</header></div></section>\n'
                f'{m.group(2) or ""}' + body[m.end():]), True
    return body, False


def crumbs(items):
    h = '<nav class="crumbs">' + " › ".join(
        f'<a href="{enc(p)}">{E(n)}</a>' if p else E(n) for n, p in items) + "</nav>"
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": SITE + enc(p)} if p else {})}
        for i, (n, p) in enumerate(items)]}
    return h, ld


def read_md(f):
    s = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?", s, re.S)
    try:
        raw = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:  # رأس قديم غير مقتبس
        raw = {k.strip(): v.strip() for k, _, v in (l.partition(":") for l in m.group(1).splitlines()) if k.strip()}
    meta = {k: ("" if v is None else str(v)) for k, v in raw.items()}
    meta["body"] = s[m.end():]
    meta["slug"] = f.stem
    meta.setdefault("image", "")
    meta.setdefault("description", "")
    meta["date"] = meta.get("date", "")[:10]
    return meta


def slugify(v, sep):
    return re.sub(r"[^\w\u0600-\u06FF]+", "-", v).strip("-")


def pic(src, attrs, sizes="(max-width:700px) 100vw, 760px"):
    """صورة بنسخ WebP (600 و1200) تُولَّد وقت البناء، مع بقاء JPG احتياطًا ولمشاركات المنصات."""
    img = f'<img src="{src}" {attrs}>'
    f = ROOT / src.lstrip("/")
    if not (src.startswith("/static/img/") and f.suffix.lower() in (".jpg", ".jpeg", ".png") and f.exists()):
        return img
    try:
        from PIL import Image
    except ImportError:
        return img
    base = OUT / src.lstrip("/")
    w600, wfull = base.with_name(base.stem + "-600.webp"), base.with_suffix(".webp")
    if not wfull.exists():
        im = Image.open(f)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        im.save(wfull, "WEBP", quality=78, method=5)
        if im.width > 700:
            im.resize((600, round(im.height * 600 / im.width)), Image.LANCZOS).save(w600, "WEBP", quality=78, method=5)
    u = src.rsplit(".", 1)[0]
    ss = (f"{u}-600.webp 600w, {u}.webp {Image.open(f).width}w" if w600.exists() else f"{u}.webp")
    return f'<picture><source type="image/webp" srcset="{ss}" sizes="{sizes}">{img}</picture>'


def cover(a):
    c = f"/static/img/covers/{a['slug']}.jpg"
    return c if (ROOT / c.lstrip("/")).exists() else (a.get("image") or None)


def inline_imgs(a, content):
    """يدرج الصور الداخلية المولّدة (tools/inline.py): ملخص بعد الافتتاحية، وفواصل فوق الأقسام."""
    d = ROOT / "static/img/inline"
    slug, t = a["slug"], E(a["title"])
    sm = d / f"{slug}-summary.jpg"
    if sm.exists():
        w, h = _size(sm)
        fig = (f'<figure class="inl sum">' + pic(f"/static/img/inline/{sm.name}", f'alt="ملخص مصوّر: {t}" width="{w}" height="{h}" loading="lazy"')
               + f'<figcaption>ملخص مصوّر من إعداد {AUTHOR_FULL}</figcaption></figure>')
        content = content.replace("</p>", "</p>" + fig, 1) if "</p>" in content else fig + content
        images.setdefault(f"/articles/{slug}", []).append((f"/static/img/inline/{sm.name}", f"ملخص مصوّر: {a['title']}"))
    heads = list(re.finditer(r'<h2 id="[^"]*">(.*?)</h2>', content))
    for n in range(len(heads), 0, -1):
        f = d / f"{slug}-s{n}.jpg"
        if not f.exists():
            continue
        m = heads[n - 1]
        ht = re.sub("<[^>]+>", "", m.group(1))
        fig = '<figure class="inl ban">' + pic(f"/static/img/inline/{f.name}", f'alt="{E(ht)} – {t}" width="1200" height="420" loading="lazy"') + '</figure>'
        content = content[:m.start()] + fig + content[m.start():]
    return content


YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def reel(a, content):
    """يدرج ريل يوتيوب (حقل video في رأس المقال) بمشغل خفيف بعد الملخص المصوّر."""
    v = (a.get("video") or "").strip()
    v = re.sub(r"^.*(?:v=|youtu\.be/|shorts/|embed/)", "", v).split("&")[0].split("?")[0]
    if not YT_ID.match(v):
        return content, None
    t = E(a.get("video_title") or a["title"])
    fig = (f'<figure class="reel"><a class="yt" href="https://www.youtube.com/shorts/{v}" data-yt="{v}" target="_blank" rel="noopener" '
           f'aria-label="تشغيل المقطع: {t}"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="مقطع قصير: {t}" width="480" height="360" loading="lazy">'
           f'<span class="play" aria-hidden="true"></span></a><figcaption>شاهد الكبسولة في أقل من دقيقة</figcaption></figure>')
    if '<figure class="inl sum">' in content:
        i = content.index("</figure>", content.index('<figure class="inl sum">')) + len("</figure>")
        content = content[:i] + fig + content[i:]
    elif "</p>" in content:
        content = content.replace("</p>", "</p>" + fig, 1)
    else:
        content = fig + content
    d = a.get("video_date") or a["date"]
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": a.get("video_title") or a["title"],
          "description": a["description"] or a["title"], "inLanguage": "ar",
          "thumbnailUrl": [f"https://i.ytimg.com/vi/{v}/hqdefault.jpg"],
          "uploadDate": d if "T" in d else d + "T09:00:00+03:00",
          "embedUrl": f"https://www.youtube.com/embed/{v}", "url": f"https://www.youtube.com/shorts/{v}"}
    return content, ld


YT_JS = """<script>document.addEventListener('click',function(e){var a=e.target.closest('a.yt');if(!a)return;e.preventDefault();
var f=document.createElement('iframe');f.src='https://www.youtube-nocookie.com/embed/'+a.dataset.yt+'?autoplay=1&playsinline=1&rel=0';
f.title=a.getAttribute('aria-label')||'';f.allow='autoplay; encrypted-media; picture-in-picture';f.allowFullscreen=true;a.replaceWith(f);});</script>"""


def _size(f):
    try:
        from PIL import Image
        return Image.open(f).size
    except Exception:
        return (1200, 680)


def _list_gaps(text):
    out, prev = [], ""
    for line in text.split("\n"):
        is_item = bool(re.match(r"\s*([-*+] |\d+[.)] )", line))
        prev_item = bool(re.match(r"\s*([-*+] |\d+[.)] )", prev))
        if is_item and prev.strip() and not prev_item:
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def md(text):
    text = _list_gaps(text)
    if not re.search(r"^## ", text, re.M):
        text = re.sub(r"^### ", "## ", text, flags=re.M)
    return markdown.markdown(text, extensions=["extra", "sane_lists", "toc"],
                             extension_configs={"toc": {"slugify": slugify}})


def ardate(d):
    try:
        y, m, dd = (int(x) for x in d[:10].split("-"))
        return f"{dd} {AR_MONTHS[m - 1]} {y}"
    except Exception:
        return d


BOE_FOLDERS = ["الأنظمة الأساسية", "الإعلام والثقافة والنشر", "الأمن الداخلي والأحوال المدنية والأنظمة الجنائية", "التجارة والاقتصاد والاستثمار",
               "التشريفات والمراسم والسلك الدبلوماسي", "التعليم والعلوم", "الحج والشؤون الإسلامية", "الخدمات البلدية والتخطيط والتطوير الحضري",
               "الخدمة العسكرية", "الخدمة المدنية", "الزراعة والمياه والثروات الحية", "السلطة القضائية وحقوق الإنسان", "السياحة والآثار",
               "الشباب والرياضة", "الصحة", "الطاقة والصناعة والتعدين", "العمل والرعاية الاجتماعية", "المال والرقابة", "المواصلات والاتصالات"]
PDF_FOLDER = "منقولة من ملفات PDF رسمية"
PDF_FOLDER_NOTE = ("أنظمة ولوائح وقواعد لا يتاح نصها الرسمي إلا ملفًا (PDF)، كاللوائح التنفيذية والقواعد المنشورة في موقعي هيئة الزكاة والضريبة والجمارك وهيئة السوق المالية، والأنظمة والقوانين الموحدة لدول مجلس التعاون. "
                   "نُقل نصها آليًا من طبقة النص في الملف الرسمي وطوبقت كل مادة مع الأصل، وفي صفحة كل وثيقة رابط ملفها الرسمي. "
                   "والعبرة في التطبيق داخل المملكة بأداة اعتمادها وما يصدر بشأنها من تعديلات.")
KIND_LABEL = {"أساسي": "أنظمة أساسية", "نظام": "أنظمة", "لائحة": "لوائح وما في حكمها", "تنظيم": "تنظيمات"}
KIND_KEY = {"أساسي": "b", "نظام": "n", "لائحة": "l", "تنظيم": "t"}
_FOLD_KW = [("السلطة القضائية وحقوق الإنسان", "قضا|مرافعات|محاكم|محاماة|تحكيم|تنفيذ|توثيق|ديوان المظالم|أحوال شخصية|معاملات المدنية|اعتراض"),
            ("الأمن الداخلي والأحوال المدنية والأنظمة الجنائية", "جزائي|جرائم|مكافحة|عقوبات|مخدرات|أمن|إثبات|بيانات الشخصية|مرور"),
            ("العمل والرعاية الاجتماعية", "عمل|عمال|تأمينات|تعاونيات|أوقاف|جمعيات|الضمان"),
            ("التجارة والاقتصاد والاستثمار", "شركات|تجار|إفلاس|منافس|مستهلك|استثمار|براءات|علامات|سجل"),
            ("الخدمات البلدية والتخطيط والتطوير الحضري", "عقار|بلدي|تخطيط|وساطة|إسكان|نزع ملكية"),
            ("السياحة والآثار", "سياح|ضيافة|آثار|تراث"), ("المواصلات والاتصالات", "نقل|طرق|بحري|طيران|اتصالات|بريد"),
            ("التعليم والعلوم", "تعليم|جامع|مناهج"), ("الصحة", "صح|طب|دواء|غذاء"), ("المال والرقابة", "زكاة|ضريب|إيرادات|ميزانية|مال|رقابة"),
            ("الإعلام والثقافة والنشر", "إعلام|مطبوعات|نشر|مؤلف|إيداع|ثقاف"), ("الخدمة المدنية", "خدمة المدنية|وظيف|موظف"),
            ("الزراعة والمياه والثروات الحية", "زراع|مياه|نبات|بيئ|صيد"), ("الطاقة والصناعة والتعدين", "طاقة|كهرباء|صناع|تعدين|بترول")]


def law_kind(t):
    return "لائحة" if re.match(r"^(اللائحة|لائحة|القواعد|قواعد)", t) else "تنظيم" if t.startswith("تنظيم") else "نظام"


def guess_folder(t):
    """للأنظمة المنقولة آليًا من أم القرى دون مجلد: أقرب مجال من مجالات هيئة الخبراء بحسب العنوان."""
    return next((f for f, kw in _FOLD_KW if re.search(kw, t)), "مجالات أخرى")


def ll_ref(kind, i):
    """رابط وثيقة في المكتبة أو الأوامر: (المسار، العنوان)."""
    if kind == "law":
        return enc("/saudi-laws/" + LL.laws[i]["slug"]), law_title(LL.laws[i]["titleAr"])
    d = LL.orders[i]
    return f"/orders/{i}", (d["type"] + (f" رقم {d['number']}" if i in LL.okey else "") + ": " + d["title"])


def astat(cs, skip=False):
    """سطر بارز فوق نص المادة: أُلغيت أو عُدّلت، وبأي أداة ومتى، كما في حاشيتها (tools/consolidate.py)."""
    k, t = ("", "") if skip else art_status(cs)
    return f'<p class="astat {k}">{E(t)}.</p>' if k else ""


def amend_source(cs, later=None):
    """سطر مصدر النص المدمج إذا أُخذ من غير حاشية المادة نفسها: أداة التعديل المنشورة في الأوامر، أو حاشية مادة أخرى من النظام (مNNN)."""
    def links(ids):
        out = []
        for i in ids or []:
            if i.startswith("م"):
                out.append(f'<a href="#a{i[1:]}">حاشية المادة ({i[1:]})</a>')
            elif i in LL.orders:
                d = LL.orders[i]
                out.append(f'<a href="/orders/{i}">{E(d["type"])}{" رقم " + E(d["number"]) if d.get("number") else ""}</a>')
        return "، و".join(out)
    t = []
    if later:
        t.append(f'صدر على هذه المادة {links(later)}، ولم تورده حواشي هيئة الخبراء في النسخة المنقولة منها، فأُخذ نصه من {"المصدر الرسمي الذي نشره" if len(later) == 1 else "المصادر الرسمية التي نشرته"}.')
    if links(cs.get("src")):
        t.append(f'أُخذ نص التعديل من {links(cs["src"])} كما نُشر رسميًا، لأن حاشية هيئة الخبراء على هذه المادة لا تورده كاملًا.')
    if links(cs.get("via")):
        t.append(f'واستند الدمج أيضًا إلى {links(cs["via"])}.')
    if cs.get("by") and LL:
        u, nm = map(E, ll_ref("law", cs["by"][0]))
        t.append(f'ألغى الباب الذي منه هذه المادة <a href="{u}#a{cs["by"][1]}">{nm}، المادة ({cs["by"][1]})</a>، ولم ترد بذلك حاشية تحت المادة في النص المنقول من هيئة الخبراء.')
    if cs.get("heir"):
        t.append("ورد اسم الجهة المستبدل في نص المادة المنشور بلفظ مختلف عن لفظ التعديل، ويدل على الجهة نفسها.")
    return f'<p class="note">{" ".join(t)}</p>' if t else ""


def begins_txt(b, pub):
    """بيان موعد بدء العمل من ناتج Links.begins."""
    A = lambda kind, i: '<a href="{}">{}</a>'.format(*map(E, ll_ref(kind, i)))
    on = LLK.ar_date(b["from"])
    if b["k"] == "days":
        return f"يبدأ العمل به في {on}، بعد مضي ({b['days']}) يومًا من {pub} في {LLK.ar_date(b['pub'])}."
    if b["k"] == "law":
        return f"يبدأ العمل به في {on} مع بدء العمل بنظامه: {A('law', b['law'])}."
    return f"نُص على أن يبدأ العمل به في {on}."


def ar_count(n):
    return "مادة واحدة" if n == 1 else "مادتان" if n == 2 else f"{n} مواد" if n <= 10 else f"{n} مادة"


def runs(a):
    """[38..57، 60] ← «المواد (38 إلى 57) و(60)» بروابط إلى أول كل مجموعة."""
    ns = sorted({int(x) for x in a if str(x).isdigit()})
    g = []
    for n in ns:
        if g and n == g[-1][1] + 1:
            g[-1][1] = n
        else:
            g.append([n, n])
    ln = lambda x, y: f'(<a href="#a{x}">{x}</a>)' if x == y else f'(<a href="#a{x}">{x}</a> إلى {y})'
    return ("المادة " if len(ns) == 1 else "المادتان " if len(ns) == 2 else "المواد ") + " و".join(ln(*x) for x in g)


def law_state(i):
    """حالة السريان المعروضة في البطاقات والتصفية: (الاسم، هل تُبرز). ما لا دليل عليه «غير محدد»."""
    m = LL.meta(i) or {}
    st = m.get("st")
    if st in ("ساري", "معدل"):
        return ("سارٍ جزئيًا", True) if m.get("part") else ("صدر بديله", True) if m.get("by") else ("سارٍ", False)
    return {"ملغى": ("غير سارٍ", True), "لم ينفذ بعد": ("مؤجل النفاذ", True),
            "تحقق": ("صدر أحدث منه" if m.get("by") else "تحقق من سريانه", True)}.get(st, ("", False))


def law_validity(L):
    """لافتة سريان النظام: ما حلّ محله بنص صريح، أو ما هو أحدث منه، أو أنه لم يبدأ العمل به بعد."""
    if not LL:
        return ""
    v, p = LL.law(L["id"]), LL.pending(L["id"])
    A = lambda kind, i: '<a href="{}">{}</a>'.format(*map(E, ll_ref(kind, i)))
    box = lambda c, h, t: f'<div class="vst {c}"><p><b>{h}</b> {t}</p></div>'
    if L.get("boeStatus") == "لاغي" and (not v or v["k"] == "newer"):
        return box("vx", "غير سارٍ: تدرجه هيئة الخبراء بمجلس الوزراء لاغيًا.", (f"والأحدث في موضوعه: {A('law', v['by'])}. " if v and v.get("by") else "") + "ويبقى النص هنا للوقائع السابقة ولفهم الأحكام التي طبقته.")
    if v:
        k = v["k"]
        ref = " و".join(filter(None, [A("law", v["by"]) if v.get("by") else "", (A("ord", v["ord"]) if v.get("ord") else "")]))
        q = f' <span class="vq">نص المادة ({v["art"]}): "{E(v["quote"][:420])}{"…" if len(v["quote"]) > 420 else ""}"</span>' if v.get("art") else ""
        if k == "mix":
            return box("vn", "نسخة تجمع النظام ولائحته أو أدلته.", f"نص النظام وحده من مصدره الرسمي في: {A('law', v['by'])}. وعند الاختلاف فالعبرة بالنسخة الرسمية.")
        if k == "same":
            return box("vn", "هذه الوثيقة منشورة أيضًا في المكتبة", f"من {'هيئة الخبراء بمجلس الوزراء' if LL.laws[v['by']].get('importedFrom') == 'boe' else 'جريدة أم القرى'}: {A('law', v['by'])}.")
        if k == "ncar":
            return box("vx", "غير سارٍ بحسب المركز الوطني للوثائق والمحفوظات.", f"{E(v['cond'])} {ref}{'.' if ref else ''} ويبقى النص هنا للوقائع السابقة.")
        if k == "conf":
            return box("vw", "حالة السريان مختلف فيها بين مصدرين رسميين:", "تدرج هيئة الخبراء هذه الوثيقة سارية، ويوردها المركز الوطني للوثائق والمحفوظات غير سارية؛ فتحقق قبل الاستناد إليها.")
        if k == "wait":
            return box("vw", "موعد بدء العمل بها غير محسوم:", f"{E(v['cond'])} {ref}.")
        if k == "newer":
            return box("vw", "صدر في الموضوع نفسه ما هو أحدث:", f"{ref}. " + (E(v["cond"]) if v.get("cond") else "ولم نجد نصًا صريحًا بإلغاء هذه الوثيقة، فتحقق قبل الاستناد إليها."))
        if k == "cond":
            return box("vw", "صدر ما يلغي هذه الوثيقة أو يحل محلها:", f"{ref}. {E(v['cond'])}")
        if not v["done"]:
            return box("vw", "سيُستبدل بهذا النص:", f"{ref}، ويُعمل بالجديد بعد مضي ({v['days']}) يومًا من نشره في {LLK.ar_date(v['pubd'])}، وينقضي الأجل في {LLK.ar_date(v['end'])}. وحتى ذلك التاريخ يبقى العمل بهذا النص.{q}")
        when = (f" وبدأ العمل بالجديد بانقضاء ({v['days']}) يومًا من نشره في {LLK.ar_date(v['pubd'])}، أي بنهاية {LLK.ar_date(v['end'])}." if v.get("end") else "")
        return box("vx", "غير سارٍ: أُلغي أو حلّ محله غيره.", f"{ref}.{when} ويبقى النص هنا للوقائع السابقة ومراجعة ما كان نافذًا وقتها.{q}")
    if p:
        return box("vw", "مؤجل النفاذ: لم يبدأ العمل به بعد.", begins_txt(p, "نشره"))
    hold = LL.extra["notes"].get(f'law:{L["id"]}')
    if hold:
        return box("vw", "إلغاء معلّق على شرط:", E(hold["t"]) + f' {A(*hold["by"])}.')
    pt = (LL.meta(L["id"]) or {}).get("part") and LL.partial("law", L["id"])
    if pt and pt.get("arts"):
        a = [str(x) for x in pt["arts"]]
        return box("vw", "سارٍ جزئيًا.", f"أُلغيت منه {ar_count(len(a))} وبقي سائره ساريًا: {runs(pt['arts'])}. وسند الإلغاء تحت كل مادة منها.")
    if pt:
        return box("vw", "سارٍ جزئيًا.", f'{E(pt["what"])}: {A(*pt["by"])}{" (المادة " + str(pt["art"]) + ")" if pt.get("art") else ""}. وبقي سائره ساريًا.')
    par = LX.parent.get(L["slug"]) if LX else None
    pv = LL.law(LL.by_slug[par]) if par in LL.by_slug else None
    if pv and pv["k"] == "repealed":
        return box("vw", "النظام الذي صدرت هذه الوثيقة تنفيذًا له", ("حلّ محله غيره" if pv["done"] else "صدر ما يحل محله") + f": {A('law', LL.by_slug[par])}. فتحقق من استمرار العمل بها.")
    return ""


# خانات التصفية بالحالة في المكتبة، بمفتاح ما يعيده law_state
FST = {"سارٍ": "سارٍ", "سارٍ جزئيًا": "سارٍ جزئيًا", "مؤجل النفاذ": "مؤجل النفاذ", "صدر بديله": "سارٍ وصدر بديله", "صدر أحدث منه": "يلزم التحقق", "تحقق من سريانه": "يلزم التحقق", "غير سارٍ": "غير سارٍ"}
STATES_NOTE = """<details class="toc" id="states"><summary>معنى حالات السريان</summary><ul>
<li><b>سارٍ:</b> أوردته هيئة الخبراء بمجلس الوزراء أو المركز الوطني للوثائق والمحفوظات ساريًا، هو أو الأداة الصادرة به، ولم نقف على أداة لاحقة تلغيه.</li>
<li><b>سارٍ جزئيًا:</b> أُلغيت مواد أو بنود منه بأداة لاحقة وبقي سائره. والملغى منه وسنده مبينان في صفحته.</li>
<li><b>مؤجل النفاذ:</b> نُشر ونص على أن يبدأ العمل به في موعد لم يحل بعد. والموعد مبين في صفحته، وتتغير الحالة بحلوله.</li>
<li><b>غير سارٍ:</b> أُلغي أو حلّ محله غيره بنص نافذ، أو أورده المركز الوطني للوثائق والمحفوظات غير سارٍ.</li>
<li><b>يلزم التحقق:</b> صدر ما هو أحدث منه في موضوعه بلا نص صريح بإلغائه، أو اختلف فيه مصدران رسميان، أو لم يُحسم موعد نفاذه.</li>
<li><b>محدد الأثر:</b> قرار يخص حالة أو جهة أو سنة مالية بعينها، فلا يُسأل عن سريانه كقاعدة عامة.</li>
<li><b>غير محدد:</b> لم نجد في المصادر الرسمية المنشورة ما يثبت سريانه أو إلغاءه.</li></ul></details>"""


def vtag(i):
    """وسم السريان في بطاقة النظام بالمكتبة، لما ليس ساريًا أو لم ينفذ أو صدر أحدث منه."""
    t, mark = law_state(i)
    return f'<span class="tag vt">{t}</span>' if mark else ""


REL_IN = {"repeal": "ألغاها أو حلّ محلها", "part": "ألغى أو استبدل جزءًا منها", "amend": "عدّلها", "extend": "مدّد العمل بها أو مهلة فيها"}
REL_OUT = {"repeal": "تلغي أو تحل محل", "part": "تلغي أو تستبدل جزءًا من", "amend": "تعدّل", "extend": "تمدّد العمل بـ أو مهلة في"}


def rel_box(kind, i, title):
    """قائمة ما ذُكرت فيه الوثيقة برقمها وتاريخها في منطوق وثيقة أخرى، وما ذكرته هي."""
    if not LL:
        return ""
    ins = LL.inb.get((kind, i), ())
    outs = LL.out.get((kind, i), ())
    if not ins and not outs:
        return ""

    def grp(rows, names):
        h = ""
        for k, nm in names.items():
            rs = [r for r in rows if r[0] == k]
            if rs:
                h += f"<p><b>{nm}:</b></p><ul>" + "".join('<li><a href="{}">{}</a>{}</li>'.format(*map(E, ll_ref(*r[1])), f" (المادة {r[2]})" if r[2] else "") for r in rs) + "</ul>"
        return h
    n = len(ins) + len(outs)
    return (f'<details class="regs rels"{" open" if n <= 6 else ""}><summary>{title} ({n})</summary>{grp(ins, REL_IN)}{grp(outs, REL_OUT)}'
            '<p class="note">مستخرجة آليًا من منطوق الوثائق المنشورة في الموقع إذا ذكرت الوثيقة برقمها وتاريخها، فلا تشمل ما لم يُنشر فيه.</p></details>')


def law_status(L):
    """بطاقة «حالة النص» في صفحة النظام: المصدر وتاريخ النسخة وما يُعرف من تعديلات."""
    uqn = L.get("importedFrom") == "uqn"
    rows = []
    if L.get("importedFrom") == "boe":
        rows.append(f'<li><b>المصدر:</b> <a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">هيئة الخبراء بمجلس الوزراء</a>، منقول كما هو، ومطابق للأصل ببصمة رقمية لكل مادة'
                    + (f' ({E(L["boeDecree"])})' if L.get("boeDecree") else "") + ".</li>")
    elif L.get("importedFrom") == "pdf":
        rows.append(f'<li><b>المصدر:</b> منقول من <a href="{E(L["pdfUrl"])}" rel="nofollow noopener" target="_blank">الملف الرسمي (PDF)</a> المنشور في '
                    f'<a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">{E(L.get("pdfPublisher") or "موقع الجهة المصدرة")}</a>'
                    + (f' ({E(L["boeDecree"])})' if L.get("boeDecree") else "") + '، باستخراج آلي لطبقة النص في الملف ثم مطابقة كل مادة مع الأصل؛ ولا يُعدَّل فيه حرف.</li>')
        if L.get("pdfNote"):
            rows.append(f"<li><b>ملاحظة:</b> {E(L['pdfNote'])}</li>")
    elif uqn:
        src = f'<a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">جريدة أم القرى</a>' if L.get("sourceUrl") else "جريدة أم القرى"
        rows.append(f"<li><b>المصدر:</b> {src}، منقول آليًا كما نُشر دون تعديل" + (f" (النشر: {E(L['uqnDate'])})" if L.get("uqnDate") else "") + ".</li>")
    elif L.get("importedFrom") == "ncar":
        rows.append(f'<li><b>المصدر:</b> <a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">المركز الوطني للوثائق والمحفوظات</a> (قاعدة الأنظمة واللوائح)، منقول آليًا كما ينشره دون تعديل'
                    + (f' ({E(L["boeDecree"])}' + (f'؛ {E(L["uqnDate"])}' if L.get("uqnDate") else "") + ")" if L.get("boeDecree") else "") + ".</li>")
    elif L.get("importedFrom") == "moj":
        rows.append(f'<li><b>المصدر:</b> <a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">البوابة القانونية لوزارة العدل</a>، منقول كما تنشره البوابة'
                    + (f' ({E(L["mojIssuance"])}' + (f' بتاريخ {E(L["mojIssueDate"])}' if L.get("mojIssueDate") else "") + ")" if L.get("mojIssuance") else "") + ".</li>")
    elif L.get("importedFrom") == "tga":
        rows.append(f'<li><b>المصدر:</b> <a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">صفحة الوثيقة في موقع الهيئة العامة للنقل</a>، منقول كما نُشر دون تعديل'
                    + (f' ({E(L["boeDecree"])})' if L.get("boeDecree") else "؛ ولا تذكر الصفحة رقم قرار الاعتماد ولا تاريخه") + ".</li>")
    elif L.get("importedFrom") == "mawani":
        rows.append(f'<li><b>المصدر:</b> <a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">صفحة الوثيقة في موقع الهيئة العامة للموانئ</a>، منقول كما نُشر دون تعديل'
                    + (f' ({E(L["boeDecree"])})' if L.get("boeDecree") else "") + ".</li>")
        rows.append(f'<li><b>أصل الوثيقة:</b> <a href="{E(L["pdfUrl"])}" rel="nofollow noopener" target="_blank">الملف الأصلي (PDF)</a>. لا تُظهر صفحة الهيئة أرقام كثير من البنود والفقرات، '
                    'فتُعرض هنا نقاطًا دون ترقيم؛ ويُرجع إلى الملف الأصلي في رقم الفقرة قبل الاستشهاد بها، وفي النماذج والأشكال المصورة.</li>')
    else:
        rows.append("<li><b>المصدر:</b> نسخة من أرشيف الموقع.</li>")
    for k, lab in (("noteAr", "ملاحظة"), ("effectAr", "النفاذ")):
        if L.get(k):
            more = f' <a href="{E(L["noteUrl"])}">الوثيقة الرسمية</a>' if k == "noteAr" and L.get("noteUrl") else ""
            rows.append(f"<li><b>{lab}:</b> {E(L[k])}{more}</li>")
    if L.get("updatedAt"):
        rows.append(f"<li><b>آخر تحديث للنسخة في المكتبة:</b> {ardate(L['updatedAt'])}م.</li>")
    ts = L.get("textStatus")
    later = " و".join('<a href="{}">{}</a>'.format(*map(E, (ll_ref("ord", u)[0], re.sub(r"[،,\s]*(?:وذلك )?على النحو (?:الآتي|التالي)[:.\s]*$", "", ll_ref("ord", u)[1])))) for u in (LL.later.get(L["id"], ()) if LL else ()))
    if ts:
        rows.append(f"<li><b>التعديلات:</b> {E(ts['text'])}" + (f' <a href="{E(ts["url"])}" rel="nofollow noopener" target="_blank">{E(ts.get("urlTitle") or "المصدر")}</a>' if ts.get("url") else "") + (f" ولا يتضمن النص ما صدر من تعديل بـ{later}." if later else "") + "</li>")
    elif L.get("amendments"):
        rows.append("<li><b>التعديلات:</b> صدرت تعديلات لاحقة لا يتضمنها النص المعروض (روابطها أعلاه)، فلا يُستند إلى المواد المعدلة قبل الرجوع إليها.</li>")
    elif later:
        rows.append("<li><b>التعديلات:</b> النص هو نص الإصدار المنشور، ولا يتضمن ما صدر بعده من تعديل بـ" + later + "؛ فلا يُستند إلى المواد المعدلة قبل الرجوع إليه.</li>")
    elif L.get("importedFrom") == "tga":
        rows.append("<li><b>التعديلات:</b> النص هو ما كان منشورًا في موقع الهيئة العامة للنقل يوم النقل، ولا يتضمن ما قد يصدر بعده.</li>")
    elif L.get("importedFrom") == "mawani":
        rows.append("<li><b>التعديلات:</b> النص هو الإصدار الذي كان منشورًا في موقع الهيئة يوم النقل، ولا يتضمن ما قد يصدر بعده؛ وراجع <a href='/ports/#tamim'>تعاميم الهيئة</a> المتصلة بموضوعه.</li>")
    elif uqn:
        rows.append("<li><b>التعديلات:</b> النص هو نص الإصدار المنشور، ولا يتضمن ما قد يصدر بعده من تعديلات.</li>")
    else:
        rows.append("<li><b>التعديلات:</b> لم نتحقق من اشتمال هذه النسخة على كل التعديلات اللاحقة.</li>")
    return ('<div class="lstat"><p class="lstat-h">حالة النص</p><ul>' + "".join(rows) + "</ul>"
            '<p>تُعرض النصوص للاطلاع والتوعية، والمرجع هو النص الرسمي النافذ وتعديلاته لدى '
            '<a href="https://laws.boe.gov.sa/" rel="nofollow noopener" target="_blank">هيئة الخبراء بمجلس الوزراء</a>.</p></div>')


def rtime(text):
    n = max(1, round(len(re.findall(r"\S+", text)) / 180))
    return {1: "دقيقة واحدة", 2: "دقيقتان"}.get(n, f"{n} دقائق" if n <= 10 else f"{n} دقيقة")


# الأنظمة التي نشرت هيئة الخبراء ترجمتها الإنجليزية (content/laws-en.json، يُجمع من مجلد Laws الإنجليزي في موقع الهيئة).
# التسمية قاعدة ملزمة: «رسمية» لترجمة الهيئة وحدها، و«آلية» لترجمة المتصفح. لا يُنقل نص الترجمة، بل يُحال إلى صفحتها.
LAWS_EN = json.loads((ROOT / "content/laws-en.json").read_text(encoding="utf-8"))
_EN_BY_SLUG = {s: x for x in LAWS_EN["laws"] for s in x["slugs"]}
BOE_EN = "https://laws.boe.gov.sa/BoeLaws/Laws/LawDetails/%s/2"
MT_URL = "https://arablawyers-xyz.translate.goog%s?_x_tr_sl=ar&_x_tr_tl=en&_x_tr_hl=en"


def en_row(L):
    x = _EN_BY_SLUG.get(L["slug"])
    mt = f'<a href="{E(MT_URL % enc("/saudi-laws/" + L["slug"]))}" rel="nofollow noopener">ترجمة هذه الصفحة</a> <span class="tag t-mt">آلية</span>'
    if not x:
        return f"<li><b>بالإنجليزية:</b> {mt}</li>"
    return (f'<li class="i-en"><b>بالإنجليزية:</b> <a href="{BOE_EN % x["id"]}" rel="nofollow noopener" target="_blank"><span lang="en" dir="ltr">{E(x["en"])}</span></a> <span class="tag t-of">رسمية</span>'
            f' · {mt}<br><small>الترجمة الرسمية منشورة في موقع هيئة الخبراء، وقد لا تشمل آخر التعديلات. والعبرة بالنص العربي.</small></li>')


def law_cite(L):
    """صيغة الإحالة إلى الوثيقة: اسمها وأداة إصدارها كما في بياناتها (تُستعمل في النسخ والتصدير)."""
    t = law_title(L["titleAr"])
    dec = re.sub(r"\s+", " ", str(L.get("boeDecree") or "")).strip()
    if not dec and L.get("mojIssuance"):
        dec = f'{L["mojIssuance"]}' + (f' بتاريخ {L["mojIssueDate"]}' if L.get("mojIssueDate") else "")
    if not dec and L.get("decreeNumber"):
        dec = f'المرسوم الملكي رقم {L["decreeNumber"]}' + (f' بتاريخ {L["hijriDecreeDate"]}' if L.get("hijriDecreeDate") else "")
    return f"{t} ({dec})" if dec else t


def law_fp(d):
    """بصمة نص الوثيقة (المواد وتعديلاتها دون التشكيل والمسافات): تتغير بتغير النص وحده، ويُقارن بها تنبيه المتابعين."""
    arts = d["getArticles"] if isinstance(d.get("getArticles"), list) else []
    norm = lambda x: re.sub(r"[\s\u064b-\u0652\u0640\u200e\u200f]+", "", x or "")
    return __import__("hashlib").sha1("|".join(f'{x.get("articleNumber")}{x.get("bis") or ""}:{norm(x.get("contentAr"))}:{norm(x.get("amendAr"))}{norm(x.get("amendLater"))}' for x in arts).encode()).hexdigest()[:12]


def law_title(t):
    return (t or "").replace("_", " ").strip()


def para(t):
    return "<br>".join(E(x.strip()) for x in (t or "").strip().split("\n") if x.strip())


def rich(blocks, X):
    """نص له بنية في مصدره (tools/import_mawani.py): عناوين وفقرات وبنود متداخلة وجداول. X يضيف روابط الإحالات."""
    out, cells = [], lambda r: "".join(
        f'<{t}{f" colspan={c[1]}" if c[1] > 1 else ""}{f" rowspan={c[2]}" if c[2] > 1 else ""}>{para(c[3])}</{t}>' for c in r for t in ["th" if c[0] else "td"])
    for k, g in groupby(blocks, key=lambda b: b[0]):
        if k == "i":
            out.append('<ul class="rl">' + "".join(f'<li{f" class=l{min(b[1], 3)}" if b[1] else ""}>{f"<b class=rn>{b[3]}.</b> " if len(b) > 3 and b[3] else ""}{X(para(b[2]))}</li>' for b in g) + "</ul>")
        elif k == "t":
            out += ['<div class="tw rt" tabindex="0" role="region" aria-label="جدول"><table>' + "".join(f"<tr>{cells(r)}</tr>" for r in b[1]) + "</table></div>" for b in g]
        else:
            out += [f'<p{" class=rh" if k == "h" else ""}>{X(para(b[1]))}</p>' for b in g]
    return "".join(out)


_XR_HEAD = re.compile(r"الماد[ةه]\s+")
_XR_EXT = re.compile(r"\s*(?:،\s*)?(?:من|في|ب)\s*(?:نظام|لائحة|اللائحة|قانون|الاتفاقي|القرار|المرسوم|الأمر|القواعد|الضوابط)")
# في اللائحة التي لها نظام أم: «المادة (5) من النظام» و«من هذا النظام» إحالة إلى النظام الأم لا إلى مادة في اللائحة
_XR_EXT_REG = re.compile(r"\s*(?:،\s*)?(?:من|في|ب)\s*(?:نظام|لائحة|اللائحة|قانون|الاتفاقي|القرار|المرسوم|الأمر|القواعد|الضوابط|النظام|هذا النظام)")
LL = None  # العلاقات بين الأدوات وحالة النفاذ (tools/legal_links.py)، يُبنى في main()
LX = None  # فهرس الربط بين الوثائق (tools/lawlinks.py)، يُبنى في main()


def xref(h, valid, self_n, ordinal, ext=_XR_EXT):
    """يحوّل الإحالة داخل نص المادة إلى مادة أخرى في النظام نفسه («المادة (84)»، «المادة الرابعة والثمانين») رابطًا لموضعها.
    تُترك الإحالة إذا تلاها اسم نظام أو لائحة أخرى. يعيد (النص، أرقام المواد المحال إليها)."""
    out, pos, tg = [], 0, set()
    for m in _XR_HEAD.finditer(h):
        if m.start() < pos:
            continue
        i = m.end(); rest = h[i:i + 140]
        mm = re.match(r"\(\s*(\d{1,3})\s*\)|(\d{1,3})(?!\d)", rest)
        if mm:
            num, ln = int(mm.group(1) or mm.group(2)), mm.end()
        else:
            par = rest.startswith("(")
            inner = rest[1:].lstrip() if par else rest
            off = len(rest) - len(inner)
            ws = re.match(r"[^\s()<>،.؛:,]+(?:\s+[^\s()<>،.؛:,]+){0,5}", inner)
            if not ws:
                continue
            ws = ws.group(0).split(); num = None
            for k in range(len(ws), 0, -1):
                v = ordinal(" ".join(ws[:k]))
                if v:
                    num = v; ln = off + re.match(r"[^\s()<>،.؛:,]+(?:\s+[^\s()<>،.؛:,]+){%d}" % (k - 1), inner).end(); break
            if not num:
                continue
            if par:
                cl = re.match(r"\s*\)", rest[ln:])
                if not cl:
                    continue
                ln += cl.end()
        if num == self_n or num not in valid or ext.match(h[i + ln:i + ln + 60]):
            continue
        tg.add(num)
        out.append(h[pos:m.start()]); out.append(f'<a class="xr" href="#{valid[num]}">{h[m.start():i + ln]}</a>'); pos = i + ln
    out.append(h[pos:])
    return "".join(out), tg


_ART_RE = re.compile(r'(المادة|المادتين|م)\s*\(?\s*([0-9]{1,3})\s*\)?(\s*(?:\([^)]{1,12}\)\s*)?من\s+)')


def link_laws(html, lawmap):
    """يربط «المادة (N) من نظام X» بموضع المادة في مكتبة الأنظمة إذا كان النظام بعنوانه نفسه والمادة موجودة."""
    names = sorted(lawmap, key=len, reverse=True)
    parts = re.split(r'(<a\b.*?</a>|<[^>]+>)', html, flags=re.S)
    for i, seg in enumerate(parts):
        if not seg or seg.startswith("<"):
            continue
        def sub(m):
            rest = seg[m.end():]
            for nm in names:
                if rest.startswith(nm) and (len(rest) == len(nm) or not ("\u0621" <= rest[len(nm)] <= "\u064a")):
                    slug, nums = lawmap[nm]
                    n = int(m.group(2))
                    if n in nums:
                        return f'<a class="lawref" href="/saudi-laws/{enc(slug)}#a{n}">{m.group(1)} ({n})</a>{m.group(3)}'
                    return m.group(0)
            return m.group(0)
        parts[i] = _ART_RE.sub(sub, seg)
    return "".join(parts)


def link_bare(html, slug, nums):
    """في المقال الذي يتناول نظامًا واحدًا (حقل laws): يربط «(المادة 13)» و«(المادتان 42 و50)» و«(المواد 13 و42 و92)» بمواضعها في المكتبة."""
    parts = re.split(r'(<a\b.*?</a>|<[^>]+>)', html, flags=re.S)
    def grp(m):
        return re.sub(r"\d{1,3}", lambda n: f'<a class="lawref" href="/saudi-laws/{enc(slug)}#a{n.group(0)}">{n.group(0)}</a>' if int(n.group(0)) in nums else n.group(0), m.group(0))
    for i, seg in enumerate(parts):
        if seg and not seg.startswith("<"):
            parts[i] = re.sub(r"\((?:المادة|المادتان|المادتين|المواد) [\d\s،,و]+\)", grp, seg)
    return "".join(parts)


def comm_src(x):
    """اسم المرجع مع رابطه إن وُجد رابط مشروع."""
    nm = E(x.get("title") or "")
    who = "، ".join(E(v) for v in (x.get("author") or x.get("issuer"), x.get("publisher"), x.get("year") or x.get("date")) if v)
    u = x.get("url") or ""
    a = f'<a href="{E(u)}" rel="nofollow noopener" target="_blank">{nm}</a>' if u.startswith("http") else nm
    return a + (f' <small>({who})</small>' if who else "")


def comm_law_box(cd):
    off, bks = cd.get("official", []), [b for b in cd.get("books", []) if b.get("verified", True)]
    def li(x, extra=""):
        d = x.get("note") or x.get("scope") or ""
        return f'<li>{comm_src(x)}{extra}' + (f'<span>{E(d)}</span>' if d else "") + "</li>"
    h = ('<details class="regs docs"><summary>مراجع شرح هذا النظام (' + str(len(off) + len(bks)) + ')</summary>'
         '<p class="note">قائمة بالشروح الرسمية والكتب والبحوث المنشورة عن هذا النظام، مع رابط كل مرجع. '
         'ولا ننقل نصوص الكتب؛ والخلاصات تحت المواد من إعداد المنصة بصياغتها، فارجع إلى المرجع نفسه قبل الاعتماد عليه.</p>')
    if off:
        h += '<h3>شروح وأدلة رسمية</h3><ul class="rlist">' + "".join(li(x) for x in off) + "</ul>"
    if bks:
        h += '<h3>كتب وبحوث</h3><ul class="rlist">' + "".join(li(x, f' <small>[{E(x.get("access") or "")}]</small>' if x.get("access") else "") for x in bks) + "</ul>"
    return h + "</details>"


def comm_art_panel(cd, key):
    ents = cd.get("articles", {}).get(key) or []
    out = []
    for e in ents:
        x = cd["_src"].get(e.get("src"))
        if e.get("hold") or not x or not (e.get("summary") or "").strip():  # hold: لم يُطابق بالنص الرسمي بعد
            continue
        q = e.get("quote") or ""
        q_html = f'<q>{E(q)}</q>' if (q and str(e.get("src", "")).startswith("o") and not q.startswith("نص المادة")) else ""
        w = f' <small>{E(e["where"])}</small>' if e.get("where") else ""
        out.append(f'<li>{comm_src(x)}{w}<span>{E(e["summary"])}</span>{q_html}</li>')
    if not out:
        return None
    return (len(out), '<ul class="rlist">' + "".join(out) + "</ul>"
            '<p class="note">خلاصات بصياغة المنصة لا بنص المؤلف، وما وُصف بأنه "ربط موضوعي" مأخوذ من موضوع المرجع لا من إحالة صريحة إلى رقم المادة.</p>')


def card(a, cats):
    c = cats.get(a["category"], {})
    cn = E(c.get("nameAr", ""))
    if cover(a):
        top = pic(cover(a), f'alt="{E(AUTHOR_FULL)}: {E(a["title"])}" loading="lazy" width="600" height="315"', "(max-width:700px) 100vw, 380px")
    else:
        top = f'<div class="ph ph-{E(a["category"])}"><span class="ph-i">⚖</span><span>{cn}</span></div>'
    return (f'<a class="card art" href="/articles/{enc(a["slug"])}">{top}<div class="cb"><span class="tag">{cn}</span>'
            f'<h3>{E(a["title"])}</h3><p>{E(a["description"])}</p>'
            f'<span class="cm"><time datetime="{a["date"]}">{ardate(a["date"])}</time> · قراءة {rtime(a["body"])}</span></div></a>')


def share(url, title, label="شارك:"):
    u, t = quote(url, safe=""), quote(title, safe="")
    return (f'<div class="share"><span>{label}</span>'
            f'<a class="s-wa" href="https://wa.me/?text={t}%20{u}" rel="noopener" target="_blank">واتساب</a>'
            f'<a class="s-x" href="https://x.com/intent/post?text={t}&url={u}" rel="noopener" target="_blank">X</a>'
            f'<a class="s-fb" href="https://www.facebook.com/sharer/sharer.php?u={u}" rel="noopener" target="_blank">فيسبوك</a>'
            f'<a class="s-tg" href="https://t.me/share/url?url={u}&text={t}" rel="noopener" target="_blank">تيليجرام</a>'
            f'<a class="s-li" href="https://www.linkedin.com/sharing/share-offsite/?url={u}" rel="noopener" target="_blank">لينكدإن</a>'
            f'<button type="button" class="s-app" data-url="{E(url)}" data-title="{E(title)}" title="إنستغرام وتيك توك ويوتيوب وغيرها من تطبيقات جهازك">إنستغرام / تيك توك / تطبيقات أخرى</button>'
            f'<button type="button" class="s-copy" data-url="{E(url)}">نسخ الرابط</button></div>')


SHARE_JS = """<script>document.addEventListener('click',function(e){var b=e.target.closest('.share button');if(!b)return;var u=b.dataset.url,t=b.dataset.title||document.title;
function cp(){(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(function(){var o=b.textContent;b.textContent='تم نسخ الرابط ✓';setTimeout(function(){b.textContent=o;},2500);},function(){prompt('انسخ الرابط:',u);});}
if(b.classList.contains('s-app')&&navigator.share){navigator.share({title:t,text:t,url:u}).catch(function(){});}else{cp();}});</script>"""


# ---------- الأوامر والتعاميم (من جريدة أم القرى) ----------
ORDER_TYPES = ["أمر ملكي", "مرسوم ملكي", "أمر سامي", "قرار مجلس الوزراء", "قرار وزاري", "قرار مجالس وهيئات", "قرار إداري", "تعميم", "لائحة أو قواعد", "اتفاقية", "مذكرة تفاهم"]
NCAR = "المركز الوطني للوثائق والمحفوظات"


def _hkey(h):
    p = (h or "").split("-")
    return "-".join(x.zfill(2) for x in p) if len(p) == 3 else ""


def hdate(h):
    p = (h or "").split("-")
    return f"{int(p[2])}/{int(p[1])}/{p[0]}هـ" if len(p) == 3 and all(x.isdigit() for x in p) else ""


def build_orders():
    files = sorted((ROOT / "content" / "orders").glob("*.json"))
    if not files:
        return
    D = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    D.sort(key=lambda d: (_hkey(d.get("hijri")), d["uid"]), reverse=True)
    idx = []
    vs = {d["uid"]: LL.order(d["uid"]) for d in D}
    same = {}  # العناوين المتطابقة (نزع الملكية مثلًا) يميزها في عنوان الصفحة رقم القرار، فلا تتشابه في نتائج البحث
    for d in D:
        same[d["title"][:90]] = same.get(d["title"][:90], 0) + 1
    for d in D:
        path = f"/orders/{d['uid']}"
        if d["uid"] in LL.cited or (d["uid"] not in LL.okey and d["number"] and LLK.SELF.match(d["title"]) and d["number"] in d["title"]):
            d.update(number="", docDate="")  # الرقم رقم أداة معدَّلة في العنوان أو محال إليها في الديباجة، لا رقم هذه الوثيقة
        idx.append({"u": d["uid"], "t": d["type"], "n": d["number"], "d": d["docDate"], "i": d["issuer"], "p": d["topics"],
                    "h": d["hijri"], "g": d["greg"], "s": d["title"], "f": d["file"], **({"v": vs[d["uid"]][0]} if vs[d["uid"]][0] else {})})
        nc = d.get("source") == NCAR
        cr, crld = crumbs([("الرئيسية", "/"), ("الأوامر والتعاميم", "/orders/"), (d["type"], None)])
        rows = [("نوع المستند", d["type"]), ("رقم المستند", d["number"]), ("تاريخ المستند", (d["docDate"] + "هـ") if d["docDate"] else ""),
                ("الجهة المصدرة", d["issuer"]), ("الموضوع", "، ".join(d["topics"])),
                ("تاريخ النشر في أم القرى", (f"العدد {d['uqIssue']}، " if d.get("uqIssue") else "") + hdate(d["hijri"]) if not nc or d.get("uqIssue") else ""),
                ("النفاذ", None),
                ("نوع الملف", d["file"])]
        vst, vwhy, vsrc = vs[d["uid"]]
        A = lambda ref: '<a href="{}">{}</a>'.format(*map(E, ll_ref(*ref)))
        if vwhy in ("ncar", "ncar-wait"):
            vtxt = E(vst) + ("، وصدرت عليه تعديلات" if d.get("amended") else "") + ' <small>(بحسب المركز الوطني للوثائق والمحفوظات)</small>'
            if vsrc:
                vtxt += f"<br><small>وصدر ما يحل محلها، ولم يثبت بدء العمل به: {A(vsrc)}</small>"
        elif vwhy == "pend":
            b0 = LL.begins(vsrc if vsrc[0] == "law" else ("ord", vsrc[1])) or LL.begins(("ord", d["uid"]))
            vtxt = f"مؤجلة النفاذ <small>(يبدأ العمل بما صدرت به في {LLK.ar_date(b0['from'])}: {A(vsrc)})</small>"
        elif vwhy == "self":
            vtxt = f'مؤجلة النفاذ <small>({begins_txt(LL.begins(("ord", d["uid"])), "نشره").rstrip(".")})</small>'
        elif vwhy == "conf":
            vtxt = f"غير محدد <small>(يوردها المركز الوطني للوثائق والمحفوظات غير سارية، والنص الصادر بها مدرج ساريًا لدى هيئة الخبراء: {A(vsrc)})</small>"
        elif vwhy == "new":
            vtxt = "غير محدد <small>(نُشرت حديثًا، ولا يوردها المركز الوطني للوثائق والمحفوظات سارية بعد؛ فتحقق من بدء العمل بها)</small>"
        elif vwhy == "tool":
            e = LL.effect[d["uid"]]
            hd = "/".join(reversed(e["d"].split("/")))
            vtxt = E(vst) + (f' <small>(يورده المركز الوطني للوثائق والمحفوظات برقم {E(e["n"])} وتاريخ {hd}هـ: {E(e["t"])})</small>' if e["same"] else
                             f' <small>(صدر بموضوعه المرسوم الملكي رقم ({E(e["n"])}) وتاريخ {hd}هـ، والمرسوم {"سارٍ" if vst == "سارية" else "غير سارٍ"} بحسب المركز الوطني للوثائق والمحفوظات)</small>')
        elif vwhy == "spec":
            vtxt = "محددة الأثر <small>(تخص عقارات أو موقعًا أو جهة أو أشخاصًا بأعيانهم، وليست قاعدة عامة يُسأل عن سريانها)</small>"
        elif vwhy == "budget":
            vtxt = f'محددة الأثر <small>(تخص سنة مالية بعينها تنتهي في {"/".join(str(int(x)) for x in reversed(LL.effect[d["uid"]]["end"].split("-")))}م)</small>'
        elif vsrc:
            why = {"repeal": "ألغاها أو حلّ محلها", "wait": "صدر ما يحل محلها ولم يثبت بدء العمل به",
                   "noted": "تعديلها مثبت في نص النظام الساري لدى هيئة الخبراء", "appr": "الوثيقة الصادرة بها غير سارية" if vst == "غير سارية" else "الوثيقة الصادرة بها سارية",
                   "decree": "المرسوم الملكي الصادر بناءً عليها " + ("غير سارٍ" if vst == "غير سارية" else "سارٍ")}.get(
                vwhy, "الصادر بها غير سارٍ" if vst == "غير سارية" else "النص الصادر بها مدرج ساريًا لدى هيئة الخبراء")
            vtxt = f'{E(vst or "غير محدد")} <small>({why}: ' + '<a href="{}">{}</a>'.format(*map(E, ll_ref(*vsrc))) + ")</small>"
        else:
            vtxt = "غير محدد <small>(لم نجد في المصادر الرسمية المنشورة ما يثبت الإلغاء أو يؤكد السريان)</small>"
        pt = vst == "سارية جزئيًا" and LL.partial("ord", d["uid"])
        if pt:
            vtxt += f'<br><small>{E(pt["what"])}: {A(pt["by"])}. وبقي سائرها.</small>'
        hold = LL.extra["notes"].get(f'ord:{d["uid"]}')
        if hold:
            vtxt += f'<br><small>{E(hold["t"])}{" " + A(hold["by"]) if hold.get("by") else ""}</small>'
        if d.get("newer"):  # وثيقة أحدث في الموضوع نفسه لا نص فيها يلغي هذه صراحة: {t, url}
            vtxt += f'<br><small>صدر بعدها في الموضوع نفسه: <a href="{E(d["newer"]["url"])}">{E(d["newer"]["t"])}</a>، ولم نجد فيها نصًا صريحًا بإلغاء هذه.</small>'
        meta = "".join(f"<tr><th>{E(k)}</th><td>{vtxt if k == 'النفاذ' else E(v)}</td></tr>" for k, v in rows if v or k == "النفاذ")
        sub = f'<p class="lead">{E(d["uqnTitle"])}</p>' if d["uqnTitle"] != d["title"] else ""
        ld = {"@context": "https://schema.org", "@type": "Legislation", "name": d["title"], "legislationType": d["type"],
              "legislationJurisdiction": "SA", "inLanguage": "ar", "isBasedOn": d["url"],
              **({"legislationIdentifier": d["number"]} if d["number"] else {}), **({"datePublished": d["greg"]} if d.get("greg") else {}),
              **({"legislationPassedBy": {"@type": "Organization", "name": d["issuer"]}} if d["issuer"] else {})}
        vcls = {"سارية": "dm-ok", "سارٍ": "dm-ok", "ساري": "dm-ok"}.get(vst or "", "dm-w" if vst in ("غير سارية", "سارية جزئيًا", "مؤجلة النفاذ") else "")
        dmeta = ('<div class="dmeta">' + f'<span class="dm-k">{E(d["type"])}</span>'
                 + (f'<span>رقم {E(d["number"])}</span>' if d["number"] else '') + (f'<span>{E(d["docDate"])}هـ</span>' if d["docDate"] else '')
                 + (f'<span>{E(d["issuer"])}</span>' if d["issuer"] else '')
                 + (f'<span class="{vcls}">{E(vst)}</span>' if vst else '') + '</div>')
        body = f"""{cr}<article class="order"><h1>{E(d["title"])}</h1>{sub}{dmeta}
<table class="otab">{meta}</table>
{rel_box("ord", d["uid"], "علاقتها بأدوات أخرى")}
<div class="obody">{(lambda b: LX.link(b, None) if LX else b)(RLM.anchors(d["body"]) if RLM and RLM.own(d["title"]) else d["body"])}</div>
<p class="note"><b>المصدر:</b> <a href="{E(d["url"])}" rel="noopener" target="_blank">{"المركز الوطني للوثائق والمحفوظات (قاعدة الأنظمة واللوائح)" if nc else "جريدة أم القرى (الجريدة الرسمية)"}</a>. النص منقول كما {"ينشره المركز" if nc else "نُشر فيها"}، وقد يكون عُدّل أو أُلغي لاحقًا؛ فارجع إلى <a href="https://laws.boe.gov.sa" rel="nofollow noopener" target="_blank">هيئة الخبراء بمجلس الوزراء</a> للنص النافذ.</p>
<p><a class="toolcta" href="/orders/">تصفح كل الأوامر والتعاميم حسب النوع والجهة والموضوع ←</a></p></article>"""
        tl = d["title"][:90]
        if same[tl] > 1 and (d["number"] or d.get("hijri")):
            tl = (f"{d['type']} رقم {d['number']}: " if d["number"] else f"{d['type']} في {hdate(d['hijri'])}: ") + tl
        write(path, page(path, tl, body, f"{d['type']}{(' رقم ' + d['number']) if d['number'] else ''}: {d['title']}، {"من المركز الوطني للوثائق والمحفوظات" if nc else "كما نُشر في جريدة أم القرى"}.",
                         jsonld=[ld, crld], og_type="article"), d.get("greg") or None)
    (OUT / "orders").mkdir(parents=True, exist_ok=True)
    (OUT / "orders" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tc = {t: sum(1 for d in D if d["type"] == t) for t in ORDER_TYPES}
    chips = '<button type="button" class="chip on" data-t="" aria-pressed="true">الكل (' + str(len(D)) + ')</button>' + "".join(
        f'<button type="button" class="chip" data-t="{E(t)}" aria-pressed="false">{E(t)} ({n})</button>' for t, n in tc.items() if n)
    issuers = sorted({d["issuer"] for d in D if d["issuer"]})
    tops = sorted({t for d in D for t in d["topics"]})
    years = sorted({d["hijri"][:4] for d in D if d["hijri"][:4].isdigit()}, reverse=True)
    first = "".join(f'<li><a href="/orders/{d["uid"]}"><b>{E(d["title"])}</b></a><span class="om">{E(d["type"])}{(" رقم " + E(d["number"])) if d["number"] else ""} · {E(d["issuer"])} · {hdate(d["hijri"])}</span></li>' for d in D[:40])
    cr, crld = crumbs([("الرئيسية", "/"), ("الأوامر والتعاميم", None)])
    body = f"""{cr}<h1>الأوامر والتعاميم والقرارات</h1>
<p class="lead">{len(D):,} مستندًا من الأوامر الملكية والمراسيم والأوامر السامية وقرارات مجلس الوزراء والقرارات الوزارية وقرارات المجالس والهيئات والتعاميم والاتفاقيات، بنصوصها كما نُشرت في جريدة أم القرى أو كما ينشرها المركز الوطني للوثائق والمحفوظات، مع رابط كل مستند في مصدره الرسمي.</p>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="النوع">{chips}</div>
<div class="orow">
<label>بحث في العنوان<input id="oq" type="search" placeholder="مثال: نظام المحاماة"></label>
<label>المصدر (الجهة)<input id="oi" list="oil" placeholder="ابحث باسم الجهة"><datalist id="oil">{"".join(f'<option value="{E(x)}">' for x in issuers)}</datalist></label>
<label>الموضوع الرئيسي<select id="op"><option value="">كل الموضوعات</option>{"".join(f'<option>{E(t)}</option>' for t in tops)}</select></label>
<label>رقم المستند<input id="on" inputmode="text" placeholder="مثال: م/151"></label>
<label>النفاذ<select id="ov"><option value="">الكل</option><option value="سارية">سارية</option><option value="سارية جزئيًا">سارية جزئيًا</option><option value="مؤجلة النفاذ">مؤجلة النفاذ</option><option value="غير سارية">غير سارية</option><option value="محددة الأثر">محددة الأثر (تخص حالة بعينها)</option><option value="غير محدد">غير محدد</option></select></label>
<label>السنة (هجري)<select id="oy"><option value="">كل السنوات</option>{"".join(f'<option value="{y}">{y}هـ</option>' for y in years)}</select></label>
<label>نوع الملف<select id="of"><option value="">الكل</option><option>نص</option><option>نص وجداول</option></select></label>
</div><p id="oc" class="meta" aria-live="polite"></p></div>
{STATES_NOTE}
<ol id="ol" class="olist">{first}</ol>
<p><button type="button" id="om" class="btn" hidden>عرض المزيد</button></p>
<p class="note">المصادر: <a href="https://www.uqn.gov.sa/decisions" rel="noopener" target="_blank">جريدة أم القرى</a>، قسم القرارات والأنظمة (المنشور منذ 1442هـ)؛ و<a href="https://ncar.gov.sa/rules-regulations" rel="noopener" target="_blank">المركز الوطني للوثائق والمحفوظات</a> (قاعدة الأنظمة واللوائح والاتفاقيات). وحالة النفاذ من المركز، أو من نص أداة لاحقة ذكرت الوثيقة برقمها وتاريخها، أو من قائمة هيئة الخبراء، ومستندها مبيّن في صفحة كل وثيقة؛ وما لا دليل عليه «غير محدد». يُصنَّف الموضوع والجهة آليًا من عنوان المستند ومطلعه، والعبرة بنص المستند. والتعاميم المنشورة هنا هي ما نشرته الجريدة الرسمية؛ وتعاميم البنك المركزي ووزارة العدل في <a href="/circulars/">فهرس التعاميم</a>. والنص النافذ بعد التعديلات يُراجع في هيئة الخبراء بمجلس الوزراء.</p>
<script src="/static/orders.js?v={VER}" defer></script>"""
    write("/orders/", page("/orders/", "الأوامر الملكية والمراسيم والقرارات والتعاميم", body,
                           "الأوامر الملكية والمراسيم وقرارات مجلس الوزراء والقرارات الوزارية والتعاميم بنصوصها من جريدة أم القرى، مع تصفية بالنوع والجهة والموضوع ورقم المستند.",
                           jsonld=[crld]))


def build_projects():
    f = ROOT / "content" / "projects.json"
    if not f.exists():
        return
    P = json.loads(f.read_text(encoding="utf-8"))["projects"]
    P.sort(key=lambda p: (p["greg"], p["ends"] or ""), reverse=True)

    def status(p):
        return "open" if p["ends"] and p["ends"] >= TODAY else ("closed" if p["ends"] else "unknown")

    def ar_d(d):
        try:
            y, m, dd = map(int, d.split("-"))
            return f"{dd} {AR_MONTHS[m - 1]} {y}م"
        except Exception:
            return ""
    PM = PLK.match(P, LL)

    def existing(m):
        """سطور «النظام القائم وما صدر بعد الطرح» من project_links.match."""
        T = {"now": "القائم عند الطرح", "parent": "النظام المتصل", "amended": "عُدّل بعد الطرح بـ", "after": "نُشر بعد الطرح بالاسم نفسه"}
        h = ""
        for k, nm in T.items():
            ls = []
            for kk, (kind, i) in m:
                if kk == k:
                    d = PLK.doc_date(LL, kind, i) if k in ("after", "amended") else None
                    ls.append('<a href="{}">{}</a>'.format(*map(E, ll_ref(kind, i))) + (f" ({ar_d(d.isoformat())})" if d else ""))
            if ls:
                h += f"<b>{nm}:</b> {'، '.join(ls)}. "
        return f'<p class="pex">{h}</p>' if h else ""
    LBL = {"open": "مفتوح للمرئيات", "closed": "انتهى الاستطلاع", "unknown": "موعد الانتهاء غير مذكور"}
    items = []
    for i, p in enumerate(P):
        st = status(p)
        items.append(f"""<li class="pj" data-s="{st}"{' data-iss="1"' if any(k == 'after' for k, _ in PM[i]) else ''} data-e="{E(p['ends'])}" data-q="{E(p['name'] + ' ' + p['entity'])}" data-i="{E(p['entity'])}">
<h3>{E(p['name'])}</h3>
<p class="om">{('<b>' + E(p['entity']) + '</b> · ') if p['entity'] else ''}طُرح بحسب تقرير أم القرى المنشور {ar_d(p['greg'])}{(' · ينتهي الاستطلاع ' + ar_d(p['ends'])) if p['ends'] else ''} · <span class="pst {st}">{LBL[st]}</span></p>
{('<p><b>الهدف كما ورد في التقرير:</b> ' + E(p['aim']) + '.</p>') if p['aim'] else ''}
{existing(PM[i])}<p class="pl"><a href="{E(p['report'])}" rel="noopener" target="_blank">التقرير في جريدة أم القرى</a> · <a href="https://istitlaa.ncc.gov.sa/" rel="noopener" target="_blank">إبداء المرئيات في منصة استطلاع</a></p></li>""")
    n_open = sum(1 for p in P if status(p) == "open")
    ents = sorted({p["entity"] for p in P if p["entity"]})
    cr, crld = crumbs([("الرئيسية", "/"), ("مشاريع الأنظمة واللوائح", None)])
    body = f"""{cr}<h1>مشاريع الأنظمة واللوائح المطروحة لأخذ المرئيات</h1>
<p class="lead">مشروعات الأنظمة واللوائح والقواعد التي طرحتها الجهات الحكومية في منصة «استطلاع» لأخذ مرئيات العموم قبل إقرارها، كما أعلنتها جريدة أم القرى في تقاريرها، مع الجهة وهدف المشروع وموعد انتهاء الاستطلاع. المفتوح منها الآن: <b id="pno">{n_open}</b>.</p>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="الحالة"><button type="button" class="chip on" data-s="" aria-pressed="true">الكل ({len(P)})</button><button type="button" class="chip" data-s="open" aria-pressed="false">مفتوح للمرئيات</button><button type="button" class="chip" data-s="closed" aria-pressed="false">انتهى الاستطلاع</button><button type="button" class="chip" data-s="issued" aria-pressed="false">نُشر بعد الطرح ({sum(1 for m in PM if any(k == 'after' for k, _ in m))})</button></div>
<div class="orow"><label>بحث في اسم المشروع<input id="pq" type="search" placeholder="مثال: نظام الاتصالات"></label>
<label>الجهة<input id="pi" list="pil" placeholder="ابحث باسم الجهة"><datalist id="pil">{"".join(f'<option value="{E(x)}">' for x in ents)}</datalist></label></div>
<p id="pc" class="meta" aria-live="polite"></p></div>
<ol id="pjl" class="olist pjl">{"".join(items)}</ol>
<p class="note">المصدر: تقارير <a href="https://www.uqn.gov.sa/news/reports" rel="noopener" target="_blank">جريدة أم القرى</a> عن المشروعات المطروحة في <a href="https://istitlaa.ncc.gov.sa/" rel="noopener" target="_blank">منصة استطلاع</a>. تذكر التقارير أبرز المشروعات المطروحة في كل أسبوع لا جميعها، وقد يُمدَّد الاستطلاع أو يُغلق؛ فالعبرة بما في منصة استطلاع. والمشروع لا يُعمل به قبل إقراره ونشره. و«القائم» و«ما نُشر بعد الطرح» يُربطان آليًا بتطابق اسم الوثيقة كاملًا مع مكتبة الموقع، وقد تختلف الصيغة المقرّة عن الصيغة المطروحة.</p>
<script src="/static/projects.js?v={VER}" defer></script>"""
    write("/law-projects/", page("/law-projects/", "مشاريع الأنظمة واللوائح المطروحة لأخذ المرئيات (استطلاع)", body,
                                 "مشروعات الأنظمة واللوائح المطروحة في منصة استطلاع لأخذ المرئيات قبل إقرارها، مع الجهة والهدف وموعد انتهاء الاستطلاع، كما أعلنتها جريدة أم القرى.",
                                 jsonld=[crld]))


def bog_url(path):
    """رابط ملف في موقع ديوان المظالم: الحروف العربية كما هي ليصغر حجم الصفحة، ويُرمَّز ما سواها."""
    path, _, page = path.partition("#page=")  # حكم داخل مجلد كامل: رابط المجلد عند صفحته
    return "https://www.bog.gov.sa" + re.sub(r"[\s%#?&\"'<>+\u200b-\u200f\ufeff]", lambda m: quote(m[0], safe=""), path) + (f"#page={page}" if page else "")


def build_bog_ahkam(laws, BOGF, HUKM_M):
    """أحكام ديوان المظالم: فهرس بالعناوين الرسمية وروابط الملفات (content/bog-ahkam.json.xz، tools/bog_ahkam.py)."""
    f = ROOT / "content" / "bog-ahkam.json.xz"
    if not f.exists():
        return
    D = json.loads(lzma.decompress(f.read_bytes()))
    I, cols = D["items"], D["cols"]
    full = BOGF.load()  # نصوص ما استُخرج من الأحكام (content/bog-text، tools/bog_full.py)، وصفحاتها /bog/<المفتاح> يركبها العامل
    BR = {"الإدارية": "a", "التجارية": "t", "الجزائية": "j"}
    VN = [""] + "الأول الثاني الثالث الرابع الخامس السادس السابع الثامن التاسع العاشر".split() + [w + " عشر" for w in "الحادي الثاني الثالث الرابع الخامس السادس السابع الثامن التاسع".split()]
    name = lambda c: re.sub(r"\s*هـ", "هـ", re.sub(r"\s*-\s*(?=\d)", "–", cols[c]["name"])) + ("هـ" if cols[c]["name"][-1].isdigit() else "")
    groups = collections.defaultdict(list)
    for i in I:
        groups[(i["c"], i["b"], i["v"])].append(i)
    multi = {c for c in cols if len({g[1] for g in groups if g[0] == c}) > 1}
    first = {}  # المجموعة ← أول صفحاتها
    own = lambda i: k if (k := BOGF.key(i["p"])) in full else ""
    num = lambda i: "رقم " + E(i["no"]) + " · " if i["no"] else ""
    link = lambda i: (f'<li><a href="/bog/{own(i)}">{E(i["t"])}</a><small class="meta"> · {num(i)}النص الكامل · <a href="{E(bog_url(i["p"]))}" rel="noopener" target="_blank">الملف الرسمي</a></small></li>' if own(i) else
                      f'<li><a href="{E(bog_url(i["p"]))}" rel="noopener" target="_blank">{E(i["t"])}</a><small class="meta"> · {num(i)}الملف الرسمي PDF</small></li>')
    slug, keys = {}, sorted(groups, key=lambda g: (g[0], "أتج".find(g[1][2:3]), g[1], g[2]))
    vname = lambda g: " · ".join(filter(None, [f"الأحكام {g[1]}" if g[0] in multi and g[1] else "", f"المجلد {VN[g[2]]}" if g[2] else ""]))
    for g in keys:
        slug[g] = g[0].lower() + (f"-{BR.get(g[1], 'x')}" if g[0] in multi else "") + (f"-{g[2]}" if g[2] else "")
        first.setdefault(g[0], slug[g])
    note = (f'<p class="note">المصدر: <a href="{E(D["source"])}" rel="noopener" target="_blank">المدونات القضائية، ديوان المظالم</a>، جُمعت القائمة في {ardate(D["checked"])}. '
            "العنوان هو التصنيف الذي وضعه الديوان للحكم. وما كُتب بجانبه «النص الكامل» استُخرج نصه آليًا من الملف الرسمي فيُقرأ هنا، وما عداه يفتح ملفه في موقع الديوان. "
            "والأنظمة التي طبقتها الأحكام القديمة قد تكون عُدلت أو أُلغيت، فيُراجع الساري منها. وهذا الموقع مستقل عن ديوان المظالم.</p>")
    for n, g in enumerate(keys):
        its = groups[g]
        secs = []
        for (s, u), xs in groupby(its, key=lambda i: (i["s"], i["u"])):
            h = " · ".join(filter(None, [s, u])) if g[0] != "A1402-1436" else ""
            xs = list(xs)
            secs.append((f"<h2>{E(h)} <small>({len(xs)})</small></h2>" if h else "") + f'<ol class="olist">{"".join(map(link, xs))}</ol>')
        path, vn = f"/bog-ahkam/{slug[g]}", vname(g)
        cr, crld = crumbs([("الرئيسية", "/"), ("أحكام ديوان المظالم", "/bog-ahkam/"), (vn or name(g[0]), None)])
        sib = [k for k in keys if k[0] == g[0] and k != g]
        nav = f'<h2>بقية مجلدات المجموعة</h2><div class="chips">{"".join(f"""<a class="chip" href="/bog-ahkam/{slug[k]}">{E(vname(k))} <small>{len(groups[k])}</small></a>""" for k in sib)}</div>' if sib else ""
        fl = D["full"].get("JudicialBlogs/" + g[0], [])
        fl = f'<h2>ملفات المجموعة كاملة</h2><ul class="olist">{"".join(f"""<li><a href="{E(bog_url(p_))}" rel="noopener" target="_blank">{E(t_)}</a></li>""" for t_, p_ in fl)}</ul>' if fl else ""
        unit = "بابًا من أبواب السوابق" if g[0] == "A1402-1436" else "حكمًا ومبدأ"
        body = f"""{cr}<h1>{E(name(g[0]))}{": " + E(vn) if vn else ""}</h1>
<p class="lead">{len(its)} {unit} من مدونات ديوان المظالم، مرتبة بأبواب المجموعة{f"، منها {nf:,} بنصها الكامل هنا" if (nf := sum(bool(own(i)) for i in its)) else ""}.</p>
{"".join(secs)}
{nav}
{fl}
{note}
<p><a href="/bog-ahkam/">كل أحكام ديوان المظالم ←</a></p>"""
        tops = "، ".join(list(dict.fromkeys(i["s"] for i in its if i["s"]))[:6])
        write(path, page(path, (name(g[0]) + (": " + vn if vn else ""))[:110], body, f"{len(its)} {unit} من {name(g[0])}{'، ' + vn if vn else ''}{'، في: ' + tops if tops else ''}، بعناوينها وروابط نصوصها الرسمية.", jsonld=[crld]), D["checked"])
    ck = sorted(cols, key=lambda c: (cols[c]["y"] or "0000", c), reverse=True)
    idx = {"c": [name(c) for c in ck], "i": [[i["t"], ck.index(i["c"]), i["b"], i["s"], i["v"], i["no"], i["p"].replace("/knowledge-center/JudicialBlogs/", ""), own(i)] for i in sorted(I, key=lambda i: ck.index(i["c"]))]}
    (OUT / "bog-ahkam").mkdir(parents=True, exist_ok=True)
    (OUT / "bog-ahkam" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cb = collections.Counter(i["b"] for i in I if i["b"])
    chips = f'<button type="button" class="chip on" data-t="" aria-pressed="true">الكل ({len(I):,})</button>' + "".join(f'<button type="button" class="chip" data-t="{k}" aria-pressed="false">{k} ({cb[k]:,})</button>' for k in BR)
    st = sorted(collections.Counter(i["s"] for i in I if i["s"]).items(), key=lambda x: (-x[1], x[0]))
    cn = collections.Counter(i["c"] for i in I)
    cards = "".join(f'<li><a href="/bog-ahkam/{first[c]}"><b>{E(name(c))}</b></a><span class="om">{cn[c]:,} {"بابًا" if c == "A1402-1436" else "ملفًا"}{f" في {sum(k[0] == c for k in keys)} مجلدات" if sum(k[0] == c for k in keys) > 2 else ""}</span></li>' for c in ck)
    cr, crld = crumbs([("الرئيسية", "/"), ("أحكام ديوان المظالم", None)])
    body = f"""{cr}<h1>أحكام ديوان المظالم</h1>
<p class="lead">{len(I):,} حكمًا ومبدأ في {len(cols)} مجموعة نشرها ديوان المظالم، من بداياته إلى عام 1446هـ: إدارية، وتجارية وجزائية من سنوات اختصاص الديوان بها. ابحث بالموضوع أو الباب. منها {len(full):,} حكمًا بنصه الكامل هنا، والبقية يفتح عنوانها الملف الرسمي في موقع الديوان. ومبادئ المحكمة الإدارية العليا في <a href="/bog-principles/">فهرسها</a>.</p>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="نوع القضاء">{chips}</div>
<div class="orow">
<label>بحث في العناوين<input id="gq" type="search" placeholder="مثال: نزع ملكية تعويض"></label>
<label>الباب<select id="gs"><option value="">كل الأبواب</option>{"".join(f'<option value="{E(x)}">{E(x)} ({n:,})</option>' for x, n in st)}</select></label>
<label>المجموعة<select id="gc"><option value="">كل المجموعات</option>{"".join(f'<option value="{n}">{E(name(c))}</option>' for n, c in enumerate(ck))}</select></label>
</div><p id="gn" class="meta" aria-live="polite"></p></div>
<ol id="gl" class="olist"></ol>
<p><button type="button" id="gm" class="btn" hidden>عرض المزيد</button></p>
<h2>المجموعات</h2><ol class="olist">{cards}</ol>
{note}
<script src="/static/bog.js?v={VER}" defer></script>"""
    write("/bog-ahkam/", page("/bog-ahkam/", "أحكام ديوان المظالم: فهرس المدونات القضائية بروابطها الرسمية", body,
                              f"{len(I):,} حكمًا ومبدأ لديوان المظالم في القضاء الإداري والتجاري والجزائي، مع بحث في عناوينها وتصفية بالباب والمجموعة وروابط نصوصها الرسمية.",
                              jsonld=[crld]), D["checked"])
    return BOGF.build({"out": OUT, "moj": HUKM_M, "laws": laws, "rl": RLP, "col": name, "url": bog_url, "group": lambda i: f"/bog-ahkam/{slug[(i['c'], i['b'], i['v'])]}",
                       "crumbs": crumbs, "page": page, "ver": VER, "site": SITE}) or []


def build_bog_principles():
    """مبادئ المحكمة الإدارية العليا (ديوان المظالم): العناوين الرسمية وروابط نصوصها في موقع الديوان."""
    f = ROOT / "content" / "bog-principles.json"
    if not f.exists():
        return
    P = json.loads(f.read_text(encoding="utf-8"))["items"]
    groups = {}
    for p in P:
        top = re.split(r"\s*[-–]\s*", p["title"], maxsplit=1)[0].strip()
        groups.setdefault(top, []).append(p)
    big = sorted((g for g in groups if len(groups[g]) >= 3), key=lambda g: -len(groups[g]))
    other = [p for g in groups if g not in big for p in groups[g]]
    secs, toc = [], []
    for i, (name, items) in enumerate([(g, groups[g]) for g in big] + ([("موضوعات أخرى", other)] if other else [])):
        lis = "".join(
            f'<li data-q="{E(p["title"])}"><a href="{E(bog_url(p["pdf"]))}" rel="noopener" target="_blank">{E(p["title"])}</a>'
            f'<small class="meta"> · مجموعة {E(p["yearLabel"])}، {E(p["vol"])}، رقم {E(p["no"])}</small></li>' for p in items)
        toc.append(f'<a class="chip" href="#g{i}">{E(name)} <small>{len(items)}</small></a>')
        secs.append(f'<section class="bgp" id="g{i}"><h2>{E(name)} <small>({len(items)})</small></h2><ol class="olist">{lis}</ol></section>')
    years = sorted({p["yearLabel"] for p in P})
    cr, crld = crumbs([("الرئيسية", "/"), ("مبادئ المحكمة الإدارية العليا", None)])
    body = f"""{cr}<h1>المبادئ التي قررتها المحكمة الإدارية العليا (ديوان المظالم)</h1>
<p class="lead">{len(P)} مبدأً قضائيًا قررتها المحكمة الإدارية العليا، في كل المجلدات التي نشرها مكتب الشؤون الفنية بديوان المظالم ({"، ".join(years)})، مرتبة بحسب موضوعها. العنوان هو التصنيف الرسمي للمبدأ، والرابط يفتح نص المبدأ ووقائعه في موقع ديوان المظالم.</p>
<div class="libbar" role="search"><input id="bq" type="search" placeholder="ابحث في عناوين المبادئ، مثال: نزع ملكية" aria-label="بحث في المبادئ"></div>
<details class="toc ftoc" open><summary>الموضوعات ({len(secs)})</summary><div class="chips">{"".join(toc)}</div></details>
<p id="bc" class="meta" aria-live="polite"></p>
{"".join(secs)}
<p class="note">المصدر: <a href="https://www.bog.gov.sa/knowledge-center/PrinciplesBlogs/Pages/default.aspx" rel="noopener" target="_blank">المدونات القضائية، ديوان المظالم</a>. هذه الصفحة فهرس للعناوين فقط، والعبرة بالنص المنشور في موقع الديوان. وأحكام الديوان في <a href="/bog-ahkam/">فهرس أحكام ديوان المظالم</a>.</p>
<script>(function(){{var q=document.getElementById('bq'),c=document.getElementById('bc');q.addEventListener('input',function(){{var v=q.value.trim(),n=0;document.querySelectorAll('.bgp').forEach(function(s){{var k=0;s.querySelectorAll('li').forEach(function(l){{var ok=!v||l.dataset.q.indexOf(v)>-1;l.hidden=!ok;if(ok)k++;}});s.hidden=!k;n+=k;}});c.textContent=v?('النتائج: '+n):'';}});}})();</script>"""
    write("/bog-principles/", page("/bog-principles/", "المبادئ التي قررتها المحكمة الإدارية العليا - ديوان المظالم", body,
                                   f"فهرس {len(P)} مبدأً قررتها المحكمة الإدارية العليا بديوان المظالم، مرتبة بالموضوع، مع روابط نصوصها الرسمية في موقع الديوان.",
                                   jsonld=[crld]))


def build_gstc_codices():
    """مدونات الأمانة العامة للجان الزكوية والضريبية والجمركية: العناوين الرسمية وروابط ملفاتها في موقع الأمانة."""
    f = ROOT / "content" / "gstc-codices.json"
    if not f.exists():
        return
    D = json.loads(f.read_text(encoding="utf-8"))
    P = D["items"]
    order = [("المبادئ", "مدونات المبادئ المستخرجة من قرارات لجان الاستئناف"), ("القرارات", "مدونات القرارات الصادرة عن اللجان"),
             ("الدفوع", "مدونات الدفوع المثارة أمام اللجان وموقف اللجان منها")]
    own = {d["id"] for k, d in AD.everything() if k == "gstc" and AD.body_text(d)}  # ما نُشر نصه في /docs/gstc/
    n_own = sum(AD.gstc_id(p) in own for p in P)

    def row(p):
        pdf, slug = E(D["base"] + quote(p["file"])), AD.gstc_id(p)
        if slug in own:
            return f'<a href="/docs/gstc/{quote(slug)}">{E(p["title"])}</a><small class="meta"> · النص الكامل · <a href="{pdf}" rel="noopener" target="_blank">الملف الرسمي PDF</a></small>'
        return f'<a href="{pdf}" rel="noopener" target="_blank">{E(p["title"])}</a><small class="meta"> · PDF</small>'
    secs, toc = [], []
    for i, (k, name) in enumerate(order):
        items = sorted([p for p in P if p["kind"] == k], key=lambda p: -int(p["year"]))
        if not items:
            continue
        lis = "".join(f'<li data-q="{E(p["title"])}">{row(p)}</li>' for p in items)
        toc.append(f'<a class="chip" href="#g{i}">{E(name)} <small>{len(items)}</small></a>')
        secs.append(f'<section class="bgp" id="g{i}"><h2>{E(name)} <small>({len(items)})</small></h2><ol class="olist">{lis}</ol></section>')
    cr, crld = crumbs([("الرئيسية", "/"), ("مدونات اللجان الزكوية والضريبية والجمركية", None)])
    body = f"""{cr}<h1>مدونات القرارات والمبادئ للجان الزكوية والضريبية والجمركية</h1>
<p class="lead">{len(P)} مدونة رسمية أصدرتها الأمانة العامة للجان الزكوية والضريبية والجمركية: مبادئ لجان الاستئناف، والقرارات الصادرة عن اللجان، والدفوع المثارة أمامها وموقف اللجان منها. {f"{n_own} منها تُقرأ في الموقع بنصها الكامل، ومع كل مدونة رابط ملفها الرسمي." if n_own else "الرابط يفتح ملف المدونة في موقع الأمانة."}</p>
<div class="libbar" role="search"><input id="bq" type="search" placeholder="ابحث في العناوين، مثال: القيمة المضافة" aria-label="بحث في المدونات"></div>
<details class="toc ftoc" open><summary>الأقسام ({len(secs)})</summary><div class="chips">{"".join(toc)}</div></details>
<p id="bc" class="meta" aria-live="polite"></p>
{"".join(secs)}
<p class="note">المصدر: <a href="{E(D["source"])}" rel="noopener" target="_blank">مدونة القرارات والمبادئ، الأمانة العامة للجان الزكوية والضريبية والجمركية</a>. والعبرة بالملفات المنشورة في موقع الأمانة.</p>
<script>(function(){{var q=document.getElementById('bq'),c=document.getElementById('bc');q.addEventListener('input',function(){{var v=q.value.trim(),n=0;document.querySelectorAll('.bgp').forEach(function(s){{var k=0;s.querySelectorAll('li').forEach(function(l){{var ok=!v||l.dataset.q.indexOf(v)>-1;l.hidden=!ok;if(ok)k++;}});s.hidden=!k;n+=k;}});c.textContent=v?('النتائج: '+n):'';}});}})();</script>"""
    write("/gstc-codices/", page("/gstc-codices/", "مدونات القرارات والمبادئ للجان الزكوية والضريبية والجمركية", body,
                                 f"فهرس {len(P)} مدونة رسمية لمبادئ لجان الاستئناف الزكوية والضريبية والجمركية وقراراتها والدفوع المثارة أمامها، بنصوصها وروابط ملفاتها الرسمية.",
                                 jsonld=[crld]))


def build_bfc_codex():
    """مدونة المبادئ المصرفية والتمويلية: فهرس موضوعاتها وصفحاتها في الملف الرسمي."""
    f = ROOT / "content" / "bfc-codex.json"
    if not f.exists():
        return
    D = json.loads(f.read_text(encoding="utf-8"))
    pdf = D["base"] + quote(D["file"])
    secs = "".join(
        f'<section class="bgp" id="b{i}"><h2>{E(s["name"])} <small>({len(s["items"])} موضوعًا)</small></h2><ol class="olist">'
        + "".join(f'<li><a href="{E(pdf)}#page={x["page"]}" rel="noopener" target="_blank">{E(x["title"])}</a><small class="meta"> · صفحة {x["page"]} من الملف</small></li>' for x in s["items"])
        + "</ol></section>" for i, s in enumerate(D["sections"]))
    toc = "".join(f'<a class="chip" href="#b{i}">{E(s["name"])} <small>{len(s["items"])}</small></a>' for i, s in enumerate(D["sections"]))
    cr, crld = crumbs([("الرئيسية", "/"), ("المبادئ المصرفية والتمويلية", None)])
    body = f"""{cr}<h1>{E(D["title"])}</h1>
<p class="lead">المدونة الرسمية التي أصدرتها {E(D["issuer"])} عام {E(D["year"])}هـ، وفيها مبادئ مستخلصة من قرارات اللجان من عام 1408هـ إلى مطلع عام 1443هـ، مع أرقام القرارات. اختر الموضوع لفتح موضعه في الملف الرسمي.</p>
<form class="libbar" role="search" action="/search"><input name="q" type="search" placeholder="ابحث داخل نص المدونة، مثال: خطاب الضمان" aria-label="بحث داخل المدونة"><button class="btn" type="submit">بحث</button></form>
<div class="chips">{toc}</div>
{secs}
<p class="note">المصدر: <a href="{E(D["source"])}" rel="noopener" target="_blank">إصدارات {E(D["issuer"])}</a>. ملف المدونة كبير (نحو 100 ميغابايت) وقد يتأخر فتحه. هذه الصفحة فهرس للموضوعات فقط، والعبرة بالملف الرسمي. صدرت المدونة عام {E(D["year"])}هـ، فيُراجع ما استجد بعدها من أنظمة وتعليمات قبل الاستناد إلى المبدأ.</p>"""
    write("/bfc-codex/", page("/bfc-codex/", D["title"], body,
                              "فهرس موضوعات مدونة المبادئ القضائية في المنازعات المصرفية والتمويلية، بروابط مواضعها في الملف الرسمي للجان المنازعات المصرفية والتمويلية.",
                              jsonld=[crld]))


AHKAM_PDF = "https://www.moj.gov.sa/ar-sa/ministry/versions/Documents/backupFiles3/AhkamGroup_{}/{}.pdf#page={}"


def build_docs():
    """وثائق الجهات الحكومية: صفحة لكل وثيقة بنصها أو بصور صفحاتها الأصلية، وفهرس بالتصفية (content/agency-docs، tools/agency_docs.py)."""
    D = AD.everything()
    if not D:
        return
    yr = lambda d: (d.get("h") or d.get("pub") or "")[:4] or (str(int((int(d["g"][:4]) - 622) * 1.0307 + int(d["g"][5:7]) / 12)) if d.get("g") else "") if not d.get("gp") else yr({"g": d["gp"]})
    day = lambda d: _hkey(d.get("h") or d.get("pub") or "") or yr(d)
    D.sort(key=lambda x: (day(x[1]), x[1]["t"]), reverse=True)
    pg = lambda n: "نص إلكتروني" if not n else "صفحة واحدة" if n == 1 else "صفحتان" if n == 2 else f"{n} صفحات" if n < 11 else f"{n} صفحة"

    def meta(k, d):
        return " · ".join(filter(None, [d["kind"], AD.AGENCIES[k][0], f"رقم {d['no']}" if d.get("no") else "", hdate(d["h"]) if d.get("h") else ("نُشر في موقعها " + hdate(d["pub"])) if d.get("pub") else d["g"].replace("-", "/") + "م" if d.get("g") else f"نُشر في موقعها {d['gp'].replace('-', '/')}م" if d.get("gp") else ""]))
    idx, same, groups = [], collections.Counter(d["t"][:90] for _, d in D), collections.defaultdict(list)
    rel_at = {(d["t"], d.get("no", "")): f"/docs/{k}/{d['id']}" for k, d in D if k == "ncar"}
    law_at, flat = collections.defaultdict(list), lambda t: re.sub(r"\W", "", re.sub("[أإآ]", "ا", re.sub(r"\s*(لعام|عام)?\s*1[34]\d\dهـ", "", t))).replace("ة", "ه").replace("ى", "ي")
    for L_ in (x_["meta"] for x_ in LX.by_slug.values()) if LX else []:
        law_at[flat(L_["titleAr"])].append(L_)

    def rel_url(t_, no_):
        """صفحة الوثيقة المرتبطة عندنا: من وثائق المركز، أو من المكتبة إن طابق العنوان ورقم الأداة وسنتها (فلا تُربط نسخة ملغاة بنص خلفها)."""
        if (t_, no_) in rel_at:
            return rel_at[t_, no_]
        y_, n_ = re.search(r"1[34]\d\d", t_), re.search(r"\d+", no_)
        for L_ in law_at.get(flat(t_), []) if y_ and n_ else []:
            nums = re.findall(r"\d+", str(L_.get("boeDecree") or ""))
            if nums and nums[0] == n_[0] and y_[0] in nums:
                return "/saudi-laws/" + enc(L_["slug"])
    for n, (k, d) in enumerate(D):
        groups[k, d["kind"], tuple(d.get("sec", []))].append(n)
    for n, (k, d) in enumerate(D):
        path, (iss, home) = f"/docs/{k}/{d['id']}", AD.AGENCIES[k]
        idx.append({"i": iss, "t": d["t"], "k": d["kind"], "n": d.get("no", ""), "y": yr(d), "x": d.get("sec", []), "u": path, "m": meta(k, d)})
        F = d["files"]
        rows = [("نوع الوثيقة", E(d["kind"])), ("نُشرت في" if k in ("uqn", "boe", "ncar") else "الجهة المصدرة", E(iss)), ("صدرت عن", E(d.get("iss", ""))), ("أداة الإصدار", E(d.get("by", ""))), ("الأطراف", E(d.get("with", ""))), ("رقم الوثيقة", E(d.get("no", ""))), ("تاريخ الوثيقة", hdate(d.get("h", "")) or (d["g"].replace("-", "/") + "م" if d.get("g") else "")),
                ("تاريخ النشر في الجريدة" if d["id"].startswith("uqn-") else "تاريخ النشر في موقع الجهة", hdate(d.get("pub", "")) or (d["gp"].replace("-", "/") + "م" if d.get("gp") else "")), ("النشر في أم القرى", f"العدد {E(d['uq'][0])} في {d['uq'][1].replace('-', '/')}م" if d.get("uq") else ""), ("الموضوع", E("، ".join(d.get("sec", [])))), ("الحالة", E(d["st"]) + " <small>(كما تعلنها الجهة)</small>" if d.get("st") else "غير محدد <small>(لا تبيّن الجهة في موقعها سريان الوثيقة، فتحقق منه قبل الاستناد إليها)</small>"),
                ("الملف الرسمي", "<br>".join(f'<a href="{E(f["url"])}" rel="noopener" target="_blank">{E(f["name"] if len(F) > 1 else "فتح الملف في موقع الجهة")}</a> {"" if f.get("lnk") and not f["n"] else f'<small>({pg(f["n"])})</small>'}' for f in F))]
        parts = []
        for i, f in enumerate(F):
            h = f"<h2>{E(f['name'])}</h2>" if len(F) > 1 else ""
            if f.get("text"):
                t = ""
                for row, g_ in groupby(f["text"], key=lambda p: p.startswith("|")):  # "|" صف جدول، و"## " عنوان
                    if row:
                        t += '<table>' + "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in p[1:].split("|")) + "</tr>" for p in g_) + "</table>"
                    else:
                        t += "".join(f"<h3>{E(p[3:])}</h3>" if p.startswith("## ") else f"<p{' dir=ltr' if len(re.findall('[A-Za-z]', p)) > len(p) / 2 else ''}>{E(p)}</p>" for p in g_)
                if RLM and i == 0 and RLM.own(d["t"]):
                    t = RLM.anchors(t)
                parts.append(h + f'<div class="obody hkm">{LX.link(t, None) if LX else t}</div>')
            elif f.get("img"):
                parts.append(h + '<div class="dpgs">' + "".join(
                    f'<a href="/docs/img/{k}/{d["id"]}-{i}-{j}.webp" target="_blank"><img src="/docs/img/{k}/{d["id"]}-{i}-{j}.webp" width="1100" height="{hh}" loading="{"eager" if j == 1 and i == 0 else "lazy"}" decoding="async" alt="{E(clip(d["t"], 110))}، الصفحة {j} من {f["n"]}"></a>' for j, hh in enumerate(f["img"], 1)) + "</div>")
            elif f.get("str"):  # شرائط: كل بضع صفحات في صورة واحدة
                parts.append(h + '<div class="dpgs">' + "".join(
                    f'<a href="/docs/img/{k}/{d["id"]}-{i}-{j}.webp" target="_blank"><img src="/docs/img/{k}/{d["id"]}-{i}-{j}.webp" width="{w_}" height="{hh}" loading="{"eager" if j == 1 and i == 0 else "lazy"}" decoding="async" alt="{E(clip(d["t"], 110))}{f"، الجزء {j} من {len(f['str'])}" if len(f["str"]) > 1 else ""}"></a>' for j, (w_, hh) in enumerate(f["str"], 1)) + "</div>")
            elif f.get("lnk"):
                parts.append(h + f'<p class="note">يُقرأ أصل الوثيقة{f" ({pg(f['n'])})" if f["n"] else ""} من <a href="{E(f["url"])}" rel="noopener" target="_blank">صفحتها في موقع الجهة</a>.{" والبحث في الموقع يشمل نصها." if f.get("ocr") else ""}</p>')
            elif f.get("en"):
                parts.append(h + f'<p class="note">تنشر الجهة هذه الوثيقة باللغة الإنجليزية ({pg(f["n"])})، وتُقرأ من <a href="{E(f["url"])}" rel="noopener" target="_blank">موقع الجهة</a>.</p>')
            else:
                parts.append(h + f'<p class="note">ملف هذه الوثيقة كبير ({pg(f["n"])})، ويُقرأ من <a href="{E(f["url"])}" rel="noopener" target="_blank">موقع الجهة</a>. والبحث في الموقع يشمل نصه.</p>')
        if d.get("rel"):  # علاقات الوثيقة وسريانها كما يعلنها المركز
            parts.append('<h2>وثائق مرتبطة بها</h2><ul class="mref">' + "".join(
                (lambda x_, u_: f'<li><a href="{u_}">{x_}</a></li>' if u_ else f"<li>{x_}</li>")(E(t_) + (f" <small>(رقم {E(no_)}{'، ' + E(st_.replace('الوثيقة ', '')) if st_ else ''})</small>" if no_ else f" <small>({E(st_.replace('الوثيقة ', ''))})</small>" if st_ else ""), rel_url(t_, no_)) for t_, no_, st_ in d["rel"]) + "</ul>")
        scan = any(f.get("img") or f.get("str") for f in F)
        g = groups[k, d["kind"], tuple(d.get("sec", []))]
        at = g.index(n)
        near = "".join(f'<li><a href="/docs/{k}/{D[m][1]["id"]}">{E(D[m][1]["t"])}</a></li>' for m in sorted(g, key=lambda m: abs(g.index(m) - at))[1:6]) if len(g) > 1 else ""
        cr, crld = crumbs([("الرئيسية", "/"), ("وثائق الجهات الحكومية", "/docs/"), (iss, None)])
        ld = {"@context": "https://schema.org", "@type": "DigitalDocument", "name": d["t"], "inLanguage": "ar", "url": SITE + path, "isBasedOn": F[0]["url"], "creator": {"@type": "GovernmentOrganization", "name": iss, "url": home}}
        body = f"""{cr}<article class="order"><h1>{E(d["t"])}</h1>
{f'<p class="lead">{E(d["about"])}</p>' if d.get("about") else ""}
{f'<p class="note"><b>هذه الوثيقة غير سارية</b> كما تعلنها الجهة، وتُعرض للرجوع إليها فيما كان خاضعًا لها.</p>' if d.get("st", "").startswith("غير سارية") else ""}
<table class="otab">{"".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows if b)}</table>
{"".join(parts)}
{rl_box(("N", d["id"]))}
{f'<h2>وثائق من النوع نفسه</h2><ul class="mref">{near}</ul>' if near else ""}
<p class="note"><b>المصدر:</b> <a href="{E(d.get("page") or F[0]["url"])}" rel="noopener" target="_blank">{E(iss)}</a>. {"الصفحات المعروضة صور الوثيقة الأصلية كما نشرتها الجهة. " if scan else ""}{E(d["src"]) + " " if d.get("src") else "النص مستخرج آليًا من الملف الرسمي وقُسمت فقراته للقراءة، وقد يختلف ترتيب الجداول ومواضع بعض الأرقام والأقواس فيه عن الأصل. " if any(f.get("text") for f in F) else ""}والعبرة بالملف الرسمي، وقد تكون الوثيقة عُدّلت أو أُلغيت بعد نشرها. والموقع غير تابع لأي جهة حكومية.</p>
<p><a href="/contact" rel="nofollow">أبلغ عن خطأ في هذه الوثيقة أو اطلب إزالتها</a> · <a href="/docs/">كل وثائق الجهات الحكومية ←</a></p></article>"""
        tl = d["t"][:90]
        if same[tl] > 1:
            tl = f"{d['kind']} {('رقم ' + d['no']) if d.get('no') else d['id']}: {tl}"
        write(path, page(path, tl, body, clip(f"{meta(k, d)}: {d.get('about') or d['t']}"), jsonld=[ld, crld], og_type="article"), CHECKED_DOCS)
    for k in {k for k, _ in D}:
        if (AD.IMG / k).exists():
            shutil.copytree(AD.IMG / k, OUT / "docs" / "img" / k)
    (OUT / "docs").mkdir(parents=True, exist_ok=True)
    (OUT / "docs" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    C = collections.Counter
    opt = lambda xs: "".join(f'<option value="{E(x)}">{E(x)} ({n})</option>' for x, n in xs)
    chips = f'<button type="button" class="chip on" data-t="" aria-pressed="true">الكل ({len(D):,})</button>' + "".join(
        f'<button type="button" class="chip" data-t="{E(c)}" aria-pressed="false">{E(c)} ({n:,})</button>' for c, n in C(x["i"] for x in idx).most_common())
    cr, crld = crumbs([("الرئيسية", "/"), ("وثائق الجهات الحكومية", None)])
    names = "، ".join(AD.AGENCIES[k][0] for k, _ in C(k for k, _ in D).most_common())
    body = f"""{cr}<h1>وثائق الجهات الحكومية</h1>
<p class="lead">{len(D):,} وثيقة من اللوائح والقواعد والتعاميم والقرارات والأدلة كما نشرتها الجهات في مواقعها: {E(names)}. تُقرأ في الموقع بنصها، أو بصور صفحاتها الأصلية إن كان ملفها مصوَّرًا، أو من أصلها في موقع الجهة، ومع كل منها رابط ملفها الرسمي.</p>
<form class="libbar" role="search" action="/search"><input name="q" type="search" placeholder="ابحث داخل نصوص الوثائق، مثال: نقل خدمات العامل" aria-label="بحث داخل نصوص الوثائق"><button class="btn" type="submit">بحث في النصوص</button></form>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="الجهة">{chips}</div>
<div class="orow">
<label>بحث في العنوان<input id="dq" type="search" placeholder="مثال: التوطين"></label>
<label>النوع<select id="dk"><option value="">كل الأنواع</option>{opt(C(x["k"] for x in idx).most_common())}</select></label>
<label>الموضوع<select id="dx"><option value="">كل الموضوعات</option>{opt(sorted(C(y for x in idx for y in x["x"]).items()))}</select></label>
<label>رقم الوثيقة<input id="dn"></label>
<label>السنة (هجري)<select id="dy"><option value="">كل السنوات</option>{"".join(f'<option value="{y}">{y}هـ</option>' for y in sorted({x["y"] for x in idx} - {""}, reverse=True))}</select></label>
</div><p id="dc" class="meta" aria-live="polite"></p></div>
<ol id="dl" class="olist">{"".join(f'<li><a href="{x["u"]}"><b>{E(x["t"])}</b></a><span class="om">{E(x["m"])}</span></li>' for x in idx[:40])}</ol>
<p><button type="button" id="dm" class="btn" hidden>عرض المزيد</button></p>
<p class="note">المصدر في كل وثيقة موقع الجهة التي أصدرتها، والموقع غير تابع لأي منها. وما لا تبيّن الجهة سريانه مكتوب في صفحته «غير محدد». والتاريخ المسبوق بعبارة «نُشر في موقعها» هو تاريخ النشر لا تاريخ الصدور. ولطلب إزالة وثيقة أو تصحيحها <a href="/contact" rel="nofollow">راسلنا</a>.</p>
<script src="/static/docs.js?v={VER}" defer></script>"""
    write("/docs/", page("/docs/", "وثائق الجهات الحكومية: لوائح وقواعد وتعاميم وأدلة", body,
                         f"{len(D):,} وثيقة من اللوائح والقواعد والتعاميم والقرارات والأدلة كما نشرتها الجهات الحكومية السعودية، مع بحث في نصوصها ورابط الملف الرسمي لكل منها.", jsonld=[crld]))


def build_circulars():
    """فهرس التعاميم: الرقم والعنوان والتاريخ والحالة والرابط الرسمي دون النص (content/circulars.json، tools/circulars_index.py)، ومعها التعاميم المنشورة بنصها في /orders/."""
    f = ROOT / "content" / "circulars.json"
    if not f.exists():
        return
    J = json.loads(f.read_text(encoding="utf-8"))
    idx = []
    own = AD.covered()  # ما نُشر بنصه أو بصور صفحاته في /docs/
    for d in J["items"]:
        sama = d["iss"] != "وزارة العدل"
        t = d["t"] or f"تعميم في موضوع: {'، '.join(d['sec'])}"
        m = " · ".join(filter(None, [d["iss"], f"رقم {d['no']}" if d["no"] else "", ("نُشر في موقعها " if d.get("pub") else "") + hdate(d["h"]), "/".join(str(int(x)) for x in reversed(d["g"].split("-"))) + "م" if d["g"] else "",
                                     "التاريخان غير متطابقين في المصدر" if d.get("dq") else "", "، ".join(d["sec"]) if sama else ""]))
        idx.append({"i": d["iss"], "t": t, "n": d["no"], "y": d["h"][:4], "s": d["st"], "x": d["sec"], "u": own.get(d["id"]) or d.get("url", ""), "m": m, "h": d["h"]})
    for o in sorted((ROOT / "content" / "orders").glob("*.json")):
        d = json.loads(o.read_text(encoding="utf-8"))
        if d["type"] == "تعميم":
            p = re.findall(r"\d+", d["docDate"] or "")
            h = _hkey("-".join(p if len(p[0]) == 4 else p[::-1])) if len(p) == 3 else _hkey(d["hijri"])
            idx.append({"i": d["issuer"] or "جهات أخرى", "t": d["title"], "n": d["number"], "y": h[:4], "s": "", "x": d["topics"], "u": f"/orders/{d['uid']}", "h": h,
                        "m": " · ".join(filter(None, [d["issuer"], f"رقم {d['number']}" if d["number"] else "", hdate(h), "بنصه الكامل من جريدة أم القرى"]))})
    idx.sort(key=lambda x: x["h"], reverse=True)
    for x in idx:
        del x["h"]
    (OUT / "circulars").mkdir(parents=True, exist_ok=True)
    (OUT / "circulars" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    opt = lambda xs: "".join(f'<option value="{E(x)}">{E(x)} ({n})</option>' for x, n in xs)
    chips = f'<button type="button" class="chip on" data-t="" aria-pressed="true">الكل ({len(idx):,})</button>' + "".join(
        f'<button type="button" class="chip" data-t="{E(c)}" aria-pressed="false">{E(c)} ({n:,})</button>' for c, n in collections.Counter(x["i"] for x in idx).most_common())
    sts = collections.Counter(x["s"] for x in idx if x["s"]).most_common()
    secs = sorted(collections.Counter(y for x in idx for y in x["x"]).items())
    years = sorted({x["y"] for x in idx} - {""}, reverse=True)

    def li(x):
        b = f"<b>{E(x['t'])}</b>"
        if x["u"]:
            b = f'<a href="{E(x["u"])}"' + ('' if x["u"].startswith("/") else ' rel="noopener" target="_blank"') + f">{b}</a>"
        s = f' <span class="pst {"open" if x["s"] == "نافذ" else "closed"}">{E(x["s"])}</span>' if x["s"] else ""
        return f'<li>{b}<span class="om">{E(x["m"])}{s}</span></li>'
    y, mo, dd = map(int, J["checked"].split("-"))
    cr, crld = crumbs([("الرئيسية", "/"), ("فهرس التعاميم", None)])
    body = f"""{cr}<h1>فهرس التعاميم</h1>
<p class="lead">{len(idx):,} تعميمًا، من البنك المركزي السعودي ووزارة العدل وهيئة السوق المالية، ومعها القرارات العامة لوزارة الموارد البشرية، برقم كل تعميم وتاريخه وموضوعه وحالته حيث تعلنها الجهة. ويفتح عنوان تعميم وزارة العدل نصه هنا، وعنوان تعميم هيئة السوق المالية والقرار الوزاري نصه أو صور صفحاته متى نُقل، ويفتح عنوان تعميم البنك المركزي نصه في موقعه.</p>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="الجهة">{chips}</div>
<div class="orow">
<label>بحث في العنوان والموضوع<input id="cq" type="search" placeholder="مثال: الحجز"></label>
<label>رقم التعميم<input id="cn" placeholder="مثال: 13/ت/8928"></label>
<label>الحالة<select id="cs"><option value="">الكل</option>{opt(sts)}</select></label>
<label>النطاق أو الموضوع<select id="cx"><option value="">الكل</option>{opt(secs)}</select></label>
<label>السنة (هجري)<select id="cy"><option value="">كل السنوات</option>{"".join(f'<option value="{v}">{v}هـ</option>' for v in years)}</select></label>
</div><p id="cc" class="meta" aria-live="polite"></p></div>
<ol id="cl" class="olist">{"".join(map(li, idx[:40]))}</ol>
<p><button type="button" id="cm" class="btn" hidden>عرض المزيد</button></p>
<p class="note">المصدر: دليل القواعد في موقع <a href="https://rulebook.sama.gov.sa/ar" rel="noopener" target="_blank">البنك المركزي السعودي</a>، وبوابة التعاميم في وزارة العدل، و<a href="https://www.hrsd.gov.sa/knowledge-centre/decisions-and-regulations/ministerial-decisions" rel="noopener" target="_blank">القرارات العامة</a> في موقع وزارة الموارد البشرية (بتاريخ نشرها في الموقع لا بتاريخ صدورها)، وصفحة <a href="https://cma.gov.sa/RulesRegulations/circulars/Pages/default.aspx" rel="noopener" target="_blank">التعاميم</a> في موقع هيئة السوق المالية (وهي لا تبيّن تاريخ التعميم ولا سريانه، فيُراجعان في نصه)، وجريدة أم القرى. ونصوص ما نُقل منها في <a href="/docs/">وثائق الجهات الحكومية</a>. آخر مراجعة للفهرس {dd} {AR_MONTHS[mo - 1]} {y}م، والحالة كما أعلنها البنك المركزي في ذلك اليوم. وتعاميم وزارة العدل في بوابتها أرشيف لا يبيّن السريان، فلا يُحتج بأي منها قبل التحقق من بقائه. ولم تُدرج القرارات الفردية التي تسمّي منشأة صرافة بعينها.</p>
<script src="/static/circulars.js?v={VER}" defer></script>"""
    write("/circulars/", page("/circulars/", "فهرس تعاميم البنك المركزي ووزارة العدل وهيئة السوق المالية", body,
                              f"فهرس {len(idx):,} تعميمًا من البنك المركزي السعودي ووزارة العدل وهيئة السوق المالية وجهات أخرى، بالرقم والتاريخ والموضوع والحالة، مع رابط النص الرسمي حيث يتاح.",
                              jsonld=[crld]))


def load_gz(name):
    return [d for f in sorted((ROOT / "content" / name).glob("*.json.gz")) for d in json.loads(gzip.decompress(f.read_bytes()))]


def ahkam_title(d):
    ks = d.get("kw") or [d.get("topic") or f"حكم في دعوى {d['cls']}"]
    t = ks[0]
    for k in ks[1:]:
        if len(t) + len(k) > 95:
            break
        t += "، " + k
    return clip(t, 130).rstrip(".")


RL, RLP, RLM = {}, {}, None  # الوثيقة ← الأحكام التي ذكرتها، وصفحة الحكم ← ما ذكره (tools/rulaws.py، تُملأ في main)
RLI = {}  # الوثيقة ← رقم ملفها في /citing/c/


def rl_title(k):
    e = RLM.index().docs[k]
    return RLM.nice(e["t"])


def rl_box(k, i=0):
    """الأحكام التي ذكرت وثيقة ليست من أنظمة المكتبة (صفحات /docs/ncar/ و/orders/)."""
    x = RL.get(k)
    if not x or not (n := RLM.total(x)):
        return ""
    rows, seen = [], set()
    for r in [r for v in x["a"].values() for r in v] + x["g"]:
        if r[0] not in seen:
            seen.add(r[0])
            rows.append(r)
    rows.sort(key=lambda r: r[3], reverse=True)
    more = f'<p><a class="pmore" href="/citing/?d={quote(str(k[1]))}">كل الأحكام ({n:,}) موزعة على المواد ←</a></p>' if n > 5 else ""
    return (f'<h2>أحكام قضائية ذكرت هذه الوثيقة <small>({n:,})</small></h2><ol class="olist">'
            + "".join(f'<li><a href="{r[0]}"><b>{E(r[1])}</b></a><span class="om">{E(r[2])}</span></li>' for r in rows[:5]) + "</ol>" + more)


def rl_section(sec, key):
    """قسم «الأنظمة التي ذكرها الحكم» في صفحة الحكم (/ahkam/ و/crsd/)."""
    p = RLP.get((sec, key))
    if not p or not (p["c"] or p["o"]):
        return ""
    li = "".join(f'<li><a href="{enc("/saudi-laws/" + s)}#a{n}">المادة ({n}) من {E(rl_title(("L", s)))}</a></li>' for s, n in p["c"]) + RLM.others_html(p["o"], E)
    return f'<h2 id="mawad">الأنظمة والمواد المذكورة {"في القرار" if sec == "crsd" else "في الحكم"}</h2><ul class="plist">{li}</ul><p class="note">الربط آلي من نص الحكم. ولا يُربط رقم المادة إلا بالنظام الذي ثبت أن الحكم ذكره بعينه، وما كان نصًا سابقًا يُسمى بأداته.</p>'


def rl_panel(slug, n):
    """أحكام الديوان واللجان ومجموعات الوزارة التي ذكرت المادة: (العدد، المحتوى)."""
    v = RL.get(("L", slug), {}).get("a", {}).get(n)
    if not v:
        return None
    # ما فيه عبارة الحكم نفسها قبل ما اقتصر على سرد السند، ثم الأحدث
    top = sorted(v, key=lambda r: len(r[4]) < 120)[:3]
    lst = "".join(f'<li class="pc"><div class="prh"><a href="{r[0]}"><b>{E(clip(r[1], 150))}</b></a><br><small>{E(r[2])}</small></div>' + (f"<blockquote>«{E(r[4])}»</blockquote>" if r[4] else "") + "</li>" for r in top)
    more = f'<a class="pmore" href="/citing/?d={quote(slug)}&amp;art={n}">كل الأحكام ({len(v):,}) ←</a>' if len(v) > 3 else ""
    return len(v), f'<ul class="plist">{lst}</ul>{more}<p class="note">الربط آلي من نص الحكم، ولا يُغني المقتطف عن قراءة الحكم كاملًا.</p>'


def rl_lawbox(slug):
    x = RL.get(("L", slug))
    if not x:
        return ""
    n, p = RLM.total(x), len({r[0] for r in x["p"]})
    if not n + p:
        return ""
    t = f"ذكره {n:,} من أحكام ديوان المظالم وقرارات لجان الأوراق المالية ومجموعات أحكام وزارة العدل" if n else ""
    q = f"وثمة {p:,} حكمًا ذكر نصًا سابقًا عليه أو لم يتبين أي نسخة طبّق، فلم يُربط بمواده" if p else ""
    return f'<p class="note rlb">⚖ {"، ".join(filter(None, [t, q]))}. <a href="/citing/?d={quote(slug)}">تصفح هذه الأحكام بحسب المادة ←</a></p>'


def build_citing(hukm):
    """/citing/: الأحكام بحسب النظام والمادة، من كل الأقسام. البيانات في /citing/c/<رقم>.json."""
    hc = collections.defaultdict(collections.Counter)  # أعداد أحكام المحاكم لكل مادة
    for r in hukm:
        for c in r["c"]:
            hc[c[0]][c[1]] += 1
    keys = {k for k, x in RL.items() if x["a"] or x["g"] or x["p"]} | {("L", s) for s in hc if ("L", s) in RLM.index().docs}
    cnt = {k: (RLM.total(RL[k]) if k in RL else 0) for k in keys}
    keys = sorted(keys, key=lambda k: (k[0] != "L", rl_title(k), str(k[1])))
    d = OUT / "citing" / "c"
    d.mkdir(parents=True, exist_ok=True)
    opts = []
    for i, k in enumerate(keys):
        RLI[k] = i
        x = RL.get(k, {"a": {}, "g": [], "p": []})
        uq = {r[0]: r for v in [*x["a"].values(), x["g"], x["p"]] for r in v}
        rows = [[r[0], clip(r[1], 170), r[2]] for r in sorted(uq.values(), key=lambda r: r[3], reverse=True)]  # الأحدث أولًا
        at = {r[0]: j for j, r in enumerate(rows)}
        ix = lambda r: at[r[0]]
        o = {"t": rl_title(k), "u": RLM.url(RLM.index().docs[k]), "a": {n: [ix(r) for r in v] for n, v in sorted(x["a"].items())}, "g": list(dict.fromkeys(ix(r) for r in x["g"])), "p": list(dict.fromkeys(ix(r) for r in x["p"])), "r": rows}
        if k[0] == "L" and k[1] in hc:
            o["h"] = dict(sorted(hc[k[1]].items()))
        (d / f"{i}.json").write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        n = cnt[k] + sum(hc[k[1]].values()) if k[0] == "L" else cnt[k]
        opts.append((k, i, n))
    grp = lambda f: "".join(f'<option value="{i}" data-s="{E(str(k[1]))}">{E(clip(rl_title(k), 110))}</option>' for k, i, n in opts if f(k))
    top = sorted(opts, key=lambda x: -x[2])[:24]
    lst = "".join(f'<li><a href="/citing/?d={quote(str(k[1]))}"><b>{E(rl_title(k))}</b></a></li>' for k, i, n in top)
    npg = {s: sum(1 for (z, _), p in RLP.items() if z == s and (p["c"] or p["o"])) for s in ("bog", "ahkam", "crsd")}
    nh = sum(1 for r in hukm if r["c"] or r.get("ot"))
    cr, crld = crumbs([("الرئيسية", "/"), ("الأحكام بحسب النظام والمادة", None)])
    tot = sum(npg.values()) + nh
    body = f"""{cr}<h1>الأحكام بحسب النظام والمادة</h1>
<p class="lead">اختر النظام أو اللائحة ورقم المادة لترى الأحكام والقرارات التي ذكرتها في كل أقسام الموقع: {tot:,} حكمًا وقرارًا مربوطة بـ{len(keys):,} وثيقة نظامية.</p>
<div class="ofilt" role="search"><div class="orow">
<label>النظام أو اللائحة<select id="cd"><option value="">اختر</option><optgroup label="أنظمة ولوائح في المكتبة">{grp(lambda k: k[0] == "L")}</optgroup><optgroup label="وثائق سابقة وقرارات أخرى">{grp(lambda k: k[0] != "L")}</optgroup></select></label>
<label>المادة<select id="ca" disabled><option value="">كل المواد</option></select></label>
</div><p id="cc" class="note" aria-live="polite"></p></div>
<ol id="cx" class="olist">{lst}</ol>
<p><button type="button" id="cm" class="btn" hidden>عرض المزيد</button></p>
<p class="note">الربط آلي من نص الحكم. لا يُربط الحكم برقم مادة إلا إذا ثبت أنه ذكر النظام نفسه المنشور هنا: بأداة إصداره، أو باسمه بعد استقرار العمل به. وما ذكر نصًا سابقًا يظهر في خيار مستقل بلا رقم مادة، لاختلاف الترقيم. والأقسام: <a href="/bog-ahkam/">أحكام ديوان المظالم</a>، و<a href="/hukm/">أحكام المحاكم</a>، و<a href="/ahkam/">مجموعات 1434 و1435هـ</a>، و<a href="/crsd/">قرارات لجان الأوراق المالية</a>.</p>
<script src="/static/citing.js?v={VER}" defer></script>"""
    write("/citing/", page("/citing/", "الأحكام القضائية بحسب النظام والمادة", body, f"{tot:,} حكمًا وقرارًا قضائيًا مربوطة بالأنظمة واللوائح ومواد كل منها: ديوان المظالم والمحاكم ولجان الأوراق المالية.", jsonld=[crld]), TODAY)
    print(f"citing: {len(keys)} وثيقة، صفحات مربوطة {npg}، والمحاكم {nh}")


def build_ahkam():
    """مجموعة الأحكام القضائية لوزارة العدل (1434هـ و1435هـ): صفحة لكل حكم بنصه الكامل، وفهرس بالتصفية (content/moj-ahkam، tools/moj_ahkam.py)."""
    files = sorted((ROOT / "content" / "moj-ahkam").glob("*.json.gz"))
    if not files:
        return
    D = [d for f in files for d in json.loads(gzip.decompress(f.read_bytes()))]
    D.sort(key=lambda d: (d.get("apd") or d.get("date") or "", d["id"]), reverse=True)
    CH = "2026-12-23"  # تاريخ النقل من الملفات الرسمية ومطابقتها

    # الأحكام المشابهة: أكثرها اشتراكًا في الكلمات الدالة النادرة ضمن نوع القضية نفسه
    norm = lambda x: re.sub("[أإآ]", "ا", re.sub("[\u064B-\u0652\u0640]", "", x)).replace("ة", "ه").replace("ى", "ي")
    words = {d["id"]: {w for w in re.findall(r"[ء-ي]{3,}", norm(" ".join(d.get("kw", []) + [d.get("topic", "")])))} for d in D}
    inv = collections.defaultdict(list)
    for i, d in enumerate(D):
        for w in words[d["id"]]:
            inv[w].append(i)

    def similar(i):
        sc = collections.Counter()
        for w in words[D[i]["id"]]:
            if len(inv[w]) < 250:
                for j in inv[w]:
                    if j != i and D[j]["cls"] == D[i]["cls"]:
                        sc[j] += 1 / len(inv[w]) ** .5
        return [D[j] for j, x in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:5] if x > .25]
    T = {d["id"]: ahkam_title(d) for d in D}
    idx = []
    for i, d in enumerate(D):
        path, y = f"/ahkam/{d['id']}", d["v"][:4]
        src = AHKAM_PDF.format(y, d["v"][5:], d["p"])
        hd = lambda h: hdate(h) if len(h) > 4 else h + "هـ"
        idx.append({"i": d["id"], "t": T[d["id"]], "c": d["cls"], "o": d.get("court", ""), "p": d.get("topic", ""), "n": d.get("no", ""),
                    "a": d.get("ap", ""), "d": d.get("apd") or d.get("date", ""), "k": " ".join(d.get("kw", []))})
        ap = " ".join(filter(None, [d.get("apc"), ("رقم " + d["ap"]) if d.get("ap") else "", ("وتاريخ " + hd(d["apd"])) if d.get("apd") else ""]))
        rows = [("مآل الحكم", "مصدَّق من محكمة الاستئناف" if d.get("ok") else ""), ("قرار الاستئناف", ap), ("المحكمة", d.get("court")),
                ("رقم القضية", (d.get("no") or "") + ((" (سنة " if len(d["date"]) == 4 else " (") + hd(d["date"]) + ")" if d.get("no") and d.get("date") and y == "1435" else "")),
                ("رقم الصك", (d.get("deed") or "") + (" وتاريخ " + hd(d["date"]) if d.get("deed") and d.get("date") else "")), ("نوع القضية", d["cls"] + " (تصنيف الموقع)"), ("الموضوع في المجموعة", d.get("topic"))]
        meta = "".join(f"<tr><th>{E(k)}</th><td>{E(v)}</td></tr>" for k, v in rows if v)
        kw = "".join(f'<a class="chip" href="/search?q={quote(k)}">{E(k)}</a>' for k in d.get("kw", []) if len(k) < 60)
        basis = "".join(f"<li>{E(b)}</li>" for b in d.get("basis", []))
        sim = "".join(f'<li><a href="/ahkam/{x["id"]}">{E(T[x["id"]])}</a><span class="om">{E(x.get("court") or "حكم قضائي")}</span></li>' for x in similar(i))
        cr, crld = crumbs([("الرئيسية", "/"), ("الأحكام القضائية", "/ahkam/"), (d["cls"], None)])
        cut = '<p class="note">يبدأ نص هذا الحكم في الملف الرسمي من هذا الموضع، وما قبله غير وارد فيه.</p>' if d.get("cut") else ""
        body = f"""{cr}<article class="order"><h1>{E(T[d["id"]])}</h1>
<p class="lead">حكم قضائي {E("من " + d["court"] if d.get("court") else "منشور")} بنصه الكامل، من مجموعة الأحكام القضائية لعام {y}هـ.</p><div class="dmeta"><span class="dm-k">{E(d["cls"])}</span>{f'<span>القضية {E(d["no"])}</span>' if d.get("no") else ""}{f'<span>{E(d["court"])}</span>' if d.get("court") else ""}{'<span class="dm-ok">مصدَّق من الاستئناف</span>' if d.get("ok") else ""}</div>
<table class="otab">{meta}</table>
{'<h2>الكلمات الدالة</h2><div class="chips">' + kw + '</div>' if kw else ''}
{'<h2>السند الشرعي أو النظامي</h2><ul>' + basis + '</ul>' if basis else ''}
<h2>نص الحكم</h2>
{cut}<div class="obody hkm">{"".join(f"<p>{E(p)}</p>" for p in d["text"])}</div>
{rl_section("ahkam", d["id"])}
{'<h2>أحكام مشابهة</h2><ol class="olist">' + sim + '</ol>' if sim else ''}
<p class="note"><b>المصدر:</b> <a href="{E(src)}" rel="noopener" target="_blank">مجموعة الأحكام القضائية لعام {y}هـ، المجلد {d["v"][5:]}، الصفحة {d["p"]} من الملف</a>، وزارة العدل. آخر تحقق: {ardate(CH)}. النص مستخرج آليًا من الملف الرسمي وقُسمت فقراته للقراءة، وأسماء الأطراف محجوبة، والعبرة بالأصل. وأرقام المواد المذكورة هي أرقامها في الأنظمة النافذة وقت نظر الدعوى، وقد صدر نظاما المرافعات الشرعية (م/1) والإجراءات الجزائية (م/2) في 22/1/1435هـ، فقد لا تطابق أرقامها اليوم.</p>
<p><a href="/contact" rel="nofollow">أبلغ عن خطأ في هذا الحكم أو اطلب حجب بيان فيه</a> · <a href="/ahkam/">كل الأحكام القضائية ←</a></p></article>"""
        desc = f"حكم قضائي {'من ' + d['court'] if d.get('court') else ''}{' في القضية رقم ' + d['no'] if d.get('no') else ''} بنصه الكامل: {T[d['id']]}."
        write(path, page(path, T[d["id"]][:90], body, re.sub(r"\s+", " ", desc), jsonld=[crld], og_type="article"), CH)
    (OUT / "ahkam").mkdir(parents=True, exist_ok=True)
    (OUT / "ahkam" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cc = collections.Counter(d["cls"] for d in D)
    chips = f'<button type="button" class="chip on" data-t="" aria-pressed="true">الكل ({len(D):,})</button>' + "".join(
        f'<button type="button" class="chip" data-t="{E(c)}" aria-pressed="false">{E(c)} ({n:,})</button>' for c, n in cc.most_common())
    opt = lambda xs: "".join(f'<option value="{E(x)}">{E(x)} ({n})</option>' for x, n in xs)
    courts = sorted(collections.Counter(d["court"] for d in D if d.get("court")).items(), key=lambda x: (-x[1], x[0]))
    tops = sorted(collections.Counter(d["topic"] for d in D if d.get("topic")).items())
    years = sorted({(d.get("apd") or d.get("date") or "")[:4] for d in D} - {""}, reverse=True)
    first = "".join(f'<li><a href="/ahkam/{d["id"]}"><b>{E(T[d["id"]])}</b></a><span class="om">{E(" · ".join(filter(None, [d["cls"], d.get("court")])))}</span></li>' for d in D[:40])
    cr, crld = crumbs([("الرئيسية", "/"), ("الأحكام القضائية", None)])
    body = f"""{cr}<h1>الأحكام القضائية بنصوصها الكاملة</h1>
<p class="lead">{len(D):,} حكمًا جزائيًا وحقوقيًا وإنهائيًا وفي الأحوال الشخصية، بوقائعها وأسبابها ومنطوقها وما انتهت إليه محكمة الاستئناف، من مجموعتي الأحكام القضائية لعامي 1434هـ و1435هـ الصادرتين عن وزارة العدل.</p>
<form class="libbar" role="search" action="/search"><input name="q" type="search" placeholder="ابحث داخل نصوص الأحكام، مثال: ضمان عيوب البناء" aria-label="بحث داخل نصوص الأحكام"><button class="btn" type="submit">بحث في النصوص</button></form>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="نوع القضية">{chips}</div>
<div class="orow">
<label>بحث في الموضوع والكلمات الدالة<input id="aq" type="search" placeholder="مثال: حضانة"></label>
<label>المحكمة<select id="ao"><option value="">كل المحاكم</option>{opt(courts)}</select></label>
<label>الموضوع (أحكام 1435هـ)<select id="ap"><option value="">كل الموضوعات</option>{opt(tops)}</select></label>
<label>رقم القضية أو القرار<input id="an" inputmode="numeric" placeholder="مثال: 34371132"></label>
<label>السنة (هجري)<select id="ay"><option value="">كل السنوات</option>{"".join(f'<option value="{y}">{y}هـ</option>' for y in years)}</select></label>
</div><p id="ac" class="meta" aria-live="polite"></p></div>
<ol id="al" class="olist">{first}</ol>
<p><button type="button" id="am" class="btn" hidden>عرض المزيد</button></p>
<p class="note">المصدر: <a href="https://www.moj.gov.sa/" rel="noopener" target="_blank">وزارة العدل</a>، مجموعة الأحكام القضائية لعام 1434هـ ولعام 1435هـ، ورابط الملف الرسمي وصفحته في كل حكم. أسماء الأطراف محجوبة. ونوع القضية تصنيف من الموقع لتيسير البحث. والأحكام للاطلاع، ولا يلزم حكم في دعوى قاضيًا في غيرها.</p>
<script src="/static/ahkam.js?v={VER}" defer></script>"""
    write("/ahkam/", page("/ahkam/", "الأحكام القضائية بنصوصها الكاملة", body,
                          "أحكام المحاكم السعودية الجزائية والحقوقية والأحوال الشخصية والإنهائية بنصوصها الكاملة من مجموعات وزارة العدل، مع تصفية بالنوع والمحكمة والموضوع والسنة.",
                          jsonld=[crld]))


def build_crsd():
    """قرارات لجان الفصل والاستئناف في منازعات الأوراق المالية: صفحة لكل قرار بنصه المنشور، وفهرس بالتصفية (content/crsd، tools/crsd.py)."""
    files = sorted((ROOT / "content" / "crsd").glob("*.json.gz"))
    if not files:
        return
    D = [d for f in files for d in json.loads(gzip.decompress(f.read_bytes()))]
    D.sort(key=lambda d: (d.get("ad") or d.get("dd") or "", d["k"], d["n"]), reverse=True)
    CH = "2026-12-24"  # تاريخ النقل من موقع الأمانة العامة للجان
    BODY = {"a": "لجنة الاستئناف", "r": "لجنة الفصل"}
    DIR = {"a": "AppealDecisions", "r": "ResolutionDecisions"}
    num = lambda d: (d.get("ap") if d["k"] == "a" else d.get("dec")) or str(d["n"])
    sub = lambda d: d.get("sub") or "منازعة في الأوراق المالية"
    ttl = lambda d: f"قرار {BODY[d['k']]} في منازعات الأوراق المالية رقم {num(d)}"
    day = lambda d: d.get("ad") or d.get("dd") or ""
    ids = {d["id"] for d in D}
    same, later = collections.defaultdict(list), {}
    for d in D:
        same[(d.get("type"), sub(d))].append(d)
        if d["k"] == "a" and d.get("dec"):
            later[d["dec"].split("/")[0]] = d["id"]
    li = lambda d: f'<li><a href="/crsd/{d["id"]}"><b>{E(sub(d))}</b></a><span class="om">{E(" · ".join(filter(None, [BODY[d["k"]] + " " + num(d), hdate(day(d)) if day(d) else "", d.get("type"), d.get("out")])))}</span></li>'
    idx = []
    for d in D:
        path = f"/crsd/{d['id']}"
        idx.append({"i": d["id"], "t": sub(d), "k": d["k"], "n": num(d), "c": d.get("case", ""), "e": d.get("dec", ""), "d": day(d), "y": d.get("type", ""), "o": d.get("out", "")})
        first = (d.get("dec") or "").split("/")[0]
        dec = E(d.get("dec", "")) + (f" بتاريخ {E(hdate(d['dd']))}" if d.get("dd") else "")
        if d["k"] == "a" and "r" + first in ids:
            dec = f'<a href="/crsd/r{first}">{dec}</a>'
        rows = [("رقم القضية لدى لجنة الفصل", E(d.get("case", ""))), ("قرار لجنة الفصل", dec),
                ("قرار لجنة الاستئناف", (E(d.get("ap", "")) + (f" بتاريخ {E(hdate(d['ad']))}" if d.get("ad") else "")) if d["k"] == "a" else (f'<a href="/crsd/{later[first]}">صدر فيه قرار من لجنة الاستئناف</a>' if first in later else "")),
                ("نتيجة الاستئناف", E(d.get("out", "")) if d["k"] == "a" else ""), ("سبب النهائية", E(d.get("fin", ""))), ("نوع الدعوى", E(d.get("type", ""))), ("التصنيف الموضوعي", E(d.get("sub", "")))]
        meta = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows if v)
        sim = [x for x in same[(d.get("type"), sub(d))] if x is not d]
        at = next((i for i, x in enumerate(sim) if day(x) <= day(d)), len(sim))
        sim = sim[max(0, at - 2):max(0, at - 2) + 5]
        txt = "".join(f"<h3>{E(p[3:])}</h3>" if p.startswith("## ") else f"<p>{E(p)}</p>" for p in d["text"])
        src = f"https://crsd.gov.sa/ar/OpenData/{DIR[d['k']]}/Documents/{d.get('f') or d['n']}.pdf"
        cr, crld = crumbs([("الرئيسية", "/"), ("قرارات لجان الأوراق المالية", "/crsd/"), (num(d), None)])
        body = f"""{cr}<article class="order"><h1>{E(ttl(d))}</h1>
<p class="lead">{E(sub(d))}: القرار بنصه كما نشرته الأمانة العامة للجان الفصل في منازعات الأوراق المالية.</p><div class="dmeta"><span class="dm-k">{E(d.get("type") or "أوراق مالية")}</span>{f'<span>{E(hdate(day(d)))}</span>' if day(d) else ""}{f'<span class="dm-ok">{E(d["out"])}</span>' if d.get("out") else ""}</div>
<table class="otab">{meta}</table>
<h2>نص القرار</h2>
<div class="obody hkm">{txt}</div>
{rl_section("crsd", d["id"])}
{'<h2>قرارات في الموضوع نفسه</h2><ol class="olist">' + "".join(map(li, sim)) + '</ol>' if sim else ''}
<p class="note"><b>المصدر:</b> <a href="{src}" rel="noopener" target="_blank">ملف القرار</a> في قسم «البيانات المفتوحة» بموقع الأمانة العامة للجان الفصل في منازعات الأوراق المالية. تاريخ النقل: {ardate(CH)}. حذفت الأمانة العامة أسماء الأطراف وبعض التواريخ قبل النشر، والعلامة (--) من أصل الملف. استُخرج النص آليًا وقُسمت فقراته للقراءة، وحُجب ما بقي فيه من أرقام تدل على أشخاص، وتُقرأ الجداول من الأصل، والعبرة به. وأرقام المواد هي أرقامها في الأنظمة واللوائح السارية وقت نظر الدعوى.</p>
<p><a href="/contact" rel="nofollow">أبلغ عن خطأ في هذا القرار أو اطلب حجب بيان فيه</a> · <a href="/crsd/">كل قرارات لجان الأوراق المالية ←</a></p></article>"""
        desc = f"{ttl(d)}{' بتاريخ ' + hdate(day(d)) if day(d) else ''}، في دعوى {d.get('type') or ''} موضوعها: {sub(d)}. الوقائع والأسباب والمنطوق كما نُشرت."
        write(path, page(path, f"{ttl(d)}: {sub(d)}"[:110], body, re.sub(r"\s+", " ", desc), jsonld=[crld], og_type="article"), CH)
    (OUT / "crsd").mkdir(parents=True, exist_ok=True)
    (OUT / "crsd" / "index.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ck = collections.Counter(d["k"] for d in D)
    chips = f'<button type="button" class="chip on" data-t="" aria-pressed="true">الكل ({len(D):,})</button>' + "".join(
        f'<button type="button" class="chip" data-t="{k}" aria-pressed="false">{BODY[k]} ({ck[k]:,})</button>' for k in "ar" if ck[k])
    opt = lambda key: "".join(f'<option value="{E(x)}">{E(x)} ({n:,})</option>' for x, n in sorted(collections.Counter(d[key] for d in D if d.get(key)).items(), key=lambda x: (-x[1], x[0])))
    years = sorted({day(d)[:4] for d in D} - {""}, reverse=True)
    cr, crld = crumbs([("الرئيسية", "/"), ("قرارات لجان الأوراق المالية", None)])
    body = f"""{cr}<h1>قرارات لجان الفصل والاستئناف في منازعات الأوراق المالية</h1>
<p class="lead">{len(D):,} قرارًا بنصوصها المنشورة: {ck["a"]:,} من لجنة الاستئناف و{ck["r"]:,} قرارًا نهائيًا من لجنة الفصل، في الدعاوى المدنية والجزائية والإدارية الناشئة عن نظام السوق المالية ولوائحه، بوقائعها وأسبابها ومنطوقها.</p>
<form class="libbar" role="search" action="/search"><input name="q" type="search" placeholder="ابحث داخل نصوص القرارات، مثال: التلاعب في سعر السهم" aria-label="بحث داخل نصوص القرارات"><button class="btn" type="submit">بحث في النصوص</button></form>
<div class="ofilt" role="search">
<div class="ktabs" role="group" aria-label="اللجنة">{chips}</div>
<div class="orow">
<label>بحث في الموضوع<input id="rq" type="search" placeholder="مثال: صناديق الاستثمار"></label>
<label>الموضوع<select id="rs"><option value="">كل الموضوعات</option>{opt("sub")}</select></label>
<label>نوع الدعوى<select id="rt"><option value="">الكل</option>{opt("type")}</select></label>
<label>نتيجة الاستئناف<select id="ro"><option value="">الكل</option>{opt("out")}</select></label>
<label>رقم القرار أو القضية<input id="rn" placeholder="مثال: 4298"></label>
<label>السنة (هجري)<select id="ry"><option value="">كل السنوات</option>{"".join(f'<option value="{y}">{y}هـ</option>' for y in years)}</select></label>
</div><p id="rc" class="meta" aria-live="polite"></p></div>
<ol id="rl" class="olist">{"".join(map(li, D[:40]))}</ol>
<p><button type="button" id="rm" class="btn" hidden>عرض المزيد</button></p>
<p class="note">المصدر: <a href="https://crsd.gov.sa/ar/OpenData/AppealDecisions/Pages/default.aspx" rel="noopener" target="_blank">قرارات لجنة الاستئناف</a> و<a href="https://crsd.gov.sa/ar/OpenData/ResolutionDecisions/Pages/default.aspx" rel="noopener" target="_blank">قرارات لجنة الفصل</a> في قسم «البيانات المفتوحة» بموقع الأمانة العامة للجان الفصل في منازعات الأوراق المالية، ورابط الملف الرسمي في كل قرار. وهي نسخ مختزلة حذفت منها الأمانة العامة أسماء الأطراف. والتصنيف الموضوعي ونوع الدعوى من القرار نفسه. وهذا الموقع مستقل عن الأمانة العامة للجان.</p>
<script src="/static/crsd.js?v={VER}" defer></script>"""
    write("/crsd/", page("/crsd/", "قرارات لجان الفصل والاستئناف في منازعات الأوراق المالية", body,
                         f"{len(D):,} قرارًا من لجنتي الفصل والاستئناف في منازعات الأوراق المالية بنصوصها المنشورة، مع تصفية بالموضوع ونوع الدعوى والنتيجة والسنة.",
                         jsonld=[crld]))


def owner_stats(arts, cats, laws, precs):
    """بيانات لوحة المالك (/data/owner-stats.json): إحصاءات المحتوى العام فقط، ولا بيانات مستخدمين فيها."""
    def cnt(p):
        return sum(1 for _ in (OUT / p).rglob("*.html")) if (OUT / p).exists() else 0
    def jlen(f, key=None):
        try:
            d = json.loads((ROOT / f).read_text(encoding="utf-8"))
            d = d.get(key, d) if (key and isinstance(d, dict)) else d
            return len(d)
        except Exception:
            return 0
    rows = []
    for a in arts:
        ap = ROOT / "static/img/covers" / f"{a['slug']}.jpg"
        rows.append({"s": a["slug"], "t": a.get("title", ""), "d": a.get("date", ""), "c": a.get("category", ""),
                     "cn": cats.get(a.get("category"), {}).get("nameAr", a.get("category", "")),
                     "j": a.get("jurisdiction") or "sa", "cover": ap.exists(), "img": bool(a.get("image")),
                     "video": bool(a.get("video")), "laws": bool(a.get("laws")),
                     "w": len(re.findall(r"\S+", a.get("body", ""))), "desc": len(a.get("description", "")), "tl": len(a.get("title", ""))})
    np = sum(len(v) for d in precs.values() for v in d.values()) if isinstance(precs, dict) else 0
    nj = len({(j[0] or {}).get("no") for d in precs.values() for v in d.values() for j in v if isinstance(j, (list, tuple)) and isinstance(j[0], dict)}) if isinstance(precs, dict) else 0
    data = {"built": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "sha": os.environ.get("GITHUB_SHA", "")[:7], "run": os.environ.get("GITHUB_RUN_ID", ""),
            "pages": len(urls), "articles": rows,
            "laws": len(laws), "law_articles": sum(len(d["getArticles"]) for d in laws if isinstance(d.get("getArticles"), list)),
            "laws_recent": [{"s": d["meta"]["slug"], "t": law_title(d["meta"]["titleAr"]), "u": (d["meta"].get("updatedAt") or "")[:10]}
                            for d in sorted(laws, key=lambda d: d["meta"].get("updatedAt") or "", reverse=True)[:8]],
            "orders": sum(1 for _ in (ROOT / "content/orders").glob("*.json")),
            "projects": jlen("content/projects.json", "projects"), "bog": jlen("content/bog-principles.json", "items"),
            "prec_refs": np, "prec_rulings": nj, "madda": cnt("madda"),
            "auth": {k: _A.get(k) for k in ("gate", "free_articles", "facebook", "gate_tools")}}
    (OUT / "data").mkdir(exist_ok=True)
    (OUT / "data/owner-stats.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def office_app(path, title, scripts, body=""):
    """صفحة مستقلة لبرنامج المكتب أو صفحة العميل: بلا رأس الموقع ولا سكربت خارجي ولا إحصاءات، وبسياسة محتوى صارمة."""
    csp = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-src blob:; object-src blob:; media-src 'self'; font-src 'self'; manifest-src 'self'; worker-src 'self'; "
           "connect-src 'self' https://firestore.googleapis.com https://identitytoolkit.googleapis.com https://securetoken.googleapis.com; base-uri 'none'; form-action 'none'")
    cfg = {"name": OF["name"], "short": OF["short"], "hours": OF["trial_hours"], "seats": OF["trial_seats"], "terms": OF["ver"], "v": VER, "ai": bool(json.loads((ROOT / "content/assistant.json").read_text(encoding="utf-8")).get("offices"))}
    js = "".join(f'<script src="/static/{f}?v={VER}" defer></script>\n' for f in ["vendor/firebase/firebase-app-compat.js", "vendor/firebase/firebase-auth-compat.js", "vendor/firebase/firebase-firestore-compat.js", "office-core.js", "office-ui.js"] + scripts)
    f = OUT / f"{path.strip('/')}.html"
    f.write_text(f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#0A2350">
<meta name="al-fb" content="{E(json.dumps(AUTH_CFG))}">
<meta name="al-of" content="{E(json.dumps(cfg, ensure_ascii=False))}">
<link rel="icon" href="{_vimg('/static/img/favicon.png')}">
<link rel="apple-touch-icon" href="{_vimg('/static/img/apple-touch-icon.png')}">
<link rel="manifest" href="/office.webmanifest"><meta name="apple-mobile-web-app-title" content="{E(OF["short"])}">
<link rel="stylesheet" href="/static/office.css?v={VER}">
{js}</head>
<body>
<div id="app"><div class="au"><p>جارٍ التحميل…</p><noscript><p>تحتاج هذه الصفحة إلى تفعيل JavaScript.</p></noscript></div></div>
<div id="pr"></div>
</body>
</html>
""", encoding="utf-8")


def office_data(name, data):
    (OUT / "data").mkdir(exist_ok=True)
    (OUT / f"data/{name}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def office_help(n):
    """دليل استعمال البرنامج: content/office-help.md، كل عنوان ## قسم في الفهرس."""
    md = (ROOT / "content/office-help.md").read_text(encoding="utf-8").replace("{name}", OF["name"])
    heads = re.findall(r"^## (.+)$", md, flags=re.M)
    body = markdown.markdown(md, extensions=["tables"])
    for i, h in enumerate(heads, 1):
        body = body.replace(f"<h2>{h}</h2>", f'<h2 id="h{i}">{h}</h2>', 1)
    toc = "".join(f'<li><a href="#h{i}">{E(h)}</a></li>' for i, h in enumerate(heads, 1))
    write("/office-help", page("/office-help", f"دليل {OF['name']}", f'<h1>دليل {n}</h1><p class="lead">خطوة خطوة، من إنشاء مكتبك إلى تصدير بياناته.</p><p><a class="btn" href="/office" rel="nofollow">افتح البرنامج</a> <a class="btn ghost" href="/office?demo=1" rel="nofollow">جرّبه ببيانات افتراضية</a> <a class="btn ghost" href="/static/video/offices-w.mp4" data-tour="offices">شرح مصوّر</a></p><script src="/static/tour.js?v={VER}" defer></script><nav aria-label="أقسام الدليل"><ol>{toc}</ol></nav><section class="content">{body}</section>',
                               "دليل استعمال برنامج إدارة مكاتب المحاماة: إنشاء المكتب واستيراد القضايا وحساب المهل ونتائج الجلسات والقوالب والأتعاب والنسخ الاحتياطي."))


import office_page as _op  # noqa: E402
OP_CSS = f'<link rel="stylesheet" href="/static/office-page.css?v={VER}">'


def build_office():
    """برنامج إدارة مكاتب المحاماة: صفحة التعريف والشروط والبرنامج وصفحة العميل والتثبيت على الجوال."""
    n = E(OF["name"])

    def size(f):  # أبعاد WebP من ترويسته، دون مكتبة صور
        b = (ROOT / f"static/img/office/{f}.webp").read_bytes()[:30]
        if b[12:16] != b"VP8 ":
            raise SystemExit(f"static/img/office/{f}.webp: احفظ الصورة WebP مضغوطة دون شفافية")
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    body, ld = _op.build(OF, SV, SITE, VER, size)
    write("/law-office", page("/law-office", f"{OF['name']}: القضايا والجلسات والمهل والأتعاب", body, "برنامج لإدارة قضايا مكتب المحاماة وعملائه وجلساته ومهله وأتعابه وفروعه، مع صفحة لكل عميل وبيانات معمّاة لا يقرؤها غير المكتب. تجربة 24 ساعة.",
                              jsonld=ld, extra_head=OP_CSS))
    terms = "".join(f"<h2>{i}. {E(h)}</h2><p>{E(t)}</p>" for i, (h, t) in enumerate(OF["terms"], 1))
    write("/office-terms", page("/office-terms", f"شروط {OF['name']} ومعالجة البيانات", f'<h1>شروط {n} ومعالجة البيانات</h1>{terms}<p class="meta">إصدار النص: {OF["ver"]}</p>', "شروط استعمال برنامج إدارة مكاتب المحاماة واتفاق معالجة البيانات بين المكتب والمشغّل."))
    office_app("/office", OF["name"], ["deadline-core.js", "office-lib.js", "docx.js", "file-core.js", "office-pro.js", "office-files.js", "tour.js", "office.js"])
    office_data("tours", json.loads((ROOT / "content/tours.json").read_text(encoding="utf-8")))
    office_help(n)
    office_app("/client", "متابعة قضيتي", ["file-core.js", "client.js"])
    (OUT / "office.webmanifest").write_text(json.dumps({
        "id": "/office", "name": OF["name"], "short_name": OF["short"], "lang": "ar", "dir": "rtl", "start_url": "/office", "scope": "/", "display": "standalone",
        "background_color": "#0A2350", "theme_color": "#0A2350", "categories": ["business", "productivity"],
        "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/static/img/icon-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        "shortcuts": [{"name": t, "url": f"/office#{v}"} for t, v in (("المواعيد", "cal"), ("القضايا", "cases"), ("المهام", "tasks"))],
    }, ensure_ascii=False), encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
    shutil.copytree(ROOT / "admin", OUT / "admin")
    for f in ("CNAME", ".nojekyll"):
        if (ROOT / f).exists():
            shutil.copy(ROOT / f, OUT / f)

    cats_all = json.loads((ROOT / "content/categories.json").read_text(encoding="utf-8"))
    cats = {c["slug"]: c for c in cats_all if c.get("isActive") and c["slug"] not in ("civil", "criminal")}
    arts = sorted((read_md(f) for f in (ROOT / "content/articles").glob("*.md")), key=lambda a: (a["date"], a["slug"]), reverse=True)
    global TICKER
    TICKER = build_ticker(arts)
    laws = []
    for L in json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")):
        d = json.loads((ROOT / f"content/laws/{L['id']}.json").read_text(encoding="utf-8"))
        d["meta"] = L
        laws.append(d)
    laws.sort(key=lambda d: d["meta"].get("sortOrder") or 0)
    import importlib.util as _iu0
    _sp0 = _iu0.spec_from_file_location("precedents", ROOT / "tools/precedents.py"); PREC = _iu0.module_from_spec(_sp0); _sp0.loader.exec_module(PREC)
    _sph0 = _iu0.spec_from_file_location("hukm", ROOT / "tools/hukm.py"); HUKM = _iu0.module_from_spec(_sph0); _sph0.loader.exec_module(HUKM)
    global RL, RLP, RLM
    RLM = _iu0.module_from_spec(_iu0.spec_from_file_location("rulaws", ROOT / "tools/rulaws.py")); RLM.__spec__.loader.exec_module(RLM)
    _spb = _iu0.spec_from_file_location("bog_full", ROOT / "tools/bog_full.py"); BOGF = _iu0.module_from_spec(_spb); _spb.loader.exec_module(BOGF)
    RLP, RL = RLM.collect(BOGF, HUKM.M, [(d, ahkam_title(d)) for d in load_gz("moj-ahkam")], [(d, "قرار " + {"a": "لجنة الاستئناف", "r": "لجنة الفصل"}[d["k"]] + " رقم " + str((d.get("ap") if d["k"] == "a" else d.get("dec")) or d["n"]) + ": " + (d.get("sub") or "منازعة في الأوراق المالية")) for d in load_gz("crsd")], HUKM.load() or [])
    HUKM.RLP = RLP
    precs = HUKM.precs(PREC.load())  # {slug: {المادة: [(حكم, موضع الاستناد)]}}
    MADDA_KEYS = {"نظام_العمل_ولائحته_التنفيذية": "labor", "نظام_الأحوال_الشخصية": "personal-status", "نظام_المعاملات_المدنية": "civil-transactions", "نظام_الإفلاس_ولائحته_التنفيذية": "bankruptcy",
                  "نظام_الإثبات": "evidence", "نظام_المحاكم_التجارية": "commercial-courts", "نظام_الشركات": "companies", "نظام_المرافعات_الشرعية": "civil-procedure",
                  "نظام_المحاماة": "lawyers", "نظام_التحكيم": "arbitration"}  # يطابق MADDA أدناه
    lawmap, lawpage, lawnums, lawsrc = {}, {}, {}, {}
    for d in laws:
        nums = {int(x["articleNumber"]) for x in (d["getArticles"] if isinstance(d["getArticles"], list) else []) if str(x.get("articleNumber", "")).isdigit()}
        lawmap.setdefault(law_title(d["meta"]["titleAr"]), (d["meta"]["slug"], nums))
        lawpage[d["meta"]["slug"]] = (d["meta"]["slug"], law_title(d["meta"]["titleAr"]), len(nums))
        lawnums[d["meta"]["slug"]] = nums
        _m = d["meta"]
        _lbl = {"boe": "هيئة الخبراء بمجلس الوزراء", "uqn": "جريدة أم القرى", "ncar": "المركز الوطني للوثائق والمحفوظات",
                "moj": "البوابة القانونية لوزارة العدل", "mawani": "الهيئة العامة للموانئ", "tga": "الهيئة العامة للنقل", "pdf": _m.get("pdfPublisher") or "موقع الجهة المصدرة"}.get(_m.get("importedFrom"))
        if _lbl and _m.get("sourceUrl"):
            lawsrc[_m["slug"]] = (_m["sourceUrl"], _lbl)
    # ---------- الربط بين الوثائق: النظام الأم واللوائح، والإحالات إلى مواد وثائق أخرى ----------
    global LX
    _sp1 = _iu0.spec_from_file_location("lawlinks", ROOT / "tools/lawlinks.py"); _LLm = _iu0.module_from_spec(_sp1); _sp1.loader.exec_module(_LLm)
    LX = _LLm.Index(laws, PREC.ordinal)
    global LL
    LL = LLK.Links(ROOT, datetime.date.fromisoformat(TODAY))
    for i0, src0, q0 in LL.unreviewed():
        print(f"تنبيه: نص يلغي نظامًا في المكتبة ولم يُراجع في content/law-status.json: {i0} ← {src0}: {q0}")
    # مبادئ المحكمة الإدارية العليا ومدونات اللجان الزكوية والضريبية والجمركية ← الأنظمة ومواد (content/doc-links.json، tools/doc_links.py)
    law_docs, art_docs = {}, {}
    # ---------- شروح الأنظمة ومراجعها (content/commentary/{lawId}.json) ----------
    # لا يُنقل فيها نص من كتاب محمي: اسم المرجع وموضعه ورابطه وخلاصة بصياغة المنصة، والاقتباس الحرفي للنصوص الرسمية وحدها.
    # لا تظهر إلا إذا كان approved=true في الملف، أو في بناء المعاينة الخاصة (AL_PREVIEW=1).
    COMM = {}
    for _cf in sorted((ROOT / "content/commentary").glob("*.json")) if (ROOT / "content/commentary").exists() else []:
        _cd = json.loads(_cf.read_text(encoding="utf-8"))
        if _cd.get("approved") or os.environ.get("AL_PREVIEW") == "1":
            _cd["_src"] = {x["id"]: x for x in _cd.get("official", []) + _cd.get("books", [])}
            COMM[int(_cd["lawId"])] = _cd
    _dl = ROOT / "content/doc-links.json"
    if _dl.exists():
        DL = json.loads(_dl.read_text(encoding="utf-8"))
        _bog = json.loads((ROOT / "content/bog-principles.json").read_text(encoding="utf-8"))["items"]
        _gs = json.loads((ROOT / "content/gstc-codices.json").read_text(encoding="utf-8"))
        def _bref(i):
            b = _bog[i]
            return (f'<a href="{E("https://www.bog.gov.sa" + quote(b["pdf"]))}" rel="noopener" target="_blank">{E(b["title"])}</a>'
                    f' <small>مبدأ للمحكمة الإدارية العليا، مجموعة {E(b["yearLabel"])}</small>')
        def _gref(ci, pn=None):
            g = _gs["items"][ci]
            return (f'<a href="{E(_gs["base"] + quote(g["file"]))}{f"#page={pn}" if pn else ""}" rel="noopener" target="_blank">{E(g["title"])}</a>'
                    + (f' <small>صفحة {pn}</small>' if pn else ""))
        # ما سُحبت نصوصه (tools/withdraw.py) لا رابط له
        DL = {"bog": {i: v for i, v in DL.get("bog", {}).items() if int(i) < len(_bog)}, "gstc": {i: v for i, v in DL.get("gstc", {}).items() if int(i) < len(_gs["items"])}}
        for i, v in DL.get("bog", {}).items():
            i = int(i)
            for sl in v["laws"]:
                law_docs.setdefault(sl, []).append(("b", i, _bref(i)))
            for sl, n in v["arts"]:
                art_docs.setdefault((sl, n), []).append(_bref(i))
        for ci, v in DL.get("gstc", {}).items():
            ci = int(ci)
            for sl in v["laws"]:
                law_docs.setdefault(sl, []).append(("g", ci, _gref(ci)))
            pages = {}
            for sl, n, pn in v["arts"]:
                pages.setdefault((sl, n), []).append(pn)
            for k, pns in pages.items():
                art_docs.setdefault(k, []).append(_gref(ci, min(pns)) + (f' <small>وصفحات أخرى ({len(set(pns)) - 1})</small>' if len(set(pns)) > 1 else ""))
    inbound = {}  # (الوثيقة، المادة) ← {(الوثيقة المحيلة، مادتها)}
    for d in laws:
        s0 = d["meta"]["slug"]
        for x in (d["getArticles"] if isinstance(d["getArticles"], list) else []):
            if isinstance(x.get("articleNumber"), int) and not x.get("bis") and not x.get("dup"):
                for tgt, n in LX.refs(x.get("contentAr") or "", s0):
                    inbound.setdefault((tgt, n), set()).add((s0, x["articleNumber"]))

    # ---------- المقالات ----------
    for i, a in enumerate(arts):
        c = cats.get(a["category"], {})
        cr, crld = crumbs([("الرئيسية", "/"), ("الكبسولات", "/articles/"), (c.get("nameAr", ""), f"/categories/{a['category']}"), (a["title"], None)])
        eg = a.get("jurisdiction") == "eg"
        a_name, a_title = (EG_NAME, EG_TITLE) if eg else (AUTHOR_FULL, AUTHOR_TITLE)
        a_note = ("" if not eg else "يُعرض المقال وفق القانون المصري والمصادر الرسمية المصرية. ")
        cv = cover(a)
        img = pic(cv, f'class="cover" alt="{E(AUTHOR_FULL)}: {E(a["title"])}" width="1200" height="630" fetchpriority="high"') if cv else ""
        caps = (f'<figure class="capsule"><img src="{a["image"]}" alt="كبسولة مصورة: {E(a["title"])}" width="1080" height="1350" loading="lazy">'
                f'<figcaption>الكبسولة المصورة كما نُشرت على منصات «{BRAND}»</figcaption></figure>') if a.get("image") and cv != a.get("image") else ""
        if cv:
            images.setdefault(f"/articles/{a['slug']}", []).append((cv, f"{AUTHOR_FULL}: {a['title']}"))
        related = [x for x in arts if x["category"] == a["category"] and x["slug"] != a["slug"]][:3]
        related += [x for x in arts if x not in related and x["slug"] != a["slug"]][:3 - len(related)]
        lb = [lawpage[x.strip()] for x in a.get("laws", "").split(",") if x.strip() in lawpage]
        tool = '<a class="toolcta" href="/tools/end-of-service">احسب مكافأة نهاية الخدمة وكل مستحقاتك وفق نظام العمل ←</a>' if a["category"] == "labor-law" else ""
        if re.search(r"ميراث|مواريث|تركة|التركات|ورثة|الورثة", a["title"] + " " + a.get("description", "")) and a.get("jurisdiction", "sa") != "eg":
            tool += '<a class="toolcta" href="/tools/mawarith">احسب نصيب كل وارث وتقسيم التركة بحاسبة المواريث ←</a>'
        if a["category"] == "bankruptcy-law" or (re.search(r"إفلاس|الإفلاس|التسوية الوقائية|إعادة التنظيم المالي", a["title"] + " " + a.get("description", "")) and a.get("jurisdiction", "sa") != "eg"):
            tool += '<a class="toolcta" href="/bankruptcy/">دليل الإفلاس الشامل وأداة اختيار الإجراء المناسب ←</a>'

        rel = tool + (('<aside class="lawbox"><h2>النص الكامل في مكتبة الأنظمة</h2><ul>' + "".join(
            f'<li><a href="/saudi-laws/{enc(sl)}">{E(tt)}</a> <small>{nn} مادة</small>'
            + (f' <small>· المصدر الرسمي: <a href="{E(lawsrc[sl][0])}" rel="nofollow noopener" target="_blank">{E(lawsrc[sl][1])}</a></small>' if sl in lawsrc else "")
            + '</li>' for sl, tt, nn in lb) + '</ul></aside>') if lb else "") \
            + '<section class="related"><h2>اقرأ أيضًا</h2><div class="grid">' + "".join(card(x, cats) for x in related) + "</div></section>"
        content = inline_imgs(a, link_laws(md(a["body"]), lawmap)) if a.get("jurisdiction") != "eg" else inline_imgs(a, md(a["body"]))
        one = [x.strip() for x in a.get("laws", "").split(",") if x.strip() in lawnums]
        if len(one) == 1 and a.get("jurisdiction") != "eg":
            content = link_bare(content, one[0], lawnums[one[0]])
        content, vld = reel(a, content)
        heads = re.findall(r'<h[23] id="([^"]+)">(.*?)</h[23]>', content)
        toc = ('<details class="toc" open><summary>محتويات المقال</summary><ol>'
               + "".join(f'<li><a href="#{h}">{t}</a></li>' for h, t in heads) + "</ol></details>") if len(heads) >= 3 else ""
        url = SITE + "/articles/" + enc(a["slug"])
        nxt = arts[i - 1] if i > 0 else None
        prv = arts[i + 1] if i + 1 < len(arts) else None
        pn = '<nav class="pn">' + (f'<a class="prev" href="/articles/{enc(prv["slug"])}"><small>السابق</small>{E(prv["title"])}</a>' if prv else "<span></span>") \
             + (f'<a class="next" href="/articles/{enc(nxt["slug"])}"><small>التالي</small>{E(nxt["title"])}</a>' if nxt else "") + "</nav>"
        stoc = ('<nav class="stoc" aria-label="محتويات المقال"><b>في هذا المقال</b><ol>'
                + "".join(f'<li><a href="#{h}">{t}</a></li>' for h, t in heads) + "</ol></nav>") if len(heads) >= 3 else ""
        side = (f'<aside class="side">{stoc}<div class="sauth">'
                f'<b>{a_name}</b><span>{a_title}</span><a href="/about">عن المنصة والمحامي المشرف ←</a></div>'
                + (f'<a class="swa" href="{WHATSAPP}" rel="noopener" target="_blank">تواصل عبر واتساب</a>' if WHATSAPP else "") + '</aside>')
        body = f"""{cr}
<div class="read">
<article class="post">
<header class="ph-head"><a class="tag" href="/categories/{enc(a['category'])}">{E(c.get('nameAr', ''))}</a>
<h1>{E(a['title'])}</h1>
<p class="excerpt">{E(a['description'])}</p>
<p class="meta"><span>إعداد: <a href="/about" rel="author">{E(a_name)}</a></span><time datetime="{a['date']}">{ardate(a['date'])}</time><span>آخر مراجعة: {ardate(a.get('updated') or a['date'])}</span><span>قراءة {rtime(a['body'])}</span></p></header>
{img}
{toc}
<div class="content">{content}</div>{YT_JS if vld else ""}
{caps}
<p class="note">{a_note}{DISCLAIMER}</p>
{share(url, a['title'])}
{FOLLOW}
<aside class="author"><a href="/about"><img class="emb-img" src="{EMBLEM}" alt="{BRAND}" width="56" height="56" loading="lazy"></a><div><strong><a href="/about" rel="author">{a_name}</a></strong><span>{a_title if eg else f"{a_title} · بإشراف {LAWYER}"}</span>
<p>{a_note}«{BRAND}»: شرح قانوني مختصر بذكر النص ورقم المادة والمصدر الرسمي.</p></div></aside>
{"" if eg else CONTACT_HTML}
</article>
{side}
</div>
{pn}
{rel}"""
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["description"],
              "inLanguage": "ar", "datePublished": a["date"], "dateModified": a["date"],
              "author": {"@type": "Organization", "name": NAME, "url": SITE + "/about"},
              "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + LOGO}},
              "mainEntityOfPage": SITE + "/articles/" + enc(a["slug"]),
              **({"image": [SITE + cover(a)]} if cover(a) else {})}
        faq = re.findall(r"\*\*([^*\n]+؟)\*\*\n([^\n]+)", a["body"])
        blocks = [ld, crld]
        if vld:
            blocks.append(vld)
        if faq:
            blocks.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq]})
        path = f"/articles/{a['slug']}"
        head = (f'<meta property="article:published_time" content="{a["date"]}">\n'
                f'<meta property="article:section" content="{E(c.get("nameAr", ""))}">\n')
        write(path, page(path, a["title"], body, a["description"] or DESC, cover(a), blocks, "article", extra_head=head), a["date"])

    cr, crld = crumbs([("الرئيسية", "/"), ("كبسولات قانونية", None)])
    write("/articles/", page("/articles/", "كبسولات قانونية: مقالات مختصرة في الأنظمة السعودية",
                             f'{cr}<h1>كبسولات قانونية</h1><p class="lead">حقك في النظام السعودي بكلام مختصر وواضح، ومعه المادة والمصدر الرسمي.</p><div class="grid">'
                             + "".join(card(a, cats) for a in arts) + "</div>",
                             "مقالات قانونية مختصرة ومبسطة في الأنظمة السعودية: العقود، نظام العمل، الإيجار، التعويض، مع ذكر المادة والمصدر الرسمي.",
                             jsonld=[crld]), arts[0]["date"] if arts else None)

    # ---------- التصنيفات ----------
    clist = ""
    for slug, c in cats.items():
        items = [a for a in arts if a["category"] == slug]
        if not items:
            continue
        cr, crld = crumbs([("الرئيسية", "/"), ("التصنيفات", "/categories/"), (c["nameAr"], None)])
        thin = len(items) < MIN_CAT  # تصنيف ضعيف: يبقى للتصفح لكن لا يُفهرس ولا يدخل خريطة الموقع حتى يكتمل
        html = page(f"/categories/{slug}", c["nameAr"],
                    f'{cr}<h1>{E(c["nameAr"])}</h1><p class="lead">{E(c.get("descriptionAr") or "")}</p><div class="grid">'
                    + "".join(card(a, cats) for a in items) + "</div>",
                    f'{c["nameAr"]}: {c.get("descriptionAr") or ""}', jsonld=[crld], index=not thin)
        if thin:
            f = OUT / f"categories/{slug}.html"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(html, encoding="utf-8")
        else:
            write(f"/categories/{slug}", html)
        clist += f'<a class="card cat-c" href="/categories/{slug}"><h3>{E(c["nameAr"])}</h3><p>{E(c.get("descriptionAr") or "")}</p><span class="tag">{len(items)} مقال</span></a>'
    cr, crld = crumbs([("الرئيسية", "/"), ("التصنيفات", None)])
    write("/categories/", page("/categories/", "التصنيفات", f'{cr}<h1>التصنيفات</h1><div class="grid">{clist}</div>',
                               "تصنيفات المقالات القانونية: القانون المدني، نظام العمل، القانون الجنائي.", jsonld=[crld]))

    # ---------- الأنظمة ----------
    # بيانات المتابعة في «حسابي» (static/desk.js): بصمة نص كل وثيقة، وقائمة المجالات والموضوعات
    law_fps = {d["meta"]["slug"]: law_fp(d) for d in laws}
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data/law-fp.json").write_text(json.dumps(law_fps, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    lcard_list, lfold = [], {}
    for d in laws:
        L = d["meta"]
        title = law_title(L["titleAr"])
        arts_l = d["getArticles"] if isinstance(d["getArticles"], list) else []
        secs = {s["id"]: s for s in (d["getSections"] if isinstance(d["getSections"], list) else [])}
        chs = {c["id"]: c for c in (d["getChapters"] if isinstance(d["getChapters"], list) else [])}
        info = [f"<li><b>{lab}:</b> {E(str(L[k]))}</li>" for k, lab in
                (("decreeNumber", "المرسوم الملكي"), ("hijriDecreeDate", "التاريخ"), ("issuingAuthority", "جهة الإصدار"), ("uqnDate", "النشر في جريدة أم القرى")) if L.get(k)]
        src = f'<p><a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">النص الرسمي</a></p>' if L.get("sourceUrl") else ""
        info.append(en_row(L))
        par_slug = LX.parent.get(L["slug"])
        if par_slug:
            info.append(f'<li><b>النظام الأم:</b> <a href="/saudi-laws/{enc(par_slug)}">{E(LX.by_slug[par_slug]["title"])}</a></li>')
        xext = _XR_EXT_REG if par_slug else _XR_EXT
        kids = sorted(LX.children.get(L["slug"], ()), key=lambda s: LX.by_slug[s]["title"])
        regs_box = ('<details class="regs" open><summary>اللوائح والقواعد المرتبطة بهذا النظام (' + str(len(kids)) + ')</summary><ul>'
                    + "".join(f'<li><a href="/saudi-laws/{enc(s)}">{E(LX.by_slug[s]["title"])}</a></li>' for s in kids) + '</ul></details>') if kids else ""
        cd_law = COMM.get(int(L["id"])) if str(L.get("id", "")).isdigit() else None
        if cd_law:
            regs_box += comm_law_box(cd_law)
        regs_box += rl_lawbox(L["slug"])
        ld_items = law_docs.get(L["slug"], [])
        if ld_items:
            ld_items = sorted(ld_items, key=lambda r: (r[0] != "b", -r[1] if r[0] == "b" else r[1]))
            regs_box += ('<details class="regs docs"><summary>مبادئ قضائية وقرارات لجان ذات صلة (' + str(len(ld_items)) + ')</summary>'
                         '<p class="note">مبادئ المحكمة الإدارية العليا التي استند «مستند الحكم» فيها إلى هذا النظام، ومدونات اللجان الزكوية والضريبية والجمركية المتصلة به، بروابط ملفاتها الرسمية. '
                         'وما أمكن التحقق من رقم مادته يظهر أيضًا تحت المادة نفسها.</p><ul>'
                         + "".join(f"<li>{h}</li>" for _, _, h in ld_items) + '</ul></details>')
        toc, out, cur_s, cur_c = [], [], None, None
        last = 1  # مستوى آخر عنوان هيكلي، ليبقى ترتيب العناوين متسلسلًا
        cons = {id(x): consolidate(x, L["id"]) for x in arts_l} if L.get("importedFrom") == "boe" or any(x.get("amendAr") for x in arts_l) else {}
        boe = L.get("importedFrom") == "boe"  # وإلا فالتعديلات من قرارات منشورة في المصدر الرسمي (tools/uqn_amend.py)
        nmerged = sum(1 for c in cons.values() if c["state"] in ("merged", "repealed"))
        nunmerged = sum(1 for c in cons.values() if c["state"] == "unmerged" or c.get("pend"))
        nlater = sum(1 for x in arts_l if x.get("amendLater") and not (cons[id(x)].get("pend") or cons[id(x)]["state"] == "info"))
        valid = {} if L.get("seqNumbers") else {x["articleNumber"]: f'a{x["articleNumber"]}' for x in arts_l
                 if isinstance(x.get("articleNumber"), int) and not x.get("bis") and not x.get("dup")}  # seqNumbers: أرقام تسلسلية لا أرقام مواد، فلا إحالات آلية
        xr_out, xr_in = {}, {}
        for x in arts_l:
            n0 = x.get("articleNumber")
            if not isinstance(n0, int) or x.get("bis") or x.get("dup"):
                continue
            c0 = cons.get(id(x)) or {}
            txt = c0.get("cur") if c0.get("state") == "merged" else x.get("contentAr")
            tg = xref(para(txt), valid, n0, PREC.ordinal, xext)[1]
            xr_out[n0] = tg
            for t0 in tg:
                xr_in.setdefault(t0, set()).add(n0)
        snip = {x["articleNumber"]: ((cons.get(id(x)) or {}).get("cur") or x.get("contentAr") or "").strip().replace("\n", " ") for x in arts_l if x["articleNumber"] in valid}
        for ai, x in enumerate(arts_l):
            if x.get("sectionId") != cur_s and x.get("sectionId") in secs:
                cur_s = x["sectionId"]
                st = secs[cur_s].get("titleAr") or secs[cur_s].get("nameAr") or ""
                out.append(f'<h2 id="s{cur_s}">{E(st)}</h2>')
                last = 2
                toc.append(f'<li><a href="#s{cur_s}">{E(st)}</a></li>')
            if x.get("chapterId") != cur_c and x.get("chapterId") in chs:
                cur_c = x["chapterId"]
                cl = 3 if cur_s else 2
                out.append(f'<h{cl} class="chap">{E(chs[cur_c].get("titleAr") or chs[cur_c].get("nameAr") or "")}</h{cl}>')
                last = cl
            n = x["articleNumber"]
            t = f' – {E(x["articleTitleAr"])}' if x.get("articleTitleAr") else ""
            plain = n in valid and not x.get("bis") and not x.get("dup")
            X = (lambda h: LX.link(xref(h, valid, n, PREC.ordinal, xext)[0], L["slug"])) if plain else (lambda h: LX.link(h, L["slug"]))
            panels = []  # (المفتاح، العنوان، العدد، المحتوى)
            notes = ""
            cs = cons.get(id(x)) or {"state": "orig"}
            orig_html = X(para(x["contentAr"].split("\nتعديلات المادة")[0])) if (x.get("contentAr") or "").strip() else "<i>لا يورد موقع هيئة الخبراء نصًا لهذه المادة، وانظر الحاشية أدناه.</i>"
            badge = ""
            if cs["state"] in ("merged", "repealed"):
                hist = "".join(f'<div class="notes amend">{para(ev[1])}</div>' for ev in cs["events"])
                added = all(ev[2] == "add" for ev in cs["events"])
                badge = ' <span class="abadge">' + ("أُعيدت صياغتها" if cs.get("gone") else "ملغاة" if cs["state"] == "repealed" else "مضافة" if added else "معدّلة") + "</span>"
                cur_html = f'<i>{E(cs["gone"])}، وانظر التعديلات السابقة أدناه.</i>' if cs.get("gone") else "<i>أُلغيت هذه المادة، وانظر التعديلات السابقة أدناه.</i>" if cs["state"] == "repealed" else X(para(cs["cur"]))
                body_html = f'<p class="v-cur">{cur_html}</p><p class="v-org">{orig_html}</p>'
                panels.append(("hist", "نص الإضافة" if added else "التعديلات السابقة", len(cs["events"]),
                               ("" if added else f'<p class="h-orig"><b>النص الأصلي قبل التعديل:</b><br>{orig_html}</p>') + hist))
                notes += amend_source(cs, x.get("amendLaterSrc"))
                if cs.get("info"):
                    notes += '<p class="note">في حواشي هذه المادة حكم لا يغيّر نصها (كتفسير أو مادة مستقلة مضافة)، تجده في «التعديلات السابقة» أدناه.</p>'
                if cs.get("pend"):
                    notes += ('<div class="notes amend"><b>تعديل لم يُدمج في النص أعلاه</b><small> (لم يتيسر دمجه بيقين؛ فاقرأ المادة مع تعديلها كما نُشر رسميًا):</small><br>'
                              + para(cs["pend"]) + "</div>")
            elif cs["state"] == "info":
                body_html = f"<p>{orig_html}</p>"
                notes += '<div class="notes amend"><b>' + ("حاشية هيئة الخبراء على المادة" if boe and x.get("amendAr") else "حكم متصل بالمادة من قرار لاحق") + '</b><small> (لا تغيّر نص المادة أعلاه):</small><br>' + para(notes_of(x)) + "</div>" + (amend_source({}, x.get("amendLaterSrc")) if x.get("amendLater") else "")
            else:
                body_html = rich(x["blocks"], X) if x.get("blocks") else f"<p>{orig_html}</p>"
                if notes_of(x):
                    badge = ' <span class="abadge">معدّلة</span>'
                    why = ("لم تنشر الهيئة نص التعديل في هذا الموضع" if (cs.get("why") or "").startswith("الحاشية تذكر") else "لم يتيسر دمجه بيقين")
                    notes += (f'<div class="notes amend"><b>تعديل لم يُدمج في النص أعلاه</b><small> ({why}؛ فاقرأ المادة مع تعديلها كما ' + ("أوردته هيئة الخبراء" if boe and not x.get("amendLater") else "نُشر رسميًا") + '):</small><br>'
                              + para(notes_of(x)) + "</div>" + (amend_source({}, x["amendLaterSrc"]) if x.get("amendLater") else ""))
            pitems = precs.get(L["slug"], {}).get(n) if isinstance(n, int) else None
            mk = MADDA_KEYS.get(L["slug"])
            if pitems:
                more = f'/madda/{mk}/{n}#prec' if mk else f'/hukm/?l={quote(L["slug"])}&amp;art={n}' if any(i.get("k") for i, _ in pitems) else None
                lst = "".join(PREC.li(it, c) for it, c in pitems[:3])
                more_a = f'<a class="pmore" href="{more}">كل الأحكام ({len(pitems):,}){" في صفحة المادة" if mk else " التي ذكرت هذه المادة"} ←</a>' if more and len(pitems) > 3 else ""
                panels.append(("prec", "أحكام قضائية", len(pitems), f'<ul class="plist">{lst}</ul>{more_a}{PREC.NOTE}'))
            if plain:
                rel = sorted(xr_out.get(n, set()) | xr_in.get(n, set()))
                if rel:
                    def _r(m):
                        k = "تحيل إليها هذه المادة" if m in xr_out.get(n, ()) else "تحيل إلى هذه المادة"
                        sn = snip.get(m, ""); sn = sn[:110] + "…" if len(sn) > 110 else sn
                        return f'<li><a href="#a{m}">المادة ({m})</a> <small>{k}</small><span>{E(sn)}</span></li>'
                    panels.append(("rel", "مواد مرتبطة", len(rel), '<ul class="rlist">' + "".join(_r(m) for m in rel) + "</ul>"))
            rp = rl_panel(L["slug"], n) if plain else None
            if rp:
                panels.append(("ruls", "أحكام الديوان واللجان", *rp))
            dref = art_docs.get((L["slug"], n)) if plain else None
            if dref:
                panels.append(("docs", "مبادئ وقرارات", len(dref), '<ul class="rlist">' + "".join(f"<li>{h}</li>" for h in dref[:30]) + "</ul>"
                               + '<p class="note">روابط إلى الملفات الرسمية لديوان المظالم والأمانة العامة للجان الزكوية والضريبية والجمركية.</p>'))
            ext_in = sorted(inbound.get((L["slug"], n), ())) if plain else []
            if ext_in:
                ext_in.sort(key=lambda r: (LX.parent.get(r[0]) != L["slug"], LX.by_slug[r[0]]["title"], r[1]))  # لوائح النظام أولًا
                panels.append(("ext", "تحيل إليها مواد في وثائق أخرى", len(ext_in), '<ul class="rlist">' + "".join(
                    f'<li><a href="/saudi-laws/{enc(s)}#a{m}">المادة ({m})</a> <small>من {E(LX.by_slug[s]["title"])}</small></li>' for s, m in ext_in[:40])
                    + (f'<li><small>و{len(ext_in) - 40} مادة أخرى.</small></li>' if len(ext_in) > 40 else "") + "</ul>"))
            if cd_law and isinstance(n, int):
                _cp = comm_art_panel(cd_law, f"{n} مكرر" if x.get("bis") else str(n)) if not x.get("dup") else None
                if _cp:
                    panels.append(("comm", "الشروح والمراجع", _cp[0], _cp[1]))
            if x.get("notesAr"):
                panels.append(("note", "حاشية", 0, f'<div class="notes">{para(x["notesAr"])}</div>'))
            hl = last + 1
            aid, alab = (f"a{n}m", f"المادة ({n} {E(x['bis'])})") if x.get("bis") else ((f"a{n}x", f"المادة ({n})") if x.get("dup") else (f"a{n}", f"المادة ({n})"))
            if x.get("label"):
                alab = E(x["label"])
            chips = []
            if x.get("sectionId") in secs:
                chips.append(secs[x["sectionId"]].get("titleAr") or secs[x["sectionId"]].get("nameAr") or "")
            if x.get("chapterId") in chs:
                chips.append(chs[x["chapterId"]].get("titleAr") or chs[x["chapterId"]].get("nameAr") or "")
            chips_html = ('<div class="achips">' + "".join(f"<span>{E(c)}</span>" for c in chips if c) + "</div>") if any(chips) else ""
            mlink = f' data-madda="/madda/{mk}/{n}"' if (mk and plain) else ""
            rel_html = ""
            if panels:
                rel_html = '<div class="arel">' + "".join(
                    f'<section class="ap" data-k="{k}"><h{min(hl + 1, 6)} class="apt">{lab}{f" <span>{c}</span>" if c else ""}</h{min(hl + 1, 6)}><div class="apb">{h}</div></section>'
                    for k, lab, c, h in panels) + "</div>"
            gcls = " gated" if (AUTH_GATE == "full" or (AUTH_GATE == "partial" and ai >= AUTH_FREE)) else ""
            ast = astat(cs, bool(x.get("dup")))
            out.append(f'<section class="law-art{gcls}" id="{aid}"{mlink}><div class="ahd">{chips_html}<h{hl} class="ah"><a href="#{aid}">{alab}</a>{t}{badge}</h{hl}></div>{ast}'
                       f'<div class="abody">{body_html}</div>{notes}{rel_html}</section>')
        L2, consol_banner = L, ""
        if nmerged or nunmerged:
            L2 = dict(L, textStatus=dict(L.get("textStatus") or {}, text=(
                f"النص المعروض صيغة موحدة غير رسمية: دُمجت فيه التعديلات والإلغاءات {('التي أوردتها الهيئة في حواشيها' + ('، وما وقفنا عليه منشورًا رسميًا ولم تورده' if nlater else '')) if boe else 'المنشورة رسميًا بعد صدوره، التي وقفنا عليها'} ({nmerged} مادة)"
                + (f"، وبقي ما لم يمكن دمجه بيقين ظاهرًا تحت مادته ({nunmerged} مادة)" if nunmerged else "") + ". والعبرة بالنص المنشور في الجريدة الرسمية."), **(dict(url=L.get("sourceUrl"), urlTitle="النص في هيئة الخبراء") if boe else dict(url=None))))
            if nmerged:
                consol_banner = ('<div class="consol"><p><b>النص المحدَّث (صيغة موحدة غير رسمية).</b> تُعرض كل مادة بآخر صيغة لها بعد تعديلاتها، '
                                 'وتحت المادة المعدلة زر لنصها الأصلي وتعديلاتها السابقة بتواريخها وأدواتها. وما لم يمكن دمجه بيقين يبقى ظاهرًا تحت مادته مع بيان ذلك. '
                                 'والمرجع النص المنشور في الجريدة الرسمية.</p>'
                                 '<button type="button" class="vtog" aria-pressed="false">عرض النص الأصلي قبل التعديلات</button></div>')
        path = f"/saudi-laws/{L['slug']}"
        cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", "/saudi-laws/"), (title, None)])
        desc = L.get("seoDescription") or L.get("descriptionAr") or f"نص {title} مرتبًا بالأبواب والمواد."
        lcta = {"نظام_العمل_ولائحته_التنفيذية": '<a class="toolcta" href="/tools/end-of-service">حاسبة نهاية الخدمة: احسب مكافأتك وكل مستحقاتك وفق هذا النظام ←</a>',
                "نظام_العمل": '<a class="toolcta" href="/tools/end-of-service">حاسبة نهاية الخدمة: احسب مكافأتك وكل مستحقاتك وفق هذا النظام ←</a>',
                "نظام_الأحوال_الشخصية": '<a class="toolcta" href="/tools/mawarith">حاسبة المواريث: احسب نصيب كل وارث وفق أحكام الميراث في هذا النظام ←</a>'}.get(L["slug"], "")
        if "الإفلاس" in L["slug"]:
            lcta = '<a class="toolcta" href="/bankruptcy/">دليل الإفلاس: الإجراءات السبعة وحقوق المدين والدائن، وأداة اختيار الإجراء المناسب ←</a>'
        kind_l = L.get("boeKind") or law_kind(title)
        nunits = f'{L["unitCount"]} {L["unitAr"]}' if L.get("unitAr") else f"{len(arts_l)} مادة"  # المقدمة والملاحق لا تُعد مواد
        n_prec = sum(len(v) for v in precs.get(L["slug"], {}).values())
        vt = re.sub(r"<[^>]+>", "", vtag(L["id"]))
        dmeta = ('<div class="dmeta">' + f'<span class="dm-k">{E(KIND_LABEL[kind_l])}</span><span>{nunits}</span>'
                 + (f'<span>{n_prec:,} حكمًا قضائيًا مرتبطًا</span>' if n_prec else '')
                 + (f'<span>{nmerged} مادة معدّلة مدموجة</span>' if nmerged else '')
                 + (f'<span class="dm-w">{E(vt)}</span>' if vt else f'<span class="dm-ok">{law_state(L["id"])[0] or "لم نقف على ما يلغيه"}</span>') + '</div>')
        toc_h = ('<details class="toc" open><summary>فهرس الأبواب</summary><ol>' + ''.join(toc) + '</ol></details>') if toc else ''
        body = f"""{cr}<h1>{E(title)}</h1><p class="lead">{E(L.get('descriptionAr') or '')}</p>{dmeta}
<div class="dview"><aside class="dside" aria-label="بطاقة الوثيقة"><div class="dsin">
<details class="dcard" open><summary class="dck">بطاقة الوثيقة وحالة النص</summary><ul class="info">{''.join(info)}<li><b>{'المعروض' if L.get('unitAr') else 'عدد المواد المعروضة'}:</b> {nunits if L.get('unitAr') else len(arts_l)}</li></ul>{src}{law_status(L2)}</details>
{toc_h}
{share(SITE + "/saudi-laws/" + enc(L['slug']), title, "شارك:")}
</div></aside><div class="dmain">{law_validity(L)}{lcta}
{('<p class="note"><b>تعديلات لاحقة منشورة:</b> ' + '، '.join('<a href="' + E(a['url']) + '" rel="nofollow noopener" target="_blank">' + E(a['title']) + '</a>' for a in L['amendments']) + '. النص أدناه هو نص الإصدار الأول قبل هذه التعديلات.</p>') if L.get('amendments') else ''}
{'<p class="note">يتضمن النص الرسمي جداول أو ملاحق لا تُعرض هنا، ويُرجع إليها في <a href="' + E(L['sourceUrl']) + '" rel="nofollow noopener" target="_blank">النص الرسمي</a>.</p>' if L.get('hasAnnex') else ''}
{consol_banner}{regs_box}{rel_box("law", L["id"], "أوامر وقرارات وأنظمة عدّلت هذه الوثيقة أو ألغتها أو ذُكر فيها ذلك")}
<div class="lawbar" role="search"><input id="lq" type="search" placeholder="ابحث في نص النظام" aria-label="بحث في نص النظام"><span class="lgo"><input id="ln" type="number" min="1" inputmode="numeric" placeholder="المادة" aria-label="رقم المادة"><button type="button" id="lgo">اذهب</button></span><small id="lcnt" aria-live="polite"></small></div>
<div class="law" data-law="{E(L['slug'])}" data-cite="{E(law_cite(L))}" data-fp="{law_fps[L['slug']]}">{''.join(out)}</div>
<script src="/static/law.js?v={VER}" defer></script>
{share(SITE + "/saudi-laws/" + enc(L['slug']), title, "شارك هذا النظام:")}</div></div>"""
        ld = {"@context": "https://schema.org", "@type": "Legislation", "name": title, "legislationJurisdiction": "SA",
              "inLanguage": "ar", **({"legislationIdentifier": L["decreeNumber"]} if L.get("decreeNumber") else {})}
        if AUTH_GATE != "none" and (AUTH_GATE == "full" or len(arts_l) > AUTH_FREE):
            ld.update({"isAccessibleForFree": False, "hasPart": {"@type": "WebPageElement", "isAccessibleForFree": False, "cssSelector": ".gated"}})
        write(path, page(path, L.get("seoTitle") or title, body, desc, jsonld=[ld, crld]), (L.get("updatedAt") or "")[:10] or None)
        kind = L.get("boeKind") or law_kind(title)
        lcard_list.append(f'<a class="card law-c" data-k="{KIND_KEY[kind]}" data-v="{FST.get(law_state(L["id"])[0], "غير محدد")}" data-t="{E(title)}" href="{enc(path)}"><span class="ph-i">§</span><h3>{E(title)}</h3><p>{E((L.get("descriptionAr") or "")[:160])}</p><span class="tags"><span class="tag">{nunits}</span><span class="tag kt">{KIND_LABEL[kind]}</span>{vtag(L["id"])}</span></a>')
        lfold.setdefault(L.get("boeFolder") or guess_folder(title), []).append(lcard_list[-1])
    otops = sorted({t for f in (ROOT / "content/orders").glob("*.json") for t in json.loads(f.read_text(encoding="utf-8")).get("topics") or []})
    (OUT / "data/topics.json").write_text(json.dumps({"folders": sorted(f for f in lfold if f != PDF_FOLDER), "topics": otops}, ensure_ascii=False), encoding="utf-8")
    lcards = "".join(reversed(lcard_list))
    lcards_home = "".join(list(reversed(lcard_list))[:6])
    cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", None)])
    kc = {k: sum(1 for d in laws if (d["meta"].get("boeKind") or law_kind(law_title(d["meta"]["titleAr"]))) == k) for k in KIND_LABEL}
    ktabs = f'<button type="button" class="chip on" data-k="">الكل ({len(laws)})</button>' + "".join(
        f'<button type="button" class="chip" data-k="{KIND_KEY[k]}">{KIND_LABEL[k]} ({n})</button>' for k, n in kc.items() if n)
    vc = {}
    for d in laws:
        v0 = FST.get(law_state(d["meta"]["id"])[0], "غير محدد")
        vc[v0] = vc.get(v0, 0) + 1
    vsel = '<option value="">كل الحالات</option>' + "".join(f'<option value="{v0}">{v0} ({vc[v0]})</option>' for v0 in dict.fromkeys([*FST.values(), "غير محدد"]) if vc.get(v0))
    fsecs, ftoc = [], []
    for i, f in enumerate([f for f in BOE_FOLDERS if f in lfold] + [f for f in lfold if f not in BOE_FOLDERS and f != PDF_FOLDER] + ([PDF_FOLDER] if PDF_FOLDER in lfold else [])):
        cards_f = lfold[f]
        ftoc.append(f'<a class="chip" href="#{"pdf" if f == PDF_FOLDER else "f" + str(i)}">{E(f)} <small>{len(cards_f)}</small></a>')
        fsecs.append(f'<section class="lfold" id="{"pdf" if f == PDF_FOLDER else "f" + str(i)}"><h2>{E(f)} <small>({len(cards_f)})</small></h2>'
                     + (f'<p class="note">{PDF_FOLDER_NOTE}</p>' if f == PDF_FOLDER else "") + f'<div class="grid">{"".join(reversed(cards_f))}</div></section>')
    write("/saudi-laws/", page("/saudi-laws/", "مكتبة الأنظمة السعودية مصنفة كتصنيف هيئة الخبراء",
                               f"""{cr}<h1>مكتبة الأنظمة السعودية</h1><p class="lead">{len(laws)} نظامًا ولائحة مرتبة بالأبواب والمواد، ومقسمة على مجالات التصنيف المعتمد في موقع هيئة الخبراء بمجلس الوزراء، ونوع الوثيقة: أنظمة، ولوائح وما في حكمها، وتنظيمات.</p>
<div class="libbar" role="search"><input id="lf" type="search" data-ls placeholder="ابحث باسم النظام أو بكلمات من نص المادة" aria-label="بحث في الأنظمة"><div class="ktabs" role="group" aria-label="نوع الوثيقة">{ktabs}</div><label class="lvl">حالة السريان <select id="lv">{vsel}</select></label></div>
{STATES_NOTE}
<p class="hero-tools"><a href="/en/laws">🌐 الأنظمة بالإنجليزية (ترجمات رسمية)</a><a href="/orders/">📜 الأوامر الملكية والمراسيم والقرارات والتعاميم</a><a href="/law-projects/">📝 مشاريع الأنظمة المطروحة لأخذ المرئيات</a><a href="/bog-ahkam/">🏛️ أحكام ديوان المظالم</a><a href="/bog-principles/">⚖️ مبادئ المحكمة الإدارية العليا</a><a href="/gstc-codices/">🧾 مدونات اللجان الزكوية والضريبية والجمركية</a>{'<a href="#pdf">📄 ' + PDF_FOLDER + '</a>' if PDF_FOLDER in lfold else ''}</p>
<details class="toc ftoc" open><summary>المجالات ({len(fsecs)})</summary><div class="chips">{"".join(ftoc)}</div></details>
<p id="lfc" class="meta" aria-live="polite"></p>
{"".join(fsecs)}
<p class="note">التصنيف مأخوذ من موقع <a href="https://laws.boe.gov.sa/BoeLaws/Laws/Folders" rel="nofollow noopener" target="_blank">هيئة الخبراء بمجلس الوزراء</a>، وتُصنف اللائحة في مجال نظامها.</p>
<script src="/static/lib.js?v={VER}" defer></script><script src="/static/dsearch.js?v={VER}" defer></script><script src="/static/lsearch.js?v={VER}" defer></script>""",
                               "مكتبة الأنظمة السعودية مقسمة على مجالات هيئة الخبراء: القضاء وحقوق الإنسان، التجارة والاستثمار، العمل، الأمن الداخلي، البلديات والعقار، مع اللوائح والتنظيمات.",
                               jsonld=[crld]))

    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("lawsearch", ROOT / "tools/lawsearch.py"); _ls = _iu.module_from_spec(_sp); _sp.loader.exec_module(_ls)
    _ls.build(laws, OUT, law_title, law_kind, LL.meta, json.loads((ROOT / "content/search-concepts.json").read_text(encoding="utf-8"))["map"])
    import assistant_index  # سريان المواد للمساعد الذكي (/ls/c/)
    assistant_index.build(laws, OUT, LL.meta)

    # ---------- الصفحات ----------
    soc_list = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{E(n)}</a></li>' for n, u in SOCIAL)
    n_arts = sum(len(d["getArticles"]) if isinstance(d["getArticles"], list) else 0 for d in laws)
    chips = "".join(f'<a class="chip" href="/categories/{slug}">{E(c["nameAr"])}</a>' for slug, c in cats.items()
                    if sum(a["category"] == slug for a in arts) >= MIN_CAT)
    feat = arts[0] if arts else None
    feat_h = ""
    if feat:
        fc = cats.get(feat["category"], {})
        feat_h = f"""<a class="feat" href="/articles/{enc(feat['slug'])}"><span class="tag">الأحدث · {E(fc.get('nameAr', ''))}</span>
<h2>{E(feat['title'])}</h2><p>{E(feat['description'])}</p><span class="more">اقرأ الكبسولة ←</span></a>"""
    n_orders = len(list((ROOT / "content/orders").glob("*.json")))
    CAT_ICON = {"civil-law": "M12 3v18M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0zM8 21h8",
                "labor-law": "M3 8h18v12H3zM8 8V5h8v3M3 13h18",
                "commercial-law": "M3 21V9l9-6 9 6v12M9 21v-6h6v6M3 9h18",
                "saudi-regulations": "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7",
                "bankruptcy-law": "M3 21h18M4 10h16M12 3l8 5H4zM6 10v8M10 10v8M14 10v8M18 10v8",
                "criminal-law": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
                "family-law": "M7 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM17 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 21c0-4 2-6 5-6s5 2 5 6M12 21c0-4 2-6 5-6s5 2 5 6",
                "administrative-law": "M4 21V8l8-5 8 5v13M9 21v-7h6v7"}
    cat_tiles = "".join(
        f'<a class="ctile" href="/categories/{slug}"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{CAT_ICON.get(slug, CAT_ICON["saudi-regulations"])}"/></svg>'
        f'<b>{E(c["nameAr"])}</b><small>{sum(a["category"] == slug for a in arts)} كبسولة</small></a>'
        for slug, c in cats.items() if sum(a["category"] == slug for a in arts) >= MIN_CAT)
    side = "".join(
        f'<a class="mini" href="/articles/{enc(x["slug"])}"><span class="tag">{E(cats.get(x["category"], {}).get("nameAr", ""))}</span>'
        f'<b>{E(x["title"])}</b><small><time datetime="{x["date"]}">{ardate(x["date"])}</time> · قراءة {rtime(x["body"])}</small></a>'
        for x in arts[1:5])
    feat_h = ""
    if feat:
        fc = cats.get(feat["category"], {})
        fimg = pic(cover(feat), f'alt="{E(feat["title"])}" width="1200" height="630" loading="lazy"', "(max-width:900px) 100vw, 640px") if cover(feat) else '<div class="ph"><span class="ph-i">⚖</span></div>'
        feat_h = f"""<a class="feat" href="/articles/{enc(feat['slug'])}">{fimg}<div class="fb"><span class="tag">الأحدث · {E(fc.get('nameAr', ''))}</span>
<h3>{E(feat['title'])}</h3><p>{E(feat['description'])}</p><span class="more">اقرأ الكبسولة ←</span></div></a>"""
    _lab = next((d for d in laws if d["meta"].get("slug") == "نظام_العمل"), None)
    _a84 = next((x for x in (_lab or {}).get("getArticles", []) if x.get("articleNumber") == 84), None) if _lab else None
    _a84t = ((_a84 or {}).get("contentAr") or "").strip().replace("\n", " ")
    _a84t = _a84t[:150] + "…" if len(_a84t) > 150 else _a84t
    n_judg = len({(j[0] or {}).get("no") for d in precs.values() for v in d.values() for j in v
                  if isinstance(j, (list, tuple)) and isinstance(j[0], dict)}) if isinstance(precs, dict) else 0
    n_hukm = len(HUKM.load())  # نصوص الأحكام الكاملة في /hukm/، وn_judg ما رُبط منها ومن غيرها بالمواد
    show_a = (f'<a class="gc gc1" href="/saudi-laws/{enc("نظام_العمل")}#a84"><span class="gk">📜 المادة (84) · نظام العمل</span><span class="gs">نص ساري</span>'
              f'<p>{E(_a84t)}</p></a>') if _a84t else ""
    show_b = (f'<a class="gc gc2" href="/saudi-laws/"><span class="gk">⚖ أحكام قضائية تحت المواد</span><b data-n="{n_judg}">{n_judg}</b><small>حكمًا من البوابة القانونية لوزارة العدل مرتبطًا بنص المادة</small></a>') if n_judg else ""
    show_c = (f'<a class="gc gc3" href="/articles/{enc(feat["slug"])}"><span class="gk">✦ أحدث كبسولة</span><p>{E(feat["title"])}</p></a>') if feat else ""
    _nw = news_items(arts, caps=False)
    _one = "".join(f'<a href="{h}"><span class="nk">{E(k)}</span><b>{E(t)}</b><time>{ardate(d) if d else ""}</time></a>' for d, k, h, t in _nw)
    news_h = (f'<aside class="nws" aria-label="آخر المستجدات"><h2><span class="lv"></span>آخر المستجدات</h2><div class="nws-v"><div class="nws-t"><div class="nws-g">{_one}</div>'
              f'<div class="nws-g" aria-hidden="true">{_one.replace("<a ", "<a tabindex=\"-1\" ")}</div></div></div>'
              f'<a class="nws-all" href="/orders/">كل الأوامر والتعاميم ←</a></aside>') if _nw else ""
    _sv = ([("/assistant", "✦", "المساعد النظامي", "اسأل بكلامك، ويجيك جواب بالمادة ومصدرها الرسمي.", "", "جواب بالمادة والمصدر", "اسأل المساعد")] if ASK_LIVE else []) + \
          ([("/services", "⚖", "الخدمات القانونية", f"استشارات وصياغة مذكرات ومراجعة عقود بأتعاب مكتوبة قدامك، يقدمها {LAWYER}.", "", "أتعاب محددة مسبقًا", "تصفح الخدمات")] if SV_LIVE else []) + [
          ("/saudi-laws/", "§", "مكتبة الأنظمة السعودية", "كل نظام ولائحة مرتبة لك بالأبواب والمواد، بآخر صيغة بعد التعديلات، ومعها النص الأصلي ورابط المصدر الرسمي.", f"{len(laws):,}", "نظامًا ولائحة", "افتح المكتبة"),
          ("/search", "⚖", "الأحكام القضائية تحت المواد", "الأحكام المنشورة مربوطة بالمادة اللي استندت لها، وتلقاها برقمها أو بجملة من منطوقها.", f"{n_judg:,}", "حكمًا مرتبطًا بالمواد", "ابحث في الأحكام"),
          ("/orders/", "📜", "الأوامر والقرارات والتعاميم", "المراسيم والأوامر والقرارات والتعاميم بنصها، وهل هي سارية، ووش عدّلت أو ألغت.", f"{n_orders:,}", "أمرًا وقرارًا وتعميمًا", "تصفح الأوامر"),
          ("/tools/deadlines", "⏱", "أدوات المحامي", "احسب مهلك النظامية، واجمع مراجع قضيتك ومواعيدها، وننبّهك إذا تعدّلت مادة تتابعها.", "", "مهلك ومراجعك في مكان واحد", "جرّب حاسبة المهل"),
          ("/tools/", "🧮", "الحاسبات والنماذج", "الحاسبة العمالية والمواريث والإفلاس، ونماذج صحف الدعاوى والخطابات تعبّيها وتنزّلها Word.", "", "تُحسب في متصفحك", "كل الأدوات")]
    _sl = []
    for i, (h, ic, t, d, n, nl, cta) in enumerate(_sv):
        _sl.append(f'<a class="sl sv-sl{" on" if i == 0 else ""}" href="{h}" role="group" aria-roledescription="slide" aria-label="{i + 1} من {len(_sv)}">'
                   f'<div class="sl-art sa{i % 4}" aria-hidden="true"><span class="sa-ic">{ic}</span>' + (f'<b class="sa-n">{n}</b>' if n else '') + f'<small>{E(nl)}</small><i class="sa-r"></i></div>'
                   f'<div class="sl-tx"><h3>{E(t)}</h3><p>{E(d)}</p><span class="more">{E(cta)} ←</span></div></a>')
    slides_h = ("".join(_sl) + '<div class="sl-nav"><button type="button" class="sl-p" aria-label="السابق">›</button><div class="sl-dots">'
                + "".join(f'<button type="button" aria-label="الشريحة {i + 1}"{" class=on" if i == 0 else ""}></button>' for i in range(len(_sl)))
                + '</div><button type="button" class="sl-n" aria-label="التالي">‹</button></div><span class="sl-bar"><i></i></span>')
    import templates as _TM0  # tools/templates.py: العدد وحده هنا، وتُبنى صفحاتها أدناه
    n_tpl = len(_TM0.load(ROOT)) + 14  # 14 نموذجًا مكتوبًا في هذا الملف (TPLS ومطالبة الدائن)، ويُراجع العدد بعد بنائها
    home_head, home_top = "", ""
    if SV_LIVE and OF:
        _sph2 = _iu.spec_from_file_location("home", ROOT / "tools/home.py"); _hm = _iu.module_from_spec(_sph2); _sph2.loader.exec_module(_hm)
        home_head, home_top = _hm.build({"sv": SV, "of": OF, "ask": ASK_LIVE, "ver": VER, "brand": BRAND, "logo": LOGO_H, "company": COMPANY, "lawyer": LAWYER, "lic": LAWYER_LIC,
                                         "n": {"laws": len(laws), "hukm": n_hukm, "orders": n_orders, "tpl": n_tpl}})
    home = f"""{home_top}
<ul class="stats sx"><li><b data-n="{len(laws)}">{len(laws):,}</b><span>نظامًا ولائحة</span></li><li><b data-n="{n_arts}">{n_arts:,}</b><span>مادة نظامية</span></li><li><b data-n="{n_hukm}">{n_hukm:,}</b><span>حكمًا قضائيًا بنصه الكامل</span></li><li><b data-n="{n_orders}">{n_orders:,}</b><span>أمرًا وقرارًا وتعميمًا</span></li></ul>
<section class="pk-tour" aria-labelledby="pk-tour-t"><div><h2 id="pk-tour-t">مرجع تقدر ترجع لمصدره</h2><p class="pk-tp">النص مثل ما انتشر رسميًا، ووش تغيّر فيه، وكيف طبّقته المحاكم.</p>
<dl><div><dt>النص من مصدره</dt><dd>كل نظام معه رابطه عند الجهة اللي نشرته، وتاريخ تحديث نسخته.</dd></div>
<div><dt>المادة بآخر صيغة</dt><dd>ندمج لك التعديلات في النص، ويبقى الأصل وتعديلاته بتواريخها تحت المادة.</dd></div>
<div><dt>الأحكام تحت المواد</dt><dd>{n_judg:,} حكمًا منشورًا، كل واحد مربوط بالمادة اللي استند لها.</dd></div>
<div><dt>بحث واحد</dt><dd>دوّر بالرقم، أو بجملة من النص، أو بمعنى سؤالك.</dd></div></dl></div>
<div class="hx-sld"><div class="sld" data-sld aria-roledescription="carousel" aria-label="خدمات الموقع وأدواته">{slides_h}</div></div></section>
<div class="pk-duo"><section class="me me2"><div class="emb"><span class="ring" aria-hidden="true"></span><img class="emb-img" src="{EMBLEM}" alt="{BRAND}" width="150" height="150" loading="lazy"></div>
<div><h2>{BRAND}</h2><p class="role">{E(COMPANY_LINE)}</p>
<p>المحامي المسؤول: {LAWYER}، {LAWYER_LINE}. نبني المحتوى على النصوص النظامية المنشورة رسميًا، ونكتب لك النظام ورقم المادة والمصدر.</p>
<p class="me-btns">{'<a class="btn" href="/services">الخدمات القانونية</a>' if SV_LIVE else '<a class="btn" href="/about">عن الشركة</a>'}<a class="btn ghost" href="/contact">تواصل معنا</a></p></div></section>
<div class="pk-news">{news_h}</div></div>
<script src="/static/dsearch.js?v={VER}" defer></script><script src="/static/lsearch.js?v={VER}" defer></script><script src="/static/home.js?v={VER}" defer></script><script src="/static/tour.js?v={VER}" defer></script>
"""
    org = {"@context": "https://schema.org", "@type": ["Organization", "LegalService"], "name": NAME, "legalName": COMPANY, "alternateName": OLD_NAME, "url": SITE + "/",
           "logo": SITE + LOGO, "image": SITE + LOGO, "telephone": PHONE_INTL, "areaServed": "SA",
           "address": {"@type": "PostalAddress", "addressLocality": CITY, "addressCountry": "SA"},
           "identifier": {"@type": "PropertyValue", "propertyID": "الرقم الوطني الموحد للسجل التجاري", "value": CR_NO},
           "founder": {"@type": "Person", "name": LAWYER_FULL}, "sameAs": [u for _, u in SOCIAL]}
    images["/"] = [(LOGO_MD, BRAND)]
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": OLD_NAME, "url": SITE + "/", "inLanguage": "ar",
           "potentialAction": {"@type": "SearchAction", "target": SITE + "/search?q={search_term_string}",
                               "query-input": "required name=search_term_string"}}
    write("/", re.sub(r'<a (?:tabindex="-1" )?class="tk-cap"[^>]*>.*?</a>', '', page("/", f"{BRAND}: الأنظمة السعودية والأحكام والخدمات القانونية", home, jsonld=[org, web], full_title=True, extra_head=home_head)))

    person = {"@context": "https://schema.org", "@type": "ProfilePage", "url": SITE + "/about", "inLanguage": "ar",
              "mainEntity": {"@type": "Person", "@id": SITE + "/about#person", "name": LAWYER_FULL, "alternateName": LAWYER,
                             "jobTitle": "محامٍ، مؤسس الشركة ومديرها", "description": f"{LAWYER}، {LAWYER_LINE}، مؤسس {COMPANY} ويقود فريقها القانوني في التخصصات كافة، وأبرزها القضايا الجزائية والمنازعات التجارية، ويشرف على محتوى «{BRAND}».",
                             "url": SITE + "/about", "worksFor": {"@type": "LegalService", "name": COMPANY}, "knowsAbout": ["القضايا الجزائية", "نظام الإجراءات الجزائية", "القضايا التجارية والعقود", "القضايا العمالية", "الأنظمة السعودية"]}}
    images["/about"] = [(LOGO_MD, BRAND)]  # لا صور شخصية في الواجهة العامة (قرار المستخدم 24 ديسمبر 2026)
    mine = "".join(card(a, cats) for a in arts[:6])
    # نبذة المحامي (content/lawyer.json): لا تظهر إلا بعد approved=true، والبناء يرفضها ما دامت فيها حقول بين معقوفين
    LW = json.loads((ROOT / "content/lawyer.json").read_text(encoding="utf-8")) if (ROOT / "content/lawyer.json").exists() else {}
    bio = ""
    if LW.get("approved"):
        _todo = sorted(set(re.findall(r"\[[^\]\n]{1,60}\]", json.dumps({k: v for k, v in LW.items() if k != "_note"}, ensure_ascii=False))))
        if _todo:
            raise SystemExit("lawyer.json: approved=true مرفوض قبل استكمال: " + "، ".join(_todo))
        rows = "".join(f'<li><b>{E(f["label"])}:</b> {E(f["value"])}</li>' for f in LW.get("facts", []) if f.get("value"))
        bio = (f'<h2>نبذة عن {LAWYER}</h2>' + "".join(f"<p>{E(x)}</p>" for x in LW.get("bio", [])) + (f'<ul class="bio-facts">{rows}</ul>' if rows else ""))
    about = f"""<section class="profile-hero"><span class="ph-emb"><img class="emb-img" src="{EMBLEM}" alt="{BRAND}" width="200" height="200" fetchpriority="high"></span>
<div><p class="kicker">المؤسس والمحامي المسؤول · {BRAND}</p><h1>{LAWYER_FULL}</h1><p class="role">مؤسس الشركة والمحامي المسؤول · يقود فريقًا قانونيًا متكاملًا في {CITY}</p>
<p>يقود فريق «{E(COMPANY)}» الذي يغطي التخصصات القانونية كافة، ويتركز الثقل الأكبر للشركة في القضايا الجزائية والمنازعات التجارية ومنازعات الشركات. يُمثَّل الأفراد والمنشآت من مرحلة التحقيق والتفاوض حتى صدور الحكم وتنفيذه، برأي قانوني واضح يبني القرار على النص والدليل.</p>
<p class="ab-cta"><a class="btn" href="/contact">تواصل مع المكتب</a><a class="btn ghost" href="tel:{PHONE_INTL}" dir="ltr">{PHONE}</a></p>
<p class="soc-row">{"".join(f'<a href="{u}" rel="noopener" target="_blank">{E(n)}</a>' for n, u in SOCIAL)}</p></div></section>
<ul class="ab-bar"><li><b>الترخيص</b><span>محاماة {LAWYER_LIC} · توثيق {NOTARY_LIC}</span></li><li><b>فريق العمل</b><span>متكامل في كل التخصصات</span></li><li><b>الثقل الأكبر</b><span>الجزائي والتجاري</span></li><li><b>جهات الترافع</b><span>النيابة العامة والمحاكم ودرجات التقاضي</span></li><li><b>المقر</b><span>{CITY}</span></li></ul>
{bio}
<section class="ab-row" style="grid-template-columns:1fr">
<div><p class="ab-k">الملف المهني</p><h2>شركة محاماة بفريق متكامل وقيادة واحدة</h2>
<p>{LAWYER_FULL} محامٍ سعودي مرخص، ومؤسس «{E(COMPANY)}» في {CITY} ومديرها. يعمل معه فريق من المحامين والمستشارين القانونيين والباحثين والمساندين، موزّع على التخصصات القانونية المختلفة، فيجد الموكل في مكان واحد من يتولى قضيته الجزائية، ونزاع منشأته التجاري، وعقودها، وشؤونها العمالية والإدارية والأسرية.</p>
<p>يتولى المحامي سامي الإشراف على الملفات وتوجيه خطة كل قضية، ويباشر بنفسه الملفات الجزائية والتجارية الكبرى، بينما يعمل الفريق على البحث والإعداد والصياغة والمتابعة، فيحظى كل ملف بعناية أكثر من محامٍ قبل أن يصل إلى قاعة المحكمة.</p>
<p>ويقوم عمل الشركة على قاعدة بسيطة: لا رأي قبل قراءة الملف كاملًا، ولا دفع بلا دليل وسند. لذلك يبدأ كل تكليف بدراسة الوقائع والمستندات، ثم بتقدير صريح للموقف يبيّن مواطن القوة والضعف والخيارات المتاحة وكلفتها، ليتخذ الموكل قراره على بيّنة.</p>
<p>ويشرف على المحتوى القانوني في «{BRAND}»، الذي يُبنى على النصوص النظامية المنشورة رسميًا، إيمانًا بأن معرفة الناس بحقوقهم أول خطوة في حمايتها.</p></div></section>
<section class="ab-strip"><p class="ab-k">مجالات الممارسة</p><h2 class="ab-h">تغطية شاملة للتخصصات القانونية</h2>
<p>يعمل فريق الشركة في المجالات التالية، ويبقى الثقل الأكبر في القضايا الجزائية والمنازعات التجارية:</p><div class="ab-cards">
<div class="ab-card lead"><b>القضايا الجزائية</b><span>الدفاع والادعاء بالحق الخاص في الاستدلال والتحقيق والمحاكمة والاعتراض، والجرائم المالية والمعلوماتية.</span></div>
<div class="ab-card lead"><b>المنازعات التجارية والشركات</b><span>المطالبات والعقود التجارية، ومنازعات الشركاء والمديرين، والأوراق التجارية، والإفلاس.</span></div>
<div class="ab-card"><b>الشركات والحوكمة</b><span>تأسيس الشركات وتعديل عقودها، وقرارات الشركاء ومجالس الإدارة، والاندماج والتصفية، والامتثال.</span></div>
<div class="ab-card"><b>العقود والاستشارات</b><span>صياغة العقود ومراجعتها والتفاوض عليها، والرأي القانوني المكتوب قبل اتخاذ القرار.</span></div>
<div class="ab-card"><b>القضايا العمالية</b><span>نزاعات العامل وصاحب العمل أمام المحاكم العمالية، ولوائح تنظيم العمل وعقود الموظفين.</span></div>
<div class="ab-card"><b>الأحوال الشخصية</b><span>النفقة والحضانة والزيارة، وقضايا الطلاق والخلع، وقسمة التركات والوصايا.</span></div>
<div class="ab-card"><b>العقار والإيجار</b><span>منازعات البيع والإيجار والمقاولات، والتسجيل العيني، والبيع على الخارطة.</span></div>
<div class="ab-card"><b>القضاء الإداري</b><span>الدعاوى أمام ديوان المظالم: إلغاء القرارات الإدارية، والتعويض، والعقود الحكومية.</span></div>
<div class="ab-card"><b>التنفيذ</b><span>طلبات التنفيذ بالسندات والأحكام، والاعتراض على إجراءات التنفيذ، ومتابعة استيفاء الحق.</span></div>
<div class="ab-card"><b>التحكيم والوساطة</b><span>صياغة شرط التحكيم، والترافع أمام هيئات التحكيم، ودعاوى البطلان والتنفيذ، والتسوية الودية.</span></div>
<div class="ab-card"><b>الزكاة والضريبة والجمارك</b><span>الاعتراض على الربوط والغرامات أمام لجان الفصل والاستئناف الزكوية والضريبية والجمركية.</span></div>
<div class="ab-card"><b>الملكية الفكرية</b><span>حماية العلامات التجارية وحقوق المؤلف وبراءات الاختراع، ودعاوى التقليد والمنافسة غير المشروعة.</span></div>
</div></section>
<section class="ab-deep"><p class="ab-k">فريق العمل</p><h2>فريق متكامل تحت قيادة واحدة</h2>
<p class="ab-lead">لا يُدار الملف في الشركة بجهد فرد واحد. يتوزع العمل على فريق من المحامين والمستشارين والباحثين القانونيين، لكل منهم مجال يتعمق فيه، ويجمعهم منهج واحد في دراسة الملف والتحقق من النص والصياغة، تحت إشراف المحامي سامي الطلحي.</p>
<div class="ab-grid">
<div><b>المحامون المترافعون</b><span>يحضرون الجلسات أمام النيابة العامة والمحاكم بدرجاتها ولجان الفصل، ويتولون المرافعة الشفهية ومناقشة الخصوم والشهود والخبراء.</span></div>
<div><b>المستشارون القانونيون</b><span>يعدّون الآراء القانونية المكتوبة، ويصوغون العقود واللوائح ويراجعونها، ويرافقون المنشآت في قراراتها قبل أن تتحول إلى نزاع.</span></div>
<div><b>البحث القانوني</b><span>يتتبع النصوص النظامية ولوائحها وتعديلاتها من مصادرها الرسمية، والمبادئ والأحكام القضائية المنشورة ذات الصلة بكل ملف.</span></div>
<div><b>الصياغة والمراجعة</b><span>تمر كل مذكرة ولائحة بمراجعة ثانية قبل الإيداع: الوقائع، والطلبات، والأرقام، والمواعيد، والإحالات النظامية.</span></div>
<div><b>متابعة القضايا</b><span>متابعة المواعيد النظامية والجلسات والإجراءات عبر المنصات العدلية، وإبلاغ الموكل بكل مستجد في ملفه.</span></div>
<div><b>المساندة الإدارية</b><span>تنظيم ملفات الموكلين وحفظ مستنداتهم بسرية، وتنسيق المواعيد والتواصل مع المكتب.</span></div>
</div>
<h3>كيف يعمل الفريق على ملفك</h3>
<ol class="ab-tl">
<li><b>استقبال الملف وتوزيعه</b><span>يُسند الملف إلى المحامي المختص بمجاله، ويُحدَّد المسؤول عنه ونقطة التواصل مع الموكل.</span></li>
<li><b>الدراسة والبحث</b><span>يُدرس الملف وتُجمع النصوص والسوابق ذات الصلة، ويُعدّ تقدير أولي للموقف.</span></li>
<li><b>المراجعة مع المحامي المسؤول</b><span>تُناقش خطة القضية ودفوعها مع المحامي سامي قبل اعتمادها.</span></li>
<li><b>الإعداد والترافع</b><span>تُصاغ المذكرات وتُراجع، ثم يُترافع فيها ويُتابع الملف حتى الحكم وتنفيذه.</span></li>
</ol></section>
<section class="ab-deep"><p class="ab-k">التخصص الجزائي</p><h2>الدفاع الجزائي: حضور من أول إجراء حتى الحكم النهائي</h2>
<p class="ab-lead">في القضية الجزائية لا تُقاس جودة الدفاع بما يُقال في جلسة المحاكمة وحدها، بل بما سبقها: محضر ضبط قُرئ بعناية، وإجراء مخالف التُقط في وقته، وأقوال أُديرت بحكمة منذ الاستدعاء الأول. على هذا الأساس يتولى المحامي سامي الطلحي وفريق القضايا الجزائية ملفات الدفاع والادعاء بالحق الخاص أمام النيابة العامة والمحكمة الجزائية ومحكمة الاستئناف والمحكمة العليا، مع حرص دائم على سرية الملف وسمعة الموكل.</p>
<h3>أنواع القضايا</h3>
<div class="ab-grid">
<div><b>الاحتيال المالي وخيانة الأمانة</b><span>الدفاع في اتهامات الاستيلاء على المال بطرق احتيالية، والتصرف في المال المؤتمن عليه، وتمثيل المجني عليه في استرداد حقه.</span></div>
<div><b>الجرائم المعلوماتية</b><span>قضايا التشهير والابتزاز والدخول غير المشروع والمساس بالحياة الخاصة عبر الوسائل التقنية، وفحص الدليل الرقمي وسلامة استخراجه.</span></div>
<div><b>الجرائم المالية والاقتصادية</b><span>غسل الأموال، والتستر التجاري، والرشوة والتزوير، وما يتصل بها من حجز الأموال ومصادرتها.</span></div>
<div><b>قضايا الاعتداء على النفس والمال</b><span>المشاجرات والإيذاء والسرقة والإتلاف، والمطالبة بالحق الخاص والتعويض إلى جانب الحق العام.</span></div>
<div><b>قضايا المخدرات</b><span>مراجعة إجراءات الضبط والتفتيش والتحريز وسلسلة حفظ المضبوطات، وفحص مدى مشروعية الدليل.</span></div>
<div><b>قضايا الشيكات والأوراق التجارية</b><span>الشق الجزائي لإصدار شيك دون رصيد، والتنسيق بينه وبين المطالبة المالية أو التنفيذ.</span></div>
</div>
<h3>مراحل العمل في الملف الجزائي</h3>
<ol class="ab-tl">
<li><b>الاستدلال والقبض</b><span>الحضور مع الموكل، والتحقق من مشروعية القبض والتفتيش ومدة التوقيف، وتوجيهه قبل أي أقوال.</span></li>
<li><b>التحقيق لدى النيابة العامة</b><span>حضور جلسات التحقيق، وطلب الاطلاع على ما يجيزه النظام، وتقديم طلبات الإفراج والكفالة، والاعتراض على إجراءات التحقيق.</span></li>
<li><b>لائحة الاتهام</b><span>تحليل التهمة ووصفها النظامي وأركانها، ومقارنتها بالأدلة المقدمة، وتحديد مواضع القصور فيها.</span></li>
<li><b>المحاكمة</b><span>إعداد مذكرة الدفاع، ومناقشة الشهود والخبراء، والدفع ببطلان الإجراء المخالف، وطلب استبعاد الدليل غير المشروع.</span></li>
<li><b>الاعتراض على الحكم</b><span>إعداد لائحة الاستئناف وطلب النقض في مواعيدها النظامية، مع بيان أوجه الخطأ في تطبيق النظام أو في تقدير الأدلة.</span></li>
<li><b>ما بعد الحكم</b><span>متابعة التنفيذ، والمطالبة بالحق الخاص والتعويض، وطلبات رد الاعتبار متى توافرت شروطها.</span></li>
</ol>
<div class="ab-twocol"><div><h3>الدفوع التي يُبنى عليها الدفاع</h3><ul class="ab-ticks">
<li>بطلان القبض أو التفتيش لمخالفة الإجراءات النظامية.</li>
<li>بطلان الاعتراف المنتزع بإكراه، أو العدول عنه.</li>
<li>انتفاء ركن من أركان الجريمة، أو عدم انطباق الوصف المسند.</li>
<li>تناقض الأقوال والأدلة، وقصورها عن إثبات الاتهام.</li>
<li>انقضاء الدعوى، أو سبق الفصل فيها.</li>
<li>عدم مشروعية الدليل الرقمي أو الإخلال بسلامة حفظه.</li>
</ul></div><div><h3>الأنظمة الأكثر حضورًا في العمل</h3><p class="ab-chips"><span>نظام الإجراءات الجزائية</span><span>نظام مكافحة الاحتيال المالي وخيانة الأمانة</span><span>نظام مكافحة الجرائم المعلوماتية</span><span>نظام مكافحة غسل الأموال</span><span>نظام مكافحة التستر</span><span>نظام مكافحة الرشوة</span><span>نظام مكافحة المخدرات والمؤثرات العقلية</span><span>نظام الأوراق التجارية</span></p></div></div>
</section>
<section class="ab-deep"><p class="ab-k">التخصص التجاري</p><h2>المنازعات التجارية والشركات: حماية المنشأة قبل النزاع وأثناءه</h2>
<p class="ab-lead">أغلب النزاعات التجارية تولد من بند غامض في عقد، أو قرار لم يُوثَّق في شركة، أو مستحقات بلا سند قابل للتنفيذ. لذلك يجمع العمل في هذا الجانب بين الوقاية والترافع: عقود ووثائق تسد الثغرات قبل أن تتحول إلى خلاف، وتمثيل للمنشأة أمام المحاكم التجارية ومحاكم التنفيذ وهيئات التحكيم بمذكرات تقوم على المستندات والأرقام، لا على العموميات.</p>
<h3>أنواع القضايا</h3>
<div class="ab-grid">
<div><b>المطالبات المالية والعقود التجارية</b><span>دعاوى المستحقات وفسخ العقود والتعويض، وعقود التوريد والمقاولات والوكالة والتوزيع.</span></div>
<div><b>منازعات الشركات والشركاء</b><span>الخلاف بين الشركاء، ومسؤولية المديرين وأعضاء مجالس الإدارة، وبطلان القرارات، والانسحاب والتصفية.</span></div>
<div><b>الأوراق التجارية</b><span>المطالبة بقيمة الشيكات والسندات لأمر والكمبيالات، وإقامة طلب التنفيذ بها أمام محكمة التنفيذ.</span></div>
<div><b>الإفلاس وإعادة التنظيم المالي</b><span>تمثيل المدين أو الدائنين في إجراءات التسوية الوقائية وإعادة التنظيم المالي والتصفية، وتقديم المطالبات فيها.</span></div>
<div><b>الملكية الفكرية والعلامات التجارية</b><span>حماية العلامة والاسم التجاري، والاعتراض على التسجيل، ودعاوى التقليد والمنافسة غير المشروعة.</span></div>
<div><b>التحكيم التجاري</b><span>صياغة شرط التحكيم، والترافع أمام هيئات التحكيم، ودعاوى بطلان حكم التحكيم وطلبات تنفيذه.</span></div>
</div>
<div class="ab-twocol"><div><h3>الجانب الوقائي للمنشأة</h3><ul class="ab-ticks">
<li>صياغة العقود التجارية ومراجعتها بما يحمي مركز المنشأة ويحدد الالتزامات والجزاءات بوضوح.</li>
<li>عقود تأسيس الشركات وتعديلها، وقرارات الشركاء والمديرين.</li>
<li>اتفاقيات الشراكة والاستثمار وعدم الإفصاح وعدم المنافسة.</li>
<li>سياسات التحصيل وتوثيق المستحقات بسندات قابلة للتنفيذ.</li>
<li>مراجعة الامتثال لمتطلبات السجل التجاري ونظام الشركات.</li>
<li>الإنذارات الرسمية قبل اللجوء إلى القضاء.</li>
</ul></div><div><h3>الأنظمة الأكثر حضورًا في العمل</h3><p class="ab-chips"><span>نظام المحاكم التجارية ولائحته</span><span>نظام الشركات</span><span>نظام المعاملات المدنية</span><span>نظام الإثبات</span><span>نظام الأوراق التجارية</span><span>نظام الإفلاس</span><span>نظام التحكيم</span><span>نظام التنفيذ</span><span>نظام السجل التجاري</span><span>نظام العلامات التجارية</span></p></div></div>
<h3>كيف يُدار الملف التجاري</h3>
<ol class="ab-tl">
<li><b>تقييم الموقف</b><span>قراءة العقد والمراسلات والفواتير، وتحديد قوة المطالبة وتقادمها والمحكمة المختصة.</span></li>
<li><b>الحل الودي والإنذار</b><span>الإنذار والتفاوض والصلح متى حقق مصلحة الموكل بأقل كلفة ووقت.</span></li>
<li><b>الدعوى أو التحكيم</b><span>صحيفة دعوى محكمة وحافظة مستندات مرتبة، ومذكرات ترد على كل دفع بدليله.</span></li>
<li><b>الخبرة المحاسبية</b><span>متابعة أعمال الخبير ومناقشة تقريره والاعتراض على ما يخالف المستندات.</span></li>
<li><b>الحكم والتنفيذ</b><span>الاعتراض على الحكم في مواعيده، ثم متابعة التنفيذ حتى استيفاء الحق.</span></li>
</ol>
</section>
<section class="ab-row rev" style="grid-template-columns:1fr">
<div><p class="ab-k">مبادئ العمل</p><h2>ما يمكن أن يتوقعه الموكل</h2>
<ul class="ab-ticks"><li><b>السرية:</b> ما يطّلع عليه المحامي من أسرار الموكل يبقى محفوظًا، وفاءً بواجب نظامي ومهني.</li>
<li><b>الصراحة في تقدير الموقف:</b> تقدير واقعي للقضية وخياراتها، دون تهوين أو تهويل، ودون وعود بنتيجة لا يملكها أحد.</li>
<li><b>الدقة:</b> كل مذكرة تربط الدفع بدليله وبالنص النظامي النافذ من مصدره الرسمي.</li>
<li><b>المتابعة والتواصل:</b> إطلاع الموكل على كل مستجد في ملفه، ومراعاة المواعيد النظامية بدقة.</li></ul></div></section>
<section class="ab-strip"><p class="ab-k">مسار التكليف</p><ol class="ab-steps">
<li><b>الاستماع ودراسة الملف</b><span>فهم الوقائع والمستندات كاملة قبل أي رأي.</span></li>
<li><b>تقدير الموقف</b><span>رأي واضح بالخيارات ومخاطرها وكلفتها.</span></li>
<li><b>الإعداد والصياغة</b><span>مذكرات ولوائح تربط كل دفع بدليله وسنده.</span></li>
<li><b>الترافع والمتابعة</b><span>حضور الجلسات ومتابعة المواعيد حتى الحكم وتنفيذه.</span></li>
</ol></section>
<section class="ab-row" style="grid-template-columns:1fr">
<div><p class="ab-k">الترخيص والجهة</p><h2>بيانات موثّقة</h2>
<ul class="ab-facts"><li><b>المحامي:</b> {LAWYER_FULL}</li><li><b>الترخيص:</b> مرخص بمزاولة مهنة المحاماة برقم {LAWYER_LIC}، وترخيص توثيق رقم {NOTARY_LIC}</li>
<li><b>الشركة:</b> {E(COMPANY)}، {COMPANY_KIND}</li><li><b>السجل التجاري:</b> الرقم الوطني الموحد {CR_NO}</li><li><b>المقر:</b> {CITY}، المملكة العربية السعودية</li>
<li><b>التواصل:</b> <a href="tel:{PHONE_INTL}" dir="ltr">{PHONE}</a> · <a href="/contact">نموذج التواصل</a></li></ul></div></section>
<section class="ab-strip ab-close"><p class="ab-k">«{BRAND}»</p><h2>منصة توعية قانونية</h2>
<p>تنشر المنصة كبسولات قانونية يومية ومقالات موسعة تساعد الأفراد والمنشآت على فهم حقوقهم والتزاماتهم في الأنظمة السعودية، وتُبنى على النصوص الرسمية المنشورة لدى هيئة الخبراء بمجلس الوزراء وجريدة أم القرى والجهات المختصة.</p>
<p class="ab-note">المحتوى معلومات قانونية عامة لأغراض التوعية، ولا يُعد استشارة قانونية ولا ينشئ علاقة محامٍ بموكل، ولا ينشأ أي تكليف مهني بمجرد تصفح الموقع أو مراسلتنا.</p>
<p class="ab-cta"><a class="btn" href="/contact">تواصل مع المكتب</a></p></section>
<div class="sec-h" id="capsules"><div><p class="eyebrow">من إعداد الفريق</p><h2>الكبسولات القانونية</h2></div><a href="/articles/">كل الكبسولات ←</a></div>
<div class="grid">{mine}</div>
<script src="/static/about-motion.js?v={VER}" defer></script>"""
    write("/about", page("/about", f"{LAWYER_FULL}: محامٍ في القضايا الجزائية والتجارية بجدة | {BRAND}", about,
                         f"{LAWYER}، محامٍ مرخص في جدة ومؤسس {COMPANY}، يقود فريقًا قانونيًا متكاملًا في التخصصات كافة، وأبرزها القضايا الجزائية والمنازعات التجارية.",
                         None, [person], "profile", full_title=True))
    # ---------- صفحة المحكّم ----------
    ARB = "/saudi-laws/" + enc("نظام_التحكيم")
    ARB_R = "/saudi-laws/" + enc("اللائحة_التنفيذية_لنظام_التحكيم")
    def am(n): return f'<a class="lawref" href="{ARB}#a{n}">المادة ({n})</a>'
    arb_faq = [("هل يجب أن يكون اتفاق التحكيم مكتوبًا؟", "نعم. اشترط نظام التحكيم أن يكون اتفاق التحكيم مكتوبًا وإلا كان باطلًا، ويجوز أن يسبق النزاع أو يأتي بعده (المادة 9)."),
               ("كم يكون عدد المحكمين؟", "محكّم واحد أو أكثر، بشرط أن يكون العدد فرديًا وإلا كان التحكيم باطلًا (المادة 13)."),
               ("ما المدة التي يصدر فيها حكم التحكيم؟", "خلال المدة التي يتفق عليها الطرفان، فإن لم يتفقا فخلال اثني عشر شهرًا من بدء الإجراءات، ولهيئة التحكيم مدها ستة أشهر ما لم يتفق الطرفان على أكثر (المادة 40)."),
               ("هل يجوز الطعن في حكم التحكيم؟", "لا يقبل حكم التحكيم الطعن بأي طريق، عدا دعوى البطلان في الأحوال التي حددها النظام (المادتان 49 و50)."),
               ("هل حكم التحكيم واجب التنفيذ؟", "يحوز حجية الأمر المقضي به ويكون واجب النفاذ، ولا يُقبل طلب تنفيذه إلا بعد انقضاء ميعاد دعوى البطلان، مع التحقق من الشروط الواردة في النظام (المادتان 52 و55).")]
    arb_ld = [{"@context": "https://schema.org", "@type": "WebPage", "url": SITE + "/arbitrator", "inLanguage": "ar",
               "about": {"@type": "Thing", "name": "التحكيم التجاري"}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in arb_faq]}]
    arb_cr, arb_crld = crumbs([("الرئيسية", "/"), ("التحكيم في النظام السعودي", None)])
    arb_ld.append(arb_crld)
    arbp = f"""{arb_cr}
<h1>التحكيم في نظام التحكيم السعودي</h1>
<p class="lead">تعريف مبسط بالتحكيم وفق نظام التحكيم السعودي، مع الإحالة إلى نصوصه الكاملة في مكتبة الأنظمة.</p>
<h2>ما التحكيم؟</h2>
<p>التحكيم طريق لحسم النزاع يتفق فيه الأطراف على عرضه على محكّم أو هيئة تحكيم بدل المحكمة، ويصدر فيه حكم ملزم. وينظمه في المملكة <a href="{ARB}">نظام التحكيم</a> الصادر بالمرسوم الملكي رقم (م/34) وتاريخ 24/5/1433هـ، و<a href="{ARB_R}">لائحته التنفيذية</a>.</p>
<h2>أهم أحكامه باختصار</h2>
<ul>
<li><strong>اتفاق التحكيم:</strong> يجوز قبل النزاع، شرطًا في عقد أو اتفاقًا مستقلًا، أو بعده ولو رُفعت دعوى، ويجب أن يكون مكتوبًا وإلا كان باطلًا ({am(9)}).</li>
<li><strong>تشكيل الهيئة:</strong> محكّم واحد أو أكثر بعدد فردي وإلا بطل التحكيم ({am(13)}).</li>
<li><strong>شروط المحكّم:</strong> كمال الأهلية، وحسن السيرة والسلوك، وشهادة جامعية على الأقل في العلوم الشرعية أو النظامية، ويكفي توافر الشهادة في رئيس الهيئة إن تعدد المحكّمون ({am(14)}).</li>
<li><strong>مدة الحكم:</strong> ما اتفق عليه الطرفان، وإلا اثنا عشر شهرًا من بدء الإجراءات، وللهيئة مدها ستة أشهر ما لم يتفق الطرفان على أكثر ({am(40)}).</li>
<li><strong>الطعن:</strong> لا طعن في حكم التحكيم إلا بدعوى البطلان في أحوال محددة ({am(49)}، {am(50)}).</li>
<li><strong>التنفيذ:</strong> للحكم حجية الأمر المقضي به وهو واجب النفاذ، ولا يُطلب تنفيذه إلا بعد انقضاء ميعاد دعوى البطلان وبعد التحقق من شروط النظام ({am(52)}، {am(55)}).</li>
</ul>
<p class="note">النصوص من نظام التحكيم كما نشرته هيئة الخبراء بمجلس الوزراء، والعبرة بالنص الرسمي وتعديلاته. المحتوى توعوي عام ولا يُعد رأيًا في نزاع بعينه، ولا ينشأ عنه تكليف مهني.</p>
<section class="faq"><h2>أسئلة شائعة عن التحكيم</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in arb_faq)}</section>
{share(SITE + "/arbitrator", "التحكيم في نظام التحكيم السعودي", "شارك الصفحة:")}"""
    write("/arbitrator", page("/arbitrator", f"التحكيم في نظام التحكيم السعودي | {BRAND}", arbp,
                              "تعريف مبسط بالتحكيم في السعودية: اتفاقه وهيئته ومدة حكمه والطعن فيه وتنفيذه، بالإحالة إلى نظام التحكيم.",
                              None, arb_ld, full_title=True))
    contact = f"""<h1>تواصل معنا</h1>
<p class="lead">حيّاك الله. عندك ملاحظة على المحتوى أو تبغى تتواصل معنا؟ تلقانا على منصاتنا تحت.</p>
{'<p><button type="button" class="btn" data-support hidden>اسأل خدمة العملاء الحين</button></p>' if SUP_ON else ""}
{f'<p><a class="btn" href="{WHATSAPP}" rel="noopener" target="_blank">راسلنا على واتساب</a></p>' if WHATSAPP else ""}
<p class="note">لا ترسل مستندات أو تفاصيل قضيتك من هذه القنوات قبل ما نتفق على الخدمة. ومراسلتنا ما توقف أي ميعاد نظامي.</p>
<h2>المنصات</h2><ul>{soc_list}</ul>"""
    write("/contact", page("/contact", "تواصل معنا", contact, f"تواصل مع {NAME} عبر منصات التواصل."))
    fol_all = [(n, u) for n, u in SOCIAL if n != "لينكدإن"] + [("ثريدز", "https://www.threads.com/@arablawyerscom"), ("بنترست", "https://www.pinterest.com/arablawyerscom/")]
    fol_desc = {"تيليجرام": "الكبسولة اليومية ورابط المقال في قناة عامة، بلا مجموعات ولا تعليقات.", "يوتيوب": "ريلز قصيرة تشرح مادة نظامية في أقل من دقيقة.",
                "X": "الكبسولة والمستجد النظامي باختصار.", "إنستغرام": "الكبسولات المصورة والريلز.", "تيك توك": "ريلز المواد النظامية.",
                "فيسبوك": "المنشور اليومي والريلز.", "ثريدز": "نسخة مختصرة من الدروس العملية.", "بنترست": "صور الكبسولات محفوظة في لوحة واحدة."}
    fol_ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f"تابع {BRAND}", "url": SITE + "/follow",
              "about": {"@type": "Organization", "name": BRAND, "url": SITE, "telephone": PHONE_INTL, "sameAs": [u for _, u in fol_all]}}
    folp = f"""<h1>تابع {BRAND}</h1>
<p class="lead">كبسولة قانونية كل يوم عن الأنظمة السعودية، مع النظام ورقم المادة والمصدر الرسمي. اختر منصتك:</p>
<ul class="fol">{"".join(f'<li><a href="{E(u)}" rel="noopener" target="_blank"><b>{E(n)}</b></a> <small>{E(fol_desc.get(n, ""))}</small></li>' for n, u in fol_all)}</ul>
<h2>امسح الباركود</h2>
<div class="fol-qr"><figure><img src="/static/img/follow-qr-telegram.png" width="200" height="200" alt="باركود قناة {E(BRAND)} على تيليجرام" loading="lazy"><figcaption>قناة تيليجرام</figcaption></figure>
<figure><img src="/static/img/follow-qr-phone.png" width="200" height="200" alt="باركود رقم التواصل {PHONE}" loading="lazy"><figcaption>رقم التواصل <a href="tel:{PHONE_INTL}" dir="ltr">{PHONE}</a></figcaption></figure></div>
<p class="note">المنشورات توعية عامة ولا تُعد استشارة في واقعة بعينها. ولا ترسل تفاصيل قضيتك في تعليق عام؛ تواصل معنا عبر <a href="/contact">صفحة التواصل</a>.</p>
<style>.fol{{list-style:none;padding:0;display:grid;gap:.6rem}}.fol li{{border:1px solid #e3dccb;border-radius:10px;padding:.7rem 1rem}}.fol small{{display:block;color:#555}}.fol-qr{{display:flex;flex-wrap:wrap;gap:1.5rem}}.fol-qr figure{{margin:0;text-align:center}}</style>
{share(SITE + "/follow", f"تابع {BRAND}", "شارك الصفحة:")}"""
    write("/follow", page("/follow", f"تابع {BRAND} على تيليجرام ويوتيوب وX وإنستغرام وتيك توك", folp,
                          f"روابط حسابات {BRAND} الرسمية: تيليجرام ويوتيوب وX وإنستغرام وتيك توك وفيسبوك وثريدز وبنترست، مع باركود القناة ورقم التواصل.", None, fol_ld))

    legal = json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8"))
    if AUTH_ON and legal.get("privacy_auth"):
        legal["privacy"] = [s for s in legal["privacy"] if s[0] not in {h for h, _ in legal["privacy_auth"]}]
        legal["privacy"][1:1] = legal["privacy_auth"]
    if SV_LIVE and legal.get("privacy_services"):  # طلبات الخدمة: لا تظهر في سياسة الخصوصية إلا مع إطلاق الخدمات
        o, n = legal.get("privacy_services_replace") or ["", ""]
        legal["privacy"] = [[h, t.replace(o, n) if o else t] for h, t in legal["privacy"]]
        k = len(legal.get("privacy_auth") or []) + 1 if AUTH_ON else 1
        legal["privacy"][k:k] = legal["privacy_services"]
    # النص الكامل يذكر الحفظ في المتصفح والبحث بالمعنى والإملاء، فيُراجع بما يُفتح منها فعلًا
    ask_privacy = ["privacy_assistant_full" if ASK.get("keep") or ASK.get("semantic") or ASK.get("mic") else "privacy_assistant"] + ["privacy_assistant_upload"] * bool(ASK.get("upload")) + ["privacy_assistant_subs"] * (ASK.get("subs") is True)
    if ASK_LIVE:  # بيان المساعد النظامي: يظهر مع فتحه للعموم فقط
        i = next(n for n, (h, _) in enumerate(legal["privacy"]) if h == "حذف الحساب")
        legal["privacy"][i:i] = [x for k in ask_privacy for x in legal[k]]
    if SUP_ON:  # دردشة خدمة العملاء
        i = next(n for n, (h, _) in enumerate(legal["privacy"]) if h == "حذف الحساب")
        legal["privacy"][i:i] = legal["privacy_support_ai" if SUP["ai"]["live"] else "privacy_support"]
    if SV_LIVE and legal.get("terms_services"):  # شروط الخدمات المدفوعة: تُدرج قبل بند النظام الحاكم مع إطلاق الخدمات فقط
        i = next((n for n, (h, _) in enumerate(legal["terms"]) if h == legal.get("terms_services_before")), len(legal["terms"]))
        legal["terms"][i:i] = legal["terms_services"]
    if AUTH_ON:
        write("/account", page("/account", "حسابي", '<h1>حسابي</h1><p class="note">إنشاء الحساب اختياري. نحفظ اسمك وبريدك ووسيلة الدخول وما تحفظه بنفسك من مواد وملاحظات وملفات ومواعيد، لتشغيل حسابك وإرسال رسالة الجديد والتنبيهات بالبريد (ويمكنك إيقافها من هذه الصفحة)، وتُعالج لدى مزودي الخدمة (Firebase من Google، وResend للبريد) وقد تتم المعالجة خارج المملكة. ويمكنك حذف حسابك وبياناته من هذه الصفحة في أي وقت. التفاصيل وحقوقك في <a href="/privacy">سياسة الخصوصية</a>.</p><div id="al-account" class="al-account"><p>جارٍ التحميل…</p></div>',
                               "المواد التي حفظتها وملاحظاتك في مكتبة الأنظمة.", index=False))
        urls[:] = [u for u in urls if u[0] != "/account"]
    if AUTH_ON:
        write("/owner", page("/owner", "لوحة تحكم المالك", '<div id="al-owner" class="ow"><p>جارٍ التحقق من الحساب…</p></div>'
                             + '<script>window.ALPLANS=' + json.dumps([{"id": x["id"], "t": x["title"], "usd": x["usd"]} for x in ((SV or {}).get("ai") or {}).get("plans", []) if x.get("on")], ensure_ascii=False) + '</script>',
                             "لوحة تحكم مالك الموقع.", index=False, wide=True))
        urls[:] = [u for u in urls if u[0] != "/owner"]
    # المساعد الذكي: مخفي (noindex وخارج القوائم وخريطة الموقع) حتى live=true في content/assistant.json
    if ASK["live"]:
        ev = json.loads((ROOT / "assistant/eval/questions.json").read_text(encoding="utf-8"))["items"]
        if any(not x["approved"] for x in ev):
            raise SystemExit("content/assistant.json: لا يُطلق المساعد قبل اعتماد كل أجوبة assistant/eval/questions.json (approved)")
        if ASK.get("members") and not (ASK.get("subs") or ASK.get("offices")):
            raise SystemExit("content/assistant.json: لا يُقصر المساعد على المشتركين (members) قبل فتح subs أو offices، وإلا أُغلق على الجميع")
        if ASK.get("subs") and ASK["limits"]["usd"] <= 80:
            raise SystemExit("content/assistant.json: لا يُفتح للمشتركين (subs) قبل رفع limits.usd بما يكفي عددهم (docs/ASSISTANT.md)")
        if not json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8")).get("privacy_assistant"):
            raise SystemExit("content/assistant.json: لا يُطلق المساعد قبل إضافة بيانه إلى سياسة الخصوصية (docs/ASSISTANT.md)")
    if AUTH_ON:
        ask_cfg = json.dumps({"live": ASK["live"], "offices": bool(ASK.get("offices")), "subs": ASK.get("subs") is True, "mic": bool(ASK.get("mic")), "keep": bool(ASK.get("keep")), "members": bool(ASK.get("members")), "upload": bool(ASK.get("upload")), "deep": bool(ASK.get("deep")), "english": bool(ASK.get("english")), "text": ASK["limits"]["text"], "endpoint": ASK["endpoint"], **({"plans": "/assistant-plans"} if SV and (SV.get("ai") or {}).get("live") else {}), "v": VER, "pro": sorted(set(ASK["pro"]) | set(_A.get("owners") or []))})
        write("/assistant", page("/assistant", "المساعد النظامي", '<h1 class="al-h1">المساعد النظامي</h1>'
                                 '<div id="al-ask"><p>جارٍ التحميل…</p><noscript>يتطلب المساعد تفعيل JavaScript.</noscript></div>'
                                 f'<script>window.ALASK={ask_cfg}</script>' + "".join(f'<script src="/static/{f}?v={VER}" defer></script>' for f in ("redact.js", "docx.js", "assistant-doc.js", "assistant.js")),
                                 "اسأل عن الأنظمة السعودية بكلامك، وتصلك الأحكام بموادها ومصادرها وحالة سريانها.", index=bool(ASK["live"]), wide=True, extra_head=f'<link rel="stylesheet" href="/static/assistant.css?v={VER}">'))
        if not ASK["live"]:
            urls[:] = [u for u in urls if u[0] != "/assistant"]
    for key, title in (("privacy", "سياسة الخصوصية"), ("disclaimer", "إخلاء المسؤولية"), ("terms", "الشروط والأحكام")):
        secs = "".join(f"<h2>{E(h)}</h2><p>{E(t)}</p>" for h, t in legal[key])
        upd = f'<p class="meta">آخر تحديث: {ardate(legal["updated"])}</p>' if legal.get("updated") else ""
        write(f"/{key}", page(f"/{key}", title, f"<h1>{title}</h1>{upd}{secs}", legal[key][1][1][:160]))

    # ---------- النسخة الإنجليزية للصفحات النظامية وصفحة المحامي ----------
    en_file = ROOT / "content/legal_en.json"
    if en_file.exists():
        EN = json.loads(en_file.read_text(encoding="utf-8"))
        ar0 = json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8"))
        if AUTH_ON and EN.get("privacy_auth"):
            auth_h = {h for h, _ in ar0["privacy_auth"]}
            keep = [en for ar, en in zip(ar0["privacy"], EN["privacy"]) if ar[0] not in auth_h]
            EN["privacy"] = keep[:1] + EN["privacy_auth"] + keep[1:]
        if SV_LIVE and EN.get("privacy_services"):
            o, n = EN.get("privacy_services_replace") or ["", ""]
            EN["privacy"] = [[h, t.replace(o, n) if o else t] for h, t in EN["privacy"]]
            k = len(EN.get("privacy_auth") or []) + 1 if AUTH_ON else 1
            EN["privacy"][k:k] = EN["privacy_services"]
        if ASK_LIVE:
            i = next((n for n, (h, _) in enumerate(EN["privacy"]) if h == EN["privacy_auth"][-2][0]), len(EN["privacy"]))
            EN["privacy"][i:i] = [x for k in ask_privacy for x in EN[k]]
        if SUP_ON:
            i = next((n for n, (h, _) in enumerate(EN["privacy"]) if h == EN["privacy_auth"][-2][0]), len(EN["privacy"]))
            EN["privacy"][i:i] = EN["privacy_support_ai" if SUP["ai"]["live"] else "privacy_support"]
        if SV_LIVE and EN.get("terms_services"):
            i = next((n for n, (h, _) in enumerate(EN["terms"]) if h == "Governing law and jurisdiction"), len(EN["terms"]))
            EN["terms"][i:i] = EN["terms_services"]
        note = '<p class="mt-note">This English version is provided for convenience. The Arabic text prevails.</p>'
        ar_link = lambda ar: f'<p><a href="{ar}" lang="ar">النص العربي</a></p>'
        def en_upd():
            try:
                d = datetime.date.fromisoformat(EN.get("updated", ""))
                return f'<p class="meta">Last updated: {d.day} {d.strftime("%B %Y")}</p>'
            except ValueError:
                return ""
        def en_page(path, ar, title, body, desc):
            h = page(path, title, f"{note}{body}{ar_link(ar)}", desc)
            h = h.replace('<html lang="ar" dir="rtl">', '<html lang="en" dir="ltr">', 1).replace('content="ar_SA"', 'content="en_US"', 1)
            alt = (f'<link rel="alternate" hreflang="ar" href="{SITE}{ar}">'
                   f'<link rel="alternate" hreflang="en" href="{SITE}{path}">')
            h = h.replace('<link rel="canonical"', alt + '<link rel="canonical"', 1)
            h = re.sub(r'<a class="lang" id="langbtn" href="[^"]*"[^>]*>EN</a>', f'<a class="lang" id="langbtn" href="{ar}" lang="ar">عربي</a>', h, count=1)
            h = re.sub(r"<body([^>]*)>", lambda m: ("<body" + (m.group(1).replace('class="', 'class="is-en ', 1) if 'class="' in m.group(1) else m.group(1) + ' class="is-en"') + ">"), h, count=1)
            write(path, h)
        paras = lambda t: "".join(f"<p>{E(x)}</p>" for x in t.split("\n\n") if x.strip())
        for key, title in (("privacy", "Privacy Policy"), ("disclaimer", "Disclaimer"), ("terms", "Terms and Conditions")):
            secs = "".join(f"<h2>{E(h)}</h2>{paras(t)}" for h, t in EN[key])
            en_page(f"/en/{key}", f"/{key}", title, f"<h1>{title}</h1>{en_upd()}{secs}", EN[key][0][1][:160])
        slug_t = {d["meta"]["slug"]: law_title(d["meta"]["titleAr"]) for d in laws}
        def en_li(x):
            ar = " · ".join(f'<a href="/saudi-laws/{enc(s)}" lang="ar" dir="rtl">{E(slug_t[s])}</a>' for s in x["slugs"][:1])
            return (f'<li data-t="{E((x["en"] + " " + x["ar"]).lower())}"><a href="{BOE_EN % x["id"]}" rel="nofollow noopener" target="_blank"><b>{E(x["en"])}</b></a>'
                    f'<small>Issued {E(x["issued"])} AH{" · Arabic text on this site: " + ar if ar else ""}</small></li>')
        def en_gone(x):  # ملغى لدى الهيئة، أو انقضى أجل نفاذ بديله بحسب content/law-status.json
            v = LL.law(LL.by_slug[x["slugs"][0]]) if LL and x["slugs"] else None
            return x.get("repealed") or bool(v and v["k"] == "repealed" and v["done"])
        live = sorted((x for x in LAWS_EN["laws"] if not en_gone(x)), key=lambda x: x["en"].lower())
        en_page("/en/laws", "/saudi-laws/", "Saudi Laws in English: Official Translations", f"""<h1>Saudi Laws in English</h1>
<p class="lead">{len(live)} Saudi laws and regulations whose English translation is published by the Bureau of Experts at the Council of Ministers. Each title opens the Bureau's own page, where the translated document can be downloaded.</p>
<ul class="en-key"><li><span class="tag t-of">Official</span> Translation published by the Bureau of Experts. It may predate the latest amendments, so check the status of each article in the Arabic text.</li>
<li><span class="tag t-mt">Machine</span> Any other page of this site can be read in English through automatic translation (the EN button). It is a reading aid and must not be relied on or quoted.</li></ul>
<p><input id="enq" type="search" placeholder="Filter by title, e.g. labor" aria-label="Filter laws by title"> <small id="enc" aria-live="polite"></small></p>
<ul class="en-laws" id="enl">{"".join(en_li(x) for x in live)}</ul>
<p class="meta">List checked against the Bureau's website on {LAWS_EN["checked"]}. This site is not affiliated with the Bureau.</p>
<script>(function(){{var q=document.getElementById('enq'),l=[].slice.call(document.querySelectorAll('#enl>li')),c=document.getElementById('enc');q.addEventListener('input',function(){{var v=q.value.trim().toLowerCase(),n=0;l.forEach(function(x){{var on=!v||x.getAttribute('data-t').indexOf(v)>-1;x.hidden=!on;if(on)n++}});c.textContent=v?n+' found':''}})}})()</script>""",
                f"{len(live)} Saudi laws and regulations with official English translations by the Bureau of Experts, linked to the Arabic text of each law.")
        A = EN.get("about") or {}
        if A:
            secs = "".join(f"<h2>{E(h)}</h2>{paras(t)}" for h, t in A.get("sections", []))
            en_page("/en/about", "/about", A.get("title", "About"),
                    f'<h1>Sami Shaker Awad Al-Talhi</h1><p class="meta">Licensed to practise law under licence no. {LAWYER_LIC}; notary licence no. {NOTARY_LIC}</p>'
                    f'<p class="lead">{E(A.get("lead", ""))}</p>{secs}', A.get("lead", "")[:160])
        for ar in ("/privacy", "/disclaimer", "/terms") + (("/about",) if A else ()):
            fp = OUT / f"{ar.strip('/')}.html"
            if fp.exists():
                h = fp.read_text(encoding="utf-8")
                h = re.sub(r'(<a class="lang" id="langbtn" href=")[^"]*(")', lambda m: m.group(1) + "/en" + ar + m.group(2), h, count=1)
                h = h.replace('<link rel="canonical"', f'<link rel="alternate" hreflang="ar" href="{SITE}{ar}"><link rel="alternate" hreflang="en" href="{SITE}/en{ar}"><link rel="canonical"', 1)
                fp.write_text(h, encoding="utf-8")
    # ---------- صفحات الخدمات والاشتراك وطلب الخدمة (SV_LIVE: انظر أعلى الملف) ----------
    if SV:
        hid = "" if SV_LIVE else ('<p class="note" role="status">هذه الصفحة غير مفعّلة بعد: الخدمات المدفوعة تبدأ بعد اكتمال متطلبات الإطلاق '
                                  '(تفعيل بوابة الدفع باسم الشركة واعتماد عقد الأتعاب)، ولا تُقبل طلبات قبل ذلك.</p>')
        pre = (f'<p class="note">تُقدَّم الخدمات المدفوعة من {E(SV["provider"])} (السجل التجاري: {E(SV["provider_cr"])})، '
               f'بإشراف {LAWYER}، {LAWYER_LINE}. ولا تقوم علاقة محامٍ بموكل إلا بعد قبول الطلب كتابةً وتوقيع عقد الأتعاب. '
               + (f'العنوان: {E(SV["address"])}. ' if SV.get("address") else "")
               + (f'التواصل: {E(SV["contact"])}. ' if SV.get("contact") else "")
               + (f'طريقة الدفع: {E(SV["payment"])}. ' if SV.get("payment") else "")
               + 
               f'وتسري <a href="/terms">الشروط والأحكام</a> و<a href="/privacy">سياسة الخصوصية</a>.</p>')
        pol = (f'<p class="note">يرد المحامي على الطلب بالقبول أو الاعتذار خلال {E(SV.get("reply_days", ""))}، ثم يُرسل عقد الأتعاب. '
               f'الإلغاء والاسترداد: {E(SV.get("cancel", ""))} ولا يتضمن أي عمل ضمان نتيجة.</p>')
        pre += pol
        cards_sv = "".join(f'<div class="svc-card"><h2>{E(x["title"])}</h2><p>{E(x["desc"])}</p>'
                           + (f'<p><b>لا تشمل:</b> {E(x["out"])}</p>' if x.get("out") else "")
                           + (f'<p><b>المستندات المطلوبة:</b> {E(x["docs"])}</p>' if x.get("docs") else "")
                           + f'<p class="svc-price">الأتعاب: {E(x["price"])}</p><p class="meta">التسليم: {E(x["time"])}</p>'
                           f'<p><a class="btn ghost" href="/request?s={E(x["id"])}" rel="nofollow">اطلب هذي الخدمة</a></p></div>' for x in SV["services"])
        write("/services", page("/services", "الخدمات القانونية", f"<h1>الخدمات القانونية</h1><p class=\"lead\">حيّاك الله. اختر الخدمة اللي تحتاجها، وأتعابها ومدتها مكتوبة قدامك قبل ما تطلب. وما يلزمك شي إلا بعد ما نقبل طلبك وتوافق أنت على العقد.</p>{hid}<div class=\"svc-grid\">{cards_sv}</div>"
                                f'<h2>مو متأكد أي خدمة تناسبك؟</h2><p>اكتب لنا وش صار معك ووش تبغى توصل له، ونرد عليك خلال {E(SV.get("reply_days", ""))}.</p><p><a class="btn" href="/request" rel="nofollow">اطلب الخدمة</a></p>{pre}', "استشارة قانونية مكتوبة أو هاتفية، وصياغة العقود والمذكرات ومراجعتها، والإنذارات، والترافع أمام المحاكم السعودية، بأتعاب معلنة قبل الطلب.", index=SV_LIVE))
        # بطاقتان: البرنامج وحده، والبرنامج مع الاستشارات، وفي كل بطاقة الشهري والسنوي. الأسعار والمقاعد من services.json وoffice.json
        _pl = {x["id"]: x for x in SV["plans"]}
        _seat = {x["id"]: x["seats"] for x in OF["plans"]} if OF else {}

        def plan_card(m, y, t, lead, gives):
            opt = "".join(f'<a class="op-pr" href="/request?s={i}" rel="nofollow"><span>{nm}</span><b>{E(_pl[i]["price"].rsplit(" ", 1)[0])}</b>'
                          + (f'<small>حتى {_op.WORD[_seat[i]]} مستخدمين</small>' if i in _seat else "") + '<em>اشترك</em></a>' for i, nm in ((m, "شهري"), (y, "سنوي")))
            return (f'<div class="svc-card"><h2>{t}</h2><p>{lead}</p><ul>{"".join(f"<li>{g}</li>" for g in gives)}</ul>'
                    f'<div class="op-prs">{opt}</div></div>')
        _prog = f'{E(OF["name"]) if OF else "البرنامج"} كامل، ومعه صفحة لكل عميل. <a href="/law-office">تفاصيل البرنامج</a>'
        cards_pl = (plan_card("plan-office-m", "plan-office-y", "البرنامج وحده", "للمكتب اللي يبغى يرتّب شغله وقضاياه.", [_prog, "بدون استشارات", "والسنوي بسعر عشرة أشهر"])
                    + plan_card("plan-monthly", "plan-yearly", "البرنامج مع الاستشارات", "للمكتب أو المنشأة أو الفرد اللي يحتاج رأي قانوني كل شهر.",
                                [_prog, "استشارتان مكتوبتان قصيرتان كل شهر، حتى صفحة لكل وحدة", "استشارة هاتفية 30 دقيقة كل شهر", "خصم 15% على بقية الخدمات", "وفي السنوي: سعر عشرة أشهر، ومراجعة عقد حتى 15 صفحة دون مقابل"]))
        trial_pl = ""
        if OF and SV_LIVE:  # التجربة قبل الاشتراك: النص نفسه في الرئيسية (tools/home.py)
            trial_pl = (f'<section class="svc-card tr-box"><h2>جرّب 24 ساعة قبل ما تشترك</h2>{_hm.trial_box(OF)[0]}'
                        '<p><a class="btn" href="/office" rel="nofollow">ابدأ تجربة 24 ساعة</a> <a class="btn ghost" href="/office?demo=1" rel="nofollow">شوف البرنامج ببيانات افتراضية</a></p></section>')
        sub_faq = [("كيف أشترك؟", f"تختار المدة وترسل الطلب من حسابك، ونرد عليك خلال {SV['reply_days']}. بعدها تقرا العقد وتوافق عليه من صفحة طلبك، وتوصلك طريقة السداد، ونفعّل الاشتراك على حسابك نفسه. والدفع داخل الموقع ما تفعّل إلى الآن."),
                   ("أي اشتراك يناسبني؟", "إذا تبغى ترتّب شغل مكتبك وبس، خذ البرنامج وحده. وإذا تحتاج رأي قانوني كل شهر، لمكتبك أو لمنشأتك أو لنفسك، خذ البرنامج مع الاستشارات."),
                   ("بيانات التجربة تنتقل معي للاشتراك؟", "نعم. نفعّل الاشتراك على مكتبك نفسه، بكل اللي دخّلته فيه."),
                   ("وش يبقى لي إذا انتهى الاشتراك؟", "تتوقف الإضافة والتعديل، وتقدر تقرا بياناتك وتصدّرها وتحذفها. وما نحذف بيانات مكتبك إلا بعد إشعارك بالبريد ومرور تسعين يومًا على الإشعار."),
                   ("لو ما استعملت استشارات الشهر، تترحّل؟", "لا. حصة كل شهر تنتهي بنهايته.")]
        tbl = _op.compare(OF, SV) if OF and SV_LIVE else ""
        write("/subscription", page("/subscription", "الاشتراك الشهري والسنوي لمكاتب المحاماة والأفراد", f'<h1>الاشتراك</h1><p class="lead">خذ {E(OF["name"]) if OF else "الخدمات القانونية"} وحده، أو خذه مع استشارات قانونية كل شهر. شهري أو سنوي، على راحتك.</p>{hid}<div class="svc-grid op-g2">{cards_pl}</div>'
                                    + (f"<h2>وش الفرق بينها؟</h2>{tbl}" if tbl else "") + trial_pl + f"<h2>أسئلة عن الاشتراك</h2>{_op.faqs(sub_faq)}{pre}"
                                    '<p class="note">يُجدَّد الاشتراك بعد إشعارك قبل التجديد، ويمكنك إلغاؤه فيسري الإلغاء في نهاية المدة الجارية.</p>',
                                    "اشتراك شهري أو سنوي في برنامج إدارة مكاتب المحاماة وحده، أو مع استشارتين مكتوبتين واستشارة هاتفية كل شهر وخصم على بقية الخدمات. وتجربة 24 ساعة دون بيانات دفع.",
                                    jsonld=[_op.ld_faq(sub_faq)], index=SV_LIVE, extra_head=OP_CSS))
        if OF:
            build_office()
        # باقات المساعد المستقلة (services.json: ai). لا صفحة لها ولا أسعار قبل فتحها
        AI = SV.get("ai") or {}
        ai_on = [x for x in AI.get("plans", []) if x.get("on")] if AI.get("live") else []
        if AI.get("live") and not (SV_LIVE and ASK["live"] and ASK.get("subs") and ai_on):
            raise SystemExit("services.json: لا تُفتح باقات المساعد (ai.live) قبل فتح الخدمات والمساعد وsubs في content/assistant.json، وظهور باقة واحدة على الأقل")
        if ai_on:
            cards_ai = "".join(f'<div class="svc-card"><h2>{E(x["title"])}</h2><p>{E(x["for"])}</p>'
                               f'<p>نحو {x["from"]:,} إلى {x["to"]:,} سؤالًا في الشهر، بحسب طول السؤال وتركيبه.</p>'
                               f'<p class="svc-price">{x["month"]:,} ريالًا شهريًا</p><p class="meta">أو {x["year"]:,} ريالًا سنويًا، وهو سعر عشرة أشهر</p>'
                               f'<p><a class="btn" href="/request?s=ai-{x["id"]}-m" rel="nofollow">اشترك شهريًا</a> <a class="btn ghost" href="/request?s=ai-{x["id"]}-y" rel="nofollow">اشترك سنويًا</a></p></div>' for x in ai_on)
            terms_ai = "".join(f"<h3>{E(h)}</h3><p>{E(t)}</p>" for h, t in AI["terms"])
            write("/assistant-plans", page("/assistant-plans", "باقات المساعد النظامي",
                  '<h1>باقات المساعد النظامي</h1><p class="lead">اسأل بكلامك، وتصلك الأحكام بموادها وأحكام المحاكم فيها، ورابط كل نص في الموقع لتراجعه.</p>'
                  f'<div class="svc-grid">{cards_ai}</div>'
                  '<p class="note">الجواب في كل الباقات واحد في مصادره وتحققه، والفرق في الحصة. والاشتراك في الموقع يشمل حصة من المساعد يتقاسمها أعضاء المكتب: <a href="/subscription">تفاصيل الاشتراك</a>. والبحث في الأنظمة والأحكام متاح للجميع بلا اشتراك.</p>'
                  f'<h2 id="terms">شروط الباقات</h2>{terms_ai}<p>وتسري <a href="/terms">الشروط والأحكام</a> و<a href="/privacy">سياسة الخصوصية</a>. طريقة الدفع: {E(SV.get("payment", "").replace("عقد الأتعاب", "شروط الباقة"))}.</p><p class="meta">إصدار الشروط: {E(AI["ver"])}</p>',
                  "باقات شهرية وسنوية لسؤال المساعد النظامي عن الأنظمة السعودية وأحكام المحاكم بمصادرها."))
        # نموذج الطلب: يكتب في Firestore requests/{id} (قواعده في firestore.rules)، ويتابعه المالك من تبويب «الطلبات» في /owner.
        # لا دفع إلكتروني فيه: يُتفق على الأتعاب ويُوقَّع العقد بعد قبول الطلب.
        # عقد الأتعاب الإلكتروني للخدمات الثابتة: content/fee-agreement.md (يُضاف عند الإطلاق بعد اعتماده، ولا يُرفع مسودةً إلى المستودع العام).
        # يُعرض في /fee-agreement (noindex)، ويوافق عليه العميل من «طلباتك» بعد قبول طلبه، ويُحفظ إصدار النص (fee) مع الموافقة.
        fee_md = ROOT / "content/fee-agreement.md"
        fee_ver = ""
        if fee_md.exists():
            fee_txt = fee_md.read_text(encoding="utf-8")
            fee_ver = __import__("hashlib").md5(fee_txt.encode()).hexdigest()[:10]
            write("/fee-agreement", page("/fee-agreement", "عقد الأتعاب للخدمات الثابتة",
                                         f'{hid}<article class="post">{markdown.markdown(fee_txt)}</article><p class="meta">إصدار النص: {fee_ver}</p>',
                                         "عقد الأتعاب للخدمات القانونية الثابتة.", index=False))
            urls[:] = [u for u in urls if u[0] != "/fee-agreement"]
        elif SV_LIVE:
            raise SystemExit("services.json: live=true مرفوض قبل إضافة content/fee-agreement.md المعتمد")
        req_cfg = json.dumps({"live": SV_LIVE, "fee": fee_ver, "days": SV.get("reply_days", ""), "services": [{"id": x["id"], "t": x["title"], "p": x["price"], "w": x["time"]} for x in SV["services"]],
                              "plans": [{"id": x["id"], "t": f'{x["title"]} ({x["price"]})', "p": x["price"], "d": (OF["line"].get(x["id"], "") + " " if OF else "") + x["desc"]} for x in SV.get("plans", [])],
                              "help": [{"id": "support", "t": "بلاغ عن الموقع (دون أتعاب)"}],
                              **({"aiv": AI["ver"], "ai": [{"id": f'ai-{x["id"]}-{k}', "t": f'باقة المساعد {x["title"]}، {w} ({x[p]:,} ريالًا)'} for x in ai_on for k, w, p in (("m", "شهريًا", "month"), ("y", "سنويًا", "year"))]} if ai_on else {})}, ensure_ascii=False)
        req = (f'<h1>اطلب خدمة قانونية</h1><p class="lead">اكتب لنا وش تحتاج، ونرد عليك بالقبول أو الاعتذار خلال {E(SV.get("reply_days", ""))}. وإرسال الطلب ما يلزمك بأي مبلغ.</p>{hid}{pre}'
               '<div id="al-req" class="acc-card"><p>جارٍ التحميل…</p><noscript>يتطلب النموذج تفعيل JavaScript.</noscript></div>'
               '<p class="note">لا تُرسل في الطلب أرقام هوية أو حسابات بنكية أو كلمات مرور. يُعامل الطلب بسرية، '
               'ولا يُعد إرساله قبولًا للتوكيل ولا التزامًا بأتعاب.</p>'
               f'<script>window.ALREQ={req_cfg}</script><script src="/static/request.js?v={VER}" defer></script>')
        write("/request", page("/request", "اطلب خدمة قانونية", req, "أرسل طلب خدمة قانونية.", index=SV_LIVE))
        if not SV_LIVE:
            urls[:] = [u for u in urls if u[0] not in ("/services", "/subscription", "/request")]
        else:
            urls[:] = [u for u in urls if u[0] != "/request"]

    if SUP_ON:
        from tools import support as SUPPORT
        sup = SUPPORT.build(SUP, SV, OF, ASK, _A, {"phone": PHONE, "tel": PHONE_INTL, "company": COMPANY, "kind": COMPANY_KIND, "cr": CR_NO, "city": CITY, "lawyer": LAWYER_FULL, "license": LAWYER_LINE})
        office_data("support", {"v": VER, **sup})

    # ---------- تحويل الروابط القديمة ----------
    for old, new in (("/consultation", "/contact"), ("/consultations", "/contact"),
                     ("/lawyer", "/about"), ("/advanced-search", "/articles/")):
        (OUT / f"{old.strip('/')}.html").write_text(
            f'<!DOCTYPE html><html lang="ar"><head><meta charset="utf-8"><title>{NAME}</title>'
            f'<link rel="canonical" href="{SITE}{new}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={new}"></head><body><a href="{new}">انتقل</a></body></html>',
            encoding="utf-8")

    idx = [{"t": a["title"], "d": a["description"], "u": "/articles/" + a["slug"], "c": cats.get(a["category"], {}).get("nameAr", "")} for a in arts]
    idx += [{"t": law_title(d["meta"]["titleAr"]), "d": (d["meta"].get("descriptionAr") or "")[:200], "u": "/saudi-laws/" + d["meta"]["slug"], "c": "نظام"} for d in laws]
    (OUT / "search-index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    # حاسبة مكافأة نهاية الخدمة (نظام العمل م84–م88)
    LW = "/saudi-laws/" + enc("نظام_العمل_ولائحته_التنفيذية")
    ar = lambda n: f'<a class="lawref" href="{LW}#a{n}">المادة ({n})</a>'
    calc_faq = [
        ("كيف تُحسب مكافأة نهاية الخدمة في نظام العمل السعودي؟",
         "أجر نصف شهر عن كل سنة من السنوات الخمس الأولى، وأجر شهر عن كل سنة بعدها، ويُتخذ الأجر الأخير أساسًا للحساب، وتُحسب أجزاء السنة بنسبة ما قضاه العامل منها في العمل (المادة 84 من نظام العمل)."),
        ("كم يستحق العامل من المكافأة إذا استقال؟",
         "لا شيء إذا قلت خدمته عن سنتين متتاليتين، وثلث المكافأة من سنتين إلى خمس سنوات، وثلثاها إذا زادت على خمس ولم تبلغ عشر سنوات، وكاملة إذا بلغت عشر سنوات فأكثر (المادة 85)."),
        ("متى يستحق المستقيل المكافأة كاملة رغم قصر خدمته؟",
         "إذا ترك العمل لقوة قاهرة خارجة عن إرادته، وكذلك العاملة إذا أنهت العقد خلال ستة أشهر من عقد زواجها أو ثلاثة أشهر من وضعها (المادة 87)."),
        ("كيف يُحسب التعويض عن الفصل لسبب غير مشروع؟",
         "ما لم يحدد العقد تعويضًا: أجر خمسة عشر يومًا عن كل سنة خدمة في العقد غير محدد المدة، وأجر المدة الباقية في العقد محدد المدة، ولا يقل التعويض عن أجر شهرين (المادة 77)."),
        ("هل أستحق أجر الإجازات التي لم أستعملها؟",
         "نعم، يستحق العامل أجر أيام الإجازة المستحقة التي لم يستعملها إذا ترك العمل، وأجر الإجازة عن أجزاء السنة بنسبة ما قضاه منها في العمل (المادة 111)."),
        ("متى تُصرف المكافأة؟",
         "خلال أسبوع على الأكثر من انتهاء العلاقة إذا أنهاها صاحب العمل، وخلال أسبوعين إذا أنهاها العامل، ولصاحب العمل أن يحسم أي دين مستحق له بسبب العمل (المادة 88)."),
        ("هل تُحسب مكافأة نهاية الخدمة على الراتب الأساسي أم الإجمالي؟",
         "تُحسب على الأجر الأخير (المادة 84)، والأجر في نظام العمل هو الأجر الفعلي: الأجر الأساسي مضافًا إليه البدلات والزيادات المستحقة كبدل السكن والنقل (المادة 2)."),
        ("كم مكافأة نهاية الخدمة بعد خمس سنوات؟",
         "إذا انتهت العلاقة بغير الاستقالة: نصف أجر شهر عن كل سنة، أي أجر شهرين ونصف (المادة 84). وفي الاستقالة يستحق العامل ثلث ذلك (المادة 85)."),
        ("كم مكافأة نهاية الخدمة إذا استقلت بعد ثلاث سنوات؟",
         "ثلث المكافأة: فمن أجره 8,000 ريال تكون مكافأته الكاملة 12,000 ريال (نصف شهر × 3 سنوات)، ويستحق ثلثها 4,000 ريال (المادتان 84 و85)."),
        ("هل تقبل الحاسبة التاريخ الهجري؟",
         "نعم، تُدخل تواريخ بداية الخدمة ونهايتها بالهجري أو الميلادي وفق تقويم أم القرى، ويمكن حساب سنوات الخدمة بالسنة الهجرية إذا نص العقد عليها."),
        ("هل يحق لصاحب العمل حسم السلف من مكافأة نهاية الخدمة؟",
         "لصاحب العمل أن يحسم أي دين مستحق له بسبب العمل من المبالغ المستحقة للعامل (المادة 88)، والحاسبة تتيح إدخال هذه الديون لتُحسم من الصافي."),
        ("هل هذه الحاسبة رسمية؟",
         "لا، هي حاسبة توعوية تقديرية مبنية على نصوص نظام العمل. وللتحقق الرسمي توجد حاسبة مكافأة نهاية الخدمة لدى وزارة الموارد البشرية والتنمية الاجتماعية ومنصة قوى، والعبرة بالعقد وما تقرره الجهة المختصة."),
    ]
    calc = f"""{crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("الحاسبة العمالية", None)])[0]}
<article class="post calc">
<h1>حاسبة نهاية الخدمة: حساب مكافأة نهاية الخدمة وكل المستحقات وفق نظام العمل السعودي</h1>
<p class="lead">احسب حقك التقديري: مكافأة نهاية الخدمة، وأجر الإجازات غير المستعملة، والأجور المتأخرة، والأجر الإضافي، وتعويض مهلة الإشعار، والتعويض عن الإنهاء لسبب غير مشروع، مع موعد التسوية، وفق {ar(84)} وما بعدها من نظام العمل.</p>
<form id="eosf" class="eos" data-law="{LW}" onsubmit="return false">
<fieldset><legend>1. الأجر</legend>
<div class="row2"><label>الأجر الأساسي الشهري<input id="wb" type="number" min="0" step="any" inputmode="decimal" placeholder="مثال: 6000"></label>
<label>بدل السكن<input id="wh" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>بدل النقل<input id="wt" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>بدلات أخرى ثابتة<input id="wo" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label></div>
<p class="wtot">الأجر الإجمالي الشهري (أساس الحساب): <b id="wtot">—</b></p>
<details><summary>أجري متغير (عمولات أو نسب)</summary><label>إجمالي ما تقاضيته في آخر 12 شهرًا<input id="wy" type="number" min="0" step="any" inputmode="decimal" placeholder="اختياري"></label>
<small>يُحسب حينئذ متوسط الأجر الشهري. ويجوز الاتفاق على استبعاد العمولات والنسب من أجر حساب المكافأة ({ar(86)}).</small></details>
</fieldset>
<fieldset><legend>2. العقد والخدمة</legend>
<div class="row2"><label>نوع العقد<select id="ct"><option value="open">غير محدد المدة</option><option value="fixed">محدد المدة</option></select></label>
<label>سبب انتهاء العلاقة<select id="r"></select></label>
<label>السنة المعتمدة في العقد لحساب المدة<select id="yb"><option value="g">ميلادية</option><option value="h">هجرية (إذا نص عليها العقد)</option></select></label>
<label>تاريخ بداية الخدمة<input id="d1" type="date"></label>
<label>تاريخ انتهاء الخدمة<input id="d2" type="date"></label>
<label id="rem">تاريخ انتهاء العقد الأصلي (للعقد محدد المدة)<input id="d3" type="date"></label>
<label>أيام الإجازة بدون أجر فيما زاد على 20 يومًا في كل إجازة (تُخصم من المدة، م116)<input id="unpaid" type="number" min="0" step="1" inputmode="numeric" placeholder="0"></label></div>
</fieldset>
<fieldset><legend>3. مستحقات أخرى (اختيارية)</legend>
<div class="row2"><label>رصيد الإجازة السنوية غير المستعمل (يوم)<input id="leave" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>أجور متأخرة: عدد الأشهر<input id="backm" type="number" min="0" step="1" inputmode="numeric" placeholder="0"></label>
<label>أجور متأخرة: عدد الأيام<input id="backd" type="number" min="0" step="1" inputmode="numeric" placeholder="0"></label>
<label>ساعات العمل الإضافي غير المدفوعة<input id="oth" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>ساعات العمل اليومية الفعلية<select id="dh">{"".join(f'<option{" selected" if h == 8 else ""}>{h}</option>' for h in range(4, 13))}</select></label>
<label>أيام مهلة الإشعار التي لم تُراعَ (عقد غير محدد المدة)<input id="notice" type="number" min="0" step="1" inputmode="numeric" placeholder="0"></label>
<label>ديون لصاحب العمل بسبب العمل كالسلف (تُحسم، م88)<input id="dues" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label></div>
</fieldset>
<button type="button" id="go">احسب المستحقات</button>
</form>
<div id="out" class="eos-out" aria-live="polite" hidden></div>
<h2>أمثلة محلولة لحساب مكافأة نهاية الخدمة</h2>
<div class="tw"><table class="mw-t ex-t"><thead><tr><th>الحالة</th><th>طريقة الحساب</th><th>المكافأة</th></tr></thead><tbody>
<tr><td>انتهاء العقد بعد 7 سنوات، والأجر الفعلي 10,000 ريال (أساسي 7,000 + سكن 2,500 + نقل 500)</td><td>(5,000 × 5) + (10,000 × 2)</td><td>45,000 ريال</td></tr>
<tr><td>الحالة نفسها لكن بالاستقالة</td><td>45,000 × 2/3 لأن الخدمة أكثر من 5 سنوات وأقل من 10 ({ar(85)})</td><td>30,000 ريال</td></tr>
<tr><td>استقالة بعد 3 سنوات، والأجر 8,000 ريال</td><td>(4,000 × 3) × 1/3</td><td>4,000 ريال</td></tr>
<tr><td>فصل دون سبب مشروع بعد 4 سنوات في عقد غير محدد المدة، والأجر 6,000 ريال</td><td>مكافأة (3,000 × 4) = 12,000، وتعويض {ar(77)}: 15 يومًا × 200 × 4 = 12,000</td><td>24,000 ريال</td></tr>
</tbody></table></div>
<p>الأجر اليومي في الأمثلة هو الأجر الشهري مقسومًا على 30، لأن الشهر في نظام العمل ثلاثون يومًا ({ar(2)}). أدخل بياناتك في الحاسبة أعلاه لتحصل على حسابك مفصلًا، وتطبعه أو تحفظه ملف PDF.</p>
<p>للشرح الكامل: <a href="/articles/end-of-service-calculation-saudi">كيف تحسب مكافأة نهاية الخدمة في السعودية؟ الطريقة خطوة بخطوة مع أمثلة</a>.</p>
<h2>كيف تُحسب المستحقات؟</h2>
<ul>
<li><strong>مكافأة نهاية الخدمة:</strong> نصف أجر شهر عن كل سنة من السنوات الخمس الأولى، وأجر شهر عن كل سنة بعدها، وأجزاء السنة بنسبتها، على أساس الأجر الأخير ({ar(84)}).</li>
<li><strong>الاستقالة:</strong> لا مكافأة قبل سنتين متتاليتين، والثلث من سنتين إلى خمس، والثلثان فوق خمس وأقل من عشر، وكاملة من عشر سنوات ({ar(85)}). وتُستحق كاملة للقوة القاهرة، وللعاملة خلال 6 أشهر من زواجها أو 3 أشهر من وضعها ({ar(87)}).</li>
<li><strong>لا مكافأة:</strong> عند الفسخ في إحدى حالات {ar(80)}، ومنها الإنهاء خلال فترة التجربة ({ar(53)}).</li>
<li><strong>أجر الإجازة:</strong> يستحق العامل أجر أيام الإجازة التي لم يستعملها عند تركه العمل، وأجزاء السنة بنسبتها ({ar(111)}). والإجازة 21 يومًا على الأقل، و30 يومًا بعد خمس سنوات متصلة ({ar(109)}).</li>
<li><strong>الأجر الإضافي:</strong> أجر الساعة مضافًا إليه 50% من الأجر الأساسي ({ar(107)} بعد تعديل 1446هـ).</li>
<li><strong>مهلة الإشعار:</strong> في العقد غير محدد المدة 60 يومًا إذا أنهى صاحب العمل و30 يومًا إذا أنهى العامل ({ar(75)})، ومن لم يراعها يدفع أجر المدة ({ar(76)}).</li>
<li><strong>الإنهاء لسبب غير مشروع:</strong> ما لم يحدد العقد تعويضًا: أجر 15 يومًا عن كل سنة في العقد غير محدد المدة، وأجر المدة الباقية في العقد محدد المدة، وبحد أدنى أجر شهرين ({ar(77)}).</li>
<li><strong>موعد التسوية:</strong> أسبوع إذا أنهى صاحب العمل العلاقة، وأسبوعان إذا أنهاها العامل ({ar(88)}).</li>
</ul>
<p class="note">الحاسبة تقديرية. تحسب الأجر اليومي بقسمة الأجر الشهري على 30، وتقبل التواريخ بالتقويمين الميلادي والهجري (أم القرى)، وتحسب السنوات بالسنة الميلادية أو الهجرية بحسب ما ينص عليه العقد. ولا تشمل حسم اشتراكات التأمينات الاجتماعية. والعبرة بالعقد والوقائع وما تقرره الجهة المختصة. النصوص من <a href="{LW}">نظام العمل في مكتبة الأنظمة</a> وتعديلاته المنشورة في أم القرى عام 1446هـ.</p>
<a class="toolcta" href="/templates/end-of-service-claim">بعد الحساب: جهّز خطاب مطالبة صاحب العمل بمستحقاتك ←</a>
<section class="faq"><h2>أسئلة شائعة</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in calc_faq)}</section>
{share(SITE + "/tools/end-of-service", "الحاسبة العمالية: مكافأة نهاية الخدمة وكل المستحقات", "شارك الحاسبة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/eos.js?v={VER}" defer></script>"""
    calc_ld = [crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("الحاسبة العمالية", None)])[1]] + [
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "الحاسبة العمالية: مكافأة نهاية الخدمة والمستحقات", "url": SITE + "/tools/end-of-service", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/static/img/logo-300.png"}, "author": {"@type": "Organization", "name": NAME, "url": SITE + "/about"}, "dateModified": TODAY, "image": SITE + "/static/img/og-eos.jpg",
         "alternateName": ["حاسبة نهاية الخدمة", "حاسبة مكافأة نهاية الخدمة", "حساب نهاية الخدمة السعودية"],
         "description": "حساب مكافأة نهاية الخدمة وأجر الإجازات والأجر الإضافي وتعويض الإشعار والفصل وفق نظام العمل السعودي، بالتاريخ الهجري والميلادي.",
         "featureList": ["مكافأة نهاية الخدمة للاستقالة وانتهاء العقد والفصل", "التاريخ الهجري والميلادي", "أجر الإجازات والأجر الإضافي", "تعويض المادة 77 ومهلة الإشعار", "تفصيل حسابي وطباعة PDF"],
         "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in calc_faq]}]
    write("/tools/end-of-service", page("/tools/end-of-service", f"حاسبة نهاية الخدمة {YEAR} | حساب مكافأة نهاية الخدمة في السعودية", calc,
          "حاسبة مكافأة نهاية الخدمة مجانية وفق نظام العمل السعودي: الاستقالة وانتهاء العقد والفصل، مع الإجازات والأجر الإضافي والتعويض، بالتاريخ الهجري والميلادي وطباعة PDF.", "/static/img/og-eos.jpg", calc_ld, full_title=True), TODAY)
    # ---------- حاسبة المواريث (نظام الأحوال الشخصية م197–245) ----------
    PSL = "/saudi-laws/" + enc("نظام_الأحوال_الشخصية")
    pa = lambda n: f'<a class="lawref" href="{PSL}#a{n}">المادة ({n})</a>'
    def hf(k, label, mx=20, one=False):
        if one:
            return f'<label class="hr">{label}<select id="{k}" data-heir><option value="0">لا</option><option value="1">نعم</option></select></label>'
        return f'<label class="hr">{label}<input id="{k}" data-heir type="number" min="0" max="{mx}" step="1" value="0" inputmode="numeric"></label>'
    grp = lambda t, items, open_=True: f'<details class="hg"{" open" if open_ else ""}><summary>{t}</summary><div class="hgrid">{"".join(items)}</div></details>'
    mw_faq = [
        ("كيف تُقسم التركة قبل الإرث؟", "يُبدأ بتجهيز الميت بالمعروف، ثم قضاء ديونه، ثم تنفيذ وصيته، ثم يقسم الباقي على الورثة (المادة 198 من نظام الأحوال الشخصية)."),
        ("هل يحجب الجد الإخوة في النظام السعودي؟", "نعم، يكون ميراث الجد مثل ميراث الأب ويحجب الإخوة، وإذا انحصر الورثة في أحد الزوجين وأم وجد أخذت الأم ثلث كل التركة (المادة 212)."),
        ("ما العول والرد؟", "العول: إذا زادت الفروض على التركة نقصت الأنصبة بنسبة فروضها (المادة 230). والرد: إذا بقي شيء بعد الفروض ولا عاصب رُد على أصحاب الفروض غير الزوجين، ولا يرد على أحد الزوجين إلا إذا لم يوجد وارث غيره ولا ذوو أرحام (المادة 231)."),
        ("متى يرث ذوو الأرحام وكيف؟", "يرثون إذا لم يوجد صاحب فرض ولا عاصب، أو وجد أحد الزوجين وحده، ويُنزل كل منهم منزلة من أدلى به دون تفضيل الذكر على الأنثى (المواد 234 و235)."),
        ("كيف يُحسب نصيب الحمل؟", "يوقف للحمل أوفر النصيبين على تقدير الذكورة أو الأنوثة أو التعدد بحسب التقرير الطبي، ويعطى باقي الورثة أقل النصيبين حتى الوضع (المادة 240)."),
        ("كم تبلغ الوصية؟", "تنفذ الوصية في حدود ثلث التركة، وما زاد يوقف على إجازة الورثة، ولا وصية لوارث إلا بإجازة باقي الورثة بعد الوفاة (المادتان 190 و179)."),
        ("كم نصيب الزوجة من الميراث؟", "الربع إذا لم يكن للزوج فرع وارث، والثمن إذا كان له فرع وارث، وتشترك الزوجات عند تعددهن في هذا الفرض (المادة 210 من نظام الأحوال الشخصية)."),
        ("كم نصيب الزوج من ميراث زوجته؟", "النصف إذا لم يكن للزوجة فرع وارث، والربع إذا كان لها فرع وارث (المادة 209)."),
        ("كم نصيب البنت من ميراث أبيها؟", "النصف للبنت الواحدة، والثلثان للبنتين فأكثر، إذا لم يوجد ابن للميت. فإن وجد ابن ورثوا الباقي تعصيبًا، للذكر مثل حظ الأنثيين (المادة 215)."),
        ("كم نصيب الأم من الميراث؟", "السدس إذا كان للميت فرع وارث أو اثنان فأكثر من الإخوة، والثلث في غير ذلك، ولها ثلث الباقي في العمريتين (المادة 213)."),
        ("هل ترث الأخت مع البنت؟", "نعم، الأخت الشقيقة أو لأب مع البنت أو بنت الابن عصبة مع الغير، فتأخذ الباقي بعد الفروض (المادة 226)."),
        ("هل حاسبة المواريث رسمية؟", "لا، هي حاسبة توعوية تقديرية مبنية على نصوص نظام الأحوال الشخصية. والمرجع الرسمي صك حصر الورثة، وتقدم وزارة العدل خدمة حساب المواريث عبر منصة ناجز."),
    ]
    mw = f"""{crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("حاسبة المواريث", None)])[0]}
<article class="post calc">
<h1>حاسبة المواريث: حساب الميراث وتقسيم التركة وفق نظام الأحوال الشخصية السعودي</h1>
<p class="lead">اعرف نصيب كل وارث بالكسر والنسبة والمبلغ، مع الحجب والعول والرد وذوي الأرحام والحمل، وحل مفصل بأصل المسألة وتصحيحها، وكل حكم مربوط بمادته من {pa(197)} وما بعدها.</p>
<form id="mw" class="eos mw" data-law="{PSL}" onsubmit="return false">
<fieldset><legend>1. التركة (اختياري لحساب المبالغ)</legend>
<p class="hint">أضف أموال المتوفى بأنواعها: نقد، وعقار، وأسهم، وحصص، وذهب، ومركبات، وغيرها، بقيمتها التقديرية، وكميتها إن شئت، لتظهر حصة كل وارث من كل عنصر.</p>
<div id="est-items" class="items"></div>
<p class="wtot"><button type="button" id="add-item" class="sec">+ إضافة مال آخر</button> مجموع قيمة التركة: <b id="est-total">—</b></p>
<input id="est" type="hidden">
<div class="row2"><label>مصاريف تجهيز الميت<input id="fun" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>الديون<input id="debt" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label>الوصية (مبلغ)<input id="will" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label></div>
<label class="chk"><input id="willheir" type="checkbox"> الوصية لأحد الورثة</label>
<label class="chk"><input id="willok" type="checkbox"> أجاز الورثة الوصية كلها بعد الوفاة</label>
</fieldset>
<fieldset><legend>2. الورثة الأحياء وقت الوفاة</legend>
<label>جنس المتوفى<select id="sex"><option value="m">ذكر</option><option value="f">أنثى</option></select></label>
{grp("الزوجية", [f'<span id="row-wife">{hf("wife", "عدد الزوجات", 4)}</span>', f'<span id="row-husband">{hf("husband", "الزوج", one=True)}</span>'])}
{grp("الأصول", [hf("father", "الأب", one=True), hf("mother", "الأم", one=True), hf("grandfather", "الجد أبو الأب", one=True), hf("gm_m", "الجدة أم الأم", one=True), hf("gm_f", "الجدة أم الأب", one=True), hf("gm_ff", "الجدة أم أبي الأب", one=True)])}
{grp("الفروع", [hf("son", "الأبناء"), hf("daughter", "البنات"), hf("sson", "أبناء الابن"), hf("sdau", "بنات الابن"), hf("ssson", "أبناء ابن الابن"), hf("ssdau", "بنات ابن الابن")])}
{grp("الإخوة والأخوات", [hf("fb", "الإخوة الأشقاء"), hf("fs", "الأخوات الشقيقات"), hf("pb", "الإخوة لأب"), hf("ps", "الأخوات لأب"), hf("mb", "الإخوة لأم"), hf("ms", "الأخوات لأم")])}
{grp("العصبات الأبعد", [hf("fbs", "أبناء الأخ الشقيق"), hf("pbs", "أبناء الأخ لأب"), hf("fu", "الأعمام الأشقاء"), hf("pu", "الأعمام لأب"), hf("fus", "أبناء العم الشقيق"), hf("pus", "أبناء العم لأب")], False)}
{grp("ذوو الأرحام (يرثون عند عدم أصحاب الفروض والعصبات)", [hf("dchild", "أولاد البنات"), hf("sdchild", "أولاد بنات الابن"), hf("khal", "الأخوال والخالات"), hf("mgf", "الجد أبو الأم", one=True), hf("amma", "العمات والأعمام لأم"), hf("fbd", "بنات الأخ الشقيق"), hf("pbd", "بنات الأخ لأب"), hf("fschild", "أولاد الأخت الشقيقة"), hf("pschild", "أولاد الأخت لأب"), hf("mchild", "أولاد الإخوة لأم"), hf("fud", "بنات العم الشقيق"), hf("pud", "بنات العم لأب")], False)}
<label class="chk"><input id="haml" type="checkbox"> زوجة المتوفى حامل منه</label>
<label id="haml-n" hidden>عدد الأجنة بحسب التقرير الطبي<select id="haml-c"><option>1</option><option>2</option><option>3</option></select></label>
</fieldset>
<div class="btns"><button type="button" id="mw-go">احسب المواريث</button><button type="button" id="mw-reset" class="sec">مسح الورثة</button></div>
</form>
<div id="mw-out" class="mw-out" aria-live="polite" hidden></div>
<h2>أمثلة محلولة لتقسيم الميراث</h2>
<div class="tw"><table class="mw-t ex-t"><thead><tr><th>الورثة والتركة</th><th>القسمة</th></tr></thead><tbody>
<tr><td>زوجة وابن وبنت، والتركة 240,000 ريال</td><td>الزوجة الثمن 30,000 ({pa(210)})، والباقي 210,000 للابن والبنت للذكر مثل حظ الأنثيين: الابن 140,000، والبنت 70,000 ({pa(215)})</td></tr>
<tr><td>زوج وأم وأخ شقيق، والتركة 120,000 ريال</td><td>الزوج النصف 60,000 ({pa(209)})، والأم الثلث 40,000 ({pa(213)})، والأخ الشقيق الباقي 20,000 تعصيبًا ({pa(227)})</td></tr>
<tr><td>بنت وأخت شقيقة، والتركة 90,000 ريال</td><td>البنت النصف 45,000 ({pa(215)})، والأخت الباقي 45,000 عصبة مع الغير ({pa(226)})</td></tr>
<tr><td>زوج وأختان شقيقتان وأم، والتركة 160,000 ريال</td><td>أصل المسألة 6 وتعول إلى 8 ({pa(230)}): الزوج 3 أسهم = 60,000، والأختان 4 أسهم = 80,000 (لكل واحدة 40,000)، والأم 1 سهم = 20,000</td></tr>
</tbody></table></div>
<p>أدخل الورثة وأموال التركة بأنواعها في الحاسبة أعلاه لتحصل على الحل المفصل بأصل المسألة والأدلة، وتطبعه أو تحفظه ملف PDF.</p>
<p>للشرح الكامل: <a href="/articles/inheritance-calculation-saudi">كيف يُقسَّم الميراث في السعودية؟ خطوات حساب التركة وأنصبة الورثة</a>.</p>
<h2>ما الذي تراعيه الحاسبة؟</h2>
<ul>
<li><strong>الحقوق المقدمة على الإرث:</strong> التجهيز ثم الديون ثم الوصية في حدود الثلث ({pa(198)}، {pa(190)}).</li>
<li><strong>أصحاب الفروض:</strong> الزوجان والأب والأم والجد والجدات والبنات وبنات الابن والأخوات والإخوة لأم ({pa(208)} إلى {pa(220)}).</li>
<li><strong>الحجب:</strong> حجب الحرمان والنقصان، والجد يحجب الإخوة كالأب ({pa(212)})، والجدة القريبة تحجب البعيدة، والأب لا يحجب أمه ({pa(214)}).</li>
<li><strong>التعصيب:</strong> العصبة بالنفس وبالغير ومع الغير، وتقديم الأولى جهةً ثم الأقرب درجةً ثم الأقوى قرابة ({pa(223)} إلى {pa(229)}).</li>
<li><strong>المسائل الخاصة:</strong> العمريتان ({pa(213)})، والمشرّكة بلا تشريك ({pa(227)})، والعول ({pa(230)})، والرد ({pa(231)}).</li>
<li><strong>ذوو الأرحام والحمل:</strong> بالتنزيل ({pa(235)})، والحمل بأوفر النصيبين ({pa(240)}).</li>
</ul>
<p class="note">الحاسبة تقديرية وتفترض أن الورثة المدخلين أحياء وقت الوفاة وليس بهم مانع من الإرث كالقتل أو اختلاف الدين ({pa(200)}، {pa(202)}). ولا تشمل المناسخات والمفقود والخنثى، وتوريث ذوي الأرحام فيها مبسط للدرجة الأولى. والمرجع في الحالات المتنازع فيها حصر الورثة والصك الصادر من المحكمة المختصة. النصوص من <a href="{PSL}">نظام الأحوال الشخصية في مكتبة الأنظمة</a> منسوخًا من جريدة أم القرى.</p>
<section class="faq"><h2>أسئلة شائعة</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in mw_faq)}</section>
{share(SITE + "/tools/mawarith", "حاسبة المواريث الشرعية وفق نظام الأحوال الشخصية السعودي", "شارك الحاسبة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/mawarith-engine.js?v={VER}" defer></script><script src="/static/mawarith.js?v={VER}" defer></script>"""
    mw_ld = [crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("حاسبة المواريث", None)])[1],
             {"@context": "https://schema.org", "@type": "WebApplication", "name": "حاسبة المواريث الشرعية", "url": SITE + "/tools/mawarith", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/static/img/logo-300.png"}, "author": {"@type": "Organization", "name": NAME, "url": SITE + "/about"}, "dateModified": TODAY, "image": SITE + "/static/img/og-mawarith.jpg",
              "alternateName": ["حاسبة الميراث", "حساب المواريث", "تقسيم الميراث", "حاسبة الورثة"],
              "description": "حساب نصيب كل وارث وتقسيم التركة بأنواعها وفق نظام الأحوال الشخصية السعودي، مع الحجب والعول والرد والأدلة الشرعية.",
              "featureList": ["نصيب كل وارث بالكسر والنسبة والمبلغ", "تقسيم العقار والأسهم والنقد والذهب", "الحجب والعول والرد وذوو الأرحام والحمل", "الأدلة من القرآن والسنة ومواد النظام", "طباعة وحفظ PDF ومشاركة المسألة"],
              "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True,
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in mw_faq]}]
    write("/tools/mawarith", page("/tools/mawarith", f"حاسبة المواريث {YEAR} | حساب الميراث وتقسيم التركة في السعودية", mw,
          "حاسبة المواريث الشرعية مجانية وفق نظام الأحوال الشخصية السعودي: نصيب كل وارث بالمبلغ، وتقسيم العقار والأسهم والنقد، مع الحجب والعول والرد والأدلة، وطباعة PDF.", "/static/img/og-mawarith.jpg", mw_ld, full_title=True), TODAY)

    # ---------- قسم الإفلاس ----------
    BKL = "/saudi-laws/" + enc("نظام_الإفلاس_ولائحته_التنفيذية")
    bl = lambda n: f'<a class="lawref" href="{BKL}#a{n}">المادة ({n})</a>'
    rl = lambda n, at: f'<a class="lawref" href="{BKL}#a{at}">المادة ({n}) من اللائحة التنفيذية</a>'
    INFO = "/saudi-laws/" + enc("لائحة_المعلومات_والوثائق_المنصوص_عليها_في_نظام_الإفلاس_ولائحته_التنفيذية")
    BKLIB = [("نظام_الإفلاس_ولائحته_التنفيذية", "نظام الإفلاس ولائحته التنفيذية", "النظام الصادر بالمرسوم الملكي (م/50) وتاريخ 28/5/1439هـ، ومع كل مادة ما يتصل بها من اللائحة التنفيذية."),
             ("لائحة_المعلومات_والوثائق_المنصوص_عليها_في_نظام_الإفلاس_ولائحته_التنفيذية", "لائحة المعلومات والوثائق", "ما يرفقه المدين أو الدائن بطلب افتتاح كل إجراء."),
             ("القواعد_المنظمة_لعمل_أمناء_الإفلاس_والخبراء", "القواعد المنظمة لعمل أمناء الإفلاس والخبراء", "الصادرة بقرار لجنة الإفلاس، وتنظم الترخيص والواجبات والسلوك."),
             ("القواعد_المنظمة_لإجراءات_الإفلاس_العابرة_للحدود", "القواعد المنظمة لإجراءات الإفلاس العابرة للحدود", "التعاون مع المحاكم الأجنبية والاعتراف بالإجراءات الأجنبية.")]
    bk_lib = "".join(f'<a class="card law" href="/saudi-laws/{enc(s)}"><div class="cb"><span class="tag">مكتبة الأنظمة</span><h3>{E(t)}</h3><p>{E(d)}</p></div></a>' for s, t, d in BKLIB)
    bk_arts = [a for a in arts if a["category"] == "bankruptcy-law" or re.search(r"إفلاس|الإفلاس|التصفية|التسوية الوقائية|متعثر", a["title"])]
    bk_faq = [
        ("ما الفرق بين المتعثر والمفلس في نظام الإفلاس؟", "المتعثر مدين توقف عن سداد دين مطالب به في موعد استحقاقه، والمفلس مدين استغرقت ديونه جميع أصوله (المادة 1)."),
        ("على من يطبق نظام الإفلاس؟", "على الشخص الطبيعي الذي يمارس في المملكة أعمالًا تجارية أو مهنية أو تهدف إلى الربح، والشركات والكيانات الهادفة إلى الربح المسجلة في المملكة، والمستثمر غير السعودي في حدود أصوله الموجودة في المملكة (المادة 4)."),
        ("ما إجراءات الإفلاس في السعودية؟", "سبعة إجراءات: التسوية الوقائية، وإعادة التنظيم المالي، والتصفية، والتسوية الوقائية لصغار المدينين، وإعادة التنظيم المالي لصغار المدينين، والتصفية لصغار المدينين، والتصفية الإدارية (المادة 2)."),
        ("من هو المدين الصغير؟", "المدين الذي تنطبق عليه معايير لجنة الإفلاس (المادة 1)، وبحسب لجنة الإفلاس هو من لا يتجاوز إجمالي ديونه مليوني ريال."),
        ("ما الحد الأدنى للدين الذي يجيز للدائن طلب تصفية المدين؟", "حددته لجنة الإفلاس بخمسين ألف ريال لطلب التصفية أو التصفية لصغار المدينين، ويشترط أيضًا أن يكون الدين حالًا ومحددًا، وأن يطالب الدائن المدين قبل 28 يومًا من قيد الطلب دون سداد أو منازعة (المادة 93)."),
        ("هل يستطيع الدائن طلب التسوية الوقائية للمدين؟", "لا، التسوية الوقائية يطلبها المدين وحده (المادة 13). وللدائن طلب إعادة التنظيم المالي (المادة 42) أو التصفية (المادة 92)."),
        ("هل تتوقف المطالبات والتنفيذ على المدين بعد افتتاح الإجراء؟", "في إعادة التنظيم المالي تُعلق المطالبات تلقائيًا 180 يومًا قابلة للتمديد بما لا يزيد على 180 يومًا (المادة 46)، وفي التصفية من قيد الطلب حتى الرفض أو الإنهاء (المادة 97). أما في التسوية الوقائية فلا يكون التعليق إلا بطلب المدين وقرار المحكمة، وبحد أقصى 180 يومًا (المادتان 17 و18)."),
        ("ما ترتيب سداد الديون في التصفية؟", "تُقدم أتعاب الأمين والخبير ومصروفات البيع (المادة 195)، ثم الديون المضمونة ضمانًا عينيًا، فالتمويل المضمون، فأجر 30 يومًا للعمال، فالنفقات الأسرية، فمصروفات استمرار النشاط، فأجور العمال السابقة، فالديون غير المضمونة، ثم المستحقات الحكومية غير المضمونة (المادة 196)."),
        ("كيف يصوت الدائنون على المقترح؟", "تُقبل الفئة للمقترح إذا وافق عليه دائنون تمثل مطالباتهم ثلثي قيمة ديون المصوتين فيها، ومن ضمنهم دائنون تمثل مطالباتهم أكثر من نصف ديون الأطراف غير ذوي العلاقة (المادتان 31 و79)."),
        ("هل تبرأ ذمة المدين بعد انتهاء التصفية؟", "لا تبرأ ذمة المدين الطبيعي من الدين المتبقي إلا بإبراء من الدائنين، ويُعد مفلسًا تجاههم 24 شهرًا بعد إنهاء التصفية دون أن يحق لهم طلب إجراء إفلاس جديد خلالها (المادة 125)."),
        ("ما عقوبة الاحتيال في إجراءات الإفلاس؟", "السجن مدة لا تزيد على خمس سنوات وغرامة لا تزيد على خمسة ملايين ريال أو إحداهما، مع جواز حظر إدارة المنشآت الربحية مدة لا تزيد على خمس سنوات (المادة 203)، وتضاعف العقوبة عند العود (المادة 209)."),
        ("ما آخر موعد لتقديم الدائن مطالبته في إجراء الإفلاس؟", "المدة التي يحددها الأمين في إعلان الافتتاح، ولا تزيد على 90 يومًا في إعادة التنظيم المالي والتصفية (المادة 56)، ولا على 60 يومًا في إجراءات صغار المدينين (المادة 150) والتصفية الإدارية (المادة 172)."),
        ("ماذا يحدث إذا تأخر الدائن في تقديم مطالبته؟", "في إعادة التنظيم المالي يُستبعد من التصويت على المقترح إلا إذا أثبت للمحكمة عذرًا من الأعذار المحددة (المادة 64)، وفي التصفية تقبل المطالبة المتأخرة قبل التوزيع النهائي بشروط (المادة 112)."),
        ("متى يُصدق على مقترح إعادة التنظيم المالي رغم رفض بعض فئات الدائنين؟", "إذا قبلته فئة واحدة على الأقل، ووافق عليه دائنون تمثل مطالباتهم 50% على الأقل من مطالبات المصوتين في جميع الفئات، ورأت المحكمة أنه يحقق مصالح أغلبية الدائنين ويستوفي معايير العدالة (المادة 80)."),
        ("ما لجنة الدائنين ومتى تشكل؟", "لجنة من ثلاثة دائنين على الأقل تشكلها المحكمة من تلقاء نفسها أو بطلب الأمين أو دائنين تمثل مطالباتهم 50% من الديون، ومن مهماتها الموافقة على بيع أي أصل تتجاوز قيمته ربع أصول التفليسة (المادة 73، والمادتان 24 و26 من اللائحة التنفيذية)."),
        ("أين يقدم طلب الإفلاس؟", "إلى المحكمة التجارية (المادة 1) عبر بوابة القضاء التجاري في موقع وزارة العدل، أما قرارات صغار المدينين فتودع في سجل الإفلاس أو تُودع قضائيًا عن طريق الأمين بحسب الإجراء."),
    ]
    def bkl(t):
        return re.sub(r"\(المادة (\d+)\)", lambda m: f"({bl(int(m.group(1)))})", re.sub(r"\(المادتان (\d+) و(\d+)\)", lambda m: f"({bl(int(m.group(1)))} و{bl(int(m.group(2)))})", E(t)))
    bk_faq_h = "".join(f"<details><summary>{E(q)}</summary><p>{bkl(x)}</p></details>" for q, x in bk_faq)
    PROC = [
        ("التسوية الوقائية", "المدين وحده", "مضطرب ماليًا أو متعثر أو مفلس", "المدين نفسه", "بطلب المدين مع تقرير أمين: حتى 90 يومًا تمدد 30 يومًا، وبحد أقصى 180 يومًا", (13, 18)),
        ("إعادة التنظيم المالي", "المدين أو الدائن أو الجهة المختصة", "مضطرب ماليًا أو متعثر أو مفلس", "المدين تحت إشراف أمين تعينه المحكمة", "تلقائي 180 يومًا، والتمديد بما لا يزيد على 180 يومًا", (42, 46)),
        ("التصفية", "المدين أو الدائن أو الجهة المختصة", "متعثر أو مفلس، ويتعذر استمرار نشاطه، وأصوله تكفي للمصروفات", "أمين التصفية، وتُغل يد المدين", "تلقائي من قيد الطلب حتى رفضه أو إنهاء الإجراء", (92, 97)),
        ("التسوية الوقائية لصغار المدينين", "المدين الصغير بقرار منه يودعه في سجل الإفلاس", "مضطرب ماليًا أو متعثر أو مفلس", "المدين نفسه", "بطلب إلى المحكمة، لا يزيد على 90 يومًا", (129, 131)),
        ("إعادة التنظيم المالي لصغار المدينين", "المدين الصغير أو الجهة المختصة بقرار وإيداع قضائي، أو الدائن بطلب للمحكمة", "مضطرب ماليًا أو متعثر أو مفلس", "المدين تحت إشراف الأمين", "تلقائي 180 يومًا، والتمديد بما لا يزيد على 120 يومًا", (145, 147)),
        ("التصفية لصغار المدينين", "المدين الصغير أو الدائن أو الجهة المختصة", "متعثر أو مفلس، ويتعذر استمرار نشاطه، وأصوله تكفي للمصروفات", "الأمين، ويطلب الإنهاء خلال 12 شهرًا", "وفق أحكام التصفية", (162, 165)),
        ("التصفية الإدارية", "المدين أو الجهة المختصة", "متعثر أو مفلس، وأصوله لا تكفي لمصروفات التصفية", "لجنة الإفلاس، وتُغل يد المدين", "تلقائي من قيد الطلب حتى رفضه أو إنهاء الإجراء", (168, 171)),
    ]
    proc_rows = "".join(f"<tr><th>{t}</th><td>{w}</td><td>{s}</td><td>{m}</td><td>{h}</td><td>{bl(x)}، {bl(y)}</td></tr>" for t, w, s, m, h, (x, y) in PROC)
    TIMES = [
        ("40 يومًا", "موعد نظر المحكمة في طلب افتتاح التسوية الوقائية أو التصفية من تاريخ القيد", (15, 99)),
        ("5 أيام", "تبليغ المدين بموعد الجلسة من تاريخ قيد الطلب", (15, 99)),
        ("40 يومًا", "موعد تصويت الدائنين على مقترح التسوية الوقائية، ويجوز مدها 40 يومًا أخرى", (16,)),
        ("7 أيام", "إعلان افتتاح التسوية الوقائية (على المدين)، وإعلان افتتاح إعادة التنظيم المالي (على الأمين من تعيينه)", (16, 56)),
        ("90 يومًا", "الحد الأعلى لمدة تقديم الدائنين مطالباتهم إلى الأمين من الإعلان أو التبليغ", (56,)),
        ("60 يومًا", "الحد الأعلى لمدة تقديم المطالبات في إعادة التنظيم المالي لصغار المدينين والتصفية لصغار المدينين والتصفية الإدارية", (150, 166, 172)),
        ("14 يومًا", "تقديم الأمين قائمة المطالبات إلى المحكمة من انتهاء مدة تقديمها", (68,)),
        ("5 أيام", "تبليغ الدائن الذي أوصى الأمين برفض مطالبته أو عرضها على خبير، من تقديم القائمة", (68,)),
        ("21 يومًا", "تبليغ الدائنين بموعد التصويت على مقترح إعادة التنظيم المالي قبل حلوله، على الأقل", (77,)),
        ("14 يومًا", "اعتراض الدائن على خطة التسوية الوقائية لصغار المدينين من إيداع نتيجة التصويت", (137,)),
        ("3 أشهر", "تقرير الأمين الدوري عن سير التصفية، وللدائنين الاطلاع عليه", (115,)),
        ("30 / 21 يومًا", "تبليغ الدائن بقرار التوزيع قبل إجرائه بـ30 يومًا على الأقل، والاعتراض عليه خلال 21 يومًا من التبليغ", (116,)),
        ("28 يومًا", "مطالبة الدائن مدينه بالسداد قبل قيد طلب التصفية", (93,)),
        ("12 شهرًا", "لا يتكرر إجراء التسوية الوقائية أو إعادة التنظيم المالي للمدين نفسه خلالها", (13, 42)),
        ("12 / 24 شهرًا", "التصرفات القابلة للإلغاء قبل الافتتاح: 12 شهرًا مع غير ذي العلاقة، و24 شهرًا مع ذي العلاقة", (210,)),
        ("12 شهرًا", "طلب الأمين إنهاء التصفية لصغار المدينين من تاريخ افتتاحها", (165,)),
        ("30 يومًا", "إزالة اسم المدين الطبيعي من سجل الإفلاس بعد الحكم بإنهاء التصفية", (125,)),
        ("24 شهرًا", "يبقى المدين الطبيعي مفلسًا تجاه الدائنين المتبقين، دون حقهم في طلب إجراء إفلاس جديد", (125, 181)),
        ("14 يومًا", "الاعتراض على إجراءات وقرارات المدين والدائن والأمين والجهة المختصة ولجنة الإفلاس، وعلى أحكام المحكمة أمام الاستئناف فيما لم يرد فيه نص خاص", (215, 216, 217)),
        ("30 يومًا", "قرار الجهة المختصة في طلب الكيان المنظم، ومضيها دون قرار موافقة ضمنية", (3,)),
    ]
    time_rows = "".join(f"<tr><th>{d}</th><td>{t}</td><td>{'، '.join(bl(n) for n in ns)}</td></tr>" for d, t, ns in TIMES)
    PRI = ["أتعاب الأمين والخبير ومصروفات بيع الأصول (تُقدم على جميع الديون)", "الديون المضمونة ضمانًا عينيًا كالرهن", "التمويل المضمون الذي حصل عليه المدين أثناء الإجراء", "مبلغ لعمال المدين يعادل أجر 30 يومًا", "النفقات الأسرية المقررة بنص نظامي أو حكم قضائي", "المصروفات اللازمة لاستمرار نشاط المدين أثناء الإجراء", "أجور عمال المدين السابقة", "الديون غير المضمونة", "الرسوم والاشتراكات والضرائب والمستحقات الحكومية غير المضمونة"]
    pri_h = "<ol class='bk-pri'>" + "".join(f"<li>{p}</li>" for p in PRI) + "</ol>"
    bk = f"""{crumbs([("الرئيسية", "/"), ("الإفلاس", None)])[0]}
<article class="post calc bk">
<h1>الإفلاس في السعودية: دليل شامل لإجراءات الإفلاس وحقوق المدين والدائن</h1>
<p class="lead">كل ما يتعلق بالإفلاس وفق نظام الإفلاس السعودي ولائحته التنفيذية وقرارات لجنة الإفلاس: الإجراءات السبعة وشروط كل منها، ومن يطلبها، وتعليق المطالبات، وتصويت الدائنين، وترتيب سداد الديون، والمدد النظامية، والعقوبات، مع أداة تحدد الإجراء المناسب لحالتك وحاسبة لتوزيع حصيلة التصفية.</p>
<nav class="bk-toc" aria-label="محتويات القسم"><a href="#selector">أي إجراء يناسبني؟</a><a href="#procs">الإجراءات السبعة</a><a href="#journey">مراحل الإجراء</a><a href="#who">النطاق والجهات</a><a href="#suspend">تعليق المطالبات</a><a href="#claims">مطالبة الدائن</a><a href="#vote">تصويت الدائنين</a><a href="#committee">لجنة الدائنين</a><a href="#trustee">أمين الإفلاس</a><a href="#assets">الأصول والبيع</a><a href="#priority">ترتيب الديون</a><a href="#times">المدد النظامية</a><a href="#creditor">حقوق الدائن</a><a href="#debtor">حقوق المدين</a><a href="#crimes">العقوبات</a><a href="#glossary">المصطلحات</a><a href="#lib">الأنظمة</a><a href="#faq">أسئلة شائعة</a></nav>
<p class="hero-tools"><a href="#selector">🧭 أداة اختيار إجراء الإفلاس</a><a href="/tools/bankruptcy-claim">📝 أداة تجهيز مطالبة الدائن</a><a href="/tools/bankruptcy-vote">🗳 حاسبة نتيجة تصويت الدائنين</a><a href="/tools/bankruptcy-distribution">🧮 حاسبة توزيع حصيلة التصفية</a><a href="{BKL}">📘 نص نظام الإفلاس</a></p>

<h2 id="selector">أي إجراء إفلاس يناسبك؟</h2>
<p>أجب عن الأسئلة التالية لتعرف الإجراءات المتاحة لك وشروطها وطريقة طلبها، مع المادة النظامية لكل نتيجة.</p>
<form id="bksel" class="eos" data-law="{BKL}" onsubmit="return false">
<fieldset><legend>1. صفتك</legend><div class="bk-opts">
<label><input type="radio" name="role" value="debtor" checked> مدين (تاجر أو شركة أو صاحب نشاط مهني)</label>
<label><input type="radio" name="role" value="creditor"> دائن</label>
<label><input type="radio" name="role" value="auth"> جهة مختصة بالإشراف على كيان منظم</label></div></fieldset>
<fieldset><legend>2. الوضع المالي للمدين</legend><div class="bk-opts">
<label><input type="radio" name="st" value="dist"> يتوقع اضطرابات مالية يخشى معها التعثر</label>
<label><input type="radio" name="st" value="def"> متعثر: توقف عن سداد دين حل موعده</label>
<label><input type="radio" name="st" value="bk"> مفلس: ديونه تستغرق جميع أصوله</label></div></fieldset>
<fieldset><legend>3. حجم الديون ونوع المدين</legend><div class="bk-opts">
<label><input type="radio" name="small" value="y"> إجمالي الديون لا يتجاوز مليوني ريال (مدين صغير)</label>
<label><input type="radio" name="small" value="n" checked> الديون تتجاوز مليوني ريال</label></div>
<div class="bk-opts"><label><input type="radio" name="reg" value="n" checked> ليس كيانًا منظمًا</label>
<label><input type="radio" name="reg" value="y"> كيان منظم (بنك، تأمين، تمويل، اتصالات، كهرباء، مياه...)</label></div></fieldset>
<fieldset><legend>4. النشاط والأصول</legend><div class="row2">
<label>هل يمكن استمرار النشاط إذا أُعيد ترتيب الديون؟<span class="bk-opts in"><label><input type="radio" name="viable" value="y"> نعم</label><label><input type="radio" name="viable" value="n"> لا</label><label><input type="radio" name="viable" value="u" checked> غير متأكد</label></span></label>
<label>هل تكفي الأصول لمصروفات التصفية وأتعاب الأمين؟<span class="bk-opts in"><label><input type="radio" name="cover" value="y"> نعم</label><label><input type="radio" name="cover" value="n"> لا</label><label><input type="radio" name="cover" value="u" checked> غير متأكد</label></span></label></div>
<div class="bk-opts" data-for="debtor auth"><label><input type="checkbox" id="usedps"> خضع للتسوية الوقائية خلال 12 شهرًا</label><label><input type="checkbox" id="usedro"> خضع لإعادة التنظيم المالي خلال 12 شهرًا</label></div></fieldset>
<fieldset data-for="creditor"><legend>5. شروط طلب الدائن التصفية</legend><div class="bk-opts">
<label><input type="checkbox" id="c1"> الدين حال الأجل ومحدد المقدار والسبب</label>
<label><input type="checkbox" id="c2"> الدين (أو مجموع ديون مقدمي الطلب) 50,000 ريال فأكثر</label>
<label><input type="checkbox" id="c3"> الدين بسند تنفيذي أو ورقة عادية، وطالبت المدين قبل 28 يومًا فلم يسدد ولم ينازع</label>
<label><input type="checkbox" id="c4"> نازع المدين في الدين قبل الطلب</label></div></fieldset>
<button type="button" id="bkgo">اعرض الإجراءات المتاحة</button>
</form>
<div id="bkout" class="eos-out" aria-live="polite" hidden></div>

<h2 id="procs">إجراءات الإفلاس السبعة</h2>
<p>ينظم النظام سبعة إجراءات ({bl(2)}): ثلاثة للإنقاذ تهدف إلى بقاء النشاط واتفاق المدين مع دائنيه، وثلاثة للتصفية تبيع الأصول وتوزع حصيلتها، وثلاثة منها نسخ مبسطة لصغار المدينين بتكلفة ومدة أقل. وتختص بالحكم فيها المحكمة التجارية ({bl(1)}، {bl(6)}).</p>
<div class="tw"><table class="bk-tbl"><thead><tr><th>الإجراء</th><th>من يطلبه</th><th>حالة المدين</th><th>من يدير النشاط</th><th>تعليق المطالبات</th><th>السند</th></tr></thead><tbody>{proc_rows}</tbody></table></div>
<ul>
<li><strong>التسوية الوقائية:</strong> أخف الإجراءات؛ يبقى المدين مديرًا لنشاطه، ويعد مقترحه ويعرضه على دائنيه، ولا تحل آجال الديون بافتتاحها ({bl(22)}) وتبقى العقود قائمة ({bl(24)})، وللمحكمة إنهاء عقد بطلب المدين إذا كان ضروريًا لحماية نشاطه ولم يلحق المتعاقد ضرر بالغ ({bl(25)}).</li>
<li><strong>إعادة التنظيم المالي:</strong> دور أكبر للدائنين والمحكمة؛ تعين المحكمة أمينًا يشرف على النشاط ({bl(50)}، {bl(57)})، ويعد المدين المقترح بمساعدته ({bl(75)})، وتصرفات المدين خارج النشاط المعتاد تحتاج موافقة الأمين ({bl(70)}).</li>
<li><strong>التصفية:</strong> تُغل يد المدين فور تعيين الأمين، ويبطل كل تصرف منه في أصول التفليسة بعد ذلك ({bl(100)})، ويبيع الأمين الأصول ويصدر قرار التوزيع ({bl(103)}، {bl(116)})، ويرد للمدين ما زاد بعد سداد جميع الديون ({bl(119)}).</li>
<li><strong>صغار المدينين:</strong> المدين الصغير من تنطبق عليه معايير لجنة الإفلاس ({bl(1)})، وهو بحسب اللجنة من لا يتجاوز إجمالي ديونه مليوني ريال. ويصدر هو أو الجهة المختصة قرار الافتتاح، فيودعه في سجل الإفلاس في التسوية الوقائية ({bl(129)})، أو يتولى الأمين إيداعه قضائيًا في إعادة التنظيم والتصفية ({bl(145)})، وله أن يختار الإجراء العادي بدلًا من المبسط ({bl(128)}، {bl(143)}، {bl(161)}).</li>
<li><strong>التصفية الإدارية:</strong> لمن لا تكفي أصوله لمصروفات التصفية؛ تديرها لجنة الإفلاس ({bl(171)})، وتفتتحها المحكمة أيضًا إذا أنهت التصفية لعدم كفاية الأصول ({bl(123)}).</li>
</ul>
<p>وإذا انتهت التسوية الوقائية أو إعادة التنظيم المالي دون نجاح، فللمحكمة أن تفتتح الإجراء المناسب ولو من تلقاء نفسها متى كان المدين متعثرًا أو مفلسًا ({bl(41)}، {bl(90)}).</p>

<h2 id="journey">مراحل الإجراء خطوة بخطوة</h2>
<p>كيف يسير الإجراء من قيد الطلب إلى نهايته، ومن المسؤول عن كل خطوة ومدتها. وتختلف التفاصيل بحسب الإجراء وما تقضي به المحكمة.</p>
<div class="bk-jr">
<section><h3>إعادة التنظيم المالي</h3><ol class="bk-steps">
<li><b>قيد الطلب</b> من المدين أو الدائن أو الجهة المختصة ({bl(42)}).</li>
<li><b>حكم الافتتاح وتعيين الأمين</b> من قائمة أمناء الإفلاس، ويجوز لمقدم الطلب اقتراح اسمه ({bl(50)})، وتُعلق المطالبات 180 يومًا قابلة للتمديد بما لا يزيد على 180 يومًا ({bl(46)}).</li>
<li><b>الإعلان ودعوة الدائنين</b>: يعلن الأمين الحكم خلال 7 أيام من تعيينه، ويدعو الدائنين إلى تقديم مطالباتهم خلال مدة لا تزيد على 90 يومًا ({bl(56)}).</li>
<li><b>المطالبات والجرد والعقود</b>: يقدم الدائنون مطالباتهم بوثائقها ({bl(63)})، ويعد الأمين قائمة جرد الأصول ({bl(65)})، ويفحص عقود المدين، وله إنهاء ما يلزم منها خلال 60 يومًا من الافتتاح ({bl(60)}، {bl(61)}).</li>
<li><b>قائمة المطالبات</b>: تقدم إلى المحكمة خلال 14 يومًا من انتهاء مدة التقديم، ويُبلغ من أوصي برفض مطالبته خلال 5 أيام ({bl(68)}).</li>
<li><b>المقترح</b>: يعده المدين بمساعدة الأمين، ويقدم الأمين تقريره عن إمكان قبوله وقابليته للتنفيذ ({bl(75)})، ويصنف الدائنون في فئات ({bl(74)}).</li>
<li><b>التبليغ بموعد التصويت</b> قبل حلوله بـ21 يومًا على الأقل مع نسخة من المقترح ({bl(77)}).</li>
<li><b>التصويت</b> بنصاب الثلثين في كل فئة، وإبلاغ النتيجة وإيداعها لدى المحكمة ({bl(79)}).</li>
<li><b>التصديق</b>: تصدق المحكمة على المقترح المستوفي لمعايير العدالة فيصبح خطة ({bl(80)})، ويعلن الأمين التصديق خلال 10 أيام ({bl(83)}).</li>
<li><b>تنفيذ الخطة وإنهاء الإجراء</b> تحت إشراف الأمين ({bl(84)}، {bl(86)})، وإذا انتهى الإجراء دون نجاح فللمحكمة افتتاح التصفية أو التصفية الإدارية متى تحققت شروطها ({bl(90)}).</li>
</ol></section>
<section><h3>التصفية</h3><ol class="bk-steps">
<li><b>قيد الطلب</b> من المدين أو الدائن أو الجهة المختصة ({bl(92)})، وللدائن شروط خاصة ({bl(93)}، {bl(94)}).</li>
<li><b>تعليق المطالبات</b> من قيد الطلب حتى رفضه أو إنهاء الإجراء ({bl(97)})، وتنظر المحكمة الطلب خلال 40 يومًا من قيده ({bl(99)}).</li>
<li><b>الافتتاح وغل يد المدين</b> فور تعيين الأمين، ويبطل تصرفه في أصول التفليسة بعد ذلك ({bl(100)})، وتحل الديون الآجلة ({bl(113)}).</li>
<li><b>الإعلان وتقديم المطالبات</b> وفق أحكام إعادة التنظيم المالي التي يحيل إليها النظام ({bl(126)}).</li>
<li><b>بيع الأصول</b> بالتزامن مع التحقق من المطالبات ({bl(103)})، وبأفضل سعر ممكن مع إيداع الحصيلة في حساب جارٍ ({bl(104)})، وبموافقة الدائنين في الحالات المؤثرة ({bl(106)}، {bl(108)}).</li>
<li><b>تقارير دورية</b> إلى المحكمة كل 3 أشهر على الأقل، وللدائنين الاطلاع عليها ({bl(115)}).</li>
<li><b>قرار التوزيع</b> بحسب ترتيب الأولوية، ويُبلغ كل دائن قبل 30 يومًا من التوزيع، وله الاعتراض خلال 21 يومًا ({bl(116)}).</li>
<li><b>رد الفائض وإنهاء الإجراء</b>: يرد الأمين للمدين ما زاد ({bl(119)})، ويطلب إنهاء التصفية بعد البيع والتوزيع، ولكل ذي مصلحة الاعتراض خلال 14 يومًا ({bl(121)}).</li>
</ol></section>
</div>

<h2 id="who">النطاق والجهات</h2>
<ul>
<li><strong>من يخضع للنظام:</strong> الشخص الطبيعي الذي يمارس في المملكة أعمالًا تجارية أو مهنية أو تهدف إلى الربح، والشركات والكيانات الهادفة إلى الربح المسجلة في المملكة، والمستثمر غير السعودي في حدود أصوله في المملكة ({bl(4)}).</li>
<li><strong>الكيانات المنظمة:</strong> كالبنوك وشركات التمويل والتأمين وشركات الاتصالات والمياه والكهرباء؛ لا يقيد طلبها إلا بعد موافقة الجهة المختصة ({bl(3)}).</li>
<li><strong>المحكمة التجارية:</strong> تصدر الأحكام والقرارات، وتشرف على التنفيذ، وتفصل في النزاعات، وتوقع العقوبات ({bl(6)}).</li>
<li><strong>لجنة الإفلاس:</strong> تُشكل بقرار من مجلس الوزراء وتعمل تحت إشراف وزير التجارة؛ تدير سجل الإفلاس، وترخص أمناء الإفلاس والخبراء، وتضع معايير صغار المدينين، وتحدد الحد الأدنى لدين طلب التصفية، وتدير التصفية الإدارية ({bl(9)}).</li>
<li><strong>أمين الإفلاس:</strong> من تعينه المحكمة أو مقدم الطلب لأداء مهمات الإجراء، ولا يجوز أن يكون دائنًا للمدين أو قريبًا له أو ذا مصلحة تعارض الإجراء ({bl(1)}، {bl(52)}).</li>
<li><strong>سجل الإفلاس:</strong> تنشئه لجنة الإفلاس وتودع فيه الأحكام والقرارات، ويتاح للعموم الاطلاع عليه ({bl(227)}).</li>
<li><strong>لا تصفية اختيارية لمتعثر:</strong> لا يصفى شخص بموجب نظام آخر إلا إذا كانت أصوله تكفي لجميع ديونه وكان غير متعثر، وإلا فأعضاء مجلس الإدارة أو المديرون مسؤولون بالتضامن عن الدين المتبقي ({bl(7)}).</li>
</ul>

<h2 id="suspend">تعليق المطالبات</h2>
<p>تعليق المطالبات هو وقف الحق في اتخاذ أو استكمال أي إجراء أو دعوى ضد المدين أو أصوله أو ضامن دينه مدة محددة ({bl(1)}). وخلاله لا يجوز رفع دعوى أو طلب إجراء إفلاس ضد المدين، ولا التنفيذ على الأصول المرهونة أو الرجوع على الضامن إلا بموافقة المحكمة، ويبطل كل إجراء مخالف ({bl(20)}). ومدته تختلف بحسب الإجراء كما في الجدول أعلاه ({bl(18)}، {bl(46)}، {bl(97)}، {bl(131)}، {bl(147)}، {bl(169)}).</p>

<h2 id="claims">رحلة مطالبة الدائن</h2>
<p>إذا افتتح إجراء إفلاس لمدينك فحقك يمر بالمراحل التالية، ولكل مرحلة موعد إذا فات قد يُفقدك حق التصويت أو يؤخر حصولك على نصيبك:</p>
<ol class="bk-steps">
<li><b>تابع الإعلان:</b> يكون الإعلان عن الأحكام والقرارات على الموقع الإلكتروني للجنة الإفلاس ({rl(6, 15)})، ويُبلغ الأمين الدائنين المعلومين لديه ({bl(56)}).</li>
<li><b>قدّم المطالبة في المدة:</b> إلى الأمين أو لجنة الإفلاس وفق النموذج المحدد ({rl(13, 68)})، خلال مدة لا تزيد على 90 يومًا في إعادة التنظيم المالي والتصفية ({bl(56)}، {bl(126)})، و60 يومًا في إجراءات صغار المدينين والتصفية الإدارية ({bl(150)}، {bl(172)}).</li>
<li><b>ضمّنها ما يوجبه النظام:</b> قيمتها في تاريخ حكم الافتتاح، والدين غير المستحق وموعد استحقاقه، والوثائق المؤيدة، وما إذا كانت مضمونة وطبيعة الضمان، وقيمة تقديرية إذا لم تكن القيمة محددة بدقة ({bl(63)})، مع خصم ما استوفيته من الضامن ({bl(111)}).</li>
<li><b>استجب لطلبات الاستكمال:</b> للأمين أن يطلب معلومة أو وثيقة إضافية تؤيد المطالبة ({bl(59)}).</li>
<li><b>توصية الأمين:</b> يوصي في كل مطالبة بالقبول أو الرفض أو العرض على خبير، ويبين سبب توصيته ويفصح عن علاقته بأي دائن (<a class="lawref" href="{INFO}#a18">المادة (18) من لائحة المعلومات والوثائق</a>)، ويقدم القائمة إلى المحكمة خلال 14 يومًا من انتهاء مدة التقديم ({bl(68)}).</li>
<li><b>الاعتراض على التوصية:</b> يُبلغ الدائن الذي أوصي برفض مطالبته أو عرضها على خبير خلال 5 أيام، وله أن يطلب من المحكمة النظر في مطالبته ({bl(68)}).</li>
<li><b>التصويت أو التوزيع:</b> بعد اعتماد قائمة المطالبات المقبولة تصوت على المقترح إذا رتب أثرًا في حقوقك ({bl(76)})، أو تتسلم نصيبك من حصيلة التصفية بحسب أولوية دينك ({bl(116)}، {bl(196)}).</li>
</ol>
<p>ولك الاطلاع على ما لدى الأمين أو لجنة الإفلاس من معلومات ووثائق الإجراء ما لم تُقرر سريتها، ولك الاعتراض على قرار السرية أمام المحكمة ({rl(10, 103)}). <a class="toolcta" href="/tools/bankruptcy-claim">احسب آخر موعد لمطالبتك وافحص اكتمالها ←</a></p>

<h2 id="vote">تصويت الدائنين على المقترح</h2>
<ul>
<li><strong>الفئات:</strong> إذا اختلفت طبيعة الديون أو الحقوق صُنف الدائنون في فئات بشكل عادل ({bl(29)}، {bl(74)}).</li>
<li><strong>النصاب:</strong> تقبل الفئة المقترح إذا وافق عليه دائنون تمثل مطالباتهم ثلثي قيمة ديون المصوتين في الفئة، ومن ضمنهم دائنون تمثل مطالباتهم أكثر من نصف ديون الأطراف غير ذوي العلاقة ({bl(31)}، {bl(79)}).</li>
<li><strong>التصديق:</strong> تصدق المحكمة على المقترح بعد التحقق من قبول الدائنين واستيفائه معايير العدالة، فتصبح الخطة ملزمة للمدين والدائنين والملاك ({bl(34)}، {bl(35)}، {bl(37)}).</li>
<li><strong>الدائن غير المصوت:</strong> يستبعد من التصويت في إعادة التنظيم المالي من لم يقدم مطالبته في المدة المحددة ({bl(64)}).</li>
<li><strong>من يحق له التصويت:</strong> الدائن الذي يرتب المقترح أثرًا في حقوقه وله مطالبة مدرجة في قائمة المطالبات المقبولة التي اعتمدتها المحكمة ({bl(27)}، {bl(76)}).</li>
<li><strong>الملاك:</strong> إذا مس المقترح حقوقهم صوتوا عليه قبل الدائنين ({bl(28)}، {bl(78)})، وفي إعادة التنظيم المالي يصوت الدائنون في الموعد وإن رفض الملاك ({rl(46, 79)}).</li>
<li><strong>التصديق رغم رفض فئة:</strong> في إعادة التنظيم المالي تصدق المحكمة إذا قبلت جميع الفئات والملاك، أو قبلت فئة واحدة على الأقل ووافق دائنون تمثل مطالباتهم 50% على الأقل من مطالبات المصوتين في جميع الفئات، ورأت المحكمة أن التصديق يحقق مصالح أغلبية الدائنين ({bl(80)}).</li>
<li><strong>صغار المدينين:</strong> في التسوية الوقائية لصغار المدينين نصاب الثلثين على جميع المصوتين دون فئات ({bl(134)})، وفي إعادة التنظيم المالي لصغار المدينين فئتان: المضمونون ويشترط إجماعهم، وغير المضمونين بنصاب الثلثين ({bl(153)}، {bl(154)}).</li>
<li><strong>قرارات الدائنين في التصفية:</strong> كبيع أصل مؤثر تعددت عروض شرائه أو رفع دعوى أو إرجاء البيع؛ تصح بأغلبية قيمة مطالبات المصوتين ({bl(108)})، ولا يصوت إلا أصحاب المطالبات غير المتنازع عليها ما لم تسمح المحكمة ({bl(109)}).</li>
<li><strong>محضر التصويت:</strong> يقيد فيه تاريخ الاجتماع ومكانه والدائنون الحاضرون وفئاتهم وقيمة كل دين ونتيجة التصويت ({rl(17, 79)})، ويرافق إيداع النتيجة لدى المحكمة ما يثبت التبليغ ونسبة تصويت كل فئة (<a class="lawref" href="{INFO}#a19">المادة (19) من لائحة المعلومات والوثائق</a>).</li>
<li><strong>الاعتراض:</strong> للدائن الذي صوت بالرفض الاعتراض في جلسة التصديق بدعوى الإخلال بمعايير العدالة ({bl(34)}، {bl(80)})، وفي التسوية الوقائية لصغار المدينين خلال 14 يومًا من إيداع النتيجة ({bl(137)}).</li>
</ul>
<p><a class="toolcta" href="/tools/bankruptcy-vote">احسب نتيجة التصويت لكل فئة وحالة التصديق ←</a></p>

<h2 id="committee">لجنة الدائنين</h2>
<ul>
<li><strong>التشكيل:</strong> تُشكل في الأحوال التي تحددها اللائحة ({bl(73)})، من ثلاثة دائنين على الأقل بقرار من المحكمة من تلقاء نفسها أو بطلب الأمين أو دائنين تمثل مطالباتهم 50% من الديون ({rl(24, 73)}).</li>
<li><strong>الترشح:</strong> يُبلغ الأمين الدائنين خلال 5 أيام، ويقدم الراغب طلبه خلال 14 يومًا، ويشترط أن تكون له مطالبة مقبولة وألا يكون دينه مضمونًا بكامله، ويراعي الأمين التمثيل العادل ({rl(24, 73)}).</li>
<li><strong>المهمات:</strong> الموافقة على بيع أي أصل تتجاوز قيمته ربع قيمة أصول التفليسة، وإبداء الرأي في بيع الأصول والمقترح وتعديل الخطة والتمويل المضمون وإنهاء عقود المدين، والتبليغ عن المخالفات ({rl(26, 73)}).</li>
<li><strong>الاجتماعات:</strong> يصح الاجتماع بحضور أغلبية الأعضاء، وتصدر القرارات بأغلبية الحاضرين، ويجوز عقد الاجتماعات والتصويت بوسائل التقنية الحديثة ({rl(27, 73)}).</li>
</ul>

<h2 id="trustee">أمين الإفلاس: مهماته وما يقدمه للدائنين</h2>
<ul>
<li><strong>التعيين والاستقلال:</strong> من قائمة أمناء الإفلاس التي تعدها لجنة الإفلاس ({bl(1)}، {bl(50)})، ولا يكون دائنًا للمدين أو قريبًا له أو ذا مصلحة تعارض الإجراء ({bl(52)}). وتنظم <a href="/saudi-laws/{enc('القواعد_المنظمة_لعمل_أمناء_الإفلاس_والخبراء')}">القواعد المنظمة لعمل أمناء الإفلاس والخبراء</a> واجباته وسلوكه.</li>
<li><strong>الإعلان والتبليغ:</strong> يعلن الافتتاح ويبلغ الدائنين المعلومين ويدعوهم إلى تقديم المطالبات ({bl(56)}).</li>
<li><strong>الإشراف:</strong> يتحقق من سلامة إدارة المدين لنشاطه ويراقب عملياته المالية، ويحضر اجتماعات الدائنين ({bl(57)}، {bl(58)})، وله الاطلاع على كل معلومة أو وثيقة عن المدين وأصوله ({bl(59)}).</li>
<li><strong>الجرد والمطالبات:</strong> يعد قائمة جرد الأصول ({bl(65)})، ويراجع المطالبات ويعد قائمتها بتوصياته ({bl(68)}، {rl(14, 68)}).</li>
<li><strong>المقترح والتقارير:</strong> يقدم تقريره عن المقترح وقابليته للتنفيذ ({bl(75)})، وفي التصفية تقريرًا دوريًا كل 3 أشهر ({bl(115)}).</li>
<li><strong>البيع والتوزيع:</strong> يبيع أصول التفليسة ويصدر قرار التوزيع ({bl(104)}، {bl(116)})، ويحق له أتعاب وفق قواعد لجنة الإفلاس، وتتقدم أتعابه ومصروفات البيع على جميع الديون ({bl(195)}).</li>
</ul>

<h2 id="assets">جرد الأصول وبيعها والمزادات</h2>
<ul>
<li><strong>قائمة الجرد:</strong> تفاصيل أصول التفليسة وما عليها من ضمانات، وما يحوزه المدين منها وما هو محل دعوى من الغير ({bl(65)}).</li>
<li><strong>الأصول المملوكة للغير:</strong> لمن يملك أصلًا في حيازة المدين أن يطلب من المحكمة استرداده بما يثبت ملكيته ({bl(67)}).</li>
<li><strong>الإعلان قبل البيع:</strong> تحدد المحكمة الأصول التي يجب الإعلان عنها قبل بيعها ({bl(105)}).</li>
<li><strong>الأصول المؤثرة:</strong> لا يبيع الأمين أصلًا تتجاوز قيمته ربع قيمة أصول التفليسة إلا بعد تصويت الدائنين أو موافقة لجنة الدائنين ({bl(106)}).</li>
<li><strong>من يُمنع من الشراء إلا في المزاد العلني:</strong> الدائن، والمدين والمالك وأقاربهما حتى الدرجة الرابعة، وشريك المدين والعاملون لديه ومراجع حساباته ووكيله خلال السنتين السابقتين، والأمين وأقاربه حتى الدرجة الرابعة ({bl(107)}).</li>
<li><strong>التوزيع العيني:</strong> للأمين بعد موافقة الدائنين أن يوزع أصلًا غير نقدي على دائن مقابل مطالبته بقيمته التقديرية إذا تعذر بيعه أو كان عدم بيعه في مصلحة بقية الدائنين ({bl(118)}).</li>
<li><strong>الأصل المرهون في إعادة التنظيم:</strong> يبيعه الأمين بناء على الخطة وبموافقة المحكمة، وتودع الحصيلة في حساب مستقل لسداد الدائن المضمون، ويرد الفائض إلى حساب المدين ({bl(82)}).</li>
</ul>

<h2 id="priority">ترتيب سداد الديون في التصفية</h2>
<p>يُستوفى الدين الأعلى أولوية قبل الأدنى، وإذا لم تكف الحصيلة لديون الدرجة الواحدة قُسمت بينهم قسمة غرماء ({bl(195)}، {bl(196)}، {bl(198)}):</p>
{pri_h}
<p>وإذا زادت حصيلة بيع الأصل المرهون على الدين المضمون به أضيف الفائض إلى أصول التفليسة، وإن نقصت عُد الباقي دينًا غير مضمون ({bl(197)}). <a class="toolcta" href="/tools/bankruptcy-distribution">احسب توزيع حصيلة التصفية على الدائنين بحسب هذا الترتيب ←</a></p>

<h2 id="times">المدد النظامية المهمة</h2>
<div class="tw"><table class="bk-tbl"><thead><tr><th>المدة</th><th>ما تتعلق به</th><th>السند</th></tr></thead><tbody>{time_rows}</tbody></table></div>

<h2 id="creditor">حقوق الدائن</h2>
<ul>
<li><strong>طلب الإجراء:</strong> للدائن طلب إعادة التنظيم المالي ({bl(42)}) أو التصفية ({bl(92)}) بشروط المادة ({bl(93)}): دين حال محدد، لا يقل عن الحد الذي حددته لجنة الإفلاس وهو 50,000 ريال، ومطالبة سابقة بـ28 يومًا دون سداد أو منازعة؛ فإن كان المدين قد نازع في الدين فلا يقيد الطلب ({bl(94)}).</li>
<li><strong>تقديم المطالبة:</strong> إلى الأمين خلال المدة المعلنة التي لا تزيد على 90 يومًا ({bl(56)}، {bl(63)})، وتقبل المطالبة المتأخرة في التصفية قبل التوزيع النهائي بشروط ({bl(112)}).</li>
<li><strong>الاعتراض:</strong> على قرارات المدين أو الأمين خلال 14 يومًا ({bl(215)})، وعلى أحكام بعينها أمام محكمة الاستئناف ({bl(217)}).</li>
<li><strong>إلغاء التصرفات الضارة:</strong> الاعتراض على تنازل المدين عن أصوله أو بيعها بأقل من قيمتها أو سداد ديون قبل أجلها أو إبراء مدينيه خلال 12 شهرًا قبل الافتتاح، و24 شهرًا مع الأطراف ذوي العلاقة ({bl(210)}).</li>
<li><strong>الضامن:</strong> لا يعفى ضامن الدين بإنهاء إعادة التنظيم المالي ({bl(88)})، ولا يرجع عليه خلال تعليق المطالبات إلا بموافقة المحكمة ({bl(20)}).</li>
</ul>

<h2 id="debtor">حقوق المدين وواجباته</h2>
<ul>
<li><strong>فرصة الإنقاذ:</strong> يهدف النظام إلى تمكين المدين من تنظيم أوضاعه ومعاودة نشاطه ({bl(5)}).</li>
<li><strong>ما يكفي للمعيشة:</strong> يحتفظ المدين الطبيعي من أصول التفليسة بما يكفيه ومن يعول بالمعروف، وتحدده المحكمة ({bl(66)}).</li>
<li><strong>البداية الجديدة:</strong> يزال اسم المدين الطبيعي من سجل الإفلاس بعد 30 يومًا من الحكم بإنهاء التصفية ليعود إلى ممارسة الأعمال، لكن ذمته لا تبرأ من الدين المتبقي إلا بإبراء ({bl(125)}).</li>
<li><strong>الإفصاح والتعاون:</strong> على المدين تقديم المعلومات والوثائق وقائمة عقوده للأمين ({bl(60)})، وإخفاء الأصول أو العبث بالدفاتر جريمة ({bl(201)}).</li>
<li><strong>التمويل أثناء الإجراء:</strong> يجوز للمدين الحصول على تمويل وفق ضوابط الفصل العاشر، ويكون التمويل المضمون الذي توافق عليه المحكمة ذا أولوية ({bl(182)}، {bl(187)}).</li>
<li><strong>العمال:</strong> لهم أولوية بأجر 30 يومًا ثم بأجورهم السابقة ({bl(196)})، وللمحكمة بطلب الأمين النظر في إنهاء عقودهم في التصفية وفق نظام العمل ({bl(114)}).</li>
<li><strong>وفاة المدين:</strong> يستمر الإجراء، ويجتمع الورثة والدائنون لتقرير تأسيس شركة تحل محل المدين أو طلب التصفية ({bl(219)}، {bl(222)})، وتدفع مصروفات الدفن قبل الديون ذات الأولوية ({bl(225)}).</li>
</ul>

<h2 id="crimes">الأفعال المجرمة والعقوبات</h2>
<ul>
<li><strong>أفعال المدين ومديريه:</strong> إساءة التصرف في الأصول، وممارسة النشاط بقصد الاحتيال، والاستمرار في النشاط مع انتفاء إمكانية تجنب التصفية، وغيرها إذا أضرت بالدائنين ({bl(200)}).</li>
<li><strong>أفعال أي شخص:</strong> اختلاس الأصول أو إخفاؤها، وإتلاف الدفاتر أو تغييرها، والحسابات الوهمية ({bl(201)}).</li>
<li><strong>أفعال الدائن:</strong> تقديم مطالبة احتيالية أو مبالغ فيها، والتواطؤ مع المدين ضد بقية الدائنين، وإساءة استغلال إجراءات الإفلاس ({bl(202)}).</li>
<li><strong>العقوبة:</strong> السجن مدة لا تزيد على خمس سنوات وغرامة لا تزيد على خمسة ملايين ريال أو إحداهما، وللمحكمة حظر إدارة المنشآت الربحية أو تملك حصص مسيطرة فيها مدة لا تزيد على خمس سنوات ({bl(203)}).</li>
<li><strong>مخالفة النظام واللائحة:</strong> غرامة لا تزيد على 500,000 ريال ({bl(207)})، وتضاعف العقوبات عند العود خلال ثلاث سنوات ({bl(209)})، وتختص النيابة العامة بالتحقيق والادعاء ({bl(208)}).</li>
</ul>

<h2 id="how">كيف تقدم طلب الإفلاس؟</h2>
<ol>
<li>حدد الإجراء المناسب بالأداة أعلاه، وراجع شروطه في النظام.</li>
<li>جهز المعلومات والوثائق المطلوبة في <a href="/saudi-laws/{enc('لائحة_المعلومات_والوثائق_المنصوص_عليها_في_نظام_الإفلاس_ولائحته_التنفيذية')}">لائحة المعلومات والوثائق</a> (القوائم المالية، قائمة الدائنين والأصول، المقترح بحسب الإجراء).</li>
<li>قدم الطلب إلى المحكمة التجارية عبر بوابة القضاء التجاري في موقع وزارة العدل، أو أصدر قرار الافتتاح وأودعه في سجل الإفلاس في إجراءات صغار المدينين بحسب نوع الإجراء.</li>
<li>للدائنين: تابع صفحة الإعلانات وخدمة المطالبات في موقع لجنة الإفلاس لمعرفة الإجراءات المفتتحة وتقديم المطالبات في مواعيدها، واستعن بـ<a href="/tools/bankruptcy-claim">أداة تجهيز مطالبة الدائن</a> لحساب آخر موعد وفحص اكتمال مطالبتك.</li>
</ol>

<h2 id="glossary">مصطلحات الإفلاس</h2>
<p>تعريفات {bl(1)} من نظام الإفلاس بإيجاز:</p>
<dl class="bk-gl"><div><dt>المتعثر</dt><dd>مدين توقف عن سداد دين مطالب به في موعد استحقاقه.</dd></div><div><dt>المفلس</dt><dd>مدين استغرقت ديونه جميع أصوله.</dd></div><div><dt>المدين الصغير</dt><dd>مدين تنطبق عليه المعايير التي تضعها لجنة الإفلاس بالتنسيق مع الهيئة العامة للمنشآت الصغيرة والمتوسطة.</dd></div><div><dt>الطرف ذو العلاقة</dt><dd>مدير المدين وعضو مجلس إدارته وشريكه ومالكه وأقاربهم حتى الدرجة الثالثة، ومن بينه وبين المدين علاقة عمل، ومن يسيطر على المدين أو يسيطر عليه المدين بملكية تزيد على 50%.</dd></div><div><dt>أمين الإفلاس</dt><dd>من تعينه المحكمة أو مقدم الطلب لأداء مهمات الإجراء، ويشمل أمين إعادة التنظيم المالي وأمين التصفية.</dd></div><div><dt>أصول التفليسة</dt><dd>أصول المدين في تاريخ افتتاح الإجراء أو خلال سريانه.</dd></div><div><dt>ديون التفليسة</dt><dd>الديون الثابتة في ذمة المدين في تاريخ افتتاح إجراء التصفية أو الناشئة عن عقود أو التزامات سابقة عليه.</dd></div><div><dt>تعليق المطالبات</dt><dd>تعليق الحق في اتخاذ أو استكمال أي إجراء أو تصرف أو دعوى تجاه المدين أو أصوله أو ضامن دينه خلال مدة محددة.</dd></div><div><dt>المقترح</dt><dd>عرض التسوية الوقائية أو إعادة التنظيم المالي (ونسختيهما لصغار المدينين) الذي يصوت عليه الدائنون.</dd></div><div><dt>الخطة</dt><dd>المقترح المقبول أو المصدق عليه بحسب نوع الإجراء.</dd></div><div><dt>الإيداع القضائي</dt><dd>تسليم الأمين المحكمةَ قرار المدين الصغير أو الجهة المختصة بافتتاح إعادة التنظيم المالي لصغار المدينين أو التصفية لصغار المدينين.</dd></div><div><dt>سجل الإفلاس</dt><dd>سجل تنشئه لجنة الإفلاس وتحفظه وتديره، وتودع فيه الأحكام والقرارات.</dd></div><div><dt>الكيان المنظم</dt><dd>شخص مرخص له بممارسة نشاط مالي أو يدير مرفقًا عامًا، كالبنوك والتأمين والاتصالات.</dd></div></dl>

<h2 id="lib">أنظمة الإفلاس في مكتبة الأنظمة</h2>
<div class="grid">{bk_lib}</div>
{('<h2>مقالات عن الإفلاس</h2><div class="grid">' + "".join(card(a, cats) for a in bk_arts[:6]) + '</div>') if bk_arts else ''}

<section class="faq"><h2 id="faq">أسئلة شائعة عن الإفلاس</h2>
{bk_faq_h}</section>
<p class="note">المرجع: نظام الإفلاس الصادر بالمرسوم الملكي رقم (م/50) وتاريخ 28/5/1439هـ وتعديلاته (ومنها تعديل المادتين 46 و147)، ولائحته التنفيذية، وقرارات لجنة الإفلاس المنشورة في موقعها الرسمي (bankruptcy.gov.sa). المحتوى توعوي عام، والعبرة بالنص الرسمي النافذ وما تقضي به المحكمة التجارية.</p>
{share(SITE + "/bankruptcy/", "دليل الإفلاس في السعودية: الإجراءات وحقوق المدين والدائن", "شارك الدليل:")}
</article>
<script src="/static/bk.js?v={VER}" defer></script>"""
    bk_ld = [crumbs([("الرئيسية", "/"), ("الإفلاس", None)])[1],
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in bk_faq]}]
    write("/bankruptcy/", page("/bankruptcy/", f"الإفلاس في السعودية {YEAR} | دليل إجراءات الإفلاس ونظامه وحقوق الدائنين", bk,
          "دليل شامل لنظام الإفلاس السعودي: التسوية الوقائية وإعادة التنظيم المالي والتصفية وإجراءات صغار المدينين، والمدد وترتيب الديون والعقوبات، مع أداة اختيار الإجراء المناسب.",
          "/static/img/og-bankruptcy.jpg", bk_ld, full_title=True), TODAY)

    # حاسبة توزيع حصيلة التصفية
    bkd_faq = [
        ("كيف توزع حصيلة التصفية على الدائنين؟", "تُستوفى أولًا أتعاب الأمين والخبير ومصروفات البيع (المادة 195)، ثم الديون بحسب أولويتها في المادة 196، ويُقسم ما لا يكفي لديون الدرجة الواحدة قسمة غرماء (المادة 198)."),
        ("ماذا يحدث إذا لم تكف قيمة الرهن لسداد الدين المضمون؟", "يُعامل المتبقي دينًا غير مضمون، وإذا زادت قيمة الأصل المرهون على الدين أضيف الفائض إلى أصول التفليسة (المادة 197)."),
        ("ما أولوية أجور العمال في الإفلاس؟", "لعمال المدين أولوية بمبلغ يعادل أجر 30 يومًا بعد الديون المضمونة والتمويل المضمون، ثم أجورهم السابقة قبل الديون غير المضمونة (المادة 196)."),
        ("هل للحكومة أولوية في ديون الضرائب؟", "الرسوم والاشتراكات والضرائب والمستحقات الحكومية غير المضمونة تأتي في آخر الترتيب بعد الديون غير المضمونة (المادة 196)."),
        ("ماذا يحدث بالفائض بعد سداد الديون؟", "يرده الأمين إلى المدين بعد الوفاء بجميع ديونه (المادة 119)."),
    ]
    bkd = f"""{crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("حاسبة توزيع حصيلة التصفية", None)])[0]}
<article class="post calc">
<h1>حاسبة توزيع حصيلة التصفية على الدائنين وفق نظام الإفلاس السعودي</h1>
<p class="lead">أدخل حصيلة بيع الأصول وأتعاب الإجراء وديون الدائنين بدرجاتها، فتحسب الحاسبة نصيب كل دائن بحسب ترتيب الأولوية في {bl(196)} وقسمة الغرماء في {bl(198)}، مع معالجة الرهن وفق {bl(197)}، وتقريرًا قابلًا للطباعة وPDF.</p>
<form id="bkd" class="eos" data-law="{BKL}" onsubmit="return false">
<fieldset><legend>1. الحصيلة والمصروفات</legend><div class="row2">
<label>حصيلة بيع الأصول غير المرهونة (والنقد المتاح)<input id="pool" type="number" min="0" step="any" inputmode="decimal" placeholder="مثال: 1000000"></label>
<label>أتعاب الأمين والخبير ومصروفات البيع (م195)<input id="fees" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label></div></fieldset>
<fieldset><legend>2. الدائنون</legend><p class="hint">للدين المرهون أدخل حصيلة بيع الأصل الضامن له؛ فهو يُستوفى منها أولًا.</p>
<div id="bkrows" class="items"></div><p class="wtot"><button type="button" id="bkadd" class="sec">+ إضافة دائن</button></p></fieldset>
<button type="button" id="bkdgo">احسب التوزيع</button>
</form>
<div id="bkdout" class="eos-out" aria-live="polite" hidden></div>
<h2>ترتيب سداد الديون في التصفية</h2>
{pri_h}
<section class="faq"><h2>أسئلة شائعة</h2>
{"".join(f"<details><summary>{E(q)}</summary><p>{bkl(x)}</p></details>" for q, x in bkd_faq)}</section>
<p class="note">الحاسبة توعوية تقديرية. والعبرة بقرار التوزيع الذي يصدره الأمين وما تقضي به المحكمة التجارية. <a href="/bankruptcy/">دليل الإفلاس الكامل ←</a></p>
{share(SITE + "/tools/bankruptcy-distribution", "حاسبة توزيع حصيلة التصفية وفق نظام الإفلاس", "شارك الحاسبة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/bk.js?v={VER}" defer></script>"""
    bkd_ld = [crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("حاسبة توزيع حصيلة التصفية", None)])[1],
              {"@context": "https://schema.org", "@type": "WebApplication", "name": "حاسبة توزيع حصيلة التصفية", "url": SITE + "/tools/bankruptcy-distribution", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/"}, "dateModified": TODAY,
               "description": "حساب نصيب كل دائن من حصيلة التصفية بحسب ترتيب أولوية الديون في نظام الإفلاس السعودي.", "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in bkd_faq]}]
    write("/tools/bankruptcy-distribution", page("/tools/bankruptcy-distribution", f"حاسبة توزيع حصيلة التصفية {YEAR} | ترتيب ديون الإفلاس في السعودية", bkd,
          "احسب نصيب كل دائن من حصيلة التصفية وفق ترتيب أولوية الديون في نظام الإفلاس السعودي: الرهن، وأجور العمال، والديون غير المضمونة، والمستحقات الحكومية.",
          "/static/img/og-bankruptcy.jpg", bkd_ld, full_title=True), TODAY)

    # حاسبة نتيجة تصويت الدائنين
    bkv_faq = [
        ("كيف تحسب موافقة فئة الدائنين على المقترح؟", "تعد الفئة موافقة إذا وافق على المقترح دائنون تمثل مطالباتهم ثلثي قيمة ديون المصوتين في الفئة، وكان من ضمنهم دائنون تمثل مطالباتهم أكثر من نصف قيمة ديون الأطراف غير ذوي العلاقة إن وجدوا (المادتان 31 و79)."),
        ("هل يحسب الدائن الذي لم يصوت؟", "لا، فالنسبة تقاس على قيمة ديون المصوتين، فلا يدخل من لم يصوت في الحساب."),
        ("ما حكم رفض فئة واحدة لمقترح التسوية الوقائية؟", "لا يكون المقترح مقبولًا في التسوية الوقائية إلا إذا وافقت عليه كل فئة من فئات الدائنين (المادة 31)."),
        ("هل يمكن التصديق على مقترح إعادة التنظيم المالي إذا رفضته فئة؟", "نعم، إذا قبلته فئة واحدة على الأقل، ووافق عليه دائنون تمثل مطالباتهم 50% على الأقل من مطالبات المصوتين في جميع الفئات، ورأت المحكمة أنه يحقق مصالح أغلبية الدائنين ويستوفي معايير العدالة (المادة 80)."),
        ("من هو الطرف ذو العلاقة؟", "مدير المدين وعضو مجلس إدارته وشريكه ومالكه وأقاربهم حتى الدرجة الثالثة، ومن بينه وبين المدين علاقة عمل، ومن يسيطر على المدين أو يسيطر عليه المدين بملكية تزيد على 50% (المادة 1)."),
        ("ما نصاب قرارات الدائنين في التصفية؟", "يصح القرار إذا صوت عليه دائنون يمثلون أغلبية قيمة مطالبات الدائنين المصوتين (المادة 108)، ولا يصوت إلا أصحاب المطالبات غير المتنازع عليها ما لم تسمح المحكمة (المادة 109)."),
    ]
    bkv = f"""{crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("حاسبة نتيجة تصويت الدائنين", None)])[0]}
<article class="post calc">
<h1>حاسبة نتيجة تصويت الدائنين على مقترح التسوية أو إعادة التنظيم المالي</h1>
<p class="lead">أدخل الدائنين وفئاتهم وقيمة مطالباتهم المقبولة وتصويت كل منهم، فتحسب الحاسبة موافقة كل فئة بنصاب الثلثين وشرط غير ذوي العلاقة ({bl(31)}، {bl(79)})، وحالة التصديق رغم رفض فئة ({bl(80)})، ونصاب صغار المدينين وقرارات التصفية، مع تقرير قابل للطباعة وPDF.</p>
<form id="bkv" class="eos" data-law="{BKL}" onsubmit="return false">
<fieldset><legend>1. الإجراء</legend><div class="row2">
<label>نوع الإجراء<select id="vmode">
<option value="ro" selected>إعادة التنظيم المالي</option><option value="ps">التسوية الوقائية</option>
<option value="sps">التسوية الوقائية لصغار المدينين</option><option value="sro">إعادة التنظيم المالي لصغار المدينين</option>
<option value="liq">قرار الدائنين في التصفية (بيع أصل مؤثر، رفع دعوى، إرجاء البيع، الصلح)</option></select></label>
<label data-modes="ps ro sps">تصويت الملاك (إذا مس المقترح حقوقهم)<select id="vown"><option value="">لا يمس حقوقهم</option><option value="y">قبلوا المقترح</option><option value="n">رفضوا المقترح</option></select></label>
<label data-modes="liq" class="ck"><input type="checkbox" id="vcp"> سمحت المحكمة بتصويت أصحاب المطالبات المتنازع عليها</label></div></fieldset>
<fieldset><legend>2. الدائنون وتصويتهم</legend><p class="hint">أدخل قيمة المطالبة كما في قائمة المطالبات المقبولة. اكتب اسم الفئة كما في المقترح؛ والدائنون بالاسم نفسه فئة واحدة.</p>
<datalist id="bkvcls"><option value="مضمونون"><option value="غير مضمونين"><option value="العمال"><option value="جهات حكومية"><option value="ذوو العلاقة"></datalist>
<div id="bkvrows" class="items"></div><p class="wtot"><button type="button" id="bkvadd" class="sec">+ إضافة دائن</button></p></fieldset>
<button type="button" id="bkvgo">احسب نتيجة التصويت</button>
</form>
<div id="bkvout" class="eos-out" aria-live="polite" hidden></div>
<h2>قواعد التصويت في نظام الإفلاس</h2>
<div class="tw"><table class="bk-tbl"><thead><tr><th>الإجراء</th><th>متى يقبل المقترح أو القرار</th><th>السند</th></tr></thead><tbody>
<tr><th>التسوية الوقائية</th><td>موافقة كل فئة: ثلثا ديون المصوتين فيها، ومن ضمنهم أكثر من نصف ديون غير ذوي العلاقة، ثم تصديق المحكمة</td><td>{bl(31)}، {bl(34)}</td></tr>
<tr><th>إعادة التنظيم المالي</th><td>قبول جميع الفئات والملاك، أو قبول فئة واحدة مع موافقة 50% من مطالبات المصوتين في جميع الفئات وتقدير المحكمة</td><td>{bl(79)}، {bl(80)}</td></tr>
<tr><th>التسوية الوقائية لصغار المدينين</th><td>ثلثا ديون المصوتين، ومن ضمنهم أكثر من نصف ديون غير ذوي العلاقة، ويسري من إيداع النتيجة</td><td>{bl(134)}، {bl(136)}</td></tr>
<tr><th>إعادة التنظيم المالي لصغار المدينين</th><td>إجماع المضمونين، وثلثا ديون غير المضمونين المصوتين مع شرط غير ذوي العلاقة</td><td>{bl(153)}، {bl(154)}</td></tr>
<tr><th>قرارات التصفية</th><td>أغلبية قيمة مطالبات المصوتين، وأصحاب المطالبات غير المتنازع عليها</td><td>{bl(108)}، {bl(109)}</td></tr>
</tbody></table></div>
<section class="faq"><h2>أسئلة شائعة</h2>
{"".join(f"<details><summary>{E(q)}</summary><p>{bkl(x)}</p></details>" for q, x in bkv_faq)}</section>
<p class="note">الحاسبة توعوية تقديرية، ولا تغني عن محضر التصويت وما تقضي به المحكمة التجارية. <a href="/bankruptcy/#vote">تصويت الدائنين في دليل الإفلاس ←</a> · <a href="/tools/bankruptcy-claim">أداة تجهيز مطالبة الدائن ←</a></p>
{share(SITE + "/tools/bankruptcy-vote", "حاسبة نتيجة تصويت الدائنين وفق نظام الإفلاس", "شارك الحاسبة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/bk.js?v={VER}" defer></script>"""
    bkv_ld = [crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("حاسبة نتيجة تصويت الدائنين", None)])[1],
              {"@context": "https://schema.org", "@type": "WebApplication", "name": "حاسبة نتيجة تصويت الدائنين", "url": SITE + "/tools/bankruptcy-vote", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/"}, "dateModified": TODAY,
               "description": "حساب نتيجة تصويت الدائنين على مقترح التسوية الوقائية وإعادة التنظيم المالي وفق نظام الإفلاس السعودي.", "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in bkv_faq]}]
    write("/tools/bankruptcy-vote", page("/tools/bankruptcy-vote", f"حاسبة تصويت الدائنين {YEAR} | نصاب قبول مقترح الإفلاس في السعودية", bkv,
          "احسب نتيجة تصويت الدائنين على مقترح التسوية الوقائية أو إعادة التنظيم المالي: نصاب الثلثين لكل فئة، وشرط غير ذوي العلاقة، والتصديق رغم رفض فئة، وفق نظام الإفلاس.",
          "/static/img/og-bankruptcy.jpg", bkv_ld, full_title=True), TODAY)

    # أداة تجهيز مطالبة الدائن
    bkc_faq = [
        ("ما المدة المحددة لتقديم مطالبة الدائن في الإفلاس؟", "يحددها إعلان الافتتاح، ولا تزيد على 90 يومًا من الإعلان أو التبليغ في إعادة التنظيم المالي والتصفية (المادة 56)، و60 يومًا في إجراءات صغار المدينين (المادة 150) والتصفية الإدارية (المادة 172)."),
        ("ماذا يجب أن تتضمن المطالبة؟", "قيمتها في تاريخ حكم الافتتاح، والدين الذي لم يستحق بعد وموعد استحقاقه، والوثائق المؤيدة، وما إذا كانت مضمونة وطبيعة ضماناتها، وقيمة تقديرية إذا لم تكن القيمة محددة بدقة (المادة 63)."),
        ("هل أقدم مطالبة بالدين الآجل أو المحتمل؟", "نعم، تقدم المطالبة الحالة والآجلة والموقوفة على شرط والمحتملة وكل ما له قيمة مالية حالية أو مستقبلية (المادة 63)."),
        ("ماذا لو استوفيت جزءًا من الدين من الضامن؟", "يخصم الدائن ما حصل عليه من مطالبته، وللضامن أن يقدم مطالبة بما أداه (المادة 111)."),
        ("ماذا لو أوصى الأمين برفض مطالبتي؟", "يبلغك خلال 5 أيام من تقديم قائمة المطالبات إلى المحكمة، ولك أن تطلب من المحكمة النظر في مطالبتك (المادة 68)."),
        ("كيف أطالب في التسوية الوقائية؟", "لا يعين فيها أمين لتلقي المطالبات؛ فالمدين يحدد الدائنين في المقترح، ومن لم تدرج مطالبته يطلب من المحكمة إدراجها خلال 14 يومًا من إعلان المدين افتتاح الإجراء (المادة 33 من اللائحة التنفيذية)."),
    ]
    docs_h = "".join(f'<label><input type="checkbox" id="{i}"> {t}</label>' for i, t in [("d1", "العقد أو أمر الشراء أو الاتفاق المنشئ للدين"), ("d2", "الفواتير أو المستخلصات وما يثبت التسليم أو التنفيذ"), ("d3", "كشف حساب أو مطابقة رصيد موقعة"), ("d4", "الحكم أو السند التنفيذي أو الورقة التجارية (إن وجدت)"), ("d5", "مستندات الضمان: الرهن أو الكفالة أو غيرهما"), ("d6", "المطالبات والمراسلات السابقة مع المدين"), ("d7", "ما يثبت صفة مقدم المطالبة: السجل التجاري أو الوكالة أو التفويض")])
    bkc = f"""{crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("أداة تجهيز مطالبة الدائن", None)])[0]}
<article class="post calc">
<h1>أداة تجهيز مطالبة الدائن في إجراءات الإفلاس</h1>
<p class="lead">إذا افتتح إجراء إفلاس لمدينك: احسب آخر موعد لتقديم مطالبتك، وافحص اكتمال بياناتها ومستنداتها وفق {bl(63)}، واعرف ما يلي التقديم من توصية الأمين والاعتراض والتصويت والتوزيع، ثم اطبع ملخصًا منظمًا لمطالبتك.</p>
<form id="bkc" class="eos" data-law="{BKL}" onsubmit="return false">
<fieldset><legend>1. الإجراء والمواعيد</legend><div class="row2">
<label>الإجراء المفتتح للمدين<select id="cproc"><option value="ro">إعادة التنظيم المالي</option><option value="liq">التصفية</option><option value="sro">إعادة التنظيم المالي لصغار المدينين</option><option value="sliq">التصفية لصغار المدينين</option><option value="adm">التصفية الإدارية</option><option value="ps">التسوية الوقائية</option></select></label>
<label>تاريخ الإعلان أو تبليغك بالافتتاح<input id="cann" type="date"></label>
<label id="cdlwrap">آخر موعد لتقديم المطالبات بحسب الإعلان (إن ذُكر)<input id="cdl" type="date"></label></div>
<p class="hint" id="cpsnote" hidden>في التسوية الوقائية: أدخل تاريخ إعلان المدين افتتاح الإجراء، لحساب مهلة طلب إدراج مطالبتك لدى المحكمة.</p></fieldset>
<fieldset><legend>2. الدائن والمدين</legend><div class="row2">
<label>اسم الدائن وصفته<input id="cname" type="text" placeholder="مثال: شركة ... (دائن)"></label>
<label>اسم المدين<input id="cdeb" type="text" placeholder="كما في إعلان الافتتاح"></label></div>
<div class="bk-opts"><label><input type="checkbox" id="crel"> أنا طرف ذو علاقة بالمدين (شريك أو مدير أو قريب أو شركة شقيقة...)</label></div></fieldset>
<fieldset><legend>3. المطالبة</legend><div class="row2">
<label>قيمة المطالبة في تاريخ حكم الافتتاح<input id="camt" type="number" min="0" step="any" inputmode="decimal" placeholder="مثال: 350000"></label>
<label>نوع الدين<select id="ctype"><option value="due">حال</option><option value="later">آجل لم يستحق بعد</option><option value="cond">موقوف على شرط</option><option value="cont">محتمل</option></select></label>
<label id="cduewrap" hidden>تاريخ استحقاق الدين الآجل<input id="cdue" type="date"></label></div>
<div class="bk-opts"><label><input type="checkbox" id="cest"> القيمة تقديرية (غير محددة بدقة)</label>
<label><input type="checkbox" id="csec"> المطالبة مضمونة (رهن أو ضمان آخر)</label>
<label><input type="checkbox" id="cgua"> للدين ضامن أو كفيل</label>
<label><input type="checkbox" id="cset"> للمدين دين في ذمتي (احتمال مقاصة)</label></div>
<div class="row2" id="csecwrap" hidden><label>نوع الضمان<input id="cstype" type="text" placeholder="مثال: رهن عقاري، رهن أسهم"></label>
<label>القيمة التقديرية للأصل الضامن<input id="csval" type="number" min="0" step="any" inputmode="decimal"></label></div>
<div class="row2"><label>ما استوفيته من الضامن أو غيره (يُخصم)<input id="crec" type="number" min="0" step="any" inputmode="decimal" placeholder="0"></label>
<label class="ck"><input type="checkbox" id="cnorec"> لم أستوف شيئًا من الضامن</label></div></fieldset>
<fieldset><legend>4. المستندات المتوفرة</legend><div class="bk-opts">{docs_h}</div></fieldset>
<button type="button" id="bkcgo">افحص المطالبة واحسب الموعد</button>
</form>
<div id="bkcout" class="eos-out" aria-live="polite" hidden></div>
<h2>ما يوجبه النظام في مطالبة الدائن</h2>
<ul>
<li>تقديمها إلى الأمين (أو لجنة الإفلاس في التصفية الإدارية) وفق النموذج المحدد وخلال المدة ({rl(13, 68)}).</li>
<li>بيان قيمتها في تاريخ حكم الافتتاح، والدين غير المستحق وموعد استحقاقه، وإرفاق الوثائق المؤيدة، وتحديد ما إذا كانت مضمونة وطبيعة الضمان ({bl(63)}).</li>
<li>تقديمها بقيمة تقديرية إذا لم تكن قيمتها محددة بدقة، ويتحقق الأمين من قيمتها الفعلية ({bl(63)}).</li>
<li>خصم ما استوفاه الدائن من الضامن أو غيره قبل الافتتاح أو بعده ({bl(111)}).</li>
<li>تقديم مطالبة احتيالية أو مبالغ فيها جريمة يعاقب عليها النظام ({bl(202)}، {bl(203)}).</li>
</ul>
<section class="faq"><h2>أسئلة شائعة</h2>
{"".join(f"<details><summary>{E(q)}</summary><p>{bkl(x)}</p></details>" for q, x in bkc_faq)}</section>
<p class="note">الأداة لا تقدم المطالبة ولا ترسل أي بيانات؛ فكل ما تدخله يبقى في متصفحك. والتقديم يكون إلى الأمين أو لجنة الإفلاس وفق النموذج المعتمد. <a href="/bankruptcy/#claims">رحلة مطالبة الدائن في دليل الإفلاس ←</a> · <a href="/tools/bankruptcy-vote">حاسبة نتيجة التصويت ←</a></p>
{share(SITE + "/tools/bankruptcy-claim", "أداة تجهيز مطالبة الدائن في إجراءات الإفلاس", "شارك الأداة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/bk.js?v={VER}" defer></script>"""
    bkc_ld = [crumbs([("الرئيسية", "/"), ("الإفلاس", "/bankruptcy/"), ("أداة تجهيز مطالبة الدائن", None)])[1],
              {"@context": "https://schema.org", "@type": "WebApplication", "name": "أداة تجهيز مطالبة الدائن في الإفلاس", "url": SITE + "/tools/bankruptcy-claim", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/"}, "dateModified": TODAY,
               "description": "حساب آخر موعد لتقديم مطالبة الدائن في إجراءات الإفلاس السعودية وفحص اكتمال بياناتها ومستنداتها.", "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in bkc_faq]}]
    write("/tools/bankruptcy-claim", page("/tools/bankruptcy-claim", f"تقديم مطالبة الدائن في الإفلاس {YEAR} | المدة والمستندات وفحص الاكتمال", bkc,
          "جهّز مطالبتك كدائن في إجراء الإفلاس: آخر موعد للتقديم (90 أو 60 يومًا)، وما توجبه المادة 63 من بيانات ومستندات، وتوصية الأمين والاعتراض، مع ملخص قابل للطباعة.",
          "/static/img/og-bankruptcy.jpg", bkc_ld, full_title=True), TODAY)

    # ---------- حاسبة المهل النظامية (/tools/deadlines، القواعد في content/deadlines.json) ----------
    DLC = json.loads((ROOT / "content/deadlines.json").read_text(encoding="utf-8"))
    dl_laws = {d["meta"]["slug"]: d for d in laws}

    def dl_ref(slug, n, aid=None, mk=""):
        d = dl_laws.get(slug)
        if not d or not any(str(x.get("articleNumber")) == str(n) for x in d["getArticles"]):
            raise SystemExit(f"إحالة في المهل أو النماذج: المادة {n} من {slug} غير موجودة في المكتبة")
        nm = re.sub(r"\s*[١1]448هـ$", "", law_title(d["meta"]["titleAr"]))
        return f"/saudi-laws/{enc(slug)}#{aid or 'a' + str(n)}", f"المادة ({n}{mk}) من {nm}"

    dl_rules, dl_opts, dl_rows, dl_grp = [], "", "", []
    for g in DLC["groups"]:
        dl_opts += f'<optgroup label="{E(g["t"])}">' + "".join(f'<option value="{r["id"]}">{E(r["t"])}</option>' for r in g["rules"]) + "</optgroup>"
        dl_rows += f'<tr><th colspan="4">{E(g["t"])}</th></tr>'
        dl_grp.append({"t": g["t"], "rules": []})
        for r in g["rules"]:
            r = json.loads(json.dumps(r))
            for s in r["steps"]:
                s["u"], s["a"] = dl_ref(s["law"], s["art"], s.get("aid"), s.get("mk", ""))
            for sl in dict.fromkeys(s["law"] for s in r["steps"]):  # تنبيه آلي إذا أُلغي نظام المهلة أو تقرر حلول غيره محله (content/law-status.json)
                v = LL.law(LL.by_slug[sl]) if LL and sl in LL.by_slug else None
                if v and v["k"] == "repealed":
                    nw = law_title(LL.laws[v["by"]]["titleAr"])
                    r["note"] = (r.get("note", "") + (f" تنبيه: {law_title(dl_laws[sl]['meta']['titleAr'])} حلّ محله {nw}، فتحقق من المهلة في النظام الجديد ومن النظام الواجب التطبيق على واقعتك." if v["done"] else
                                 f" تنبيه: صدر {nw} ويحل محل {law_title(dl_laws[sl]['meta']['titleAr'])} بعد انقضاء أجل نفاذه في {LLK.ar_date(v['end'])}، فتحقق من النظام الواجب التطبيق على واقعتك.")).strip()
            extra = [dl_ref(*x) for x in r.pop("ref", [])]
            unit = lambda s: {"day": f'{s["n"]} يومًا' if s["n"] > 10 else f'{s["n"]} أيام', "workday": f'{s["n"]} أيام عمل', "hmonth": f'{s["n"]} شهرًا هجريًا',
                              "hyear": "سنة هجرية" if s["n"] == 1 else f'{s["n"]} سنوات هجرية'}[s["unit"]]
            seen_u, refs = set(), []
            for u, a in [(s["u"], s["a"]) for s in r["steps"]] + extra:
                if u not in seen_u:
                    seen_u.add(u)
                    refs.append(f'<a class="lawref" href="{u}">{E(a)}</a>')
            dl_rows += (f'<tr><td>{E(r["t"])}</td><td>' + "<br>".join(f'{E(s["t"])}: <b>{unit(s)}</b>' for s in r["steps"]) + f'</td><td>{E(r["from"])}</td><td>{"<br>".join(refs)}</td></tr>')
            dl_rules.append(r); dl_grp[-1]["rules"].append(r)
    m22 = '<a class="lawref" href="{}">{}</a>'.format(*dl_ref("نظام_المرافعات_الشرعية", 22))
    dl_faq = [
        ("كم مدة الاستئناف في السعودية؟", "ثلاثون يومًا في الأحكام عمومًا، وعشرة أيام في المسائل المستعجلة (المادة 187 من نظام المرافعات الشرعية). وفي المحاكم التجارية ثلاثون يومًا، وعشرة أيام في أحكام الاختصاص والدعاوى المستعجلة (المادة 79 من نظام المحاكم التجارية)."),
        ("متى تبدأ مهلة الاعتراض على الحكم؟", "من تاريخ تسلم صورة صك الحكم، أو من التاريخ المحدد لتسلمها إن لم يحضر المحكوم عليه. ويبدأ موعد الاعتراض على الحكم الغيابي من تاريخ تبليغه (المادة 179 من نظام المرافعات الشرعية)."),
        ("هل يُحسب يوم التبليغ من المدة؟", "لا، فلا يُحسب يوم الإعلان أو اليوم الذي حدث فيه الأمر المجري للموعد، وينقضي الموعد بانقضاء اليوم الأخير منه (المادة 22 من نظام المرافعات الشرعية)."),
        ("ماذا لو وافق آخر يوم عطلة رسمية؟", "يمتد الموعد إلى أول يوم عمل بعدها (المادة 22 من نظام المرافعات الشرعية). والأحوط الإيداع قبل العطلة."),
        ("كم مدة رفع الدعوى العمالية؟", "لا تُقبل الدعوى العمالية بعد مضي اثني عشر شهرًا من تاريخ انتهاء علاقة العمل، ما لم يقدم المدعي عذرًا تقبله المحكمة أو يصدر إقرار بالحق من المدعى عليه (المادة 234 المضافة إلى نظام العمل)."),
        ("كم مدة رفع دعوى بطلان حكم التحكيم؟", "ستون يومًا تالية لتاريخ إبلاغ الطرف بحكم التحكيم (المادة 51 من نظام التحكيم)."),
    ]
    if OF:  # القواعد نفسها لبرنامج المكتب (static/office-pro.js)
        office_data("office-rules", {"checked": DLC["checked"], "groups": dl_grp})
    dl_data = json.dumps(dl_rules, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    dl_body = f"""{crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("حاسبة المهل النظامية", None)])[0]}
<article class="post calc">
<h1>حاسبة المهل النظامية: مواعيد الاعتراض والتظلم والدعاوى</h1>
<p class="lead">اختر الإجراء واكتب تاريخ بدء المهلة، وتطلع لك مواعيده بالميلادي والهجري ومعها المادة اللي تقررها. بعدها احفظ الموعد في ملف قضيتك أو تقويمك، ونذكّرك به على بريدك.</p>
<p class="note dl-warn" role="note"><b>للاسترشاد فقط:</b> الحاسبة أداة مساعدة، وليست استشارة قانونية، ولا يُعتمد عليها وحدها في حفظ حق أو ميعاد. اقرأ نص المادة المبيّن مع كل مهلة، وتحقق من تعديلاته ومن تاريخ التبليغ في أوراقك، وراجع محاميًا قبل فوات الموعد بوقت كافٍ. وقد تسري على حالتك مهلة أقصر أو نص خاص.</p>
<form id="dlf" class="eos" onsubmit="return false">
<fieldset><legend>1. الإجراء</legend><label>ما الذي تريد حساب مهلته؟<select id="dlr"><option value="">اختر…</option>{dl_opts}</select></label></fieldset>
<fieldset><legend>2. التواريخ</legend><label><span id="dlfrom">تاريخ بدء المهلة</span><input type="date" id="dls"></label><div id="dlask"></div>
<details><summary>أضف عطلة رسمية تقع في المدة (اختياري)</summary><p class="hint">تعرف الحاسبة عطلة الجمعة والسبت وحدها. أضف إجازات الأعياد والعطل المعلنة ليظهر أثرها في آخر يوم وفي المهل المحسوبة بأيام العمل.</p><div id="dlhol"></div><button type="button" id="dlhadd" class="sec">+ إضافة عطلة</button></details></fieldset>
<button type="button" id="dlgo">احسب المهلة</button>
</form>
<div id="dlout" class="eos-out" aria-live="polite" hidden></div>
<h2>كيف تُحسب المهلة؟</h2>
<ul><li>لا يُحسب يوم الإعلان أو اليوم الذي بدأ به الموعد، وينقضي الموعد بانقضاء يومه الأخير ({m22}).</li>
<li>إذا صادف آخر الموعد عطلة رسمية امتد إلى أول يوم عمل بعدها، وتبيّن لك الحاسبة التاريخين.</li>
<li>السنوات والأشهر محسوبة بالتقويم الهجري (أم القرى).</li>
<li>إذا احتملت المدة أكثر من طريقة حساب أخذت الحاسبة بالتاريخ الأبكر احتياطًا، وبيّنت ذلك.</li></ul>
<h2>جدول المهل</h2>
<div class="tw"><table class="bk-tbl dl-tbl"><thead><tr><th>الإجراء</th><th>المدة</th><th>تبدأ من</th><th>السند</th></tr></thead><tbody>{dl_rows}</tbody></table></div>
<p class="note">آخر مراجعة للمواد على نصها في المكتبة: {ardate(DLC["checked"])}.</p>
<section class="faq"><h2>أسئلة شائعة</h2>
{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in dl_faq)}</section>
<p class="note">الحساب إرشادي. العبرة بالنص النافذ وبتاريخ التبليغ الثابت في أوراق القضية، فلا تعتمد على الحاسبة أو التذكير وحدهما في حفظ موعد.</p>
{share(SITE + "/tools/deadlines", "حاسبة المهل النظامية: مواعيد الاعتراض والتظلم", "شارك الحاسبة:")}
</article>
<script type="application/json" id="dl-data">{dl_data}</script>
<script src="/static/calc-tools.js?v={{VER}}" defer></script><script src="/static/deadline-core.js?v={{VER}}" defer></script><script src="/static/deadlines.js?v={{VER}}" defer></script>""".replace("{VER}", VER)
    dl_ld = [crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("حاسبة المهل النظامية", None)])[1],
             {"@context": "https://schema.org", "@type": "WebApplication", "name": "حاسبة المهل النظامية", "url": SITE + "/tools/deadlines", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/"}, "dateModified": DLC["checked"],
              "description": "حساب مواعيد الاعتراض على الأحكام والتظلم ودعوى بطلان التحكيم والدعوى العمالية وفق الأنظمة السعودية.", "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in dl_faq]}]
    write("/tools/deadlines", page("/tools/deadlines", f"حاسبة المهل النظامية {YEAR} | مدة الاستئناف والنقض والتظلم في السعودية", dl_body,
          "احسب آخر يوم للاستئناف وطلب النقض والتظلم من القرار الإداري ودعوى بطلان التحكيم والدعوى العمالية، بالتاريخين الهجري والميلادي مع المادة النظامية.",
          None, dl_ld, full_title=True), DLC["checked"])

    # ---------- النماذج الإرشادية (/templates/) ----------
    LWP = f"/saudi-laws/{enc('نظام_العمل_ولائحته_التنفيذية')}"
    ENFP = f"/saudi-laws/{enc('نظام_التنفيذ')}"
    la = lambda n: f'<a class="lawref" href="{LWP}#a{n}">المادة ({n})</a>'
    TPLS = [
        ("resignation", "📄", "نموذج طلب استقالة", f"نموذج طلب استقالة {YEAR} | صيغة جاهزة وفق نظام العمل السعودي",
         "نموذج طلب استقالة يُملأ ويُطبع مجانًا، مع أحكام الاستقالة في نظام العمل السعودي: متى تُعد مقبولة، والعدول عنها، وتصفية المستحقات.",
         "اكتب بياناتك فيظهر الخطاب جاهزًا للطباعة أو النسخ. وقبل التقديم راجع أحكام الاستقالة أدناه.",
         f"""<ul>
<li><strong>متى تُعد مقبولة؟</strong> يُعد طلب الاستقالة مقبولًا إذا مضى على تقديمه ثلاثون يومًا دون رد من صاحب العمل، ولصاحب العمل تأجيل القبول مدة لا تزيد على ستين يومًا بإيضاح مكتوب مسبب يقدمه قبل انقضاء الثلاثين ({la(79)}، الفقرة 1).</li>
<li><strong>لا تكتب تاريخًا مؤجلًا:</strong> لا يصح أن يُحدد في طلب الاستقالة تاريخ مؤجل لها ({la(79)}، الفقرة 4)، ولذلك لا يتضمن النموذج «آخر يوم عمل».</li>
<li><strong>العدول:</strong> للعامل العدول عن الطلب خلال سبعة أيام من تقديمه ما لم يقبله صاحب العمل قبل العدول ({la(79)}، الفقرة 3).</li>
<li><strong>العقد سارٍ حتى الانتهاء:</strong> يبقى عقد العمل ساريًا خلال مدة الطلب، ويلتزم الطرفان بكل التزاماته ({la(79)}، الفقرة 5).</li>
<li><strong>المكافأة عند الاستقالة:</strong> ثلث المكافأة بعد سنتين متتاليتين إلى خمس سنوات، وثلثاها فوق خمس إلى أقل من عشر، وكاملة بعد عشر سنوات ({la(85)}). <a href="/tools/end-of-service">احسبها بالحاسبة العمالية</a>.</li>
<li><strong>التسوية وشهادة الخدمة:</strong> إذا كان العامل هو من أنهى العقد فعلى صاحب العمل تصفية حقوقه خلال مدة لا تزيد على أسبوعين ({la(88)})، وعليه أن يعطيه بناءً على طلبه شهادة خدمة دون مقابل ({la(64)}).</li>
</ul>"""),
        ("end-of-service-claim", "💼", "نموذج مطالبة بمستحقات نهاية الخدمة", f"نموذج مطالبة بمستحقات نهاية الخدمة {YEAR} | خطاب جاهز",
         "خطاب مطالبة صاحب العمل بتسوية مستحقات نهاية الخدمة: المكافأة والأجور المتأخرة وأجر الإجازات، مع مهلة السداد في المادة 88 من نظام العمل.",
         "احسب مستحقاتك أولًا بالحاسبة العمالية، ثم اكتب بياناتك ليظهر خطاب المطالبة جاهزًا للطباعة أو النسخ.",
         f"""<ul>
<li><strong>أساس المكافأة:</strong> أجر نصف شهر عن كل سنة من السنوات الخمس الأولى، وأجر شهر عن كل سنة بعدها، على أساس الأجر الأخير، ولأجزاء السنة بنسبتها ({la(84)}).</li>
<li><strong>موعد التسوية:</strong> خلال أسبوع على الأكثر من انتهاء العلاقة العقدية، وخلال أسبوعين إذا كان العامل هو من أنهى العقد، ولصاحب العمل أن يحسم ما له من دين بسبب العمل ({la(88)}). يغيّر النموذج المدة تلقائيًا بحسب سبب الانتهاء.</li>
<li><strong>تعويض مهلة الإشعار:</strong> في العقد غير محدد المدة إذا لم يراعِ الطرف المنهي مهلة الإشعار ({la(75)} و{la(76)}).</li>
<li><strong>المبلغ:</strong> اكتب الإجمالي من <a href="/tools/end-of-service">الحاسبة العمالية</a> واحتفظ بتقريرها المطبوع مرفقًا.</li>
<li><strong>احفظ ما يثبت التسليم:</strong> سلّم الخطاب بطريقة تثبت تاريخ استلامه.</li>
</ul>"""),
        ("debt-demand", "🧾", "نموذج مطالبة ودية بسداد دين", f"نموذج مطالبة ودية بسداد دين {YEAR} | خطاب جاهز",
         "خطاب مطالبة ودية بسداد دين مستحق بفاتورة أو عقد أو سند لأمر أو شيك، مع مهلة سداد، يُملأ ويُطبع مجانًا، وما يلزم معرفته عن السندات التنفيذية.",
         "اكتب بيانات الدين فيظهر خطاب المطالبة جاهزًا للطباعة أو النسخ.",
         f"""<ul>
<li><strong>اذكر سبب الدين بدقة:</strong> رقم الفاتورة أو العقد أو السند وتاريخه وتاريخ الاستحقاق، واحتفظ بأصل المستند.</li>
<li><strong>هل معك سند تنفيذي؟</strong> لا يجوز التنفيذ الجبري إلا بسند تنفيذي، ومن السندات التنفيذية في نظام التنفيذ: الشيكات، والكمبيالات والسندات لأمر متى كانت مسجلة في المنصات الإلكترونية الوطنية، والعقود والإقرارات الموثقة وفقًا لنظام التوثيق، واتفاقات التسوية ووثائق الصلح الموثقة (<a class="lawref" href="{ENFP}#a7">المادة (7) من نظام التنفيذ</a>). فإن كان دينك ثابتًا بأحدها فقد يُطلب تنفيذه مباشرة دون دعوى.</li>
<li><strong>المدة:</strong> لا يُقبل طلب التنفيذ بموجب سند تنفيذي مضى على تاريخ استحقاقه أكثر من عشر سنوات، دون إخلال بما تقضي به الأحكام النظامية ذات الصلة (<a class="lawref" href="{ENFP}#a11">المادة (11) من نظام التنفيذ</a>).</li>
<li><strong>إن كان المدين في إجراء إفلاس:</strong> لا تكفي المطالبة الودية، بل تُقدَّم المطالبة إلى الأمين في موعدها. استعمل <a href="/tools/bankruptcy-claim">أداة تجهيز مطالبة الدائن</a>.</li>
<li><strong>احفظ ما يثبت التسليم:</strong> أرسل الخطاب بطريقة تثبت تاريخ استلامه.</li>
</ul>"""),
    ]
    rl = lambda slug, n, aid=None, mk="": '<a class="lawref" href="{}">{}</a>'.format(*dl_ref(slug, n, aid, mk))
    LB, CV, SH, CO, BG = "نظام_العمل", "نظام_المعاملات_المدنية", "نظام_المرافعات_الشرعية", "نظام_المحاكم_التجارية", "نظام_المرافعات_أمام_ديوان_المظالم"
    DLNK = lambda rid, t: f'<a href="/tools/deadlines?r={rid}">{t}</a>'
    TPLS += [
        ("resignation-withdrawal", "↩️", "نموذج عدول عن استقالة", f"نموذج عدول عن استقالة {YEAR} | سحب طلب الاستقالة وفق نظام العمل",
         "خطاب عدول عن طلب الاستقالة خلال سبعة أيام من تقديمه وفق المادة التاسعة والسبعين مكرر من نظام العمل السعودي، يُملأ ويُطبع وينزل Word.",
         "اكتب بيانات طلب الاستقالة فيظهر خطاب العدول. المدة سبعة أيام، فلا تؤخره.",
         f"""<ul><li><strong>المدة:</strong> للعامل العدول خلال مدة لا تتجاوز سبعة أيام من تاريخ تقديم الطلب، ما لم يقبله صاحب العمل قبل العدول ({rl(LB, 79, "a79m", " مكرر")}، الفقرة 3). {DLNK("lab-r", "احسب آخر يوم")}.</li>
<li><strong>أثبت التسليم:</strong> أرسل الخطاب بوسيلة تثبت تاريخ وصوله، فالعبرة بوقوع العدول في المدة وقبل القبول.</li>
<li><strong>العقد سارٍ:</strong> يبقى عقد العمل ساريًا خلال مدة طلب الاستقالة (الفقرة 5 من المادة نفسها).</li></ul>"""),
        ("service-certificate", "🎓", "نموذج طلب شهادة خدمة", f"نموذج طلب شهادة خدمة {YEAR} | خطاب جاهز وفق نظام العمل",
         "خطاب طلب شهادة خدمة وإعادة الوثائق من صاحب العمل بعد انتهاء العقد وفق المادة 64 من نظام العمل السعودي.",
         "اكتب بيانات عملك فيظهر خطاب الطلب جاهزًا.",
         f"""<ul><li><strong>دون مقابل:</strong> يلتزم صاحب العمل عند انتهاء العقد بأن يعطي العامل، بناءً على طلبه، شهادة خدمة دون مقابل، يوضح فيها تاريخ الالتحاق وتاريخ انتهاء العلاقة والمهنة والأجر الأخير ({rl(LB, 64)}).</li>
<li><strong>لا إساءة فيها:</strong> لا يجوز تضمين الشهادة ما قد يسيء إلى سمعة العامل أو يقلل من فرص العمل أمامه (النص المعدل للمادة).</li>
<li><strong>الوثائق:</strong> يلتزم صاحب العمل بإعادة ما أودعه العامل لديه من شهادات أو وثائق.</li></ul>"""),
        ("penalty-grievance", "⚖️", "نموذج تظلم من جزاء تأديبي", f"نموذج تظلم من جزاء تأديبي {YEAR} | إنذار أو خصم وفق نظام العمل",
         "تظلم كتابي من قرار إنذار أو خصم أو جزاء تأديبي لدى صاحب العمل وفق المادة 72 المعدلة من نظام العمل، مع مواعيد التظلم والاعتراض.",
         "اكتب بيانات القرار وأسباب تظلمك، كل سبب في سطر.",
         f"""<ul><li><strong>التظلم أولًا:</strong> للعامل التظلم كتابة للجهة المختصة لدى صاحب العمل خلال ثلاثين يومًا من إبلاغه بالقرار، عدا أيام العطل الرسمية ({rl(LB, 72)}، النص المعدل بالمرسوم الملكي م/44).</li>
<li><strong>ثم المحكمة العمالية:</strong> إذا رُفض التظلم أو لم يُبت فيه كتابة خلال خمسة عشر يومًا، فله الاعتراض أمام المحكمة العمالية خلال ثلاثين يومًا من الرفض أو من انتهاء مدة البت أيهما أقرب. {DLNK("lab-p", "احسب المواعيد")}.</li>
<li><strong>اكتب أسبابًا محددة:</strong> الواقعة وتاريخها ودليلها، وما يخالفه القرار في لائحة تنظيم العمل أو النظام.</li></ul>"""),
        ("admin-grievance", "🏢", "نموذج تظلم من قرار إداري", f"نموذج تظلم من قرار إداري {YEAR} | قبل دعوى الإلغاء في ديوان المظالم",
         "تظلم إلى الجهة مصدرة القرار الإداري قبل رفع دعوى الإلغاء أمام المحكمة الإدارية، وفق المادة 8 من نظام المرافعات أمام ديوان المظالم.",
         "اكتب بيانات القرار والأسباب، فيظهر التظلم جاهزًا للتقديم إلى الجهة مصدرة القرار.",
         f"""<ul><li><strong>التظلم سابق على الدعوى:</strong> يجب في دعاوى الإلغاء غير المتعلقة بشؤون الخدمة المدنية، وفيما لم يرد به نص خاص، أن يسبقها التظلم إلى الجهة مصدرة القرار خلال ستين يومًا من العلم به ({rl(BG, 8)}، الفقرة 4 المعدلة).</li>
<li><strong>بعد التظلم:</strong> على الجهة أن تبت فيه خلال ستين يومًا، وتُرفع الدعوى خلال ستين يومًا من العلم بالرفض أو من انتهاء مدة البت. {DLNK("adm", "احسب المواعيد")}.</li>
<li><strong>احفظ رقم القيد:</strong> يجب أن تتضمن صحيفة دعوى الإلغاء تاريخ العلم بالقرار وتاريخ التظلم ونتيجته ({rl(BG, 5)}).</li>
<li><strong>للموظف العام:</strong> للتظلم في شؤون الخدمة المدنية والعسكرية أحكام أخرى في المادة (8) نفسها.</li></ul>"""),
        ("default-notice", "📨", "نموذج إعذار بتنفيذ التزام", f"نموذج إعذار {YEAR} | إنذار بتنفيذ العقد وفق نظام المعاملات المدنية",
         "خطاب إعذار المدين بتنفيذ التزامه العقدي قبل طلب التنفيذ أو الفسخ والتعويض، وفق نظام المعاملات المدنية السعودي.",
         "اكتب بيانات العقد والالتزام الذي لم يُنفذ، فيظهر خطاب الإعذار.",
         f"""<ul><li><strong>لماذا الإعذار؟</strong> في العقود الملزمة للجانبين، للمتعاقد بعد إعذار المخل أن يطلب تنفيذ العقد أو فسخه، مع التعويض إن كان له مقتض ({rl(CV, 107)}). ولا يُستحق التعويض إلا بعد الإعذار ما لم يوجد اتفاق أو نص بخلافه ({rl(CV, 175)}).</li>
<li><strong>متى لا يلزم؟</strong> في حالات منها الاتفاق على عد المدين معذرًا بحلول الأجل، أو تصريحه كتابة بأنه لن ينفذ ({rl(CV, 176)}).</li>
<li><strong>الوسيلة:</strong> بأي وسيلة متفق عليها بين المتعاقدين أو مقررة نظامًا للتبليغ ({rl(CV, 177)}). فراجع بند الإشعارات في عقدك.</li>
<li><strong>في الدعاوى التجارية:</strong> يجب في الدعاوى التي تحددها اللائحة إخطار المدعى عليه كتابة بأداء الحق قبل خمسة عشر يومًا على الأقل من إقامة الدعوى ({rl(CO, 19)}).</li></ul>"""),
        ("promissory-note", "💳", "نموذج سند لأمر", f"نموذج سند لأمر {YEAR} | البيانات الإلزامية وفق نظام الأوراق التجارية",
         "نموذج سند لأمر يتضمن البيانات المنصوص عليها في المادة 87 من نظام الأوراق التجارية، مع شرط التسجيل ليكون سندًا تنفيذيًا.",
         "اكتب بيانات السند فيظهر النص متضمنًا بيانات المادة (87) من نظام الأوراق التجارية.",
         f"""<ul><li><strong>البيانات الإلزامية:</strong> عبارة «سند لأمر» في المتن، والتعهد غير المعلق على شرط بوفاء مبلغ معين، وميعاد الاستحقاق ومكان الوفاء، واسم المستفيد، وتاريخ الإنشاء ومكانه، وتوقيع المحرر ({rl("نظام_الأوراق_التجارية", 87)}).</li>
<li><strong>أثر النقص:</strong> السند الخالي من أحدها لا يُعد سندًا لأمر إلا في أحوال محددة، منها أن خلوه من ميعاد الاستحقاق يجعله واجب الوفاء لدى الاطلاع ({rl("نظام_الأوراق_التجارية", 88)}).</li>
<li><strong>التنفيذ يحتاج التسجيل:</strong> لا يكون السند لأمر سندًا تنفيذيًا وفق نظام التنفيذ إلا إذا كان مسجلًا في المنصات الإلكترونية الوطنية ({rl("نظام_التنفيذ", 7)}، الفقرة 1/د). فالنسخة الورقية وحدها لا تكفي لطلب التنفيذ المباشر.</li>
<li><strong>للمحرر:</strong> لا توقّع سندًا فيه بيانات فارغة، واربطه في عقد مستقل بسبب الدين.</li></ul>"""),
        ("data-request", "🔐", "نموذج طلب بيانات شخصية", f"نموذج طلب الاطلاع على البيانات الشخصية أو إتلافها {YEAR}",
         "طلب إلى جهة لديها بياناتك: العلم بالغرض، ونسخة من البيانات، والتصحيح، والإتلاف، وفق المادة 4 من نظام حماية البيانات الشخصية.",
         "اختر الحق الذي تطلبه فيظهر الطلب جاهزًا.",
         f"""<ul><li><strong>حقوقك:</strong> العلم بمسوغ الجمع وغرضه، والوصول إلى البيانات والحصول على نسخة منها، وطلب تصحيحها، وطلب إتلاف ما انتهت الحاجة إليه منها ({rl("نظام_حماية_البيانات_الشخصية", 4)}).</li>
<li><strong>قد يُقيد الوصول:</strong> في أحوال محددة، منها حماية صاحب البيانات أو غيره من الضرر ({rl("نظام_حماية_البيانات_الشخصية", 9)}).</li>
<li><strong>لا ترسل أكثر مما يلزم:</strong> اكتفِ بما تتحقق به الجهة من هويتك، ولا ترفق وثائق لم تُطلب.</li></ul>"""),
        ("online-purchase-withdrawal", "🛒", "نموذج فسخ شراء من متجر إلكتروني", f"نموذج فسخ شراء إلكتروني {YEAR} | الإرجاع خلال سبعة أيام",
         "إشعار المتجر الإلكتروني بفسخ العقد خلال سبعة أيام من تسلم المنتج وفق المادة 13 من نظام التجارة الإلكترونية السعودي.",
         "اكتب بيانات الطلب فيظهر الإشعار جاهزًا للإرسال إلى المتجر.",
         f"""<ul><li><strong>المدة والشرط:</strong> للمستهلك فسخ العقد خلال الأيام السبعة التالية لتسلم المنتج أو التعاقد على الخدمة، ما دام لم يستعمل المنتج أو يستفد من الخدمة، ويتحمل تكاليف الفسخ ما لم يُتفق على غير ذلك ({rl("نظام_التجارة_الإلكترونية", 13)}). {DLNK("eco", "احسب آخر يوم")}.</li>
<li><strong>ما لا يشمله:</strong> حالات منها ما صُنع بناءً على طلبك، والصحف والكتب، وخدمات الإيواء والنقل والإطعام، والبرامج المحملة، مع استثناء المعيب وغير المطابق في بعضها (الفقرة 2).</li>
<li><strong>نظام جديد قادم:</strong> نُشر نظام حماية المستهلك في 27 نوفمبر 2026م، ويُعمل به بعد مضي 180 يومًا من نشره، ويلغي نظام التجارة الإلكترونية ({rl("نظام_حماية_المستهلك", 76)}).</li></ul>"""),
        ("statement-of-claim", "📜", "نموذج صحيفة دعوى", f"نموذج صحيفة دعوى {YEAR} | البيانات المطلوبة وفق نظام المرافعات",
         "نموذج صحيفة دعوى مرتب بالوقائع والأسانيد والطلبات، بالبيانات التي توجبها المادة 41 من نظام المرافعات الشرعية.",
         "اكتب كل واقعة وكل بيّنة وكل طلب في سطر، فيرقمها النموذج.",
         f"""<ul><li><strong>البيانات الواجبة:</strong> بيانات المدعي وممثله والمدعى عليه، وتاريخ الصحيفة، والمحكمة، وموضوع الدعوى وما يطلبه المدعي وأسانيده ({rl(SH, 41)}).</li>
<li><strong>لا تجمع طلبات لا رابط بينها</strong> في صحيفة واحدة (الفقرة 2 من المادة نفسها، و{rl(CO, 20)} في الدعوى التجارية).</li>
<li><strong>الدعوى التجارية:</strong> تحدد اللائحة الدعاوى التي يجب رفعها من محامٍ، والدعاوى التي يسبقها إخطار كتابي ({rl(CO, 19)}).</li>
<li><strong>رقم الهوية:</strong> تركناه فراغًا في النموذج حتى لا يُحفظ في حسابك. اكتبه في ملف Word أو عند التقديم.</li>
<li><strong>المدد:</strong> راجع مدة سماع الدعوى قبل رفعها في <a href="/tools/deadlines">حاسبة المهل النظامية</a>.</li></ul>"""),
        ("appeal-memo", "📑", "نموذج مذكرة اعتراض بطلب الاستئناف", f"نموذج لائحة اعتراضية على حكم {YEAR} | مذكرة استئناف",
         "نموذج لائحة اعتراضية بطلب الاستئناف مرتب بمنطوق الحكم وأسباب الاعتراض والطلبات، بالبيانات التي توجبها المادة 188 من نظام المرافعات الشرعية.",
         "اكتب بيانات الحكم وكل سبب وكل طلب في سطر، فيرقمها النموذج.",
         f"""<ul><li><strong>البيانات الواجبة:</strong> بيان الحكم ورقمه وتاريخه، والأسباب التي بُني عليها الاعتراض، وطلبات المعترض وتوقيعه، وتاريخ الإيداع ({rl(SH, 188)}).</li>
<li><strong>الموعد:</strong> ثلاثون يومًا، وعشرة أيام في المسائل المستعجلة، ويسقط الحق بفواتها ({rl(SH, 187)}). {DLNK("app", "احسب آخر يوم")}.</li>
<li><strong>الأحكام التجارية:</strong> يُرفع الاستئناف بصحيفة تتضمن بيانات الحكم والأسباب والطلبات وما تحدده اللائحة ({rl(CO, 81)}).</li>
<li><strong>اربط كل سبب بأثره:</strong> اذكر موضع الخطأ في أسباب الحكم، ودليله في ملف القضية، والطلب المبني عليه.</li></ul>"""),
    ]
    # بقية النماذج نصوص في content/templates (الصيغة في tools/templates.py)
    _sp = importlib.util.spec_from_file_location("templates", ROOT / "tools/templates.py"); TM = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(TM)
    tcat = {"resignation": "labor", "end-of-service-claim": "labor", "resignation-withdrawal": "labor", "service-certificate": "labor", "penalty-grievance": "labor", "debt-demand": "civil", "default-notice": "civil",
            "promissory-note": "civil", "admin-grievance": "admin", "data-request": "tech", "online-purchase-withdrawal": "consumer", "statement-of-claim": "litigation", "appeal-memo": "appeal"}
    tdef = {}
    for t in TM.load(ROOT):
        if t["k"] in tcat: raise SystemExit(f"content/templates: slug مكرر {t['k']}")
        tcat[t["k"]], tdef[t["k"]] = t["cat"], t
        TPLS.append((t["k"], t["ic"], t["h"], f"{t['h']} {YEAR} | صيغة جاهزة Word وPDF", t["d"], t["q"] or "اكتب البيانات فتظهر الوثيقة جاهزة للطباعة أو النسخ أو التنزيل بصيغة Word.", TM.notes_html(t, dl_ref)))
    if OF:  # النماذج النصية نفسها لبرنامج المكتب، تُعبأ من ملف القضية (static/office-lib.js: fill)
        office_data("office-tpl", {"c": [[c, nm] for c, _, nm in TM.CATS], "t": [{"k": k, "c": t["cat"], "h": t["h"], **TM.spec(t)} for k, t in tdef.items()]})
    tcard = {k: f'<a class="tool" href="/templates/{k}"><span class="ti">{ic}</span><span><b>{E(h)}</b><small>{E(d)}</small></span><i>املأ النموذج ←</i></a>' for k, ic, h, _, d, _, _ in TPLS}
    tcard["bk"] = '<a class="tool" href="/tools/bankruptcy-claim"><span class="ti">📝</span><span><b>مطالبة الدائن في الإفلاس</b><small>آخر موعد لتقديم المطالبة إلى الأمين، وفحص اكتمال بياناتها ومستنداتها، وملخص قابل للطباعة.</small></span><i>جهّز مطالبتك ←</i></a>'
    tcat["bk"] = "execution"
    if len(tcard) != n_tpl:
        raise SystemExit(f"عدد النماذج في الرئيسية {n_tpl} والصحيح {len(tcard)}")
    TPL_NOTE = '<p class="note">نماذج إرشادية عامة للتوعية، تُراجع وتُعدّل بحسب الحالة، ولا تُعد استشارة قانونية. ما تكتبه يبقى في متصفحك ولا يُرسل إلى الموقع، إلا إذا اخترت حفظه في ملف قضية بحسابك.</p>'
    CATN = {c: n for c, _, n in TM.CATS}
    for k, ic, h, ttl, d, intro, notes in TPLS:
        c = tcat[k]
        cr, crld = crumbs([("الرئيسية", "/"), ("النماذج", "/templates/"), (h, None)])
        dfn = f'<script type="application/json" id="tpl-def">{json.dumps(TM.spec(tdef[k]), ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>' if k in tdef else ""
        same = [kk for kk in tcard if kk != k and tcat[kk] == c]; i0 = next((i for i, kk in enumerate([x for x in tcard if tcat[x] == c]) if kk == k), 0)
        rel = (same[i0:] + same[:i0])[:6]  # الستة التالية في القسم، لا الأولى دائمًا
        rel += [kk for kk in tcard if kk != k and kk not in rel][:max(0, 3 - len(rel))]
        body = f"""{cr}<h1>{E(h)}</h1><p class="lead">{E(intro)}</p>
<div id="tpl" class="tpl" data-t="{k}">{TM.blank_html(tdef[k]) if k in tdef else ""}</div>{dfn}
{TPL_NOTE}
<section class="content"><h2>قبل أن تستعمل النموذج</h2>{notes}</section>
<h2>نماذج أخرى: {E(CATN[c])}</h2><section class="tools">{"".join(tcard[x] for x in rel)}</section><p><a href="/templates/#{c}">كل نماذج {E(CATN[c])} ←</a> · <a href="/templates/">كل الأقسام ←</a></p>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/tpl.js?v={VER}" defer></script>"""
        ld = [crld, {"@context": "https://schema.org", "@type": "WebApplication", "name": h, "url": SITE + f"/templates/{k}", "description": d,
                     "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True,
                     "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/"}}]
        write(f"/templates/{k}", page(f"/templates/{k}", ttl, body, d, None, ld, full_title=True), TODAY)
    n_tpl = len(tcard)
    gr = [(c, ic, n, [k for k in tcard if tcat[k] == c]) for c, ic, n in TM.CATS]
    gr = [g for g in gr if g[3]]
    tp_cr, tp_ld = crumbs([("الرئيسية", "/"), ("النماذج", None)])
    write("/templates/", page("/templates/", f"نماذج قانونية جاهزة Word مجانًا: {n_tpl} نموذجًا من العقود والدعاوى والخطابات", f"""{tp_cr}
<h1>النماذج الإرشادية</h1><p class="lead">{n_tpl} نموذجًا في {len(gr)} قسمًا: عقود، ودعاوى ومذكرات، وإنذارات ومطالبات، وخطابات وقرارات. تعبّيها من متصفحك وتطبعها أو تنزّلها Word أو تحفظها في ملف القضية، ومعها الأحكام النظامية اللي تحتاجها قبل ما تستعملها.</p>
<div class="libbar" role="search"><input id="tq" type="search" placeholder="ابحث في النماذج، مثال: عقد مقاولة" aria-label="بحث في النماذج"></div>
<nav class="ktabs tp-tabs" aria-label="أقسام النماذج">{"".join(f'<a class="chip" href="#{c}">{ic} {E(n)} ({len(l)})</a>' for c, ic, n, l in gr)}</nav>
<p id="tq0" class="note" hidden>ما لقينا نموذج بهذي الكلمات. جرّب كلمة ثانية.</p>
{"".join(f'<section class="lfold tp-g" id="{c}"><h2>{ic} {E(n)} <small>({len(l)})</small></h2><div class="tools">{"".join(tcard[k] for k in l)}</div></section>' for c, ic, n, l in gr)}{TPL_NOTE}
<script>(function(){{var q=document.getElementById('tq'),G=[].slice.call(document.querySelectorAll('.tp-g')),z=document.getElementById('tq0');
function n(s){{return s.replace(/[\u064B-\u0652\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').toLowerCase();}}
q.addEventListener('input',function(){{var w=n(q.value).split(/\\s+/).filter(Boolean),any=false;G.forEach(function(g){{var c=0;[].forEach.call(g.querySelectorAll('.tool'),function(a){{var h=n(a.textContent),ok=w.every(function(k){{return h.indexOf(k)>-1;}});a.hidden=!ok;if(ok)c++;}});g.hidden=!c;if(c)any=true;}});z.hidden=any;}});}})();</script>""",
          f"{n_tpl} نموذجًا قانونيًا مجانيًا وفق الأنظمة السعودية تُملأ وتنزل Word وPDF: عقود، وصحف دعاوى، ومذكرات، واعتراضات، وإنذارات، ونماذج عمالية وتجارية وعقارية وأحوال شخصية وتنفيذ وتحكيم.",
          None, [tp_ld, {"@context": "https://schema.org", "@type": "ItemList", "name": "النماذج الإرشادية", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "url": SITE + f"/templates/{x[0]}", "name": x[2]} for i, x in enumerate(TPLS)]}]), TODAY)

    sidx = json.loads((OUT / "search-index.json").read_text(encoding="utf-8")) + [{"t": x[2], "d": x[4], "u": f"/templates/{x[0]}", "c": "نموذج"} for x in TPLS]
    (OUT / "search-index.json").write_text(json.dumps(sidx, ensure_ascii=False), encoding="utf-8")

    # ---------- صفحة الحاسبات ----------
    tl = f"""{crumbs([("الرئيسية", "/"), ("الحاسبات", None)])[0]}
<h1>الحاسبات القانونية</h1><p class="lead">أدوات مجانية تحسب لك حقك على الأنظمة السعودية، ومع كل نتيجة مادتها.</p>
{TOOLS_HTML}
<h2>النماذج الإرشادية</h2><p>خطابات تعبّيها وتطبعها من متصفحك، ومعها الأحكام النظامية اللي تحتاجها قبل ما ترسلها.</p>
<section class="tools">{"".join([v for kk, v in tcard.items() if kk != "bk"][:6])}</section><p><a href="/templates/">كل النماذج ←</a></p>
<h2>كيف تشتغل الحاسبات؟</h2>
<ul><li>الحساب كله داخل متصفحك، وبياناتك ما تنرسل لأي خادم.</li>
<li>مع كل نتيجة المادة النظامية اللي انبنت عليها، ومعها رابط نصها الكامل في <a href="/saudi-laws/">مكتبة الأنظمة</a>.</li>
<li>في حاسبتي المواريث والعمالية تنحفظ المسألة في الرابط، وتقدر تطبعها أو تنزّلها PDF أو تشاركها مثل ما هي.</li></ul>
<section class="faq"><h2>أسئلة شائعة عن الحاسبات</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in tools_faq)}</section>
<p class="note">النتائج إرشادية تعين على فهم الحق وتقديره، ولا تغني عن دراسة الحالة بمستنداتها.</p>"""
    tools_ld = [crumbs([("الرئيسية", "/"), ("الحاسبات", None)])[1],
        {"@context": "https://schema.org", "@type": "ItemList", "name": "الحاسبات القانونية", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": SITE + u, "name": n} for i, (u, n) in enumerate(TOOLS_LIST)]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in tools_faq]}]
    write("/tools/", page("/tools/", "الحاسبات القانونية: حاسبة المواريث والحاسبة العمالية وحاسبات الإفلاس", tl,
          "حاسبات قانونية مجانية وفق الأنظمة السعودية: حاسبة المواريث الشرعية، والحاسبة العمالية، وحاسبة المهل النظامية، وحاسبات الإفلاس للتوزيع وتصويت الدائنين وتجهيز المطالبة.",
          None, tools_ld))
    search = r"""<h1>البحث في الموقع</h1>
<p class="lead">دوّر باسم النظام أو اللائحة، أو بكلمات من نص المادة، أو اكتب اسم النظام ورقم المادة (مثل: نظام العمل 77). ودوّر كذلك في الأحكام القضائية والأوامر والمراسيم والقرارات والتعاميم والمبادئ وصفحات مدونات اللجان برقمها أو بجزء منه أو بأي جملة من نصها، وحط الجملة بين علامتي تنصيص "…" عشان تطلع لك بلفظها. والبحث ما يتأثر بالهمزات والتاء المربوطة والتشكيل.</p>
<form class="hsearch big" role="search" onsubmit="return false"><input id="q" type="search" name="q" data-ls placeholder="مثال: فسخ العقد، نظام العمل 77، رقم حكم أو قرار" aria-label="بحث" autofocus></form>
<div id="sdir"></div>
<a id="askai" class="toolcta" href="/assistant" hidden><b>اسأل المساعد</b> <span></span><small>جواب من نصوص الأنظمة والأحكام بروابطها، يعدّه الذكاء الاصطناعي</small></a>
<section id="sem" class="semb" hidden aria-live="polite"></section>
<div class="stabs" role="group" aria-label="نطاق النتائج"><button type="button" class="chip on" data-t="law">في نصوص الأنظمة <small id="c1"></small></button><button type="button" class="chip" data-t="lawn">أسماء الأنظمة <small id="c3"></small></button><button type="button" class="chip" data-t="doc">الأحكام والأوامر والتعاميم <small id="c4"></small></button><button type="button" class="chip" data-t="site">الكبسولات والصفحات <small id="c2"></small></button></div>
<div id="dflt" class="ofilt dflt" hidden role="group" aria-label="تصفية الأحكام والأوامر"><div class="orow"><label>النوع<select id="fs"></select></label><label>الجهة أو المحكمة<select id="fo"></select></label><label>المدينة<select id="fc"></select></label><label>النظام المستند إليه<select id="fl"></select></label></div><div class="orow"><label>السريان<select id="fv"></select></label><label>من سنة (هـ)<input id="fy1" type="number" inputmode="numeric" min="1300" max="1500" placeholder="1440"></label><label>إلى سنة (هـ)<input id="fy2" type="number" inputmode="numeric" min="1300" max="1500" placeholder="1448"></label><label>الترتيب<select id="fsort"><option value="">الأقرب للبحث</option><option value="new">الأحدث</option><option value="old">الأقدم</option></select></label><button type="button" class="chip" id="freset">إلغاء التصفية</button></div><p class="note">تلميح: ضع الجملة بين علامتي تنصيص "…" لمطابقتها بلفظها، واكتب -كلمة لاستبعاد ما فيه هذه الكلمة.</p></div>
<div id="lflt" class="ofilt dflt" hidden role="group" aria-label="تصفية نتائج الأنظمة"><div class="orow"><label>نوع الوثيقة<select id="lk"></select></label><label>النظام أو اللائحة<select id="ll"></select></label><label>الحالة<select id="lst"></select></label><button type="button" class="chip" id="lreset">إلغاء التصفية</button></div></div>
<div id="r-law" class="sres"></div><div id="r-lawn" class="sres" hidden></div><div id="r-doc" class="sres" hidden></div><div id="r-site" class="grid" hidden></div>
<p id="dmore-w" hidden><button type="button" class="btn ghost" id="dmore">عرض مزيد</button></p>
<p id="more-w" hidden><button type="button" class="btn ghost" id="more">عرض مزيد من المواد</button></p>
<script src="/static/dsearch.js?v=VERX" defer></script><script src="/static/lsearch.js?v=VERX" defer></script>
<script>
document.addEventListener('DOMContentLoaded',function(){var S=window.LawSearch,DS=window.DocSearch,q=document.getElementById('q'),D=[],R=null,DR=null,DV=[],RV=[],dnote='',dshown=0,shown=0,seq=0,tab='law',ltab=0;
var rl=document.getElementById('r-law'),rn=document.getElementById('r-lawn'),rs=document.getElementById('r-site'),mw=document.getElementById('more-w'),dir=document.getElementById('sdir'),rd=document.getElementById('r-doc'),dw=document.getElementById('dmore-w');
function setTab(t){tab=t;[].forEach.call(document.querySelectorAll('.stabs .chip'),function(x){x.classList.toggle('on',x.dataset.t===t);x.setAttribute('aria-pressed',x.dataset.t===t);});rl.hidden=t!=='law';rn.hidden=t!=='lawn';rs.hidden=t!=='site';rd.hidden=t!=='doc';document.getElementById('lflt').hidden=t!=='law'||!R||R.ids.length<2;document.getElementById('dflt').hidden=t!=='doc'||!DR||!DR.ids.length;mw.hidden=t!=='law'||!R||shown>=R.ids.length;dw.hidden=t!=='doc'||!DR||dshown>=DR.ids.length;}
function dmore(){var ids=DV.slice(dshown,dshown+20);dshown+=ids.length;DS.rows(ids).then(function(rows){rd.insertAdjacentHTML('beforeend',rows.map(function(x){return DS.row(x,DR.ts,DR);}).join(''));dw.hidden=dshown>=DV.length||tab!=='doc';});}
var FS=['fs','fo','fc','fl','fv'],FK={fs:'s',fo:'o',fc:'c',fl:'l',fv:'v'},FL={fs:'كل الأنواع',fo:'كل الجهات',fc:'كل المدن',fl:'كل الأنظمة',fv:'الكل'};
function flt(){var o={};FS.forEach(function(id){o[FK[id]]=document.getElementById(id).value;});o.y1=document.getElementById('fy1').value;o.y2=document.getElementById('fy2').value;return o;}
function applyF(){if(!DR)return;var my2=seq;DS.refine(DR.ids,flt(),document.getElementById('fsort').value).then(function(x){if(my2!==seq)return;DV=x.ids;
FS.forEach(function(id){var el=document.getElementById(id),cur=el.value,k=FK[id],c=x.cnt[k],names=k==='v'?['غير معروف','سارية','غير سارية']:x.F[k];var keys=Object.keys(c).filter(function(v){return k!=='v'||v!=='0';}).sort(function(a,b){return c[b]-c[a];});
el.innerHTML='<option value="">'+FL[id]+'</option>'+keys.map(function(v){return '<option value="'+v+'"'+(v===cur?' selected':'')+'>'+DS.esc(names[+v]||'غير محدد')+' ('+c[v].toLocaleString('ar')+')</option>';}).join('');el.parentNode.hidden=keys.length<(cur?1:2)&&!cur;});
document.getElementById('c4').textContent='('+(DV.length===DR.ids.length?'':DV.length.toLocaleString('ar')+' من ')+DR.ids.length.toLocaleString('ar')+')';
rd.innerHTML=DV.length?dnote:'<p class="lnone">لا نتائج بهذه التصفية.</p>';dshown=0;if(DV.length)dmore();else dw.hidden=true;});}
FS.concat(['fsort']).forEach(function(id){document.getElementById(id).addEventListener('change',applyF);});['fy1','fy2'].forEach(function(id){var t2;document.getElementById(id).addEventListener('input',function(){clearTimeout(t2);t2=setTimeout(applyF,400);});});
document.getElementById('freset').addEventListener('click',function(){FS.concat(['fy1','fy2','fsort']).forEach(function(id){document.getElementById(id).value='';});applyF();});
function n(s){return (s||'').replace(/[ً-ْـ]/g,'').replace(/[أإآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').toLowerCase();}
function nearNote(r){var k=function(x){return x.toLocaleString('ar');};return '<p class="note">'+(r.near?'اجتمعت كلمات بحثك أو صيغها في موضع واحد من '+k(r.near)+' مستند'+(r.more?'، و'+k(r.more)+' ينقصها لفظ واحد مذكور تحت كل نتيجة':'')+'.'+(r.exact?' ووردت العبارة متصلة بلفظها في '+k(r.exact)+' من أول النتائج.':'')+(r.lows?' وتأتي النماذج والأدلة بعد الأحكام، واكتب "نموذج" أو "دليل" في بحثك لتتقدم.':''):'لا مستند تجتمع فيه كل الكلمات في موضع واحد. هذه النتائج ينقصها لفظ واحد مذكور تحت كل منها.')+' <button type="button" class="chip" id="dfar">اعرض ما وردت فيه الكلمات متفرقة</button></p>';}
document.getElementById('r-doc').addEventListener('click',function(e){if(e.target.id!=='dfar')return;var my4=seq;e.target.disabled=true;DS.far(q.value.trim()).then(function(r){if(my4!==seq)return;DR=r;dnote='<p class="note">'+(r.ids.length?'مستندات وردت فيها كلمات بحثك متفرقة في أي موضع منها.':'لا مستند آخر وردت فيه الكلمات.')+'</p>';applyF();});});
function site(v){var w=n(v).split(/\s+/).filter(Boolean);if(!w.length)return[];return D.filter(function(x){var h=n(x.t+' '+x.d+' '+x.c);return w.every(function(k){return h.indexOf(k)>-1;});});}
function more(){var ids=RV.slice(shown,shown+20);shown+=ids.length;S.rows(ids,R.ts).then(function(rows){rl.insertAdjacentHTML('beforeend',rows.map(function(x){return '<a class="sr" href="'+S.url(x.L,x.a)+'"><span class="sr-h"><b>'+(/^\\d/.test(x.lab)?'المادة ('+S.esc(x.lab)+')':S.esc(x.lab))+'</b> · '+S.esc(x.L[1])+(x.title?' · '+S.esc(x.title):'')+'</span><span class="sr-t">'+S.snip(x.body,R.ts,260)+'</span></a>';}).join(''));mw.hidden=shown>=RV.length||tab!=='law';});}
var LK={'أساسي':'نظام أساسي','نظام':'نظام','لائحة':'لائحة','تنظيم':'تنظيم'};
function lstat(L){var s=L[5]||{};return s.st==='ملغى'?'غير سارٍ':s.st==='لم ينفذ بعد'?'مؤجل النفاذ':s.st==='تحقق'?'يلزم التحقق':s.st==='ساري'||s.st==='معدل'?(s.part?'سارٍ جزئيًا':s.by?'سارٍ وصدر بديله':'سارٍ'):'غير محدد';}
function applyL(){if(!R)return;var my3=seq;S.meta().then(function(M){if(my3!==seq)return;var k=document.getElementById('lk').value,l=document.getElementById('ll').value,st=document.getElementById('lst').value;
var ck={},cl={},cs={};RV=R.ids.filter(function(i){var li=S.lawOf(i),L=M.laws[li],a=!k||L[2]===k,b=!l||String(li)===l,c=!st||lstat(L)===st;if(b&&c)ck[L[2]]=(ck[L[2]]||0)+1;if(a&&c)cl[li]=(cl[li]||0)+1;if(a&&b)cs[lstat(L)]=(cs[lstat(L)]||0)+1;return a&&b&&c;});
function fill(id,c,name,all){var el=document.getElementById(id),cur=el.value,ks=Object.keys(c).sort(function(x,y){return c[y]-c[x];}).slice(0,id==='ll'?60:20);el.innerHTML='<option value="">'+all+'</option>'+ks.map(function(v){return '<option value="'+S.esc(v)+'"'+(v===cur?' selected':'')+'>'+S.esc(name(v))+' ('+c[v].toLocaleString('ar')+')</option>';}).join('');el.parentNode.hidden=ks.length<2&&!cur;}
fill('lk',ck,function(v){return LK[v]||v;},'كل الأنواع');fill('ll',cl,function(v){return M.laws[+v][1];},'كل الأنظمة واللوائح');fill('lst',cs,function(v){return v;},'كل الحالات');
document.getElementById('lflt').hidden=tab!=='law'||R.ids.length<2;document.getElementById('c1').textContent='('+(RV.length===R.ids.length?'':RV.length.toLocaleString('ar')+' من ')+R.ids.length.toLocaleString('ar')+')';
[].forEach.call(rl.querySelectorAll('.sr'),function(e){e.remove();});shown=0;if(RV.length)more();else mw.hidden=true;});}
['lk','ll','lst'].forEach(function(id){document.getElementById(id).addEventListener('change',applyL);});document.getElementById('lreset').addEventListener('click',function(){['lk','ll','lst'].forEach(function(id){document.getElementById(id).value='';});applyL();});
var SEM='SEMURL',sb=document.getElementById('sem'),st0;
function sem(v,isnum,my){clearTimeout(st0);document.getElementById('askai').hidden=true;sb.hidden=true;sb.innerHTML='';var w=v.replace(/["«»“”]/g,'').replace(/(^|\s)-\S+/g,' ').trim();if(isnum||n(w).replace(/\s/g,'').length<4||!/[ء-ي]{3}/.test(w))return;
var ab=document.getElementById('askai');if(S.asks(w)){ab.href=S.askUrl(v);ab.querySelector('span').textContent='"'+(v.length>90?v.slice(0,90)+'…':v)+'"';ab.hidden=false;}
st0=setTimeout(function(){fetch(SEM+'/q?l=12&d=8&q='+encodeURIComponent(w)).then(function(r){return r.ok?r.json():null;}).then(function(d){if(my!==seq||!d||(!d.l.length&&!d.d.length))return;var T=S.toks(w);
function li(x,i){return '<a class="sr sem'+(i>=5?' semx':'')+'" href="'+x.u+'"'+(i>=5?' hidden':'')+'><span class="sr-h"><b>المادة ('+S.esc(x.a)+')</b> · '+S.esc(x.t)+(x.st==='ملغى'?' · <em>ملغى</em>':'')+'</span><span class="sr-t">'+S.mark(x.s,T)+'</span></a>';}
function di(x,i){return '<a class="sr sem'+(i>=3?' semx':'')+'" href="'+x.u+'"'+(i>=3?' hidden':'')+'><span class="sr-h"><b>'+S.esc(x.x||'وثيقة')+'</b> · '+S.esc(x.t)+'</span><span class="sr-t">'+S.mark(x.s,T)+'</span></a>';}
sb.innerHTML='<h2>بالمعنى <small>ما يوافق مقصود البحث ولو اختلفت ألفاظه</small></h2>'+(d.l.length?'<h3>في الأنظمة</h3>'+d.l.map(li).join(''):'')+(d.d.length?'<h3>في الأحكام والأوامر والتعاميم</h3>'+d.d.map(di).join(''):'')+((d.l.length>5||d.d.length>3)?'<p><button type="button" class="btn ghost" id="semm">عرض مزيد بالمعنى</button></p>':'')+'<p class="note">ترتيب هذه النتائج بقرب المعنى آليًا، فراجع نص كل مادة قبل الاستناد إليها.</p>';sb.hidden=false;
var b=document.getElementById('semm');if(b)b.addEventListener('click',function(){[].forEach.call(sb.querySelectorAll('.semx'),function(e){e.hidden=false;});b.parentNode.remove();});}).catch(function(){});},500);}
function run(){var v=q.value.trim(),my=++seq;history.replaceState(null,'',v?'?q='+encodeURIComponent(v):location.pathname);
rl.innerHTML='';rn.innerHTML='';rd.innerHTML='';dir.innerHTML='';shown=0;dshown=0;DR=null;DV=[];RV=[];document.getElementById('dflt').hidden=true;document.getElementById('lflt').hidden=true;mw.hidden=true;dw.hidden=true;document.getElementById('c4').textContent='';if(!ltab&&tab!=='law')setTab('law');
var st=site(v);document.getElementById('c2').textContent=v?'('+st.length+')':'';
rs.innerHTML=st.map(function(x){return '<a class="card" href="'+x.u+'"><div class="cb"><span class="tag">'+S.esc(x.c)+'</span><h3>'+S.esc(x.t)+'</h3><p>'+S.esc(x.d)+'</p></div></a>';}).join('')||(v?'<p class="lnone">لا نتائج في الكبسولات والصفحات.</p>':'');
if(n(v).length<1||!v){document.getElementById('c1').textContent='';document.getElementById('c3').textContent='';return;}
var isnum=/[0-9٠-٩]{4,}/.test(v)&&!/[ء-ي]{3,}/.test(v.replace(/(حكم|قرار|رقم|تعميم|امر|أمر|مرسوم|ملكي|سامي|م\/)/g,''));
sem(v,isnum,my);
DS.search(v).then(function(r){if(my!==seq)return;DR=r;if(r.ids.length<3||r.partial)DS.suggest(v).then(function(sg){if(my!==seq||!sg)return;var w2=function(){if(my!==seq)return;if(!R)return setTimeout(w2,150);if(R.partial||DR.partial||R.ids.length+DR.ids.length<5)dir.insertAdjacentHTML('beforeend','<p class="dym">هل تقصد: <a href="?q='+encodeURIComponent(sg)+'" id="dyml">'+DS.esc(sg)+'</a>؟</p>');var a=document.getElementById('dyml');if(a)a.addEventListener('click',function(e){e.preventDefault();q.value=sg;run();});};w2();});document.getElementById('c4').textContent='('+r.ids.length.toLocaleString('ar')+')';if(!r.ids.length){rd.innerHTML='<p class="lnone">لا يطابق هذا البحث حكمًا أو أمرًا أو تعميمًا'+(/["«“]/.test(v)?' بهذا اللفظ؛ احذف علامتي التنصيص لعرض الأقرب':'. جرّب الرقم وحده أو كلمات أقل')+'.</p>';return;}dnote=r.near!=null&&r.ts.length>1?nearNote(r):r.partial?'<p class="note">لا مستند يجمع كل الكلمات؛ هذه أقرب النتائج.</p>':(r.exact?'<p class="note">وردت العبارة بلفظها متصلة في '+r.exact.toLocaleString('ar')+' مستند، وهي في أول القائمة. ضع العبارة بين علامتي تنصيص "…" لعرضها وحدها.</p>':'');document.getElementById('dflt').hidden=tab!=='doc';applyF();if(!ltab&&r.exact&&!isnum)setTimeout(function(){if(my===seq&&!ltab&&(!R||R.ids.length<r.exact))setTab('doc');},300);if(!ltab&&(isnum||r.sc[r.ids[0]]>=80))S.direct(v).then(function(d){if(my===seq&&!d&&!ltab)setTab('doc');});});
if(n(v).length<2){document.getElementById('c1').textContent='';document.getElementById('c3').textContent='';return;}
S.direct(v).then(function(d){if(my===seq&&d)dir.innerHTML='<a class="toolcta" href="'+S.url(d.L,d.a)+'">انتقل إلى المادة ('+S.esc(d.n)+') من '+S.esc(d.L[1])+' ←</a>';});
S.laws(v).then(function(ls){if(my!==seq)return;document.getElementById('c3').textContent='('+ls.length+')';S.meta().then(function(M){rn.innerHTML=ls.map(function(i){var L=M.laws[i];return '<a class="sr" href="'+S.url(L)+'"><span class="sr-h"><b>'+S.esc(S.KIND[L[2]]||L[2])+'</b> · '+L[4]+' مادة</span><span class="sr-t">'+S.mark(L[1],S.toks(v))+'</span></a>';}).join('')||'<p class="lnone">لا يطابق اسمُ نظام هذا البحث؛ راجع نتائج النصوص.</p>';});});
S.search(v).then(function(r){if(my!==seq)return;R=r;if(r.con)rl.innerHTML='<p class="note">'+(r.con>1?'أول النتائج المواد المتصلة':'أول النتائج المادة المتصلة')+' بالمصطلح الذي كتبته'+(r.ids.length>r.con?'، ويليها ما ورد فيه لفظه'+(r.partial?' أو أغلبه':''):'')+'.</p>';else if(r.partial)rl.innerHTML='<p class="note">لا توجد مادة تجمع كل الكلمات؛ هذه أقرب النتائج (تجمع أغلبها).</p>';document.getElementById('c1').textContent='('+r.ids.length.toLocaleString('ar')+')';if(!r.ids.length){rl.innerHTML='<p class="lnone">لا توجد مادة تحتوي كل هذه الكلمات. جرّب كلمات أقل أو صيغة أخرى للكلمة.</p>';if(!ltab&&tab==='law')Promise.resolve().then(function(){var w=function(){if(my!==seq)return;if(DR){if(DR.ids.length)setTab('doc');}else setTimeout(w,150);};w();});return;}applyL();});}
[].forEach.call(document.querySelectorAll('.stabs .chip'),function(b){b.addEventListener('click',function(){ltab=1;setTab(b.dataset.t);});});
document.getElementById('dmore').addEventListener('click',dmore);
document.getElementById('more').addEventListener('click',more);
var t;q.addEventListener('input',function(){clearTimeout(t);t=setTimeout(run,350);});
fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){D=d;var p=new URLSearchParams(location.search).get('q');if(p){q.value=p;}run();});});
</script>""".replace("VERX", VER).replace("SEMURL", SEM_URL)
    (OUT / "search.html").write_text(page("/search", "البحث", search, "ابحث في كبسولات قانونية ومكتبة الأنظمة السعودية.", index=False), encoding="utf-8")

    (OUT / "404.html").write_text(page("/404", "الصفحة غير موجودة",
                                       '<h1>الصفحة غير موجودة</h1><p>ما لقينا الصفحة اللي تبغاها، ويمكن انتقلت. <a href="/">ارجع للرئيسية</a> أو <a href="/articles/">تصفّح الكبسولات</a>.</p>',
                                       index=False), encoding="utf-8")

    # ---------- RSS ----------
    from email.utils import format_datetime
    items = "".join(
        f"<item><title>{E(a['title'])}</title><link>{SITE}/articles/{enc(a['slug'])}</link>"
        f"<guid>{SITE}/articles/{enc(a['slug'])}</guid><description>{E(a['description'])}</description>"
        f"<pubDate>{format_datetime(datetime.datetime.fromisoformat(a['date']).replace(tzinfo=datetime.timezone.utc))}</pubDate></item>"
        for a in arts[:30])
    (OUT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{BRAND} | {OLD_NAME}</title>'
                                  f'<link>{SITE}/</link><description>{E(DESC)}</description><language>ar</language>{items}</channel></rss>',
                                  encoding="utf-8")

    # ---------- صفحات المواد المستقلة (/madda/) ----------
    # صفحة لكل مادة من الأنظمة الرئيسية يشرحها محتوى في الموقع: النص كما في المكتبة، وما يشرحها، والحاسبة ذات الصلة.
    MADDA = {"نظام_العمل_ولائحته_التنفيذية": ("labor", "نظام العمل السعودي", 1, '<a class="toolcta" href="/tools/end-of-service">الحاسبة العمالية: احسب مكافأة نهاية الخدمة وكل مستحقاتك ←</a>'),
             "نظام_الأحوال_الشخصية": ("personal-status", "نظام الأحوال الشخصية السعودي", 1, '<a class="toolcta" href="/tools/mawarith">حاسبة المواريث: احسب نصيب كل وارث ←</a>'),
             "نظام_المعاملات_المدنية": ("civil-transactions", "نظام المعاملات المدنية السعودي", 1, ""),
             "نظام_الإفلاس_ولائحته_التنفيذية": ("bankruptcy", "نظام الإفلاس السعودي", 4, '<a class="toolcta" href="/bankruptcy/">دليل الإفلاس: الإجراءات السبعة وأداة اختيار الإجراء المناسب ←</a>'),
             # أنظمة تُنشأ لها صفحات مواد لأن لها أحكامًا قضائية منشورة (content/precedents)
             "نظام_الإثبات": ("evidence", "نظام الإثبات السعودي", 99, ""),
             "نظام_المحاكم_التجارية": ("commercial-courts", "نظام المحاكم التجارية السعودي", 99, ""),
             "نظام_الشركات": ("companies", "نظام الشركات السعودي", 99, ""),
             "نظام_المرافعات_الشرعية": ("civil-procedure", "نظام المرافعات الشرعية السعودي", 99, ""),
             "نظام_المحاماة": ("lawyers", "نظام المحاماة السعودي", 99, ""),
             "نظام_التحكيم": ("arbitration", "نظام التحكيم السعودي", 99, "")}
    cites = {}
    for f in OUT.rglob("*.html"):
        rel = f.relative_to(OUT).as_posix()
        if rel.startswith(("saudi-laws/", "madda/")):
            continue
        h = f.read_text(encoding="utf-8")
        if 'content="noindex' in h:
            continue
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
        if not h1:
            continue
        url = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel[:-5])
        name = re.sub(r"<[^>]+>", "", h1.group(1)).strip()
        for m in re.finditer(r'href="/saudi-laws/([^"#]+)#a(\d+)"', h):
            cites.setdefault((unquote(m.group(1)), int(m.group(2))), {})[url] = name
    madda_links = {}
    for d in laws:
        L = d["meta"]
        if L["slug"] not in MADDA:
            continue
        key, short, mincite, cta = MADDA[L["slug"]]
        arts_l = {x["articleNumber"]: x for x in (d["getArticles"] if isinstance(d["getArticles"], list) else [])}
        lprec = precs.get(L["slug"], {})
        nums = sorted(n for n in arts_l if len(cites.get((L["slug"], n), {})) >= mincite or lprec.get(n))
        lawp = f"/saudi-laws/{L['slug']}"
        ltitle = law_title(L["titleAr"])
        for i, n in enumerate(nums):
            x = arts_l[n]
            path = f"/madda/{key}/{n}"
            madda_links[(L["slug"], n)] = path
            t = f' – {E(x["articleTitleAr"])}' if x.get("articleTitleAr") else ""
            cs = consolidate(x, L["id"]) if L.get("importedFrom") == "boe" or x.get("amendAr") else {"state": "orig"}
            cur = cs["cur"] if cs["state"] == "merged" else (cs.get("gone") or "أُلغيت هذه المادة") + "." if cs["state"] == "repealed" else x["contentAr"]
            amd = ""
            if cs["state"] == "repealed" and (x.get("contentAr") or "").strip():
                amd = f'<details class="notes"><summary>نص المادة الأصلي قبل إلغائها</summary><p>{para(x["contentAr"])}</p></details>'
            if cs["state"] in ("merged", "repealed"):
                amd += f'<p class="note">النص بعد دمج {'التعديلات التي أوردتها هيئة الخبراء' if L.get("importedFrom") == "boe" else 'التعديلات المنشورة رسميًا'} (صيغة موحدة غير رسمية)، ونصوص التعديلات في <a href="{enc(lawp)}#a{n}">صفحة النظام</a>.</p>' + amend_source(cs, x.get("amendLaterSrc"))
            elif cs["state"] == "unmerged":
                amd = f'<div class="notes amend"><b>تعديل لم يُدمج في النص أعلاه (كما نُشر رسميًا):</b><br>{para(notes_of(x))}</div>'
            if cs["state"] != "unmerged" and cs.get("pend"):
                amd += f'<div class="notes amend"><b>تعديل لم يُدمج في النص أعلاه (كما نُشر رسميًا):</b><br>{para(cs["pend"])}</div>'
            notes = f'<h2>ما يتصل بها من اللائحة التنفيذية</h2><div class="notes">{para(x["notesAr"])}</div>' if x.get("notesAr") else ""
            refs = cites.get((L["slug"], n), {})
            _rl = lambda f: "".join(f'<li><a href="{enc(u)}">{E(nm)}</a></li>' for u, nm in sorted(refs.items(), key=lambda kv: kv[1]) if f(u))
            _tool = lambda u: u.startswith(("/tools/", "/templates/"))
            refl, tooll = _rl(lambda u: not _tool(u)), _rl(_tool)
            _hub = {"labor": ("labor", "المركز العمالي"), "evidence": ("evidence", "مركز الإثبات"), "commercial-courts": ("commercial", "المركز التجاري"), "companies": ("commercial", "المركز التجاري")}.get(key)
            hubl = f'<p><a href="/{_hub[0]}/">{_hub[1]}: كل المواد والأحكام والنماذج ←</a></p>' if _hub else ""
            prech = PREC.render_madda(lprec.get(n), n, slug=L["slug"])
            if rp := rl_panel(L["slug"], n):
                prech += f'<h2 id="ruls">أحكام الديوان واللجان التي ذكرت المادة ({n}) <small>({rp[0]:,})</small></h2>{rp[1]}'
            nav = []
            if i > 0:
                nav.append(f'<a href="/madda/{key}/{nums[i-1]}">→ المادة ({nums[i-1]})</a>')
            nav.append(f'<a href="{enc(lawp)}#a{n}">المادة في سياق النظام كاملًا</a>')
            if i < len(nums) - 1:
                nav.append(f'<a href="/madda/{key}/{nums[i+1]}">المادة ({nums[i+1]}) ←</a>')
            cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", "/saudi-laws/"), (ltitle, lawp), (f"المادة ({n})", None)])
            body = f"""{cr}<h1>المادة ({n}) من {E(short)}</h1>
<p class="lead">نص المادة ({n}) من {E(ltitle)} كما في مكتبة الأنظمة{"، مع روابط ما يشرحها في الموقع" if refl else ""}{("، " + PREC.count_phrase(len(lprec[n]))) if lprec.get(n) else ""}.</p>
<section class="law-art madda"><h2 class="ah">نص المادة ({n}){t}</h2>{astat(cs)}{"" if cs["state"] == "repealed" and not cs.get("gone") else f"<p>{para(cur)}</p>"}{amd}</section>
{notes}
{prech}
{f'<h2>تشرحها على الموقع</h2><ul class="mref">{refl}</ul>' if refl else ""}
{f'<h2>أدوات ونماذج متصلة بالمادة</h2><ul class="mref">{tooll}</ul>' if tooll else ""}
{cta}{hubl}
<nav class="mnav">{"".join(nav)}</nav>
{law_status(L)}
{share(SITE + path, f"المادة ({n}) من {short}", "شارك هذه المادة:")}"""
            ld = {"@context": "https://schema.org", "@type": "Legislation", "name": f"المادة ({n}) من {ltitle}", "inLanguage": "ar",
                  "legislationIdentifier": f"المادة {n}", "url": SITE + path, "legislationJurisdiction": "المملكة العربية السعودية",
                  "isPartOf": {"@type": "Legislation", "name": ltitle, "url": SITE + enc(lawp)}}
            write(path, page(path, f"المادة {n} من {short}: النص الكامل", body,
                             f"نص المادة ({n}) من {short}: {cur}", jsonld=[crld, ld]), TODAY)
    # روابط «صفحة المادة» في صفحات الأنظمة
    for slug in {s for s, _ in madda_links}:
        f = OUT / "saudi-laws" / f"{slug}.html"
        h = f.read_text(encoding="utf-8")
        for (s2, n), mp in madda_links.items():
            if s2 == slug:
                h = h.replace(f'<a href="#a{n}">المادة ({n})</a>', f'<a href="#a{n}">المادة ({n})</a><a class="mpg" href="{mp}">شرحها وروابطها</a>', 1)
        f.write_text(h, encoding="utf-8")

    _sph = _iu.spec_from_file_location("hubs", ROOT / "tools/hubs.py"); _hb = _iu.module_from_spec(_sph); _sph.loader.exec_module(_hb)
    _hb.build({"laws": laws, "precs": precs, "arts": arts, "deadlines": json.loads((ROOT / "content/deadlines.json").read_text(encoding="utf-8")), "madda_links": madda_links,
               "prec": PREC, "law_title": law_title, "enc": enc, "crumbs": crumbs, "share": share, "page": page, "write": write, "today": TODAY, "site": SITE, "out": OUT,
               "later": {"/citing/", "/bfc-codex/", "/bog-ahkam/", "/circulars/", "/ahkam/", "/hukm/", "/crsd/", "/docs/"}})  # صفحات تُبنى بعد هذه
    _spp = _iu.spec_from_file_location("ports", ROOT / "tools/ports.py"); _pt = _iu.module_from_spec(_spp); _spp.loader.exec_module(_pt)
    _pt.build({"laws": laws, "law_title": law_title, "enc": enc, "crumbs": crumbs, "share": share, "page": page, "write": write, "today": TODAY, "site": SITE}, ROOT)

    build_orders()
    _sp2 = _iu.spec_from_file_location("docsearch", ROOT / "tools/docsearch.py"); _ds = _iu.module_from_spec(_sp2); _sp2.loader.exec_module(_ds)
    _ds.build(ROOT, OUT, madda_links, HUKM)
    build_projects()
    build_bog_principles()
    bog_maps = build_bog_ahkam({d["meta"]["slug"]: (law_title(d["meta"]["titleAr"]), enc(f"/saudi-laws/{d['meta']['slug']}")) for d in laws}, BOGF, HUKM.M) or []
    build_gstc_codices()
    build_bfc_codex()
    build_ahkam()
    hukm_maps = HUKM.build({"laws": laws, "law_title": law_title, "enc": enc, "crumbs": crumbs, "page": page, "write": write, "ardate": ardate, "ver": VER, "site": SITE, "out": OUT, "checked": "2026-12-26"}) or []
    build_crsd()
    build_circulars()
    build_docs()
    build_citing(HUKM.load() or [])

    if AUTH_ON:
        owner_stats(arts, cats, laws, precs)
    # ---------- خريطة الموقع للزوار (HTML) ----------
    cnt = lambda pre: sum(1 for u, _ in urls if u.startswith(pre) and u.rstrip("/") != pre.rstrip("/"))
    li = lambda xs: "".join(f'<li><a href="{enc(h)}">{E(n)}</a></li>' for h, n in xs)
    lib = [(h, f"{n} ({cnt(h):,})" if cnt(h) > 9 else n) for h, n in FOOT_LIB]
    grp = [("الصفحات الرئيسية", li(FOOT_EXPLORE)), ("المكتبة النظامية", li(lib)),
           ("الأدوات والحاسبات", li(FOOT_TOOLS + [("/tools/bankruptcy-claim", "مطالبة الدائن في الإفلاس")])),
           ("التصنيفات", li([(f"/categories/{k}", c["nameAr"]) for k, c in cats.items() if (OUT / "categories" / f"{k}.html").exists() or (OUT / "categories" / k / "index.html").exists()])),
           ("أحدث الكبسولات", li([(f"/articles/{a['slug']}", a["title"]) for a in arts[:30]]) + f'<li><a href="/articles/"><b>كل الكبسولات ({len(arts):,})</b></a></li>'),
           ("الصفحات القانونية", li([("/terms", "الشروط والأحكام"), ("/privacy", "سياسة الخصوصية"), ("/disclaimer", "إخلاء المسؤولية"), ("/feed.xml", "خلاصة RSS"), ("/sitemap.xml", "خريطة الموقع لمحركات البحث (XML)")]))]
    smh = "<h1>خريطة الموقع</h1><p class=\"lead\">كل أقسام «" + E(NAME) + "» في صفحة واحدة.</p><div class=\"smap\">" + "".join(f"<section><h2>{E(t)}</h2><ul>{x}</ul></section>" for t, x in grp) + "</div>"
    write("/sitemap", page("/sitemap", "خريطة الموقع", smh, f"خريطة موقع {NAME}: الكبسولات القانونية والمكتبة النظامية والأدوات والتصنيفات والصفحات القانونية."))
    # ---------- sitemap و robots ----------
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    sm += [f"  <url><loc>{SITE}{enc(p)}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "")
           + "".join(f"<image:image><image:loc>{SITE}{i}</image:loc></image:image>" for i, _ in images.get(p, []))
           + "</url>" for p, lm in urls]
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    # security.txt (RFC 9116): قناة الإبلاغ عن الثغرات الأمنية
    (OUT / ".well-known").mkdir(exist_ok=True)
    _exp = (datetime.date.today() + datetime.timedelta(days=330)).isoformat()
    (OUT / ".well-known" / "security.txt").write_text(
        f"Contact: {SITE}/contact\n" + (f"Contact: {WHATSAPP}\n" if WHATSAPP else "") + f"Expires: {_exp}T00:00:00Z\nPreferred-Languages: ar, en\n"
        f"Canonical: {SITE}/.well-known/security.txt\nPolicy: {SITE}/terms\n", encoding="utf-8")
    (OUT / "8efa954ddd22fb4c63a984c1c7bc7f14.txt").write_text("8efa954ddd22fb4c63a984c1c7bc7f14", encoding="utf-8")  # مفتاح IndexNow
    # ---------- التثبيت على الجوال (PWA): static/sw.js وstatic/pwa.js ----------
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "id": "/", "name": BRAND, "short_name": BRAND, "description": DESC, "lang": "ar", "dir": "rtl", "start_url": "/?app=1", "scope": "/",
        "display": "standalone", "background_color": "#0A2350", "theme_color": "#0A2350", "categories": ["education", "books", "productivity"],
        "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/static/img/icon-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        "shortcuts": [{"name": n, "url": u} for n, u in (("مكتبة الأنظمة", "/saudi-laws/"), ("ملفاتي", "/account"), ("حاسبة المهل", "/tools/deadlines"), ("البحث", "/search"))],
    }, ensure_ascii=False), encoding="utf-8")
    (OUT / "sw.js").write_text((ROOT / "static/sw.js").read_text(encoding="utf-8").replace("__VER__", VER), encoding="utf-8")
    write("/offline", page("/offline", "لا يوجد اتصال", """<h1>لا يوجد اتصال بالإنترنت</h1>
<p class="lead">هذه الصفحة ما انحفظت على جهازك من قبل. بس آخر الصفحات اللي فتحتها تقدر تقراها بدون اتصال.</p>
<p><button type="button" class="btn" onclick="location.reload()">أعد المحاولة</button></p>""", "لا يوجد اتصال بالإنترنت.", index=False))
    urls[:] = [u for u in urls if u[0] != "/offline"]
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /owner\nDisallow: /admin/\n\nSitemap: {SITE}/sitemap.xml\n" + "".join(f"Sitemap: {SITE}/{m}\n" for m in hukm_maps + bog_maps), encoding="utf-8")
    for h in json.loads((ROOT / "content/withdrawn.json").read_text(encoding="utf-8")).get("pages", []):  # أقسام سُحبت نصوصها كلها (tools/withdraw.py)
        if not (OUT / h.strip("/") / "index.html").exists() and not (OUT / f"{h.strip('/')}.html").exists():
            write(h, page(h, "نصوص غير متاحة", '<h1>نصوص غير متاحة</h1><p class="lead">سُحبت نصوص هذا القسم من الموقع، ويُطلع عليها في موقع الجهة الرسمي.</p><p><a class="btn" href="/laws/">الأنظمة واللوائح</a></p>', "سُحبت نصوص هذا القسم من الموقع.", index=False))
            urls[:] = [u for u in urls if u[0] != h]
    if SUP_ON:  # كل رابط في أجوبة الدردشة له صفحة
        miss = [h for h in SUPPORT.links(sup) if not any((OUT / x).exists() for x in (h.strip("/") + ".html", (h.strip("/") + "/index.html").lstrip("/")))]
        if miss:
            raise SystemExit(f"content/support.json: روابط بلا صفحات {miss}")
    print(f"built {len(urls)} pages: {len(arts)} articles, {len(laws)} laws")


if __name__ == "__main__":
    main()
