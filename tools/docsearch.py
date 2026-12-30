"""فهرس البحث في الأحكام والأوامر والتعاميم والمبادئ والمدونات ومشاريع الأنظمة (غير الأنظمة نفسها).

يُستدعى من build.py: build(root, out, madda) بعد بناء صفحات المواد.
المخرجات في <out>/ds/:
  meta.json   عدد المستندات، وحجم الجزء، وعدد كل نوع
  r/<k>.json  سجلات العرض مقسّمة أجزاءً (كل جزء CHUNK سجلًا): [النوع، العنوان، الوصف، المقتطف، الرابط، خارجي؟]
  i/<key>.json  فهارس الكلمات مقسّمة بأول حرفين: {كلمة: "ترحيلات"} أو {كلمة: ["ترحيلات"، "ترحيلات العنوان"]}
  n.json      أرقام المستندات (رقم القرار أو الحكم أو الاستئناف): [[الرقم، "ترحيلات"], ...] للبحث بالرقم أو بجزء منه
  f.json      بيانات التصفية لكل مستند: {"s": أنواع، "o": جهات، "c": مدن، "l": أنظمة، "d": [[نوع، سنة، جهة، مدينة، سريان، [أنظمة]], ...]}
  m.json      الأرقام الواردة في النصوص (5 خانات فأكثر، مثل رقم الدعوى في المنطوق): [[الرقم، "ترحيلات"], ...]
  w/          فهرس الفقرات (wbuild): موضع الكلمة داخل المستند، وصيغها ومرادفاتها من content/search-families.txt
المستندات مرتبة من الأحدث، فالمعرّف الأصغر أحدث. التطبيع والتجذيع من tools/lawsearch.py (مطابقان لـ static/lsearch.js وstatic/dsearch.js).
"""
import json, re, html, gzip, hashlib, lzma, os, sys
from collections import Counter, defaultdict
from functools import partial
from multiprocessing import Pool
from pathlib import Path
from urllib.parse import quote
import importlib.util as _iu

_sp = _iu.spec_from_file_location("lawsearch", Path(__file__).with_name("lawsearch.py"))
LS = _iu.module_from_spec(_sp); _sp.loader.exec_module(LS)

_sq = _iu.spec_from_file_location("agency_docs", Path(__file__).with_name("agency_docs.py"))
AD = _iu.module_from_spec(_sq); _sq.loader.exec_module(AD)

CHUNK = 200
TYPES = ["حكم قضائي", "أمر أو قرار", "مبدأ قضائي", "مدونة", "مشروع نظام", "في نص مدونة (PDF)"]
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def b36(n):
    return LS.b36(n)


def htxt(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def hsort(h):
    """تاريخ هجري «1446-10-16» أو «1447/08/08» ← مفتاح ترتيب."""
    m = re.match(r"\s*(\d{4})\D+(\d{1,2})\D+(\d{1,2})", (h or "").translate(DIGITS))
    return f"{m.group(1)}{int(m.group(2)):02d}{int(m.group(3)):02d}" if m else ""


def hfmt(h):
    m = re.match(r"\s*(\d{4})\D+(\d{1,2})\D+(\d{1,2})", (h or "").translate(DIGITS))
    return f"{int(m.group(3))}/{int(m.group(2))}/{m.group(1)}هـ" if m else ""


def wtoks(s):
    """كلمات الفهرس بلا أرقام (الأرقام في n.json)، عدا السنوات الهجرية."""
    return [w for w in LS.tokens(s) if not w.isdigit() or (len(w) == 4 and w.startswith("14"))]


CODE = re.compile(r"\b[A-Z]{1,5}-\d{2,6}-\d{2,6}(?:-\d{1,6})?\b")
_V = None


def pdf_tokens(text, root):
    """كلمات صفحة PDF، ومعها تصحيح «لا» المركبة التي تُستخرج «ال» (االستئنافية ← الاستئنافية) متى كان الناتج كلمة معروفة في المكتبة."""
    global _V
    if _V is None:
        _V = set()
        for f in (root / "content" / "laws").glob("*.json"):
            try:
                for x in json.loads(f.read_text(encoding="utf-8")).get("getArticles") or []:
                    if isinstance(x, dict):
                        _V.update(LS.tokens(x.get("contentAr") or ""))
            except Exception:
                pass
    out = set()
    for w in LS.NONWORD.split(LS.norm(text)):
        if len(w) < 2 or w in LS.STOP:
            continue
        sw = LS.stem(w)
        if sw in _V or "ال" not in w[1:] and not w.startswith("اال"):
            out.add(sw)
            continue
        fixed = None
        for i in [m.start() for m in re.finditer("(?=ال)", w)]:
            v = LS.stem(w[:i] + "لا" + w[i + 2:])
            if v in _V:
                fixed = v
                break
        out.add(fixed or sw)
    return {w for w in out if len(w) >= 2 and w not in LS.STOP and (not w.isdigit() or len(w) >= 4)}


def mentioned(text):
    """أرقام من 5 خانات فأكثر وردت في النص (رقم الدعوى أو القرار المحال إليه أو الصك): يُبحث بها أيضًا."""
    return {m for m in re.findall(r"\d{5,}", (text or "").translate(DIGITS)) if not re.fullmatch(r"(13|14)\d\d0?\d?0?\d?", m)}


def F(sub, org="", city="", laws=(), valid=""):
    """بيانات التصفية: النوع التفصيلي، والجهة أو المحكمة، والمدينة، والأنظمة المستند إليها، والسريان."""
    return (sub, org or "", city or "", tuple(laws), valid or "")


def collect(root, madda, hukm=None):
    docs = []  # (مفتاح الترتيب، السجل، نص العنوان، نص الفهرس، الأرقام، النص، الأرقام الواردة، بيانات التصفية)
    C = root / "content"

    # أحكام البوابة القانونية بنصوصها الكاملة (content/moj-full، tools/hukm.py): تُفهرس الأسباب والمنطوق والاستئناف دون الوقائع
    full = hukm.load() if hukm else []
    done = {r["id"] for r in full}
    lt = {L[1]: L[0] for L in hukm.M.lawtable()} if full else {}
    lt.update({R[1]: R[0] for R in hukm.M.regs()} if full else {})
    for r in full:
        a, sup = r.get("a") or {}, "العليا" in r["o"]
        title = hukm.name(r) + (f" في {r['p']}" if r["p"] else "") + (f" رقم {r['n']}" if r["n"] else "")
        sub = " · ".join(filter(None, ["بنصه الكامل", hfmt(r["d"]), r["r"], r["f"][1] if r["f"][0] not in ("", "-") else ""]))
        body = hukm.search_text(r)
        laws = sorted({lt[c[0]] for c in r["c"] if c[0] in lt})
        rec = [0, title, sub, "", f"/hukm/{r['k']}", 0]
        mp = next((madda[(c[0], c[1])] for c in r["c"] if (c[0], c[1]) in madda), None)
        if mp:
            rec.append(mp)
        docs.append((hsort(r["d"]), rec, title + " " + " ".join(laws), "حكم قضائي سابقه " + r["r"] + " " + body, [x for x in dict.fromkeys([r["n"], a.get("n")]) if x], ("@j", r["k"], body), mentioned(body),
                     F("قرار المحكمة العليا" if sup else ("حكم صدر فيه استئناف" if a else "حكم ابتدائي"), r["o"], r["y"], laws)))

    # ما لم يرد فيها من الأحكام المفهرسة تحت المواد (البوابة القانونية لوزارة العدل)
    pd = C / "precedents"
    if pd.exists():
        names = {}
        try:
            names = {v["slugs"][0]: k for k, v in json.loads((pd / "laws.json").read_text(encoding="utf-8")).items() if isinstance(v, dict)}
        except Exception:
            pass
        P = {}
        for f in sorted(pd.glob("*.json")):
            if f.name == "laws.json":
                continue
            db = json.loads(f.read_text(encoding="utf-8"))
            lname = db.get("name") or names.get(db["law"]) or db["law"].replace("_", " ")
            sl = [db["law"]] + db.get("aliases", [])
            for it in db["items"]:
                if it["id"] in done:
                    continue
                k = it.get("no") or it["id"]
                e = P.setdefault(k, {"it": it, "cites": []})
                for n, c in it["cites"].items():
                    mp = next((madda[(x, int(n))] for x in sl if n.isdigit() and (x, int(n)) in madda), None)
                    e["cites"].append((lname, n, c.get("ex", ""), mp))
        for k, e in P.items():
            it = e["it"]
            court = it.get("court") or ""
            sup = "العليا" in court or "الهيئة الدائمة" in court or "الهيئة العامة" in court
            lbl = "قرار" if sup else "حكم"
            place = court + (f" – {it['city']}" if it.get("city") else "")
            cl = "، ".join(f"المادة ({n}) من {ln}" for ln, n, _, _ in e["cites"][:3]) + (" وغيرها" if len(e["cites"]) > 3 else "")
            ap = it.get("appeal") or {}
            sub = " · ".join(filter(None, [place, hfmt(it.get("date")), f"استئناف رقم {ap['no']}" if ap.get("no") else "", "استند إلى " + cl if cl else ""]))
            title = f"{lbl} رقم {it.get('no') or ''}".strip()
            snip = (it.get("op") or (e["cites"][0][2] if e["cites"] else ""))[:220]
            rec = [0, title, sub, snip, f"https://laws.moj.gov.sa/ar/JudicialDecisionsList/1/{it['id']}", 1]
            m0 = next((c for c in e["cites"] if c[3]), None)
            if m0:
                rec.append(m0[3])
            words = " ".join([lbl, "حكم قضائي سابقه", court, it.get("city") or "", it.get("op") or ""] +
                             [f"{ln} {ex}" for ln, n, ex, _ in e["cites"]])
            docs.append((hsort(it.get("date")), rec, title + " " + place + " " + " ".join(c[0] for c in e["cites"]), words,
                         [x for x in [it.get("no"), ap.get("no")] if x],
                         ("j", it.get("no") or hashlib.md5(it["id"].encode()).hexdigest()[:12], "\n".join(filter(None, [it.get("op") or ""] + [ex for _, _, ex, _ in e["cites"]]))),
                         mentioned(words),
                         F("قرار المحكمة العليا" if sup else ("حكم ابتدائي" if it.get("level") == "first-final" else "حكم صدر فيه استئناف"),
                           court, it.get("city"), sorted({c[0] for c in e["cites"]}))))

    # مجموعة الأحكام القضائية لوزارة العدل بنصوصها الكاملة (content/moj-ahkam، tools/moj_ahkam.py)
    titles = {}
    try:
        for x in json.loads((C / "laws-index.json").read_text(encoding="utf-8")):
            if x.get("titleAr", "").startswith("نظام "):
                titles[x["titleAr"]] = LS.norm(x["titleAr"])
    except Exception:
        pass
    for f in sorted((C / "moj-ahkam").glob("*.json.gz")):
        for d in json.loads(gzip.decompress(f.read_bytes())):
            kw, court, num = d.get("kw", []), d.get("court", ""), d.get("no", "")
            title = "، ".join(kw[:3])[:140] or d.get("topic") or "حكم في دعوى " + d["cls"]
            sub = " · ".join(filter(None, ["بنصه الكامل", court, f"القضية {num}" if num else "", ("قرار الاستئناف " + d["ap"]) if d.get("ap") else "", hfmt(d.get("apd"))]))
            body = "\n".join(["الكلمات الدالة: " + " - ".join(kw)] + d.get("basis", []) + d["text"])
            words = " ".join(["حكم قضائي سابقه", d["cls"], court, d.get("apc", ""), d.get("topic", ""), body])
            nb = LS.norm(" ".join(d.get("basis", [])))
            laws = sorted(t for t, n in titles.items() if re.search(re.escape(n) + r"(?![ء-ي])", nb))
            day = d.get("apd") or d.get("date") or ""
            docs.append((hsort(day) or (day[:4] + "0000" if day else ""), [0, title, sub, "", f"/ahkam/{d['id']}", 0], title + " " + d.get("topic", "") + " " + court, words,
                         [x for x in [num, d.get("ap"), d.get("deed")] if x], ("a", d["id"], body), mentioned(words),
                         F("حكم " + {"جزائية": "جزائي", "حقوقية": "حقوقي", "إنهائية": "إنهائي", "أحوال شخصية": "أحوال شخصية"}[d["cls"]], court, court.split(" ب", 1)[1] if " ب" in court else "", laws)))

    # قرارات لجان الفصل والاستئناف في منازعات الأوراق المالية (content/crsd، tools/crsd.py)
    for f in sorted((C / "crsd").glob("*.json.gz")):
        for d in json.loads(gzip.decompress(f.read_bytes())):
            who = "لجنة الاستئناف" if d["k"] == "a" else "لجنة الفصل"
            num = (d.get("ap") if d["k"] == "a" else d.get("dec")) or str(d["n"])
            subj, org, day = d.get("sub") or "منازعة في الأوراق المالية", who + " في منازعات الأوراق المالية", d.get("ad") or d.get("dd") or ""
            sub = " · ".join(filter(None, ["بنصه المنشور", org, "قرار رقم " + num, hfmt(day), d.get("out", "")]))
            body = "\n".join(p.removeprefix("## ") for p in d["text"])
            nb = LS.norm(body)
            laws = sorted(t for t, n in titles.items() if n in nb and re.search(re.escape(n) + r"(?![ء-ي])", nb))
            docs.append((hsort(day), [0, f"{subj} (قرار {who} {d['n']})", sub, "", f"/crsd/{d['id']}", 0], subj + " " + org, " ".join(["حكم قضائي سابقه قرار", d.get("type", ""), org, body]),
                         [x for x in [num, d.get("dec") if d["k"] == "a" else "", d.get("case")] if x], ("s", d["id"], body), mentioned(body),
                         F("قرار لجنة الأوراق المالية", org, "", laws)))

    # الأوامر والمراسيم والقرارات والتعاميم
    od = C / "orders"
    try:
        NV = json.loads((C / "ncar-validity.json").read_text(encoding="utf-8"))
    except Exception:
        NV = {}
    if od.exists():
        for f in od.glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            num = (d.get("number") or "").translate(DIGITS).strip()
            head = d["type"] + (f" رقم {num}" if num else "") + (f" وتاريخ {d['docDate']}هـ" if d.get("docDate") else "")
            sub = " · ".join(filter(None, [head, d.get("issuer"), ("نُشر في أم القرى " + hfmt(d.get("hijri"))) if d.get("hijri") and "القرى" in (d.get("source") or "القرى") else ("المصدر: " + d["source"] if d.get("source") else "")]))
            topics = d.get("topics") or []
            if isinstance(topics, str):
                topics = [topics]
            rec = [1, d["title"], sub, "", f"/orders/{d['uid']}", 0]
            body = htxt(re.sub(r"(?i)<br\s*/?>|</p>", "\n", d.get("body") or ""))
            words = " ".join([d["type"], d.get("issuer") or "", " ".join(topics), d.get("uqnTitle") or "", body])
            docs.append((hsort(d.get("docDate")) or hsort(d.get("hijri")), rec, d["title"] + " " + d["type"] + " " + (d.get("issuer") or ""), words, [num] if num else [], ("o", d["uid"], body), mentioned(words),
                         F(d["type"], d.get("issuer"), "", (), d.get("valid") or NV.get(d["uid"], {}).get("valid"))))

    # فهرس التعاميم (content/circulars.json، tools/circulars_index.py): عناوين بلا نصوص
    f = C / "circulars.json"
    if f.exists():
        own = AD.covered()
        for d in json.loads(f.read_text(encoding="utf-8"))["items"]:
            if d["id"] in own:
                continue  # له صفحة بنصه في /docs/
            title = d["t"] or "تعميم في موضوع: " + "، ".join(d["sec"])
            sub = " · ".join(filter(None, [("قرار أو دليل" if d.get("pub") else "تعميم") + (f" رقم {d['no']}" if d["no"] else ""), d["iss"], ("نُشر في موقعها " if d.get("pub") else "") + hfmt(d["h"]), d["st"]]))
            url = d.get("url") or "/circulars/?iss=" + quote(d["iss"]) + "&no=" + quote(d["no"], safe="")
            docs.append((hsort(d["h"]), [1, title, sub, "", url, 1 if d.get("url") else 0], title + (" قرار " if d.get("pub") else " تعميم ") + d["iss"], ("قرار " if d.get("pub") else "تعميم ") + d["iss"] + " " + " ".join(d["sec"]),
                         [d["no"]] if d["no"] else [], None, None, F("قرار وزاري" if d.get("pub") else "تعميم", d["iss"], "", (), {"نافذ": "سارية", "ملغى": "غير سارية", "غير سارٍ": "غير سارية"}.get(d["st"], ""))))

    # وثائق الجهات الحكومية (content/agency-docs، tools/agency_docs.py): النص المعروض، ومعه القراءة الضوئية للملف المصوَّر بحثًا لا عرضًا
    for k, d in AD.everything():
        if k == "gstc":  # المدونات لها أدناه سجل بالعنوان وسجل لكل صفحة من ملفها
            continue
        iss, day = AD.AGENCIES[k][0], hsort(d.get("h") or d.get("pub") or "")
        sub = " · ".join(filter(None, [d["kind"] + (f" رقم {d['no']}" if d.get("no") else ""), iss, hfmt(d.get("h", "")) or ("نُشر في موقعها " + hfmt(d["pub"]) if d.get("pub") else "نُشر في موقعها " + d["gp"].replace("-", "/") + "م" if d.get("gp") else "")]))
        shown = AD.body_text(d)
        words = " ".join([d["kind"], iss, " ".join(d.get("sec", [])), d.get("about", ""), AD.body_text(d, True)])
        docs.append((day, [1, d["t"], sub, d.get("about", "")[:200], f"/docs/{k}/{d['id']}", 0], d["t"] + " " + d["kind"] + " " + iss, words, [d["no"]] if d.get("no") else [],
                     ("d", f"{k}-{d['id']}", shown) if shown else None, mentioned(d["t"] + " " + d.get("about", "") + " " + shown),
                     F("قرار وزاري" if d["kind"] == "قرار وزاري" else "تعميم" if d["kind"] == "تعميم" else d["kind"], iss, "", (), d.get("st", ""))))

    # لوائح الهيئة العامة للموانئ وتعاميمها (content/ports.json، tools/ports.py)؛ ونصوص مواد لوائحها في بحث الأنظمة (lawsearch)
    f = C / "ports.json"
    if f.exists():
        J = json.loads(f.read_text(encoding="utf-8"))
        iss = J["issuer"]
        texts = {x["portsId"]: x["slug"] for x in json.loads((C / "laws-index.json").read_text(encoding="utf-8")) if x.get("importedFrom") == "mawani"}
        for d in J["docs"]:
            nos = [v[2] for v in d["v"] if v[2]]
            last = d["v"][-1] if d["v"] else None
            sub = " · ".join(filter(None, [iss, (f"القرار {last[2]} وتاريخ {last[3]}" if last and last[2] else ""), "النص الكامل" if d["id"] in texts else "بيانات وعناوين دون النص"]))
            years = [int(y) if int(y) < 1900 else int(y) - 579 for y in re.findall(r"(\d{4})(?:هـ|م)", " ".join(v[3] for v in d["v"]) + " " + d.get("pub", ""))]
            docs.append((f"{max(years)}0000" if years else "", [1, d["t"], sub, d["about"][:200], ("/saudi-laws/" + quote(texts[d["id"]]) if d["id"] in texts else f"/ports/#{d['id']}"), 0], d["t"] + " " + iss + " موانئ", " ".join([d["k"], iss, "الموانئ ميناء", d["about"], d.get("dec", "")] + [a for a in d["a"] if a] + d.get("x", []) + nos),
                         nos, None, None, F(d["k"], iss)))
        for c in J["circulars"]:
            f = c.get("f") or []
            nos = [n for n, _ in f if n]
            url = f"https://mawani.gov.sa{f[0][1]}" if len(f) == 1 else f"/ports/#c{c['y']}"
            docs.append((f"{int(c['y']) - 579}0000", [1, c["t"], " · ".join(filter(None, [iss, "رقم " + " و".join(nos) if nos else "", c["y"] + "م"])), "", url, 1 if len(f) == 1 else 0], c["t"] + " تعميم " + iss, "تعميم الموانئ ميناء " + iss, nos, None, None, F("تعميم", iss)))

    # مبادئ المحكمة الإدارية العليا
    f = C / "bog-principles.json"
    if f.exists():
        for p in json.loads(f.read_text(encoding="utf-8"))["items"]:
            rec = [2, p["title"], f"مبدأ قررته المحكمة الإدارية العليا (ديوان المظالم) · مجموعة {p['yearLabel']}، {p['vol']}، رقم {p['no']}", "",
                   "https://www.bog.gov.sa" + quote(p["pdf"]), 1]
            docs.append((p["year"] + "0000", rec, p["title"], "مبدا قضائي ديوان المظالم المحكمه الاداريه العليا " + p["title"], [], None, None, F("مبدأ المحكمة الإدارية العليا", "ديوان المظالم")))

    # أحكام ديوان المظالم: العناوين الرسمية وروابط ملفاتها (content/bog-ahkam.json.xz)
    f = C / "bog-ahkam.json.xz"
    if f.exists():
        G = json.loads(lzma.decompress(f.read_bytes()))
        sp = _iu.spec_from_file_location("bog_full", Path(__file__).with_name("bog_full.py"))
        BF = _iu.module_from_spec(sp)
        sp.loader.exec_module(BF)
        own = BF.load()
        rlaws = lambda sec, k: sorted({lt[s] for s, _ in getattr(hukm, "RLP", {}).get((sec, k), {"c": []})["c"] if s in lt})  # ما أثبته tools/rulaws.py
        for p in G["items"]:
            col = G["cols"][p["c"]]
            r = own.get(BF.key(p["p"]))
            if r:  # بنصه الكامل: صفحته ونص بحثه يركبهما العامل من /bk/
                body, d, ns = BF.search_text(r), BF.when(r), BF.numbers(r)
                laws = rlaws("bog", BF.key(p["p"]))
                sub = " · ".join(filter(None, ["ديوان المظالم", "بنصه الكامل", f"القضية {ns[0]}" if ns else "", hfmt(d) if d else "", p["s"]]))
                docs.append((hsort(d) if d else (str(col["y"]) + "0000" if col["y"] else ""), [0, p["t"], sub, "", f"/bog/{BF.key(p['p'])}", 0], p["t"] + " " + " ".join(laws), "حكم قضائي سابقه ديوان المظالم " + p["b"] + " " + p["s"] + " " + body,
                             ns, ("@b", BF.key(p["p"]), body), mentioned(body), F("حكم ديوان المظالم", "ديوان المظالم", "", laws)))
                continue
            sub = " · ".join(filter(None, ["ديوان المظالم", col["name"], p["s"], f"رقم {p['no']}" if p["no"] else ""]))
            docs.append(((str(col["y"]) + "0000") if col["y"] else "", [0, p["t"], sub, "", "https://www.bog.gov.sa" + quote(p["p"]), 1], p["t"], " ".join(["حكم قضائي سابقه ديوان المظالم", "المحكمه", p["b"], p["s"], p["u"], p["t"]]),
                         [], None, None, F("حكم ديوان المظالم", "ديوان المظالم")))

    # مدونات اللجان الزكوية والضريبية والجمركية
    f = C / "gstc-codices.json"
    if f.exists():
        G = json.loads(f.read_text(encoding="utf-8"))
        own = {d["id"] for k, d in AD.everything() if k == "gstc" and AD.body_text(d)}
        for p in G["items"]:
            slug = AD.gstc_id(p)
            y = re.sub(r"\D", "", str(p.get("year") or ""))
            rec = [3, p["title"], f"مدونة {p.get('kind') or ''} · الأمانة العامة للجان الزكوية والضريبية والجمركية", "", "/docs/gstc/" + quote(slug) if slug in own else G["base"] + quote(p["file"]), 0 if slug in own else 1]
            docs.append(((str(int(y) - 579) + "0000") if y else "", rec, p["title"], "مدونه اللجان الزكويه الضريبيه الجمركيه " + p["title"] + " " + (p.get("kind") or ""), [], None, None, F("مدونة", "اللجان الزكوية والضريبية والجمركية")))

    # نصوص ملفات المدونات صفحةً صفحة (content/pdf-text/gstc، tools/pdf_text.py)
    f = C / "gstc-codices.json"
    if f.exists() and (C / "pdf-text" / "gstc").exists():
        G = json.loads(f.read_text(encoding="utf-8"))
        for p in G["items"]:
            pf = C / "pdf-text" / "gstc" / (Path(p["file"]).stem + ".json.gz")
            if not pf.exists():
                continue
            T = json.loads(gzip.decompress(pf.read_bytes()))
            y = re.sub(r"\D", "", str(p.get("year") or ""))
            hk = hashlib.md5(p["file"].encode()).hexdigest()[:10]
            for n, (txt, ok) in enumerate(zip(T["pages"], T["ok"]), 1):
                codes = sorted(set(CODE.findall(txt)))
                if not ok and not codes:
                    continue
                words = pdf_tokens(txt, root) if ok else set()
                if not words and not codes:
                    continue
                rec = [5, f"{p['title']} — صفحة {n}", (" · ".join(["رقم " + c for c in codes[:3]]) + " · " if codes else "") + "الأمانة العامة للجان الزكوية والضريبية والجمركية",
                       "", G["base"] + quote(p["file"]) + f"#page={n}", 1]
                docs.append((((str(int(y) - 579)) if y else "1440") + "0000", rec, p["title"] + " " + " ".join(codes), words, codes, (hk, n, txt) if ok else None, mentioned(txt), F("قرار لجنة (من مدونة)", "اللجان الزكوية والضريبية والجمركية")))

    # مدونة المبادئ المصرفية والتمويلية صفحةً صفحة (content/bfc-codex.json، tools/pdf_text.py bfc)
    f, pf = C / "bfc-codex.json", C / "pdf-text" / "bfc" / "codex.json.gz"
    if f.exists() and pf.exists():
        B = json.loads(f.read_text(encoding="utf-8"))
        url, iss = B["base"] + quote(B["file"]), B["issuer"]
        docs.append((B["year"] + "0000", [3, B["title"], "مدونة المبادئ · " + iss, "", "/bfc-codex/", 0], B["title"], "مدونه لجنه المنازعات المصرفيه التمويليه البنوك " + B["title"], [], None, None, F("مدونة", iss)))
        heads = sorted((x["page"], s["name"] + "، " + x["title"]) for s in B["sections"] for x in s["items"])
        hk = hashlib.md5(B["file"].encode()).hexdigest()[:10]
        T = json.loads(gzip.decompress(pf.read_bytes()))
        for n, txt in enumerate(T["pages"], 1):
            top = next((t for pg, t in reversed(heads) if pg <= n), None)
            if not top:
                continue  # التقديم والفهرس
            rec = [5, f"{B['title']} — صفحة {n}", f"{top} · {iss}", "", f"{url}#page={n}", 1]
            docs.append((B["year"] + "0000", rec, B["title"] + " " + top, pdf_tokens(txt, root), [], (hk, n, txt), mentioned(txt), F("مبدأ لجنة المنازعات المصرفية (من مدونة)", iss)))

    # مشاريع الأنظمة المطروحة لأخذ المرئيات
    f = C / "projects.json"
    if f.exists():
        for p in json.loads(f.read_text(encoding="utf-8"))["projects"]:
            rec = [4, p["name"], f"مشروع مطروح لأخذ المرئيات · {p.get('entity') or ''}" + (f" · ينتهي الاستطلاع {p['ends']}" if p.get("ends") else ""),
                   (p.get("aim") or "")[:200], "/law-projects/?q=" + quote(p["name"]), 0]
            docs.append((hsort(p.get("hijri")), rec, p["name"], "مشروع نظام لائحه استطلاع " + p["name"] + " " + (p.get("entity") or "") + " " + (p.get("aim") or ""), [], None, None, F("مشروع نظام", p.get("entity"))))
    return docs


# ---------- فهرس الفقرات /ds/w/: أين ترد الكلمة داخل المستند، ليُقدَّم ما تقاربت فيه كلمات البحث ----------
UNIT = 60  # كلمات الفقرة الواحدة (بلا أدوات الربط)
WSPLIT = 120_000  # جزء الكلمات الأكبر من هذا يُقسم بالحرف الثالث
# ألفاظ ربط لا تفيد في البحث داخل الفقرات (بعد التطبيع)
WSKIP = set("انه انها لم وحيث بان فان كما بما مما حيث معه وبما وذلك لما ولما وقد لدي ولم الا وبعد ولا وان دون فا وفي وقدره فقد وما اما وعليه وهو وهي ومن جاء تم تمت يتم ذي ذات فانه فانها بانه لان لانه لذا لذلك لهذه نبينا وصحبه وسلم وصلي اله تي اتي يلي يها زي فيما خلال ايضا سبق كذلك وكذلك او ام لن ليس لكن بل لو كلا وبناء فيه فيها هنا هناك نحن انا اني".split())
# حرف جر أو عطف متصل بالكلمة (برسائل، لتخفيض، ورفض): يُحذف إذا كان ما بعده أكثر ورودًا بثلاثة أمثال. وهذه مستثناة لأنها كلمات بذاتها
WKEEP = set("بلديه كميه بنيه بليه لولا والا وله ولي وليد فهد بدر فلان فرد فروع كلام لجان بحر بحري بحث بخار بشر بشري فنان فني فنيه لغه لغوي لقب لوحه لوحات فيلا فحص".split())


def canon_map(cnt):
    m = {}
    for w, k in cnt.items():
        if len(w) >= 4 and w[0] in "وفبل" and w not in WKEEP:
            r = w[1:]
            if cnt.get(r, 0) >= max(20, 3 * k):
                m[w] = r
    for w in m:  # ولتخفيض ← لتخفيض ← تخفيض
        r = m[w]
        while r in m:
            r = m[r]
        m[w] = r
    return m


_VL = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def vlq(ids):
    """فروق متتالية بلا فاصل: خمس خانات في كل محرف، وما زاد فمحرف بعده."""
    o, p = [], 0
    for i in ids:
        d = i - p
        p = i
        while d > 31:
            o.append(_VL[32 | (d & 31)])
            d >>= 5
        o.append(_VL[d])
    return "".join(o)


def families(root):
    f = root / "content" / "search-families.txt"
    out = []
    for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else ():
        ws = [] if l[:1] in "#!~" else list(dict.fromkeys(LS.tokens(l)))
        if len(ws) > 1:
            out.append(ws)
    return out


def not_forms(root):
    """أسطر تبدأ بـ!: لفظان متشابهان لا يجمعهما أصل (الشرط والشرطة)، ومثنى الثاني معه إن كان مؤنثه (الشرطتين)."""
    f = root / "content" / "search-families.txt"
    out = []
    for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        if l.startswith("!") and len(p := LS.tokens(l[1:])) > 1:
            out += [" ".join(p)] + ([f"{p[0]} {p[0]}{x}" for x in ("تين", "تان")] if p[1:] == [p[0] + "ه"] else [])
    return list(dict.fromkeys(out))


def fixed(root):
    """أسطر تبدأ بـ~: لفظ في تركيب ثابت لا يُراد به معناه (بناء على، الأمر الذي). {لفظ: (ما يليه، بوادئ ما يليه)}، والبادئة تنتهي بـ*."""
    f = root / "content" / "search-families.txt"
    out = {}
    for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else ():
        if l.startswith("~"):
            k, v = l[1:].split(":")
            v = LS.norm(v).split()
            out[LS.norm(k).strip()] = ([w for w in v if w[-1] != "*"], tuple(w[:-1] for w in v if w[-1] == "*"))
    return out


# نماذج وأدلة تُعرض مع الأحكام في تبويب واحد: تتأخر عنها ما لم يطلبها الباحث باسمها
LOW = {"نموذج", "دليل", "اشتراطات", "نشرة", "إرشادات"}


def is_low(d):
    return (d[7][0] if len(d) > 7 and d[7] else "") in LOW or (d[1][0] == 1 and re.match(r"(?:ال)?(?:نموذج|نماذج|دليل)\s", d[2] or "") is not None)


def wbuild(base, docs, toks, root):
    """/ds/w/<حرفان أو ثلاثة>.json: {كلمة: "فقرات"} أو {كلمة: ["فقرات"، "مستندات العنوان"]}؛ وmeta.json: عدد فقرات كل مستند، والأجزاء المقسومة، والمتروك، والأسر."""
    cnt = Counter()
    for t in toks:
        cnt.update(t)
    for w in [w for w in cnt if w[0] == "~"]:  # لا تتغير أصول الكلمات بالتراكيب الثابتة
        cnt[w[1:]] += cnt.pop(w)
    m = canon_map(cnt)
    ok = lambda w: w[0] != "~" and not w.isdigit() and w not in WSKIP and w not in LS.STOP
    post, tpost, u, starts = defaultdict(list), defaultdict(list), 0, []
    for i, (d, t) in enumerate(zip(docs, toks)):
        starts.append(u)
        for a in range(0, max(1, len(t)), UNIT if isinstance(t, list) else max(1, len(t))):
            for w in {m.get(w, w) for w in (t[a:a + UNIT] if isinstance(t, list) else t)}:
                post[w].append(u)
            u += 1
        for w in {m.get(w, w) for w in LS.tokens(d[2])}:
            tpost[w].append(i)
    sh = defaultdict(dict)
    for w in post.keys() | tpost.keys():
        p, t = post.get(w, ()), tpost.get(w, ())
        if ok(w) and (len(p) > 1 or t):  # ما ورد مرة واحدة يجده الفهرس الأول
            sh[w[:2]][w] = [vlq(p), vlq(t)] if t else vlq(p)
    dst = base / "w"
    dst.mkdir(parents=True, exist_ok=True)
    split, total = [], 0
    name = lambda k: "-".join(f"{ord(c):04x}" for c in k)
    for k, v in sorted(sh.items()):
        parts = {k: v}
        if sum(len(w) + (len(x) if isinstance(x, str) else len(x[0]) + len(x[1])) for w, x in v.items()) > WSPLIT:
            split.append(k)
            parts = defaultdict(dict)
            for w, x in v.items():
                parts[w[:3]][w] = x
        for q, x in parts.items():
            s = json.dumps(x, ensure_ascii=False, separators=(",", ":"))
            total += len(s)
            (dst / f"{name(q)}.json").write_text(s, encoding="utf-8")
    n = [b - a for a, b in zip(starts, starts[1:] + [u])]
    skip = sorted(WSKIP)
    (dst / "meta.json").write_text(json.dumps({"n": u, "c": "".join(vlq([x]) for x in n), "split": split, "skip": skip, "fam": families(root), "not": not_forms(root), "fix": fixed(root), "low": vlq([i for i, d in enumerate(docs) if is_low(d)])}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"فهرس الفقرات: {u:,} فقرة، {total / 1e6:.0f} م.ب")


def tokens_all(docs, fix=None):
    """كلمات كل المستندات على كل أنوية الجهاز: أطول خطوات بناء الفهرس. وصفحات الملفات مجموعات كلمات جاهزة. وما كان في تركيب ثابت (fixed) يُسبق بـ~."""
    if str(Path(__file__).parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).parent))
    import lawsearch  # باسمها في sys.modules لتصل إلى العمليات الأخرى
    txt = [d[3] for d in docs if not isinstance(d[3], set)]
    try:
        with Pool(os.cpu_count() or 1) as p:
            it = iter(p.map(partial(lawsearch.tokens, fix=fix), txt, chunksize=200))
    except OSError:
        it = map(partial(LS.tokens, fix=fix), txt)
    return [d[3] if isinstance(d[3], set) else next(it) for d in docs]


def build(root, out, madda=None, hukm=None):
    """madda: {(slug, رقم المادة): مسار صفحة المادة}"""
    docs = collect(Path(root), madda or {}, hukm)
    docs.sort(key=lambda d: d[0], reverse=True)
    base = Path(out) / "ds"
    (base / "i").mkdir(parents=True, exist_ok=True)
    (base / "r").mkdir(parents=True, exist_ok=True)
    post, tpost, nums, ment = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    cnt = [0] * len(TYPES)
    (base / "p").mkdir(parents=True, exist_ok=True)
    toks = tokens_all(docs, fixed(Path(root)))
    wbuild(base, docs, toks, Path(root))
    for i, d in enumerate(docs):
        _, rec, title, words, ns = d[:5]
        cnt[rec[0]] += 1
        if len(d) > 5 and d[5] and d[5][2].strip():
            hk, n, txt = d[5]
            n = str(n) if re.fullmatch(r"[A-Za-z0-9_-]+", str(n)) else hashlib.md5(str(n).encode()).hexdigest()[:12]
            if hk in ("@j", "@b"):  # نصه في أجزاء /hk/ أو /bk/، ويقدمه العامل cloudflare/worker.js
                hk = hk[1]
            else:
                (base / "p" / hk).mkdir(exist_ok=True)
                (base / "p" / hk / f"{n}.txt").write_text(txt, encoding="utf-8")
            while len(rec) < 7:
                rec.append(None)
            rec[7:] = [f"/ds/p/{hk}/{n}.txt"]
        tw = set(wtoks(title))
        for w in (words if isinstance(words, set) else {w for w in (x.lstrip("~") for x in toks[i]) if not w.isdigit() or (len(w) == 4 and w.startswith("14"))}) | tw:
            post[w].append(i)
        for w in tw:
            tpost[w].append(i)
        own = set()
        for n in ns:
            n = n.translate(DIGITS); own.update(re.findall(r"\d+", n))
            if not nums[n] or nums[n][-1] != i:
                nums[n].append(i)
        for n in (d[6] if len(d) > 6 and d[6] else ()):
            if n not in own:
                ment[n].append(i)

    def enc(ids):
        prev, o = 0, []
        for i in ids:
            o.append(b36(i - prev)); prev = i
        return ",".join(o)

    shards = defaultdict(dict)
    for w, ids in post.items():
        shards[LS.key(w)][w] = [enc(ids), enc(tpost[w])] if w in tpost else enc(ids)
    for k, m in shards.items():
        (base / "i" / f"{k}.json").write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for k in range(0, len(docs), CHUNK):
        (base / "r" / f"{k // CHUNK}.json").write_text(json.dumps([d[1][:7] + ([d[1][7]] if len(d[1]) > 7 and d[1][7] else []) for d in docs[k:k + CHUNK]], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (base / "n.json").write_text(json.dumps([[n, enc(ids)] for n, ids in nums.items()], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # بيانات التصفية: لكل مستند [النوع، السنة الهجرية، الجهة، المدينة، السريان(0 غير معروف،1 سارية،2 غير سارية)، [الأنظمة]]
    lists = {"s": [], "o": [], "c": [], "l": []}
    ix = {k: {} for k in lists}
    def gi(k, v):
        if v not in ix[k]:
            ix[k][v] = len(lists[k]); lists[k].append(v)
        return ix[k][v]
    fd = []
    for d in docs:
        f = d[7] if len(d) > 7 and d[7] else F("")
        y = int(d[0][:4]) if d[0][:4].isdigit() else 0
        fd.append([gi("s", f[0]), y, gi("o", f[1]), gi("c", f[2]), {"سارية": 1, "غير سارية": 2}.get(f[4], 0), [gi("l", x) for x in f[3]]])
    (base / "f.json").write_text(json.dumps(dict(lists, d=fd), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # الأرقام الواردة في النصوص: [[الرقم، "ترحيلات"], ...]
    (base / "m.json").write_text(json.dumps([[n, enc(ids)] for n, ids in ment.items()], separators=(",", ":")), encoding="utf-8")
    (base / "meta.json").write_text(json.dumps({"n": len(docs), "chunk": CHUNK, "types": TYPES, "count": cnt}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(docs), len(post), len(nums)


if __name__ == "__main__":
    import sys, time
    t = time.time()
    r = Path(__file__).resolve().parent.parent
    print(build(r, Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/dsout")), round(time.time() - t, 1), "s")
