#!/usr/bin/env python3
"""رصد ما فات أنظمة المكتبة من تعديل: بنود التعديل في الأوامر المنشورة على وثيقة في المكتبة، ولا أثر لها في نصها ولا حواشيها.

  python3 tools/missed_amendments.py [--since 2026-10-01]   (الأصل: ما نُشر في آخر 120 يومًا، و--since 1900-01-01 للكل)
الهيئة تتأخر في إثبات التعديل وقد تتركه في بعض المواد، فلا يُفترض اكتمال حواشيها. كل سطر هنا مرشح للمراجعة لا حكم:
يُقرأ القرار ثم يضاف إلى content/uqn-amendments.json (tools/uqn_amend.py)، أو يُترك إن كان أقدم من نص الهيئة أو متجاوزًا.
ثم يسرد كل قرار عنوانه تعديل أو إضافة أو حذف ولم يُقيَّد في القائمة ولم تُعرف وثيقته آليًا (اسمها في المكتبة مختلف، أو صياغة لا تُقسم بنودًا،
أو قرار وزاري). ما رُوجع ولا يلزمه دمج يُكتب سببه في content/amend-reviewed.json {رقم القرار: السبب} فلا يظهر مرة أخرى.
"""
import datetime
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from legal_links import AMEND_T, Links, clean, norm, pub_date  # noqa: E402
from uqn_amend import items, note, source  # noqa: E402

DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def bare(s):
    """الحروف والأرقام وحدها، موحدة الهمزة والتاء، للمقارنة."""
    s = re.sub("[\u064b-\u0652ـ]", "", s or "").translate(DIG)
    return re.sub(r"[^ء-ي0-9]", "", re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه"))


def tool(d):
    y = re.search(r"1[34]\d\d", f"{d.get('docDate') or ''} {d.get('hijri') or ''}".translate(DIG))
    return re.sub(r"\s", "", str(d.get("number") or "")).translate(DIG), y[0] if y else ""


REF = re.compile(r"رقم\s*\(?\s*((?:[مأا]\s*/\s*)?\d+)\s*\)?\s*و?\s*ب?تاريخ\s*([\d\s/]{8,16})")


def refs(t):
    """كل أداة ذُكرت برقمها وتاريخها: (الرقم، السنة)، بترتيب ورودها. أوسع من cites فلا يفوتها تاريخ مكتوب 1439/3/3."""
    return [(re.sub(r"\s", "", m[1]).replace("ا", "أ"), y[0]) for m in REF.finditer(t.translate(DIG)) if (y := re.search(r"1[34]\d\d", m[2]))]


def named(num, year, t):
    """هل ذُكرت الأداة برقمها وسنتها في الحاشية؟"""
    t = re.sub(r"\s", "", t.translate(DIG))
    return bool(num and year and year in t and re.search(rf"(?<![\d/]){re.escape(num)}(?!\d)", t))


def missed(L, since):
    done = {(a["law"], u) for a in json.loads((ROOT / "content/uqn-amendments.json").read_text(encoding="utf-8")) for u in (a["src"], *a.get("with", ()))}
    names = {i: f" {norm(x['titleAr'])} " for i, x in L.laws.items() if L.st.get(i, {}).get("k") not in ("repealed", "same", "ncar")}
    born = {i: pub_date(x).isoformat() for i, x in L.laws.items() if x.get("importedFrom") != "boe" and pub_date(x)}  # ما قبل نشرها داخل في نصها
    own = defaultdict(set)  # أداة الإصدار -> النظام
    for i in names:
        for k in refs(clean(L.laws[i].get("boeDecree")))[:1]:
            own[k].add(i)
    anon = {i for i in names if not any(i in v for v in own.values())}  # لا أداة مقروءة في بياناته: يُعرف باسمه
    cab = defaultdict(list)  # المرسوم -> القرار الذي سبقه بالتعديل نفسه
    for u, vs in L.decreed.items():
        for v in vs:
            cab[v].append(u)
    for u, d in L.orders.items():
        if (d.get("greg") or "") < since or d["type"] in ("قرار وزاري", "قرار إداري"):
            continue
        t = source(u)
        op = list(re.finditer(r"رسمنا بما هو آت|أمرنا بما هو آت|يقرر(?: ما ي(?:لي|أتي))?", t))
        t = t[op[-1].end():] if op else t  # المنطوق وحده، فالديباجة تذكر أنظمة لا يعدلها القرار
        title = f" {norm(d['title'])} "
        by_title = {i for i, n in names.items() if len(n.split()) >= 2 and n in title} if AMEND_T.match(title.strip()) else set()
        for it in items(t):
            q = re.search(r'[«"“:]', it)
            head = t[:t.find(it[:60]) + (q.start() if q else min(len(it), 400))]
            last = [own.get(k) for k in refs(head)]  # آخر نظام ذُكر بأداته قبل البند
            hit = (last[-1] or ()) if last else by_title
            if not hit:
                near = f" {norm(head[-260:])} "
                hit = {i for i in anon if len(names[i].split()) >= 3 and names[i] in near}
            if len(hit) > 1:  # مرسوم واحد أصدر نظامين (القضاء وديوان المظالم): الأقرب بالاسم
                hit = {i for i in hit if names[i] in f" {norm(head)} "} or hit
            for i in hit:
                if d["greg"] <= born.get(i, "") or (i, u) in done or any((i, v) in done for v in (*L.decreed.get(u, ()), *cab.get(u, ()))):
                    continue
                r = note(it, "")
                arts = [a for a in L.arts[i] if r and a.get("articleNumber") == r[0]] or L.arts[i]
                old = " ".join(clean(a.get(k)) for a in arts for k in ("amendAr", "amendLater", "contentAr"))
                quotes = re.findall(r'[«"“]([^«»"“”]{8,})[»"”]', it)
                if named(*tool(d), old) or any(named(*tool(L.orders[v]), old) for v in L.decreed.get(u, ())) or (quotes and all(bare(x) in bare(old) for x in quotes)):
                    continue
                yield i, u, r[0] if r else None, it


def main():
    a = sys.argv
    since = a[a.index("--since") + 1] if "--since" in a else (datetime.date.today() - datetime.timedelta(days=120)).isoformat()
    L = Links(ROOT)
    f = ROOT / "content/amend-reviewed.json"
    seen = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    out = sorted({r for r in missed(L, since) if r[1] not in seen}, key=lambda r: (r[0], r[1], r[2] or 0))
    for i, u, n, it in out:
        d = L.orders[u]
        print(f"{i} {L.laws[i]['titleAr'][:45]} | {u} {d['type']} {d.get('number') or ''} {d['greg']} | م {n or '؟'} | {re.sub(chr(92) + 's+', ' ', it)[:110]}")
    print(f"{len(out)} بندًا للمراجعة منذ {since}")
    listed = {u for a in json.loads((ROOT / "content/uqn-amendments.json").read_text(encoding="utf-8")) for u in (a["src"], *a.get("with", ()))}
    listed |= {v for u in listed for v in L.decreed.get(u, ())} | {u for u, vs in L.decreed.items() if listed & set(vs)} | {r[1] for r in out} | set(seen)
    rest = sorted((d["greg"], u) for u, d in L.orders.items() if (d.get("greg") or "") >= since and u not in listed and AMEND_T.match(norm(d["title"])))
    for g, u in rest:
        print(f"{u} {L.orders[u]['type']} {g} | {L.orders[u]['title'][:140]}")
    print(f"{len(rest)} قرارًا بعنوان تعديل لم يُقيَّد ولم يُراجع")


if __name__ == "__main__":
    main()
