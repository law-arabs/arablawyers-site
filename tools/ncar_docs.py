#!/usr/bin/env python3
"""وثائق المركز الوطني للوثائق والمحفوظات: من بيانات الموقع إلى manifest لأداة agency_docs.py.

python3 tools/ncar_docs.py DATA.json LIST.json OUT.json [--ocr DIR] [--files DIR] [--word FILE]
DATA: {"DT": {"d12": تفاصيل الوثيقة}, "TI": [[معرّفات الوثائق], [معرّفات المعاهدات]]}، وLIST: قائمتا الموقع.
تُعرض بيانات المركز وملخصه، ونص الملف إن سلم أو شرائط صفحاته (agency_docs.strips). والقراءة الضوئية للبحث وحده.
"""
import argparse
import json
import re
from pathlib import Path

from lxml import html

SITE = "https://ncar.gov.sa"
SKIP = {"d129", "d469", "d2389", "d2421", "d2796", "d6341"}  # منشورة في الموقع من جهاتها
KIND = {"الأوامر والتعليمات": "أوامر وتعليمات", "اللوائح": "لائحة", "التنظيمات الإدارية": "تنظيم إداري", "التنظيمات": "تنظيم", "الأنظمة": "نظام",
        "تعديلات على اللوائح والتنظيمات": "تعديل لائحة أو تنظيم", "تعديلات على الأنظمة": "تعديل نظام", "تعديلات الأنظمة": "تعديل نظام",
        "الجداول والأدلة والنماذج الموحدة": "دليل أو جدول أو نموذج", "البرامج والمبادرات": "برنامج أو مبادرة", "السياسات والخطط الاستراتيجية": "سياسة أو استراتيجية",
        "الأنظمة الاسترشادية": "نظام استرشادي", "عقود الامتياز": "عقد امتياز"}
ORDER = ["تعديل نظام", "تعديل لائحة أو تنظيم", "نظام", "نظام استرشادي", "لائحة", "عقد امتياز", "سياسة أو استراتيجية", "برنامج أو مبادرة", "دليل أو جدول أو نموذج", "تنظيم", "تنظيم إداري", "أوامر وتعليمات"]
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
sp = lambda s: re.sub(r"[\s\u200b\u200e\u200f\ufeff]+", " ", s or "").strip()
name = lambda x: sp(x.get("name_ar")) if isinstance(x, dict) else sp(x) if isinstance(x, str) else ""


def day(s):
    """١٤٤٨/٠٧/١٢ → 1448-07-12، ولا يُقبل غير تاريخ هجري كامل."""
    m = re.fullmatch(r"(1[34]\d\d)/(\d\d)/(\d\d)", (s or "").translate(DIGITS).strip())
    return "-".join(m.groups()) if m else ""


def paras(h):
    """نص المركز الإلكتروني فقراتٍ وصفوفَ جداول."""
    out = []

    def walk(e):
        for c in e:
            if not isinstance(c.tag, str) or c.tag in ("style", "script"):
                continue
            if c.tag == "table":
                for tr in c.iter("tr"):
                    cells = [sp(td.text_content()).replace("|", "/") for td in tr if td.tag in ("td", "th")]
                    if any(cells):
                        out.append("|" + "|".join(cells))
            elif any(x.tag in ("p", "div", "table", "li", "h1", "h2", "h3") for x in c.iterdescendants()):
                walk(c)
            else:
                for b in c.iter("br"):
                    b.tail = "\n" + (b.tail or "")
                out.extend(filter(None, (sp(x) for x in c.text_content().split("\n"))))
    h = re.sub(r"[\r\n]+", " ", h)  # سطر المصدر ليس سطرًا في العرض؛ الفاصل <br> والفقرات
    walk(html.fromstring(f"<div>{h}</div>"))
    return out


def word(h):
    """نص نسخة الوورد إن كانت عربية وافية، بلا علامات الاتجاه."""
    if not h:
        return []
    h = re.sub(r"(?s)<head>.*?</head>|<(/?)[a-z]+:", lambda m: "" if m[1] is None else "<" + m[1], h)
    out = paras(re.sub(r"&?#x20[0-2][0-9a-f];?|[\u200b-\u200f\u202a-\u202e]", "", h))
    t = " ".join(out)
    return out if len(re.findall("[\u0621-\u064a]", t)) > max(200, 2 * len(re.findall("[A-Za-z]", t))) else []


def main():
    ap = argparse.ArgumentParser()
    for a in ("data", "list", "out"):
        ap.add_argument(a)
    ap.add_argument("--ocr")
    ap.add_argument("--files", help="ملفات الوثائق: d12.pdf أو صور صفحاتها d12-1.webp")
    ap.add_argument("--word", help="نسخ الوورد التي ينشرها المركز محوّلة: {d12: html}؛ العربي منها نص الوثيقة، والإنجليزي ترجمة لا تُعرض")
    a = ap.parse_args()
    W = json.loads(Path(a.word).read_text(encoding="utf-8")) if a.word else {}
    D, L = json.loads(Path(a.data).read_text(encoding="utf-8")), json.loads(Path(a.list).read_text(encoding="utf-8"))
    pages, pdf, shots = {}, {}, {}
    for f in Path(a.files).iterdir() if a.files else []:
        if f.suffix == ".pdf":
            import pymupdf
            try:
                pages[f.stem] = len(pymupdf.open(f))
                pdf[f.stem] = str(f)
            except Exception:  # ملف تالف في المصدر: يبقى رابطه
                pass
        elif f.suffix == ".webp":
            shots.setdefault(f.stem.split("-")[0], []).append(str(f))
    for k, fs in shots.items():
        fs.sort(key=lambda p: int(re.search(r"-(\d+)\.webp", p)[1]))
        pages[k] = len(fs)
    out, seen = [], set()
    for k, v in D["DT"].items():
        if k in SKIP:
            continue
        treaty, i = k[0] == "t", int(k[1:])
        t, no, date, types, valid, _ = L[k[0]][i]
        v = v if isinstance(v, dict) else {}
        t, no, h = sp(v.get("title_ar") or t), sp(v.get("number") or no).translate(DIGITS), day(v.get("approve_date") or date)
        if not t or (t, no, h) in seen:
            continue
        seen.add((t, no, h))
        cats = v.get("documentCategory") or []
        cats = {KIND.get(name(c), name(c)) for c in (cats if isinstance(cats, list) else [cats])}
        kind = (name(v.get("formalName")) if treaty else next((x for x in ORDER if x in cats), "")) or ("اتفاقية" if treaty else "وثيقة رسمية")
        kind = {"مذكرة": "مذكرة تفاهم أو تعاون", "أخرى": "اتفاقية"}.get(kind, kind) if treaty else kind
        url = f"{SITE}/{'treaty' if treaty else 'document'}-details/{D['TI'][treaty][i]}"
        by = "، ".join(dict.fromkeys(filter(None, (name(x) for x in v.get("Approves") or [])))) or "، ".join(types or [])
        uq = v.get("omAlQourah_version") or {}
        g = str(uq.get("publish_date") or "")[:10]
        if len(set(no)) == 1 and no[0] in "0-.":
            no = ""
        text = paras(v.get("content_ar") or "")
        if sum(map(len, text)) < 80:
            text = word(W.get(k, ""))
        rel = []
        for r in v.get("documentRelation") or []:
            x = [sp(r.get("title_ar")), sp(r.get("number")).translate(DIGITS), sp((r.get("marker") or {}).get("title_ar"))]
            if x[0] and x[0] != t and x not in rel:
                rel.append(x)
        f = {"name": t, "url": url}
        if text:
            f["text"] = text
        else:
            f["link"] = pages.get(k, 0)
            f.update({"path": pdf[k]} if k in pdf else {"shots": shots[k]} if k in shots else {})
        if a.ocr and pages.get(k):
            o = [Path(a.ocr) / f"nc_{k}-{p}.txt" for p in range(1, pages[k] + 1)]
            f["ocr"] = [sp(p.read_text(encoding="utf-8", errors="ignore")) for p in o if p.exists()]
        P = v.get("AgreementPartners") or {}
        out.append({"id": f"ncar-{k}", "t": t, "kind": kind, "no": no, "h": h, "st": sp(v.get("is_valid") or valid), "by": by,
                    "iss": name(v.get("releaseOrgnization")), "with": "، ".join(filter(None, (name(P.get(x)) for x in ("firstPartner", "secondPartner")))) if isinstance(P, dict) else "",
                    "uq": [str(uq["version"]), g] if uq.get("version") and re.fullmatch(r"\d{4}-\d\d-\d\d", g) else "",
                    "sec": ["الاتفاقيات والمعاهدات"] if treaty else [], "page": url, "about": sp(v.get("summery_ar")), "rel": rel[:40],
                    "src": "النص والملخص والبيانات كما نشرها المركز." if text else "البيانات والملخص كما نشرها المركز، وإن ظهر النص فهو مستخرج آليًا من ملف الوثيقة.", "files": [f]})
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(len(out), "وثيقة،", sum("text" in d["files"][0] for d in out), "بنصها،", sum(not d["h"] for d in out), "بلا تاريخ")


if __name__ == "__main__":
    main()
