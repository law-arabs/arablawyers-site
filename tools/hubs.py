"""المراكز المتخصصة: /commercial/ و/evidence/ و/labor/ (يستدعيها build.py بعد صفحات المواد).

كل ما فيها مشتق من بيانات الموقع: أبواب النظام، وعدد الأحكام المنشورة تحت كل مادة، والمهل من content/deadlines.json،
والنماذج والحاسبات والكبسولات. لا تُكتب هنا أحكام نظامية بصياغة حرة.
"""
import html
from urllib.parse import quote

E = html.escape
HUBS = [
    {"key": "commercial", "h1": "المركز التجاري", "title": "القضاء التجاري في السعودية: الأنظمة والأحكام والمهل",
     "main": "نظام_المحاكم_التجارية",
     "laws": ["نظام_المحاكم_التجارية", "اللائحة_التنفيذية_لنظام_المحاكم_التجارية", "نظام_الشركات", "اللائحة_التنفيذية_لنظام_الشركات", "نظام_الأوراق_التجارية",
              "نظام_السجل_التجاري", "نظام_الأسماء_التجارية", "نظام_الوكالات_التجارية", "نظام_الامتياز_التجاري", "نظام_المنافسة", "نظام_العلامات_التجارية", "نظام_مكافحة_الغش_التجاري"],
     "cat": "commercial-law", "dl": ["com", "com-u", "com-c", "com-l", "bill", "civ-1"],
     "links": [("/templates/statement-of-claim", "نموذج صحيفة دعوى"), ("/templates/appeal-memo", "نموذج مذكرة اعتراض بطلب الاستئناف"), ("/templates/debt-demand", "نموذج مطالبة ودية بسداد دين"),
               ("/templates/default-notice", "نموذج إعذار بتنفيذ التزام"), ("/templates/promissory-note", "نموذج سند لأمر"), ("/bankruptcy/", "دليل الإفلاس وأدواته"),
               ("/bfc-codex/", "المبادئ المصرفية والتمويلية"), ("/circulars/", "فهرس تعاميم البنك المركزي")]},
    {"key": "evidence", "h1": "مركز الإثبات", "title": "الإثبات في السعودية: مواد النظام وتطبيقاتها القضائية",
     "main": "نظام_الإثبات", "laws": ["نظام_الإثبات", "الأدلة_الإجرائية_لنظام_الإثبات", "ضوابط_إجراءات_الإثبات_إلكترونياً"],
     "cat": None, "dl": [],
     "links": [("/templates/statement-of-claim", "نموذج صحيفة دعوى"), ("/templates/appeal-memo", "نموذج مذكرة اعتراض بطلب الاستئناف"), ("/tools/deadlines", "حاسبة المهل النظامية"), ("/ahkam/", "الأحكام القضائية بنصوصها الكاملة")]},
    {"key": "labor", "h1": "المركز العمالي", "title": "القضايا العمالية في السعودية: نظام العمل والمهل والحاسبات",
     "main": "نظام_العمل_ولائحته_التنفيذية",
     "laws": ["نظام_العمل_ولائحته_التنفيذية", "لائحة_العمالة_المنزلية_ومن_في_حكمهم", "نظام_التأمين_ضد_التعطل_عن_العمل", "اللائحة_التنفيذية_لضبط_أعمال_تفتيش_العمل_وتنظيمها"],
     "cat": "labor-law", "dl": ["lab-p", "lab-l", "lab-s", "lab-s2", "lab-r", "app", "cas"],
     "links": [("/tools/end-of-service", "الحاسبة العمالية: مكافأة نهاية الخدمة والمستحقات"), ("/templates/end-of-service-claim", "نموذج مطالبة بمستحقات نهاية الخدمة"), ("/templates/penalty-grievance", "نموذج تظلم من جزاء تأديبي"),
               ("/templates/resignation", "نموذج طلب استقالة"), ("/templates/resignation-withdrawal", "نموذج عدول عن استقالة"), ("/templates/service-certificate", "نموذج طلب شهادة خدمة"),
               ("/circulars/?iss=" + quote("وزارة الموارد البشرية والتنمية الاجتماعية"), "القرارات العامة لوزارة الموارد البشرية")]},
]


def build(cx):
    """cx: laws, precs, arts, deadlines, madda_links, prec (tools/precedents)، law_title, enc, crumbs, share, page, write, today, site, out"""
    by = {d["meta"]["slug"]: d for d in cx["laws"]}
    rules = {r["id"]: r for g in cx["deadlines"]["groups"] for r in g["rules"]}
    enc = cx["enc"]
    for H in HUBS:
        missing = [s for s in H["laws"] if s not in by] + [r for r in H["dl"] if r not in rules]
        missing += [u for u in (x.split("?")[0] for x, _ in H["links"]) if not ((cx["out"] / (u.strip("/") + ".html")).exists() or (cx["out"] / u.strip("/") / "index.html").exists() or u in cx["later"])]
        if missing:
            raise SystemExit(f"tools/hubs.py ({H['key']}): غير موجود في الموقع: {missing}")
        path = f"/{H['key']}/"
        rulings = {}
        for s in H["laws"]:
            for v in cx["precs"].get(s, {}).values():
                for it, c in v:
                    rulings.setdefault(it["id"], (it, c))
        d = by[H["main"]]
        mt = cx["law_title"](d["meta"]["titleAr"])
        P = cx["precs"].get(H["main"], {})
        A = {x["articleNumber"]: x for x in reversed(d["getArticles"]) if not x.get("bis")}
        aurl = lambda s, n: cx["madda_links"].get((s, n)) or f"/saudi-laws/{enc(s)}#a{n}"
        # أبواب النظام ومواده، وبجوار كل مادة عدد أحكامها
        secs = []
        for sc in d["getSections"]:
            ns = [n for n, x in A.items() if x.get("sectionId") == sc["id"] and isinstance(n, int)]
            if not ns:
                continue
            chips = "".join(f'<a class="chip{" has" if P.get(n) else ""}" href="{aurl(H["main"], n)}">{n}{f" <small>{len(P[n]):,}</small>" if P.get(n) else ""}</a>' for n in sorted(ns))
            secs.append(f'<details class="hsec"><summary>{E(sc.get("titleAr") or "")} <small>المواد {min(ns)}–{max(ns)}</small></summary><div class="chips">{chips}</div></details>')
        top = sorted(((len(v), s, n) for s in H["laws"] for n, v in cx["precs"].get(s, {}).items()), key=lambda t: (-t[0], t[1], t[2]))[:12]
        toph = ""
        if top and len(rulings) >= 100:  # ترتيب بضعة أحكام لا دلالة له
            rows = "".join(f'<li><a href="{aurl(s, n)}">المادة ({n}) من {E(cx["law_title"](by[s]["meta"]["titleAr"]))} <small>{k:,} {"أحكام" if 3 <= k <= 10 else "حكمًا" if k > 10 else "حكم" if k == 1 else "حكمان"}</small></a></li>' for k, s, n in top)
            toph = f'<h2>أكثر المواد استنادًا في الأحكام المنشورة</h2><ol class="mref hub">{rows}</ol><p class="note">الترتيب بعدد الأحكام المفهرسة في هذا الموقع وحدها.</p>'
        lawl = "".join(f'<li><a href="/saudi-laws/{enc(s)}">{E(cx["law_title"](by[s]["meta"]["titleAr"]))}</a></li>' for s in H["laws"])
        dl = "".join(f'<li><a href="/tools/deadlines?r={r}">{E(rules[r]["t"])} <small>{E("، ".join(dict.fromkeys("المادة (%s) من %s" % (st["art"], cx["law_title"](by[st["law"]]["meta"]["titleAr"])) for st in rules[r]["steps"] if st.get("art"))))}</small></a></li>' for r in H["dl"])
        links = "".join(f'<li><a href="{u}">{E(t)}</a></li>' for u, t in H["links"])
        last = sorted(rulings.values(), key=lambda ic: ic[0].get("date") or "", reverse=True)[:5]
        rl = "".join(cx["prec"].li(it, c) for it, c in last)
        caps = [a for a in cx["arts"] if a.get("category") == H["cat"]][:8] if H["cat"] else [a for a in cx["arts"] if "الإثبات" in a["title"]][:8]
        capl = "".join(f'<li><a href="/articles/{enc(a["slug"])}">{E(a["title"])}</a></li>' for a in caps)
        cr, crld = cx["crumbs"]([("الرئيسية", "/"), (H["h1"], None)])
        lead = f'{E(mt)} بأبوابه ومواده{", مع عدد الأحكام المنشورة تحت كل مادة".replace(",", "،") if P else ""}، والأنظمة المتصلة به، {"والمهل والنماذج" if H["dl"] else "والنماذج"} في صفحة واحدة.'
        body = f"""{cr}<h1>{E(H["h1"])}</h1><p class="lead">{lead}</p>
{f'<ul class="pfacts"><li><b>{len(rulings):,}</b> حكمًا مفهرسًا</li><li><b>{len(H["laws"])}</b> {"أنظمة ولوائح" if len(H["laws"]) < 11 else "نظامًا ولائحة"}</li><li><b>{sum(1 for s in H["laws"] for v in cx["precs"].get(s, {}).values() if v):,}</b> مادة لها أحكام</li></ul>' if len(rulings) >= 100 else ""}
{toph}
<h2>مواد {E(mt)} بحسب أبوابه</h2>{"".join(secs)}{'<p class="note">الرقم الصغير بجوار المادة عدد الأحكام المنشورة التي استندت إليها.</p>' if P else ""}
{f"<h2>المهل</h2><ul class='mref hub'>{dl}</ul>" if dl else ""}
<h2>أدوات ونماذج</h2><ul class="mref hub">{links}</ul>
<h2>الأنظمة واللوائح</h2><ul class="mref hub">{lawl}</ul>
{f'<h2>أحدث الأحكام المفهرسة</h2><ul class="plist">{rl}</ul>{cx["prec"].NOTE}' if rl else ""}
{f"<h2>كبسولات ذات صلة</h2><ul class='mref hub'>{capl}</ul>" if capl else ""}
{cx["share"](cx["site"] + path, H["title"], "شارك الصفحة:")}"""
        cx["write"](path, cx["page"](path, H["title"], body, f"{H['title']}: مواد {mt} بحسب أبوابه، والأنظمة المتصلة به، والنماذج والأدوات، مع روابط الأحكام المنشورة.", jsonld=[crld]), cx["today"])
