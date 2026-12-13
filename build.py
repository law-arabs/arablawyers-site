#!/usr/bin/env python3
"""يبني الموقع الثابت arablawyers.xyz من مجلد content إلى _site.

الاستخدام: python3 build.py
إضافة مقال جديد: أنشئ ملفًا في content/articles/<slug>.md بالرأس نفسه المستخدم في بقية المقالات.
"""
import html, json, re, shutil, datetime
from pathlib import Path
from urllib.parse import quote
import markdown

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://arablawyers.xyz"
NAME = "المحامون العرب"
BRAND = "كبسولات قانونية"
AUTHOR = "محمد عبدالفتاح"
AUTHOR_TITLE = "محامٍ مصري، ومستشار قانوني ومحكّم دولي"
DESC = "محتوى قانوني توعوي مبسط في الأنظمة السعودية بإشراف محمد عبدالفتاح، مستشار قانوني ومحكم دولي."
WHATSAPP = "https://wa.me/966507863882"
SOCIAL = [
    ("فيسبوك", "https://www.facebook.com/ArabLawyersCom/"),
    ("X", "https://x.com/ArabLawyersCom"),
    ("إنستغرام", "https://www.instagram.com/arablawyers4992/"),
    ("يوتيوب", "https://www.youtube.com/@muhami-shatir"),
]
DISCLAIMER = "المحتوى للتوعية القانونية العامة، ولا يُعد استشارة قانونية في حالة بعينها، ولا يغني عن مراجعة النص النظامي الرسمي."
E = html.escape
urls = []


def enc(path):
    return quote(path, safe="/#")


def write(path, content, lastmod=None):
    urls.append((path, lastmod))
    rel = path.strip("/")
    f = (OUT / rel / "index.html") if path.endswith("/") else (OUT / f"{rel}.html")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")


def page(path, title, body, description=DESC, image=None, jsonld=None, og_type="website", full_title=False, index=True):
    t = title if full_title else f"{title} | {NAME}"
    canonical = SITE + enc(path)
    img = SITE + (image or "/static/img/logo.png")
    ld = "".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False)}</script>\n' for b in (jsonld or []))
    nav = [("/", "الرئيسية"), ("/articles/", "كبسولات قانونية"), ("/saudi-laws/", "الأنظمة السعودية"),
           ("/categories/", "التصنيفات"), ("/about", "من نحن"), ("/contact", "تواصل معنا")]
    navh = "".join(f'<a href="{enc(h)}">{E(n)}</a>' for h, n in nav)
    soc = "".join(f'<a href="{u}" rel="noopener" target="_blank">{E(n)}</a>' for n, u in SOCIAL)
    robots = "index,follow,max-image-preview:large" if index else "noindex"
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(t)}</title>
<meta name="description" content="{E(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{robots}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="ar_SA">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{E(t)}">
<meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@ArabLawyersCom">
<link rel="icon" href="/static/img/favicon.png">
<link rel="apple-touch-icon" href="/static/img/apple-touch-icon.png">
<link rel="stylesheet" href="/static/style.css">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<meta name="google-site-verification" content="lOFS8F8Ys7OqE767OKuILuRWJnfN8XkNqvr3vDgUnZY">
{ld}</head>
<body>
<header class="top"><div class="wrap">
<a class="brand" href="/"><img src="/static/img/favicon.png" alt="" width="36" height="36"><span>{NAME}<small>{BRAND}</small></span></a>
<nav>{navh}</nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer class="foot"><div class="wrap">
<p><strong>{AUTHOR}</strong> · {AUTHOR_TITLE}</p>
<p class="soc">{soc}<a href="{WHATSAPP}" rel="noopener" target="_blank">واتساب</a></p>
<p class="small">{DISCLAIMER}</p>
<p class="small"><a href="/privacy">سياسة الخصوصية</a> · <a href="/disclaimer">إخلاء المسؤولية</a> · © {datetime.date.today().year} {NAME}</p>
</div></footer>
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
    s = f.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", s, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    meta["body"] = s[m.end():]
    meta["slug"] = f.stem
    return meta


def md(text):
    return markdown.markdown(text, extensions=["extra", "sane_lists"])


def law_title(t):
    return (t or "").replace("_", " ").strip()


def para(t):
    return "<br>".join(E(x.strip()) for x in (t or "").strip().split("\n") if x.strip())


def card(a, cats):
    c = cats.get(a["category"], {})
    img = f'<img src="{a["image"]}" alt="" loading="lazy" width="400" height="500">' if a.get("image") else ""
    return (f'<a class="card" href="/articles/{enc(a["slug"])}">{img}<span class="tag">{E(c.get("nameAr", ""))}</span>'
            f'<h3>{E(a["title"])}</h3><p>{E(a["description"])}</p></a>')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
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

    # ---------- المقالات ----------
    for a in arts:
        c = cats.get(a["category"], {})
        cr, crld = crumbs([("الرئيسية", "/"), ("كبسولات قانونية", "/articles/"), (a["title"], None)])
        img = f'<img class="cover" src="{a["image"]}" alt="{E(a["title"])}" width="1080" height="1350">' if a.get("image") else ""
        related = [x for x in arts if x["category"] == a["category"] and x["slug"] != a["slug"]][:3]
        rel = ('<h2>مقالات ذات صلة</h2><div class="grid">' + "".join(card(x, cats) for x in related) + "</div>") if related else ""
        body = f"""{cr}
<article class="post">
<h1>{E(a['title'])}</h1>
<p class="meta">{E(AUTHOR)} · <a href="/categories/{enc(a['category'])}">{E(c.get('nameAr', ''))}</a> · <time datetime="{a['date']}">{a['date']}</time></p>
{img}
<div class="content">{md(a['body'])}</div>
<p class="note">{DISCLAIMER}</p>
</article>
{rel}"""
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "description": a["description"],
              "inLanguage": "ar", "datePublished": a["date"], "dateModified": a["date"],
              "author": {"@type": "Person", "name": AUTHOR, "url": SITE + "/about"},
              "publisher": {"@type": "Organization", "name": NAME, "logo": {"@type": "ImageObject", "url": SITE + "/static/img/logo.png"}},
              "mainEntityOfPage": SITE + "/articles/" + enc(a["slug"]),
              **({"image": SITE + a["image"]} if a.get("image") else {})}
        faq = re.findall(r"\*\*([^*\n]+؟)\*\*\n([^\n]+)", a["body"])
        blocks = [ld, crld]
        if faq:
            blocks.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in faq]})
        path = f"/articles/{a['slug']}"
        write(path, page(path, a["title"], body, a["description"] or DESC, a.get("image"), blocks, "article"), a["date"])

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
        write(f"/categories/{slug}", page(f"/categories/{slug}", c["nameAr"],
                                           f'{cr}<h1>{E(c["nameAr"])}</h1><p class="lead">{E(c.get("descriptionAr") or "")}</p><div class="grid">'
                                           + "".join(card(a, cats) for a in items) + "</div>",
                                           f'{c["nameAr"]}: {c.get("descriptionAr") or ""}', jsonld=[crld]))
        clist += f'<a class="card" href="/categories/{slug}"><h3>{E(c["nameAr"])}</h3><p>{E(c.get("descriptionAr") or "")}</p><span class="tag">{len(items)} مقال</span></a>'
    cr, crld = crumbs([("الرئيسية", "/"), ("التصنيفات", None)])
    write("/categories/", page("/categories/", "التصنيفات", f'{cr}<h1>التصنيفات</h1><div class="grid">{clist}</div>',
                               "تصنيفات المقالات القانونية: القانون المدني، نظام العمل، القانون الجنائي.", jsonld=[crld]))

    # ---------- الأنظمة ----------
    lcards = ""
    for d in laws:
        L = d["meta"]
        title = law_title(L["titleAr"])
        arts_l = d["getArticles"] if isinstance(d["getArticles"], list) else []
        secs = {s["id"]: s for s in (d["getSections"] if isinstance(d["getSections"], list) else [])}
        chs = {c["id"]: c for c in (d["getChapters"] if isinstance(d["getChapters"], list) else [])}
        info = [f"<li><b>{lab}:</b> {E(str(L[k]))}</li>" for k, lab in
                (("decreeNumber", "المرسوم الملكي"), ("hijriDecreeDate", "التاريخ"), ("issuingAuthority", "جهة الإصدار")) if L.get(k)]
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
        body = f"""{cr}<h1>{E(title)}</h1><p class="lead">{E(L.get('descriptionAr') or '')}</p>
<ul class="info">{''.join(info)}<li><b>عدد المواد المعروضة:</b> {len(arts_l)}</li></ul>{src}
<p class="note">تُعرض النصوص للاطلاع والتوعية، والمرجع هو النص الرسمي النافذ وتعديلاته لدى هيئة الخبراء بمجلس الوزراء.</p>
{('<details class="toc" open><summary>فهرس الأبواب</summary><ol>' + ''.join(toc) + '</ol></details>') if toc else ''}
<div class="law">{''.join(out)}</div>"""
        ld = {"@context": "https://schema.org", "@type": "Legislation", "name": title, "legislationJurisdiction": "SA",
              "inLanguage": "ar", **({"legislationIdentifier": L["decreeNumber"]} if L.get("decreeNumber") else {})}
        write(path, page(path, L.get("seoTitle") or title, body, desc, jsonld=[ld, crld]), (L.get("updatedAt") or "")[:10] or None)
        lcards += f'<a class="card" href="{enc(path)}"><h3>{E(title)}</h3><p>{E((L.get("descriptionAr") or "")[:160])}</p><span class="tag">{len(arts_l)} مادة</span></a>'
    cr, crld = crumbs([("الرئيسية", "/"), ("الأنظمة السعودية", None)])
    write("/saudi-laws/", page("/saudi-laws/", "مكتبة الأنظمة السعودية",
                               f'{cr}<h1>مكتبة الأنظمة السعودية</h1><p class="lead">نصوص أنظمة سعودية مرتبة بالأبواب والمواد للاطلاع السريع.</p><div class="grid">{lcards}</div>',
                               "نصوص الأنظمة السعودية مرتبة بالمواد: نظام العمل، نظام الإثبات، نظام المرافعات الشرعية، نظام الإفلاس، نظام الأحوال الشخصية.",
                               jsonld=[crld]))

    # ---------- الصفحات ----------
    soc_list = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{E(n)}</a></li>' for n, u in SOCIAL)
    home = f"""<section class="hero">
<h1>{BRAND}</h1>
<p>{E(DESC)}</p>
<p><a class="btn" href="/articles/">تصفح الكبسولات</a> <a class="btn alt" href="/saudi-laws/">مكتبة الأنظمة</a></p>
</section>
<h2>أحدث الكبسولات</h2>
<div class="grid">{''.join(card(a, cats) for a in arts[:6])}</div>
<h2>الأنظمة السعودية</h2>
<div class="grid">{lcards}</div>
<section class="follow"><h2>تابع الكبسولات يوميًا</h2><ul>{soc_list}</ul></section>"""
    org = {"@context": "https://schema.org", "@type": "Organization", "name": NAME, "alternateName": BRAND, "url": SITE + "/",
           "logo": SITE + "/static/img/logo.png", "sameAs": [u for _, u in SOCIAL]}
    web = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + "/", "inLanguage": "ar"}
    write("/", page("/", f"{NAME} | {BRAND} في الأنظمة السعودية", home, jsonld=[org, web], full_title=True))

    person = {"@context": "https://schema.org", "@type": "Person", "name": AUTHOR, "jobTitle": AUTHOR_TITLE,
              "url": SITE + "/about", "sameAs": [u for _, u in SOCIAL]}
    about = f"""<h1>من نحن</h1>
<div class="profile"><img src="/static/img/logo.png" alt="{BRAND}" width="160" height="160">
<div><h2>{AUTHOR}</h2><p class="lead">{AUTHOR_TITLE}</p></div></div>
<p>«{BRAND}» منصة توعوية تنشر يوميًا معلومات قانونية مختصرة ومبسطة عن الأنظمة السعودية، مع ذكر النظام ورقم المادة والمصدر الرسمي، لمساعدة الأفراد والمنشآت على فهم حقوقهم والتزاماتهم.</p>
<p>المحتوى عام ولا يُعد استشارة في حالة بعينها. ولا ينشأ أي تكليف مهني بمجرد تصفح الموقع أو مراسلتنا.</p>
<h2>تابعنا</h2><ul>{soc_list}</ul>"""
    write("/about", page("/about", "من نحن", about, f"تعرّف على {BRAND} و{AUTHOR}، {AUTHOR_TITLE}.", jsonld=[person]))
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
                     ("/lawyer", "/about"), ("/search", "/articles/"), ("/advanced-search", "/articles/")):
        (OUT / f"{old.strip('/')}.html").write_text(
            f'<!DOCTYPE html><html lang="ar"><head><meta charset="utf-8"><title>{NAME}</title>'
            f'<link rel="canonical" href="{SITE}{new}"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={new}"></head><body><a href="{new}">انتقل</a></body></html>',
            encoding="utf-8")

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
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{SITE}{enc(p)}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + "</url>" for p, lm in urls]
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"built {len(urls)} pages: {len(arts)} articles, {len(laws)} laws")


if __name__ == "__main__":
    main()
