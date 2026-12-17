#!/usr/bin/env python3
"""ينقل أنظمة ولوائح من قاعدة «الأنظمة واللوائح» في المركز الوطني للوثائق والمحفوظات (ncar.gov.sa) إلى مكتبة الأنظمة.

الموقع لا يُفتح من بيئة التشغيل، فتُجمع الوثائق من متصفح المالك (الطريقة في AGENTS.md) في ملف JSON:
  [{i, t, n, dt, tool, org, cat, valid, uq, uqd, upd: [[عنوان، رقم، تاريخ، أداة]], rel, sum, L: [أسطر النص], url}]
ثم:
  python3 tools/import_ncar.py docs.json            تجربة (لا يكتب شيئًا) وتقرير بما يُقبل وما يُرفض وسببه
  python3 tools/import_ncar.py docs.json --write    نقل ما يُقبل

النص يُنقل حرفيًا من حقل المحتوى الرسمي (content_ar) بأداة التحليل نفسها التي تنقل من أم القرى (import_law.parse)،
ويُرفض كل ما لا تتسلسل مواده 1، 2، 3... أو فيه مادة فارغة، أو مواده أقل من 3. المعرّفات 7200001 فما بعد.
"""
import difflib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_law as IL

ROOT = Path(__file__).resolve().parent.parent
INDEX, LAWS = ROOT / "content/laws-index.json", ROOT / "content/laws"
BASE = "https://ncar.gov.sa/document-details/"
START = 7200001
AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def clean_title(t):
    return re.sub(r"\s+", " ", t).strip()


def _num(ln):
    x = re.sub(r"^(المادة|مادة)\s*\(\s*([^()]{1,40}?)\s*\)", r"المادة \2", ln)
    m = IL.ART.match(x)
    if not m:
        return None
    w = m.group(1).split()
    return next((IL.ordinal(" ".join(w[:j])) for j in (4, 3, 2, 1) if IL.ordinal(" ".join(w[:j]))), None)


def body_lines(d):
    """يبدأ النص من أول «المادة الأولى» تليها «المادة الثانية» (ما قبلها أداة الإصدار وقرار مجلس الوزراء)."""
    L = d["L"]
    c = [(k, n) for k, n in ((k, _num(ln)) for k, ln in enumerate(L)) if n]
    starts = [k for (k, n), (k2, n2) in zip(c, c[1:]) if n == 1 and n2 == 2]
    return L[starts[0]:] if starts else L


def convert(d, lid):
    title = clean_title(d["t"])
    secs, chaps, arts = IL.parse(body_lines(d))
    err = IL.validate(arts)
    if err:
        return None, err
    dt = (d.get("uqd") or d.get("dt") or "").translate(AR)
    meta, data = IL.build_law(lid, title, (dt.replace("/", "-"), ""), secs, chaps, arts, BASE + d["url"])
    tool = (d.get("tool") or "").split("|")[0]
    dec = f"{tool} رقم ({d['n']}) وتاريخ {d['dt'].translate(AR)}هـ" if d.get("n") and d.get("dt") else ""
    meta.update({
        "importedFrom": "ncar",
        "descriptionAr": f"نص {title} كما ينشره المركز الوطني للوثائق والمحفوظات" + (f"، الصادر ب{dec}" if dec else "") + f"، مرتبًا بالمواد ({len(arts)} مادة).",
        "uqnDate": (f"أم القرى، العدد {d['uq']} بتاريخ {d['uqd'].translate(AR)}هـ" if d.get("uq") else ""),
        "boeDecree": dec or None,
        "ncarOrg": d.get("org") or None,
    })
    upd = [u for u in d.get("upd") or [] if u and u[0]]
    if upd:
        names = "؛ ".join(f"{u[0]}" + (f" ({u[3]} رقم {u[1]} وتاريخ {str(u[2]).translate(AR)}هـ)" if u[1] else "") for u in upd[:12])
        meta["textStatus"] = {"text": f"النص المعروض هو نص الإصدار، وصدرت بعده تعديلات لا يتضمنها ({len(upd)}): {names}" + ("…" if len(upd) > 12 else "") + ". فلا يُستند إلى مادة معدلة قبل الرجوع إليها.",
                              "url": BASE + d["url"], "urlTitle": "صفحة الوثيقة ووثائق تعديلها"}
    return (meta, data), None


def norm(s):
    s = re.sub(r"[\u064b-\u0652\u0640]", "", s.replace("_", " "))
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        s = s.replace(a, b)
    s = re.sub(r"\s*(لعام\s*)?\d{4}\s*(هـ|ه)?\s*$", "", s)
    s = re.sub(r"\bالمعدله\b|\bالمحدثه\b", "", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def dup(t, lib):
    """الوثيقة موجودة في المكتبة باسم مقارب (اختلاف «لعام…» أو «المعدلة» أو لفظ يسير)."""
    n = norm(t)
    return any(difflib.SequenceMatcher(None, n, l).ratio() >= 0.93 for l in lib)


def main():
    docs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    write = "--write" in sys.argv
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    have = {L.get("sourceUrl") for L in idx}
    titles = {re.sub(r"\s+", " ", L["titleAr"].replace("_", " ")).strip() for L in idx}
    lib = [norm(L["titleAr"]) for L in idx]
    nid = max([L["id"] for L in idx if START <= L["id"] < START + 99999] + [START - 1]) + 1
    ok, bad = [], []
    for d in sorted(docs, key=lambda d: d["i"]):
        if d.get("valid") != "سارية":
            bad.append((d["t"], "غير سارية")); continue
        if BASE + d["url"] in have or clean_title(d["t"]) in titles or dup(d["t"], lib):
            continue
        res, err = convert(d, nid)
        if err:
            bad.append((d["t"], err)); continue
        meta, data = res
        ok.append((meta["titleAr"], len(data["getArticles"])))
        if write:
            (LAWS / f"{nid}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            idx.append(meta); titles.add(clean_title(d["t"]))
        nid += 1
    if write:
        INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    print("مقبول", len(ok), "مرفوض", len(bad))
    for t, n in ok:
        print("  +", n, t)
    for t, e in bad:
        print("  -", t[:90], "|", e)


if __name__ == "__main__":
    main()
