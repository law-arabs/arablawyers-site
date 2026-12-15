#!/usr/bin/env python3
"""يبني الموقع الثابت arablawyers.xyz من مجلد content إلى _site.

الاستخدام: python3 build.py
إضافة مقال جديد: أنشئ ملفًا في content/articles/<slug>.md بالرأس نفسه المستخدم في بقية المقالات.
"""
import html, json, re, shutil, datetime
from pathlib import Path
from urllib.parse import quote
import markdown
import yaml

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://arablawyers.xyz"
NAME = "المحامون العرب"
BRAND = "كبسولات قانونية"
AUTHOR = "محمد عبدالفتاح"
AUTHOR_TITLE = "مستشار قانوني ومحكّم دولي"
AUTHOR_FULL = "المستشار محمد عبدالفتاح"
EG_NAME = "المحامي محمد عبدالفتاح"
EG_TITLE = "محامٍ مصري، مكتبه في المنصورة بمحافظة الدقهلية بجوار مجمع المحاكم"
AUTHOR_IMG = "/static/img/author/mohamed-abdelfattah-1.jpg"
AUTHOR_IMG2 = "/static/img/author/mohamed-abdelfattah-2.jpg"
_S = json.loads((Path(__file__).parent / "content/settings.json").read_text(encoding="utf-8"))
DESC_DEFAULT = "محتوى قانوني توعوي مبسط في الأنظمة السعودية بإشراف محمد عبدالفتاح، مستشار قانوني ومحكم دولي."
DESC = _S.get("description") or DESC_DEFAULT
HERO = _S.get("hero_text") or "معلومة قانونية مختصرة كل يوم عن الأنظمة السعودية، مع ذكر النظام ورقم المادة والمصدر الرسمي، بلغة واضحة يفهمها الجميع."
WHATSAPP = _S.get("whatsapp") or "https://wa.me/966507863882"
SOCIAL = [(n, _S[k]) for n, k in (("فيسبوك", "facebook"), ("X", "x"), ("إنستغرام", "instagram"), ("يوتيوب", "youtube"), ("تيك توك", "tiktok"), ("تيليجرام", "telegram"), ("لينكدإن", "linkedin")) if _S.get(k)]
DISCLAIMER = _S.get("disclaimer") or "المحتوى للتوعية القانونية العامة، ولا يُعد استشارة قانونية في حالة بعينها، ولا يغني عن مراجعة النص النظامي الرسمي."
E = html.escape
_FOLLOW_ORDER = ("تيليجرام", "يوتيوب", "X", "إنستغرام", "تيك توك", "فيسبوك")
FOLLOW = ('<aside class="follow"><p><strong>كبسولة قانونية جديدة كل يوم.</strong> تابع «' + BRAND + '» على منصتك المفضلة:</p><div class="fl">'
          + "".join(f'<a href="{u}" rel="noopener" target="_blank">{n}</a>' for k in _FOLLOW_ORDER for n, u in SOCIAL if n == k)
          + f'<a class="wa" href="{WHATSAPP}" rel="noopener" target="_blank">واتساب للتواصل</a></div></aside>')
TOOLS_HTML = ('<section class="tools" aria-label="الحاسبات القانونية">'
    '<a class="tool" href="/tools/mawarith"><span class="ti">⚖</span><span><b>حاسبة المواريث الشرعية</b>'
    '<small>نصيب كل وارث بالكسر والنسبة والمبلغ، مع الحجب والعول والرد والحمل وحل مفصل، وفق نظام الأحوال الشخصية.</small></span><i>احسب الآن ←</i></a>'
    '<a class="tool" href="/tools/end-of-service"><span class="ti">💼</span><span><b>الحاسبة العمالية</b>'
    '<small>مكافأة نهاية الخدمة وأجر الإجازات والأجور المتأخرة والأجر الإضافي والتعويضات، وفق نظام العمل.</small></span><i>احسب الآن ←</i></a>'
    '</section>')
MIN_CAT = 3  # أقل عدد مقالات ليُفهرس التصنيف ويظهر في شرائح الرئيسية
YEAR = datetime.date.today().year
TODAY = datetime.date.today().isoformat()
VER = __import__("hashlib").md5(b"".join((ROOT / "static" / f).read_bytes() for f in sorted(["style.css", "report.css", "eos.js", "mawarith.js", "mawarith-engine.js", "calc-tools.js"]) if (ROOT / "static" / f).exists())).hexdigest()[:8]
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


LANG_JS = r"""<script>
(function(){var b=document.getElementById('langbtn');if(!b)return;var h=location.hostname;
if(/translate\.goog$/.test(h)||/[?&]_x_tr_tl=/.test(location.search)){
 document.documentElement.setAttribute('dir','ltr');document.documentElement.setAttribute('lang','en');document.body.classList.add('is-en');
 b.textContent='عربي';b.setAttribute('lang','ar');b.href='https://arablawyers.xyz'+location.pathname;b.setAttribute('translate','no');b.classList.add('notranslate');
 var n=document.createElement('div');n.className='mt-note notranslate';n.setAttribute('translate','no');
 n.textContent='Machine translation for convenience. The Arabic text prevails.';document.querySelector('main').prepend(n);}
else{b.href='https://arablawyers-xyz.translate.goog'+location.pathname+'?_x_tr_sl=ar&_x_tr_tl=en&_x_tr_hl=en';}
})();
</script>"""


NAV = [("/", "الرئيسية"), ("/articles/", "الكبسولات"), ("/saudi-laws/", "الأنظمة السعودية"),
       ("/tools/", "الحاسبات"), ("/categories/", "التصنيفات"), ("/about", "المستشار"), ("/contact", "تواصل")]


def page(path, title, body, description=DESC, image=None, jsonld=None, og_type="website", full_title=False, index=True,
         extra_head="", wide=False):
    t = title if full_title else f"{title} | {NAME}"
    canonical = SITE + enc(path)
    img = SITE + (image or "/static/img/og-default.jpg")
    ld = "".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>\n' for b in (jsonld or []))
    cur = lambda h: ' aria-current="page"' if (h == path or (h != "/" and path.startswith(h))) else ""
    navh = "".join(f'<a href="{enc(h)}"{cur(h)}>{E(n)}</a>' for h, n in NAV)
    soc = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{E(n)}</a></li>' for n, u in SOCIAL)
    secs = "".join(f'<li><a href="{enc(h)}">{E(n)}</a></li>' for h, n in NAV[1:])
    robots = "index,follow,max-image-preview:large" if index else "noindex,follow"
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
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
{extra_head}<link rel="icon" href="/static/img/favicon.png">
<link rel="apple-touch-icon" href="/static/img/apple-touch-icon.png">
<link rel="preload" href="/static/fonts/cairo-arabic-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/static/style.css?v={VER}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<meta name="google-site-verification" content="lOFS8F8Ys7OqE767OKuILuRWJnfN8XkNqvr3vDgUnZY">
{ld}</head>
<body>
<a class="skip" href="#main">تخطَّ إلى المحتوى</a>
<header class="top"><div class="wrap bar">
<a class="brand" href="/"><img src="/static/img/logo-104.png" alt="" width="44" height="44"><span>{BRAND}<small>{NAME}</small></span></a>
<input type="checkbox" id="mnav" class="mnav-t" aria-label="القائمة"><label for="mnav" class="mnav-b" aria-hidden="true"><i></i><i></i><i></i></label>
<a class="lang" id="langbtn" href="https://arablawyers-xyz.translate.goog{enc(path)}?_x_tr_sl=ar&amp;_x_tr_tl=en&amp;_x_tr_hl=en" hreflang="en" lang="en" rel="nofollow">EN</a>
<nav class="mainnav">{navh}<a class="srch" href="/search" aria-label="بحث"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg> بحث</a></nav>
</div></header>
<main id="main" class="wrap{' wide' if wide else ''}">
{body}
</main>
<footer class="foot"><div class="wrap cols">
<div><a class="brand" href="/"><img src="/static/img/logo-104.png" alt="" width="52" height="52" loading="lazy"><span>{BRAND}<small>{NAME}</small></span></a>
<p>{E(DESC)}</p><p><a href="/about"><strong>{AUTHOR_FULL}</strong></a><br>{AUTHOR_TITLE}</p></div>
<div><h3>الأقسام</h3><ul>{secs}<li><a href="/tools/mawarith">حاسبة المواريث</a></li><li><a href="/tools/end-of-service">الحاسبة العمالية</a></li><li><a href="/search">البحث</a></li><li><a href="/feed.xml">خلاصة RSS</a></li></ul></div>
<div><h3>تابعنا</h3><ul>{soc}<li><a href="{WHATSAPP}" rel="noopener" target="_blank">واتساب</a></li></ul></div>
</div>
<div class="wrap legal"><p>{DISCLAIMER}</p>
<p><a href="/privacy">سياسة الخصوصية</a> · <a href="/disclaimer">إخلاء المسؤولية</a> · © {datetime.date.today().year} {NAME}</p></div>
</footer>
{LANG_JS}
{SHARE_JS}
</body>
</html>
"""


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


def rtime(text):
    n = max(1, round(len(re.findall(r"\S+", text)) / 180))
    return {1: "دقيقة واحدة", 2: "دقيقتان"}.get(n, f"{n} دقائق" if n <= 10 else f"{n} دقيقة")


def law_title(t):
    return (t or "").replace("_", " ").strip()


def para(t):
    return "<br>".join(E(x.strip()) for x in (t or "").strip().split("\n") if x.strip())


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
    arts = sorted((read_md(f) for f in (ROOT / "content/articles").glob("*.md")), key=lambda a: a["date"], reverse=True)
    laws = []
    for L in json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")):
        d = json.loads((ROOT / f"content/laws/{L['id']}.json").read_text(encoding="utf-8"))
        d["meta"] = L
        laws.append(d)
    laws.sort(key=lambda d: d["meta"].get("sortOrder") or 0)
    lawmap, lawpage = {}, {}
    for d in laws:
        nums = {int(x["articleNumber"]) for x in (d["getArticles"] if isinstance(d["getArticles"], list) else []) if str(x.get("articleNumber", "")).isdigit()}
        lawmap.setdefault(law_title(d["meta"]["titleAr"]), (d["meta"]["slug"], nums))
        lawpage[d["meta"]["slug"]] = (d["meta"]["slug"], law_title(d["meta"]["titleAr"]), len(nums))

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

        rel = tool + (('<aside class="lawbox"><h2>النص الكامل في مكتبة الأنظمة</h2><ul>' + "".join(
            f'<li><a href="/saudi-laws/{enc(sl)}">{E(tt)}</a> <small>{nn} مادة</small></li>' for sl, tt, nn in lb) + '</ul></aside>') if lb else "") \
            + '<section class="related"><h2>اقرأ أيضًا</h2><div class="grid">' + "".join(card(x, cats) for x in related) + "</div></section>"
        content = inline_imgs(a, link_laws(md(a["body"]), lawmap)) if a.get("jurisdiction") != "eg" else inline_imgs(a, md(a["body"]))
        content, vld = reel(a, content)
        heads = re.findall(r'<h[23] id="([^"]+)">(.*?)</h[23]>', content)
        toc = ('<details class="toc" open><summary>محتويات المقال</summary><ol>'
               + "".join(f'<li><a href="#{h}">{t}</a></li>' for h, t in heads) + "</ol></details>") if len(heads) >= 3 else ""
        url = SITE + "/articles/" + enc(a["slug"])
        nxt = arts[i - 1] if i > 0 else None
        prv = arts[i + 1] if i + 1 < len(arts) else None
        pn = '<nav class="pn">' + (f'<a class="prev" href="/articles/{enc(prv["slug"])}"><small>السابق</small>{E(prv["title"])}</a>' if prv else "<span></span>") \
             + (f'<a class="next" href="/articles/{enc(nxt["slug"])}"><small>التالي</small>{E(nxt["title"])}</a>' if nxt else "") + "</nav>"
        body = f"""{cr}
<article class="post">
<header class="ph-head"><a class="tag" href="/categories/{enc(a['category'])}">{E(c.get('nameAr', ''))}</a>
<h1>{E(a['title'])}</h1>
<p class="excerpt">{E(a['description'])}</p>
<p class="meta"><span>بقلم <a href="/about" rel="author">{E(a_name)}</a></span><time datetime="{a['date']}">{ardate(a['date'])}</time><span>قراءة {rtime(a['body'])}</span></p></header>
{img}
{toc}
<div class="content">{content}</div>{YT_JS if vld else ""}
{caps}
<p class="note">{a_note}{DISCLAIMER}</p>
{share(url, a['title'])}
{FOLLOW}
<aside class="author"><a href="/about"><img src="{AUTHOR_IMG}" alt="{E(AUTHOR_FULL)}، {AUTHOR_TITLE}" width="88" height="88" loading="lazy"></a><div><strong><a href="/about" rel="author">{a_name}</a></strong><span>{a_title}</span>
<p>{a_note}يكتب «{BRAND}»: شرح قانوني مختصر بذكر النص ورقم المادة والمصدر الرسمي.</p></div></aside>
</article>
{pn}
{rel}"""
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["description"],
              "inLanguage": "ar", "datePublished": a["date"], "dateModified": a["date"],
              "author": {"@type": "Person", "name": AUTHOR, "alternateName": AUTHOR_FULL, "jobTitle": AUTHOR_TITLE,
                         "url": SITE + "/about", "image": SITE + AUTHOR_IMG},
              "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + "/static/img/logo.png"}},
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
                             f'{cr}<h1>كبسولات قانونية</h1><p class="lead">شرح مختصر ومبسط لأحكام الأنظمة السعودية، مع ذكر المادة والمصدر الرسمي.</p><div class="grid">'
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
    lcard_list = []
    for d in laws:
        L = d["meta"]
        title = law_title(L["titleAr"])
        arts_l = d["getArticles"] if isinstance(d["getArticles"], list) else []
        secs = {s["id"]: s for s in (d["getSections"] if isinstance(d["getSections"], list) else [])}
        chs = {c["id"]: c for c in (d["getChapters"] if isinstance(d["getChapters"], list) else [])}
        info = [f"<li><b>{lab}:</b> {E(str(L[k]))}</li>" for k, lab in
                (("decreeNumber", "المرسوم الملكي"), ("hijriDecreeDate", "التاريخ"), ("issuingAuthority", "جهة الإصدار"), ("uqnDate", "النشر في جريدة أم القرى")) if L.get(k)]
        src = f'<p><a href="{E(L["sourceUrl"])}" rel="nofollow noopener" target="_blank">النص الرسمي</a></p>' if L.get("sourceUrl") else ""
        toc, out, cur_s, cur_c = [], [], None, None
        for x in arts_l:
            if x.get("sectionId") != cur_s and x.get("sectionId") in secs:
                cur_s = x["sectionId"]
                st = secs[cur_s].get("titleAr") or secs[cur_s].get("nameAr") or ""
                out.append(f'<h2 id="s{cur_s}">{E(st)}</h2>')
                toc.append(f'<li><a href="#s{cur_s}">{E(st)}</a></li>')
            if x.get("chapterId") != cur_c and x.get("chapterId") in chs:
                cur_c = x["chapterId"]
                out.append(f'<h3 class="chap">{E(chs[cur_c].get("titleAr") or chs[cur_c].get("nameAr") or "")}</h3>')
            n = x["articleNumber"]
            t = f' – {E(x["articleTitleAr"])}' if x.get("articleTitleAr") else ""
            notes = f'<div class="notes">{para(x["notesAr"])}</div>' if x.get("notesAr") else ""
            out.append(f'<section class="law-art" id="a{n}"><h4><a href="#a{n}">المادة ({n})</a>{t}</h4><p>{para(x["contentAr"])}</p>{notes}</section>')
        path = f"/saudi-laws/{L['slug']}"
        cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", "/saudi-laws/"), (title, None)])
        desc = (L.get("seoDescription") or L.get("descriptionAr") or f"نص {title} مرتبًا بالأبواب والمواد.")[:300]
        lcta = {"نظام_العمل_ولائحته_التنفيذية": '<a class="toolcta" href="/tools/end-of-service">حاسبة نهاية الخدمة: احسب مكافأتك وكل مستحقاتك وفق هذا النظام ←</a>',
                "نظام_الأحوال_الشخصية": '<a class="toolcta" href="/tools/mawarith">حاسبة المواريث: احسب نصيب كل وارث وفق أحكام الميراث في هذا النظام ←</a>'}.get(L["slug"], "")
        body = f"""{cr}<h1>{E(title)}</h1><p class="lead">{E(L.get('descriptionAr') or '')}</p>{lcta}
<ul class="info">{''.join(info)}<li><b>عدد المواد المعروضة:</b> {len(arts_l)}</li></ul>{src}
{share(SITE + "/saudi-laws/" + enc(L['slug']), title, "شارك هذا النظام:")}
{('<p class="note"><b>تعديلات لاحقة منشورة:</b> ' + '، '.join('<a href="' + E(a['url']) + '" rel="nofollow noopener" target="_blank">' + E(a['title']) + '</a>' for a in L['amendments']) + '. النص أدناه هو نص الإصدار الأول قبل هذه التعديلات.</p>') if L.get('amendments') else ''}
{'<p class="note">يتضمن النص الرسمي جداول أو ملاحق لا تُعرض هنا، ويُرجع إليها في <a href="' + E(L['sourceUrl']) + '" rel="nofollow noopener" target="_blank">النص الرسمي</a>.</p>' if L.get('hasAnnex') else ''}
<p class="note">{'نُقل النص آليًا كما نُشر في جريدة أم القرى دون تعديل، ولا يتضمن ما قد يطرأ عليه من تعديلات لاحقة. ' if L.get('importedFrom') == 'uqn' else ''}تُعرض النصوص للاطلاع والتوعية، والمرجع هو النص الرسمي النافذ وتعديلاته لدى هيئة الخبراء بمجلس الوزراء.</p>
{('<details class="toc" open><summary>فهرس الأبواب</summary><ol>' + ''.join(toc) + '</ol></details>') if toc else ''}
<div class="law">{''.join(out)}</div>
{share(SITE + "/saudi-laws/" + enc(L['slug']), title, "شارك هذا النظام:")}"""
        ld = {"@context": "https://schema.org", "@type": "Legislation", "name": title, "legislationJurisdiction": "SA",
              "inLanguage": "ar", **({"legislationIdentifier": L["decreeNumber"]} if L.get("decreeNumber") else {})}
        write(path, page(path, L.get("seoTitle") or title, body, desc, jsonld=[ld, crld]), (L.get("updatedAt") or "")[:10] or None)
        lcard_list.append(f'<a class="card law-c" href="{enc(path)}"><span class="ph-i">§</span><h3>{E(title)}</h3><p>{E((L.get("descriptionAr") or "")[:160])}</p><span class="tag">{len(arts_l)} مادة</span></a>')
    lcards = "".join(reversed(lcard_list))
    lcards_home = "".join(list(reversed(lcard_list))[:6])
    cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", None)])
    write("/saudi-laws/", page("/saudi-laws/", "مكتبة الأنظمة السعودية",
                               f'{cr}<h1>مكتبة الأنظمة السعودية</h1><p class="lead">نصوص أنظمة سعودية مرتبة بالأبواب والمواد للاطلاع السريع.</p><div class="grid">{lcards}</div>',
                               "نصوص الأنظمة السعودية مرتبة بالمواد: نظام العمل، نظام الإثبات، نظام المرافعات الشرعية، نظام الإفلاس، نظام الأحوال الشخصية.",
                               jsonld=[crld]))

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
    home = f"""<section class="hero"><div class="hero-in">
<img class="hero-logo" src="/static/img/logo-300.png" alt="{BRAND}" width="150" height="150">
<div><p class="kicker">{NAME}</p><h1>{BRAND}</h1>
<p class="hero-p">{E(HERO)}</p>
<form class="hsearch" action="/search" role="search"><input type="search" name="q" placeholder="ابحث عن موضوع: الاستقالة، التعويض، الإيجار..." aria-label="بحث"><button>بحث</button></form>
<p class="hero-tools"><a href="/tools/mawarith">⚖ حاسبة المواريث</a><a href="/tools/end-of-service">💼 الحاسبة العمالية</a></p>
</div></div>
<ul class="stats"><li><b>{len(arts)}</b>كبسولة ومقال</li><li><b>{len(laws)}</b>أنظمة سعودية</li><li><b>{n_arts}</b>مادة نظامية</li><li><b>يوميًا</b>محتوى جديد</li></ul>
</section>
<div class="chips">{chips}</div>
<div class="sec-h"><h2>الحاسبات القانونية</h2><a href="/tools/">كل الحاسبات ←</a></div>
{TOOLS_HTML}
{feat_h}
<div class="sec-h"><h2>أحدث الكبسولات</h2><a href="/articles/">عرض الكل ←</a></div>
<div class="grid">{''.join(card(a, cats) for a in arts[1:9])}</div>
<section class="band dark"><div class="sec-h"><h2>مكتبة الأنظمة السعودية</h2><a href="/saudi-laws/">عرض الكل ←</a></div>
<p class="band-p">نصوص الأنظمة مرتبة بالأبواب والمواد، مع رابط النص الرسمي.</p>
<div class="grid">{lcards_home}</div></section>
<section class="me"><img src="{AUTHOR_IMG2}" alt="{AUTHOR_FULL}، {AUTHOR_TITLE}" width="220" height="220" loading="lazy">
<div><p class="kicker">إعداد وإشراف</p><h2>{AUTHOR_FULL}</h2><p class="role">{AUTHOR_TITLE}</p>
<p>يقدّم «{BRAND}» محتوى قانونيًا توعويًا مختصرًا عن الأنظمة السعودية، يذكر فيه النظام ورقم المادة والمصدر الرسمي، بلغة واضحة يفهمها غير المتخصص.</p>
<a class="btn" href="/about">تعرّف على المستشار</a></div></section>
<section class="follow"><div><h2>تابع الكبسولات يوميًا</h2><p>منشوران كل يوم على منصاتنا، ومقالات جديدة على الموقع كل صباح.</p></div>
<ul>{soc_list}<li><a href="/feed.xml">RSS</a></li></ul></section>"""
    org = {"@context": "https://schema.org", "@type": "Organization", "name": NAME, "alternateName": BRAND, "url": SITE + "/",
           "logo": SITE + "/static/img/logo.png", "sameAs": [u for _, u in SOCIAL],
           "founder": {"@type": "Person", "name": AUTHOR, "alternateName": AUTHOR_FULL, "url": SITE + "/about"}}
    images["/"] = [(AUTHOR_IMG2, f"{AUTHOR_FULL}، {AUTHOR_TITLE}")]
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": BRAND, "url": SITE + "/", "inLanguage": "ar",
           "potentialAction": {"@type": "SearchAction", "target": SITE + "/search?q={search_term_string}",
                               "query-input": "required name=search_term_string"}}
    write("/", page("/", f"{NAME} | {BRAND} في الأنظمة السعودية", home, jsonld=[org, web], full_title=True))

    person = {"@context": "https://schema.org", "@type": "ProfilePage", "url": SITE + "/about", "inLanguage": "ar",
              "mainEntity": {"@type": "Person", "@id": SITE + "/about#person", "name": AUTHOR, "alternateName": [AUTHOR_FULL, EG_NAME, "محمد عبد الفتاح", "Mohamed AbdelFattah"],
                             "workLocation": {"@type": "Place", "name": "المنصورة، محافظة الدقهلية، مصر",
                                              "address": {"@type": "PostalAddress", "addressLocality": "المنصورة",
                                                          "addressRegion": "الدقهلية", "addressCountry": "EG"}},
                             "jobTitle": AUTHOR_TITLE, "description": f"{AUTHOR_FULL}، {AUTHOR_TITLE}، ومعدّ «{BRAND}».",
                             "image": [SITE + AUTHOR_IMG, SITE + AUTHOR_IMG2], "url": SITE + "/about",
                             "knowsAbout": ["الأنظمة السعودية", "التحكيم", "نظام المعاملات المدنية", "نظام العمل", "العقود"],
                             "sameAs": [u for _, u in SOCIAL]}}
    images["/about"] = [(AUTHOR_IMG, f"{AUTHOR_FULL}، {AUTHOR_TITLE}"), (AUTHOR_IMG2, f"{AUTHOR_FULL}")]
    mine = "".join(card(a, cats) for a in arts[:6])
    about = f"""<section class="profile-hero"><img src="{AUTHOR_IMG}" alt="{AUTHOR_FULL}، {AUTHOR_TITLE}" width="260" height="260" fetchpriority="high">
<div><p class="kicker">{BRAND}</p><h1>{AUTHOR_FULL}</h1><p class="role">{AUTHOR_TITLE}</p>
<p>{AUTHOR_FULL} مستشار قانوني يعمل في المملكة العربية السعودية، ومحكّم دولي، ومعدّ منصة «{BRAND}» التي تنشر يوميًا معلومات قانونية مختصرة ومبسطة عن الأنظمة السعودية، مع ذكر النظام ورقم المادة والمصدر الرسمي.</p>
<p>وفي مصر: {EG_TITLE}.</p>
<p class="soc-row">{"".join(f'<a href="{u}" rel="me noopener" target="_blank">{E(n)}</a>' for n, u in SOCIAL)}</p></div></section>
<h2>عن «{BRAND}»</h2>
<p>منصة توعوية تهدف إلى مساعدة الأفراد والمنشآت على فهم حقوقهم والتزاماتهم في الأنظمة السعودية، عبر كبسولات مصورة يومية على المنصات ومقالات موسعة على هذا الموقع، تُراجَع على النصوص الرسمية المنشورة لدى هيئة الخبراء بمجلس الوزراء وجريدة أم القرى والجهات المختصة.</p>
<p>المحتوى عام ولا يُعد استشارة في حالة بعينها، ولا ينشأ أي تكليف مهني بمجرد تصفح الموقع أو مراسلتنا.</p>
<div class="sec-h"><h2>أحدث ما كتب {AUTHOR_FULL}</h2><a href="/articles/">كل المقالات ←</a></div>
<div class="grid">{mine}</div>"""
    write("/about", page("/about", f"{AUTHOR_FULL} | {AUTHOR_TITLE}", about,
                         f"{AUTHOR_FULL}، {AUTHOR_TITLE}، ومعدّ «{BRAND}»: محتوى قانوني توعوي مبسط عن الأنظمة السعودية.",
                         AUTHOR_IMG, [person], "profile", full_title=True))
    contact = f"""<h1>تواصل معنا</h1>
<p class="lead">لملاحظاتك على المحتوى أو للتواصل العام:</p>
<p><a class="btn" href="{WHATSAPP}" rel="noopener" target="_blank">راسلنا على واتساب</a></p>
<img src="/static/img/whatsapp-qr.png" alt="رمز واتساب" width="200" height="200">
<p class="note">لا ترسل مستندات سرية في الرسالة الأولى. ومراسلتنا لا توقف أي ميعاد نظامي.</p>
<h2>المنصات</h2><ul>{soc_list}</ul>"""
    write("/contact", page("/contact", "تواصل معنا", contact, f"تواصل مع {NAME} عبر واتساب أو منصات التواصل."))

    legal = json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8"))
    for key, title in (("privacy", "سياسة الخصوصية"), ("disclaimer", "إخلاء المسؤولية")):
        secs = "".join(f"<h2>{E(h)}</h2><p>{E(t)}</p>" for h, t in legal[key])
        write(f"/{key}", page(f"/{key}", title, f"<h1>{title}</h1>{secs}", legal[key][1][1][:160]))

    # ---------- تحويل الروابط القديمة ----------
    for old, new in (("/services", "/about"), ("/consultation", "/contact"), ("/consultations", "/contact"),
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
<p class="lead">احسب تقديريًا مكافأة نهاية الخدمة، وأجر الإجازات غير المستعملة، والأجور المتأخرة، والأجر الإضافي، وتعويض مهلة الإشعار، والتعويض عن الإنهاء لسبب غير مشروع، مع موعد التسوية، وفق {ar(84)} وما بعدها من نظام العمل.</p>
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
<label>تقويم إدخال التواريخ<select id="cal"><option value="g">ميلادي</option><option value="h">هجري (أم القرى)</option></select></label>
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
<section class="faq"><h2>أسئلة شائعة</h2>{"".join(f"<details><summary>{E(q)}</summary><p>{E(x)}</p></details>" for q, x in calc_faq)}</section>
{share(SITE + "/tools/end-of-service", "الحاسبة العمالية: مكافأة نهاية الخدمة وكل المستحقات", "شارك الحاسبة:")}
</article>
<script src="/static/calc-tools.js?v={VER}" defer></script><script src="/static/eos.js?v={VER}" defer></script>"""
    calc_ld = [crumbs([("الرئيسية", "/"), ("الحاسبات", "/tools/"), ("الحاسبة العمالية", None)])[1]] + [
        {"@context": "https://schema.org", "@type": "WebApplication", "name": "الحاسبة العمالية: مكافأة نهاية الخدمة والمستحقات", "url": SITE + "/tools/end-of-service", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/static/img/logo-300.png"}, "author": {"@type": "Person", "name": "محمد عبدالفتاح", "url": SITE + "/about"}, "dateModified": TODAY, "image": SITE + "/static/img/og-eos.jpg",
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
<p class="lead">احسب نصيب كل وارث بالكسر والنسبة والمبلغ، مع الحجب والعول والرد وذوي الأرحام والحمل، وحل مفصل بأصل المسألة وتصحيحها، وكل حكم مربوط بمادته من {pa(197)} وما بعدها.</p>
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
             {"@context": "https://schema.org", "@type": "WebApplication", "name": "حاسبة المواريث الشرعية", "url": SITE + "/tools/mawarith", "publisher": {"@type": "Organization", "name": NAME, "url": SITE + "/", "logo": SITE + "/static/img/logo-300.png"}, "author": {"@type": "Person", "name": "محمد عبدالفتاح", "url": SITE + "/about"}, "dateModified": TODAY, "image": SITE + "/static/img/og-mawarith.jpg",
              "alternateName": ["حاسبة الميراث", "حساب المواريث", "تقسيم الميراث", "حاسبة الورثة"],
              "description": "حساب نصيب كل وارث وتقسيم التركة بأنواعها وفق نظام الأحوال الشخصية السعودي، مع الحجب والعول والرد والأدلة الشرعية.",
              "featureList": ["نصيب كل وارث بالكسر والنسبة والمبلغ", "تقسيم العقار والأسهم والنقد والذهب", "الحجب والعول والرد وذوو الأرحام والحمل", "الأدلة من القرآن والسنة ومواد النظام", "طباعة وحفظ PDF ومشاركة المسألة"],
              "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": "ar", "isAccessibleForFree": True,
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "SAR"}},
             {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in mw_faq]}]
    write("/tools/mawarith", page("/tools/mawarith", f"حاسبة المواريث {YEAR} | حساب الميراث وتقسيم التركة في السعودية", mw,
          "حاسبة المواريث الشرعية مجانية وفق نظام الأحوال الشخصية السعودي: نصيب كل وارث بالمبلغ، وتقسيم العقار والأسهم والنقد، مع الحجب والعول والرد والأدلة، وطباعة PDF.", "/static/img/og-mawarith.jpg", mw_ld, full_title=True), TODAY)

    # ---------- صفحة الحاسبات ----------
    tl = f"""{crumbs([("الرئيسية", "/"), ("الحاسبات", None)])[0]}
<h1>الحاسبات القانونية</h1><p class="lead">أدوات مجانية تحسب الحقوق وفق الأنظمة السعودية، مع ذكر المادة لكل نتيجة.</p>
{TOOLS_HTML}"""
    write("/tools/", page("/tools/", "الحاسبات القانونية: حاسبة المواريث والحاسبة العمالية", tl,
          "حاسبات قانونية مجانية وفق الأنظمة السعودية: حاسبة المواريث الشرعية، والحاسبة العمالية لمكافأة نهاية الخدمة والمستحقات.",
          None, [crumbs([("الرئيسية", "/"), ("الحاسبات", None)])[1]]))
    search = r"""<h1>البحث في الموقع</h1>
<form class="hsearch big" role="search" onsubmit="return false"><input id="q" type="search" name="q" placeholder="اكتب كلمة: عقد، عمل، تعويض، تنفيذ..." aria-label="بحث" autofocus></form>
<p id="cnt" class="meta"></p><div id="res" class="grid"></div>
<script>
(function(){var q=document.getElementById('q'),res=document.getElementById('res'),cnt=document.getElementById('cnt'),D=[];
function n(s){return (s||'').replace(/[\u064B-\u0652\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').toLowerCase();}
function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML;}
function run(){var v=n(q.value.trim());if(!v){res.innerHTML='';cnt.textContent='';return;}var w=v.split(/\s+/);
var r=D.filter(function(x){var h=n(x.t+' '+x.d+' '+x.c);return w.every(function(k){return h.indexOf(k)>-1;});});
cnt.textContent=r.length+' نتيجة';res.innerHTML=r.map(function(x){return '<a class="card" href="'+x.u+'"><div class="cb"><span class="tag">'+esc(x.c)+'</span><h3>'+esc(x.t)+'</h3><p>'+esc(x.d)+'</p></div></a>';}).join('');}
fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){D=d;var p=new URLSearchParams(location.search).get('q');if(p){q.value=p;}run();});
q.addEventListener('input',run);})();
</script>"""
    (OUT / "search.html").write_text(page("/search", "البحث", search, "ابحث في كبسولات قانونية ومكتبة الأنظمة السعودية.", index=False), encoding="utf-8")

    (OUT / "404.html").write_text(page("/404", "الصفحة غير موجودة",
                                       '<h1>الصفحة غير موجودة</h1><p>ربما نُقلت الصفحة. <a href="/">العودة للرئيسية</a> أو <a href="/articles/">تصفح الكبسولات</a>.</p>',
                                       index=False), encoding="utf-8")

    # ---------- RSS ----------
    from email.utils import format_datetime
    items = "".join(
        f"<item><title>{E(a['title'])}</title><link>{SITE}/articles/{enc(a['slug'])}</link>"
        f"<guid>{SITE}/articles/{enc(a['slug'])}</guid><description>{E(a['description'])}</description>"
        f"<pubDate>{format_datetime(datetime.datetime.fromisoformat(a['date']).replace(tzinfo=datetime.timezone.utc))}</pubDate></item>"
        for a in arts[:30])
    (OUT / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAME} | {BRAND}</title>'
                                  f'<link>{SITE}/</link><description>{E(DESC)}</description><language>ar</language>{items}</channel></rss>',
                                  encoding="utf-8")

    # ---------- sitemap و robots ----------
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    sm += [f"  <url><loc>{SITE}{enc(p)}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "")
           + "".join(f"<image:image><image:loc>{SITE}{i}</image:loc></image:image>" for i, _ in images.get(p, []))
           + "</url>" for p, lm in urls]
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"built {len(urls)} pages: {len(arts)} articles, {len(laws)} laws")


if __name__ == "__main__":
    main()
