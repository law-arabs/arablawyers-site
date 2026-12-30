"""الصيغة الموحدة (غير الرسمية) لمادة من نظام منقول من هيئة الخبراء.

تقرأ حواشي التعديل (amendAr) كما أوردتها الهيئة تحت المادة، وتقسمها أحداثًا، وتصنف كل حدث:
  full    : نص بديل كامل للمادة (عُدلت هذه المادة ... بالنص الآتي: "...")، أو جزؤها الخاص بها من تعديل جماعي لعدة مواد.
  repeal  : إلغاء المادة أو حذفها أو إلغاء الباب الذي هي فيه.
  partial : تعديل فقرة أو عبارة أو إضافة فقرة أو غير ذلك مما لا يُدمج آليًا.
البديل الكامل والإلغاء يُدمجان هنا بترتيب زمني صاعد يُتحقق منه بسنوات أدوات التعديل. وما عداهما (تعديل فقرة أو عبارة،
أو ترتيب مضطرب، أو نص متعذر الاستخراج) يُحال إلى partial_ops: بوصفة مراجعة من content/boe-amend-recipes.txt، وإلا بقواعده.
وما تعذر بعد ذلك لا يُدمج منه شيء، ويُعرض الأصل مع التعديلات كما هي وسبب عدم الدمج (why).
"""
import hashlib
import json
import re

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import partial_ops  # noqa: E402
from import_law import ordinal  # noqa: E402

TRIG = re.compile(r"^[-–\s]*(تم|صدر|عُ?دلت|عدّلت|أُ?ضيفت|اُضيفت|أُ?لغيت|اُلغيت|حُ?ذفت|إضافة|تعديل|إلغاء|الغاء|استبدال|حذف)\b")
QUOTES = "\"“”«»"
NUM_AR = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def events(amend):
    ev = []
    for ln in amend.split("\n"):
        if TRIG.match(ln) or not ev:
            ev.append([ln])
        else:
            ev[-1].append(ln)
    return ev


def year(head):
    """سنة أداة التعديل الهجرية من سطر الحدث (أول تاريخ فيه)."""
    h = head.translate(NUM_AR)
    m = re.search(r"\b(1[34]\d\d)\s*/\s*\d{1,2}\s*/\s*\d{1,2}\b", h) or re.search(r"\b\d{1,2}\s*/\s*\d{1,2}\s*/\s*(1[34]\d\d)\b", h)
    return int(m.group(1)) if m else None


def _body(lines):
    """النص البديل بعد «بالنص الآتي:» أو «كما يلي:»، بلا علامات التنصيص المحيطة."""
    head = lines[0]
    m = re.search(r"(?:بالنص|النص)\s+(?:الآتي|التالي|التالى|الآتى)\s*[:：]?|كما\s+(?:يلي|يلى)\s*[:：]?|على النحو الآتي\s*[:：]?", head)
    if not m:
        return None
    first = head[m.end():].strip()
    body = ([first] if first else []) + [x for x in lines[1:]]
    while body and not body[-1].strip():
        body.pop()
    if not body:
        return None
    txt = "\n".join(body).strip()
    if txt[0] in QUOTES:
        end = max(txt.rfind(q) for q in QUOTES)
        if end <= 0:
            return None
        tail = txt[end + 1:].strip(" .\n")
        if tail:  # كلام بعد إغلاق التنصيص (إحالة أو حاشية): لا يُعرف حده بيقين
            return None
        txt = txt[1:end].strip()
    if re.search(r"\.\.\.|…|\bإلخ\b", txt):
        return None  # نص مختصر في الحاشية («... إلخ»): ليس نصًا بديلًا كاملًا
    if any(re.match(r"^[\s" + QUOTES + r"]*(?:(?:\d+|[أ-ي])\s*[-–.)]\s*)?(تعديل|إضافة|اضافة|حذف|استبدال|إلغاء|الغاء|إحلال)\b", x) for x in txt.split("\n")):
        return None  # «على النحو الآتي: 1- تعديل الفقرة ...»: تعديلات جزئية مرقمة لا نص بديل
    if any(TRIG.match(x) and re.search(r"بموجب|وتاريخ", x) for x in txt.split("\n")[1:]):
        return None  # يبدو أن النص يمتد إلى حاشية تعديل أخرى: لا يُدمج
    return txt or None


def _strip_head(txt, n):
    """يحذف سطر «المادة ... :» أول النص إن كان لهذه المادة؛ ويرجع None إن كان لمادة أخرى."""
    first, _, rest = txt.partition("\n")
    m = re.match(r"^[\s" + QUOTES + r"]*(?:ال)?مادة\s+(.+?)\s*[:：]\s*(.*)$", first)
    if not m:
        return txt
    k = ordinal(m.group(1).strip(" ()"))
    if k != n:
        return None
    return (m.group(2) + ("\n" + rest if rest else "")).strip() or None


def _segment(lines, n):
    """من تعديل جماعي لعدة مواد: الجزء المعنون «المادة <n> :» حتى بداية المادة التالية."""
    txt = "\n".join(lines[1:])
    parts = re.split(r"(?m)^\s*[" + QUOTES + r"]?\s*(?=(?:ال)?مادة\s+[^:\n]{2,60}[:：])", txt)
    for p in parts:
        m = re.match(r"^(?:ال)?مادة\s+([^:\n]+?)\s*[:：]\s*(.*)$", p.strip(), re.S)
        if m and ordinal(m.group(1).strip(" ()")) == n:
            body = m.group(2).strip()
            body = body.strip().rstrip(".").strip()
            if body and body[0] in QUOTES:
                body = body[1:]
            if body and body[-1] in QUOTES:
                body = body[:-1]
            return body.strip() or None
    return None


PARA = re.compile(r"^\s*\(?\s*(\d+)\s*[-–)/.]")


def replace_para(text, k, new):
    """يستبدل الفقرة (k) كاملة بنصها الجديد، بشرط أن تكون فقرات المادة المرقمة 1..ن متسلسلة بلا تكرار."""
    lines = text.split("\n")
    nums = [(i, int(m.group(1))) for i, ln in enumerate(lines) for m in [PARA.match(ln)] if m]
    seq = [n for _, n in nums]
    if not seq or seq != list(range(1, len(seq) + 1)) or k > len(seq):
        return None
    start = nums[k - 1][0]
    end = nums[k][0] if k < len(seq) else len(lines)
    if k == len(seq) and any(re.match(r"^\s*[أ-ي]\s*[-–)]", x) is None and not PARA.match(x) for x in lines[start + 1:end]) and end - start > 1:
        return None  # الفقرة الأخيرة يليها كلام غير مرقم: لا يُعرف حدها بيقين
    if not PARA.match(new):
        new = PARA.match(lines[start]).group(0).strip() + " " + new  # بصيغة ترقيم الأصل («1.» أو «1-» أو «1)»)
    elif int(PARA.match(new).group(1)) != k:
        return None
    return "\n".join(lines[:start] + [new] + lines[end:])


def _instruction(head, b):
    """نص التعديل أمرٌ بتغيير جزء (إحلال عبارة، إضافة فقرة) أو يبدأ من فقرة لاحقة أو مكررة: ليس نصًا بديلًا للمادة كلها."""
    first = re.sub(r"^[-–\s\"“”«]+", "", b.strip())
    m = re.match(r"^\(?\s*(\d+)\s*[-–)/.(]|^\(?\s*(\d+)\s*\(?\s*مكرر", first)
    if m and int(m.group(1) or m.group(2)) != 1 or re.match(r"^.{0,14}مكرر", first):
        return True
    if re.match(r"(?:إحلال|بإحلال|حذف|بحذف|إضافة|بإضافة|استبدال|إلغاء|تعديل|يستبدل|تستبدل|تحذف|يحذف|تضاف|يضاف|إلى نهايتها)(?![ء-ي])", first):
        return True
    return bool(re.search(r"إضافة", head) and not re.search(r"(?:لتكون|لتصبح|ليكون|ليصبح)[^:]{0,40}النص", head))


def classify(lines, n):
    if re.match(r"^[-–\s]*صدر\b", lines[0]) and len(lines) > 1:
        # «صدر المرسوم ... بالموافقة على تعديلات بعض المواد» ثم «وعُدلت هذه المادة ...»: الحكم للسطر الثاني
        rest = [re.sub(r"^[-–\s]*و(?=\S)", "", lines[1])] + lines[2:]
        if any(TRIG.match(x) for x in rest[1:]):
            return "partial", None  # أكثر من تعديل داخل الحدث (صدر المادة ثم فقرة...): لا يُدمج
        return classify(rest, n)
    head = re.sub(r"^[-–\s]+", "", lines[0])
    if re.search(r"(إلغاء|الغاء|أُ?لغيت|اُلغيت|ألغيت|حُ?ذفت|حذف)\s+(هذه المادة|هذا الباب|الباب|هذا الفصل|الفصل)", head) or \
            re.match(r"^(أُ?لغيت|ألغيت|حُ?ذفت)\s+هذه المادة", head):
        return "repeal", None
    if re.search(r"تعديل أحكام المواد|تعديل المواد", head):
        seg = _segment(lines, n)
        return ("full", seg) if seg else ("partial", None)
    mpar = re.match(r"^(عُ?دلت|عدّلت|تم تعديل|تعديل)\s+الفقرة\s*(?:رقم\s*)?\(\s*(\d+)\s*\)\s+(من\s+)?(هذه المادة|المادة)?", head)
    if mpar and not re.search(r"الفقرة\s*(?:رقم\s*)?\(\s*\d+\s*\)\s*(و|،)|الفقرتين|الفقرات|الفرعية", head[:160]):
        b = _body(lines)
        if b and "\n" not in b.strip():
            return "para", (int(mpar.group(2)), b.strip())
    whole = re.match(r"^(عُ?دلت|عدّلت|تم تعديل|تعديل)\s+(هذه\s+)?المادة\b", head) and not re.search(r"الفقرة|البند|صدر|عجز|عبارة|كلمة|ترتيب", head[:120])
    whole = whole or re.search(r"لتكون المادة بالنص|لتصبح المادة بالنص|ليكون نص المادة", head)
    if whole:
        b = _body(lines)
        if b:
            b = _strip_head(b, n)
            if b and not _instruction(head, b):
                return "full", b
    return "partial", None


def _recipes():
    """وصفات content/boe-amend-recipes.txt: {(معرف النظام، رقم المادة، بصمة الحاشية): الأوامر}."""
    out = {}
    p = Path(__file__).resolve().parent.parent / "content/boe-amend-recipes.txt"
    for ln in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)/(\d+) @(\w+) (.+)$", ln)
        if m:
            out[int(m.group(1)), int(m.group(2)), m.group(3)] = m.group(4)
    return out


RECIPES = _recipes()


def _fp(note):
    return hashlib.md5(" ".join(note.split()).encode()).hexdigest()[:8]


def _partial(x, res, lid):
    """التعديل الجزئي (عبارة أو فقرة): بوصفة مراجعة، وإلا بقواعد partial_ops. ما تعذر يبقى unmerged ومعه سببه."""
    note = x["amendAr"]
    rec = RECIPES.get((lid, x.get("articleNumber"), _fp(note)))
    out = {}
    try:
        cur, n, info = partial_ops.recipe(res["cur"], note, rec, lid, out) if rec else partial_ops.apply(res["cur"], note)
    except partial_ops.Stop as e:
        return {**res, "why": str(e).split(":")[0]}
    if not n:
        return {**res, "state": "info"}  # حاشية لا تغيّر نص المادة (تفسير، أو مادة مستقلة مضافة، أو إعادة ترتيب)
    if not cur:
        return {**res, "state": "repealed", "cur": "", "gone": out.get("gone")}
    return {**res, "state": "merged", "cur": cur, "info": info, "src": out.get("src"), "via": out.get("via"), "heir": out.get("heir")}


def _parts():
    """الأبواب الملغاة بنظام لاحق (content/repealed-parts.json): {(معرف النظام، رقم المادة): (نص الإلغاء كما في مادته، النظام الملغي، مادته)}."""
    root = Path(__file__).resolve().parent.parent / "content"
    names = {x["id"]: (x.get("titleAr") or "").replace("_", " ") for x in json.loads((root / "laws-index.json").read_text(encoding="utf-8"))}
    out = {}
    for p in json.loads((root / "repealed-parts.json").read_text(encoding="utf-8"))["parts"]:
        if p["by"] not in names:  # سُحب نص النظام الملغي (tools/withdraw.py)
            continue
        arts = json.loads((root / f"laws/{p['by']}.json").read_text(encoding="utf-8"))["getArticles"]
        txt = next(a["contentAr"] for a in arts if str(a["articleNumber"]) == str(p["art"]))
        for n in range(p["from"], p["to"] + 1):
            out[p["law"], n] = (f'- أُلغي الباب الذي منه هذه المادة، بالمادة ({p["art"]}) من {names[p["by"]]}: "{txt.strip()}"', p["by"], p["art"])
    return out


PARTS = _parts()


def part_repeal(lid, x):
    """نص إلغاء الباب الذي منه المادة ومصدره، أو None."""
    n = str(x.get("articleNumber"))
    return PARTS.get((int(lid), int(n))) if n.isdigit() and str(lid or "").isdigit() else None


def notes_of(x):
    """حواشي التعديل على المادة: ما أوردته هيئة الخبراء (amendAr)، ثم ما صدر بعدها ولم تورده (amendLater، tools/uqn_amend.py)."""
    return "\n".join(filter(None, [x.get("amendAr"), x.get("amendLater")]))


def _later(x, r, lid):
    """يدمج amendLater فوق ناتج حواشي الهيئة. ما تعذر دمجه يبقى النص السابق ومعه pend: التعديل الظاهر غير المدموج."""
    note = x["amendLater"]
    evs = [(ls[0], "\n".join(ls), "later") for ls in events(note)]
    if r["state"] in ("unmerged", "repealed"):
        return {**r, "events": r["events"] + evs, "pend": note}
    y = {**x, "contentAr": r["cur"], "amendAr": note}
    if (lid, x.get("articleNumber"), _fp(note)) in RECIPES:
        s = _partial(y, {"state": "unmerged", "cur": r["cur"], "events": evs}, lid)
    else:
        s = _consolidate(y, lid)
    if s["state"] == "unmerged":
        return {**(r if r["state"] == "merged" else {**s, "cur": x.get("contentAr") or ""}), "events": r["events"] + evs, "why": s.get("why", ""), "pend": note}
    out = {**r, **s, "events": r["events"] + evs, "later": True}
    for k in ("src", "via"):
        out[k] = [*(r.get(k) or []), *(s.get(k) or [])]
    if s["state"] == "info":
        out.update(state="info" if r["state"] == "orig" else r["state"], cur=r["cur"])
    return out


def consolidate(x, lid=None):
    r = _consolidate(x, lid)
    if x.get("amendLater"):
        r = _later(x, r, lid)
    note = part_repeal(lid, x)
    return {"state": "repealed", "cur": "", "events": r["events"] + [(note[0], note[0], "repeal")], "by": note[1:]} if note else r


_KIND = r"(?:ال)?(?:مرسوم|أمر|امر) (?:ال)?(?:ملكي|سامي)|قرار(?: [ء-ي]+){0,8}?"
TOOL = re.compile(r"(?:(?:بموجب|بمقتضى|صدر|وفق[ًا]*|بناء[ً]? على)\s+|(?<!الصادر )(?<!الصادرة )(?<![ء-ي])ب)(" + _KIND + r")\s*(?:(?:ذي )?(?:ال)?رقم\s*[:：]?\s*\(?|\()\s*([^()،؛:\n]{1,22}?)\s*\)?\s*(?:و|في |ب)?\s*(?:ال)?(?:تاريخ|بتاريخ)\s*[:：]?\s*\(?\s*(\d{1,4}\s*/\s*\d{1,2}\s*/\s*\d{1,4})\s*(هـ|م(?![ء-ي]))?")
PUB = re.compile(r"بموجب (قرار(?: [ء-ي]+){0,10}?) (المنشور في أم القرى)(?: بتاريخ (\d{4})/(\d\d?)/(\d\d?)م)?")
VIA = re.compile(r"بالمادة \((\d+)\) من (نظام(?: [ء-ي]+){1,6}?)(?=[:،.\"]|$)")


def _tool(ev):
    """أداة التعديل وتاريخها من سطر الحاشية نفسه: «المرسوم الملكي رقم (م/93) وتاريخ 1441/8/15هـ». فراغ إذا لم تُقرأ، فلا تُكمل من عندنا."""
    h = re.sub("[\u064B-\u0652]", "", ev[0].translate(NUM_AR)).replace("ملكى", "ملكي")
    h = re.split(r"[\"“”«]", h)[0] if ev[2] == "repeal" else re.sub(r"[\"“”«][^\"“”»]*(?:[\"“”»]|$)", " ", h)
    v = VIA.search(h)
    if v:
        return f"المادة ({v[1]}) من {v[2]}"
    m = TOOL.search(h)
    if m:
        k = m[1] if m[1].startswith(("ال", "قرار")) else re.sub(r"(^| )", r"\1ال", m[1])
        y = [p.strip() for p in m[3].split("/")]
        d = "/".join(y if len(y[0]) == 4 else y[::-1])
        return f"{k} رقم ({re.sub(r' */ *', '/', m[2].strip())}) وتاريخ {d}" + (m[4] or ("هـ" if re.match("1[34]", d) else "م"))
    m = PUB.search(h)
    return f"{m[1]} {m[2]}" + (f" بتاريخ {m[3]}/{m[4]}/{m[5]}م" if m[3] else "") if m else ""


def status(cs):
    """(الرمز، الجملة) لحالة المادة تُعرض فوق نصها: x ملغاة، p معدلة أو مضافة. وفراغ لما لم يتغير."""
    if cs["state"] not in ("merged", "repealed", "unmerged"):
        return ("", "")
    if cs.get("gone"):
        return ("p", cs["gone"])
    evs = cs.get("events") or [("", "", "")]
    if cs["state"] == "repealed":
        t = _tool(next((e for e in reversed(evs) if e[2] == "repeal"), evs[-1]))
        return ("x", "أُلغيت هذه المادة" + (f" بموجب {t}" if t else "، وأداة الإلغاء في حاشيتها"))
    t = _tool(evs[-1])
    if all(e[2] == "add" for e in evs):
        return ("p", "أُضيفت هذه المادة" + (f" بموجب {t}" if t else " بعد صدور النظام"))
    p = next(filter(None, map(_tool, reversed(evs[:-1]))), "")
    return ("p", "عُدّلت هذه المادة" + (f"، وآخر تعديل عليها بموجب {t}" if t else f"، ومن أدوات تعديلها {p}" if p else ""))


def _consolidate(x, lid=None):
    """يرجع dict: state (orig|merged|repealed|unmerged|info)، وcur (النص الساري)، وevents [(سطر الأداة، النص كاملًا، النوع)]."""
    amend = x.get("amendAr") or ""
    n = x.get("articleNumber")
    content = x.get("contentAr") or ""
    if not amend.strip() and re.match(r"^[-–\s]*(أُ?ضيفت|اُضيفت|أضيفت|إضافة مادة|تم إضافة)", content):
        # مادة مضافة لاحقًا نصها في الهيئة حاشية الإضافة نفسها: يُستخرج النص المضاف
        lines = re.sub(r"\n[-–\s]*و[أا]ُ?ضيفت هذه المادة[^\n]*$", "", content.strip()).split("\n")  # ذكر الأداة بعد النص المضاف
        b = _body(lines)
        if b:
            return {"state": "merged", "cur": b, "events": [(lines[0], content, "add")]}
        return {"state": "orig", "cur": content, "events": []}
    if not amend.strip():
        return {"state": "orig", "cur": x.get("contentAr") or "", "events": []}
    evs, state, cur, last_y, ok = [], "orig", x.get("contentAr") or "", 0, True
    for lines in events(amend):
        kind, body = classify(lines, n)
        y = year(lines[0])
        if y is not None:
            if y < last_y:
                ok = False
            last_y = max(last_y, y)
        evs.append((lines[0], "\n".join(lines), kind))
        if kind == "para":
            k, txt = body
            nxt = replace_para(cur, k, txt) if state != "repealed" else None
            if nxt is None:
                state = "unmerged"
            else:
                cur, state = nxt, ("merged" if state in ("orig", "merged") else state)
            evs[-1] = (evs[-1][0], evs[-1][1], "para")
        elif kind == "full":
            cur, state = body, "merged"
        elif kind == "repeal":
            cur, state = "", "repealed"
        else:
            state = "unmerged"
    if not ok:
        state = "unmerged"
    if state == "unmerged":
        cur = x.get("contentAr") or ""
        return _partial(x, {"state": state, "cur": cur, "events": evs}, lid)
    return {"state": state, "cur": cur, "events": evs}
