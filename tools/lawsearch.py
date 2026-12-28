"""فهرس البحث في نصوص الأنظمة (أسماءً ومواد) لموقع ثابت.

يُستدعى من build.py: build(laws, out_dir).
المخرجات في <out>/ls/:
  meta.json      الأنظمة [slug, title, kind, startId, count, حالة السريان إن تُحقق منها (legal_links.Links.meta)] وعلامات المواد (مرساة كل مادة) وعدد المستندات
  i/<key>.json   فهارس مقسّمة بأول حرفين من الكلمة بعد التطبيع: {كلمة: "ترحيلات base36 مفصولة بفاصلة"}
  k.json         مصطلحات الممارسين ومادة كل منها [[المفاتيح], رقم المادة العام] من content/search-concepts.json (يعرضها lsearch.js أول النتائج)
  t/<n>.json     نصوص مواد النظام رقم n (للمقتطفات والتظليل)
التطبيع والتجذيع الخفيف هنا مطابقان لـ static/lsearch.js؛ أي تعديل يُجرى في الموضعين.
"""
import json, re
from collections import defaultdict

from consolidate import consolidate, notes_of

TASHKEEL = re.compile(r"[ً-ْٰـ]")
NONWORD = re.compile(r"[^0-9a-zء-ي]+")
PREFIXES = ("وبال", "وكال", "فبال", "فال", "وال", "بال", "كال", "لل", "ال")
STOP = set("في من على الي عن او ان اذا ما لا مع هذا هذه هذي التي الذي الذين ذلك تلك كل اي ثم قد و ب ل ف به بها له لها فيه فيها منه منها عليه عليها اليه عند بعد قبل غير بين حتي كان كانت يكون تكون هو هي هم".split())


def norm(s):
    s = TASHKEEL.sub("", s or "").lower()
    s = re.sub("[أإآٱ]", "ا", s).replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    return s.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))


def stem(w):
    for p in PREFIXES:
        if w.startswith(p) and len(w) - len(p) >= 2:
            return w[len(p):]
    return w


def tokens(s, fix=None):
    """fix: {لفظ: (ما يليه، بادئة ما يليه)} تراكيب ثابتة لا يُراد بها معنى اللفظ (بناء على)، فيخرج مسبوقًا بـ~."""
    out = []
    ws = NONWORD.split(norm(s))
    for i, w in enumerate(ws):
        if len(w) < 2 or w in STOP:
            continue
        f = fix and (fix.get(w) or (w[0] in "وف" and fix.get(w[1:])))
        f = f and i + 1 < len(ws) and (ws[i + 1] in f[0] or (f[1] and ws[i + 1].startswith(f[1])))
        w = stem(w)
        if len(w) >= 2 and w not in STOP:
            out.append("~" + w if f else w)
    return out


def key(w):
    return "-".join(f"{ord(c):04x}" for c in w[:2])


def b36(n):
    s = ""
    while True:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        if not n:
            return s


ENTRY = re.compile(r"^(.+?)، المادة (\d+): ")


def terms(concepts, meta_laws, anchors):
    """مدخل القاموس الذي يحدد مادة بعينها ← رقمها العام. وما حُذف نظامه من المكتبة أو أُلغي لا يُعرض."""
    out, laws = [], {}
    for L in meta_laws:
        if len(L) < 6 or L[5].get("st") not in ("ملغى", "نسخة", "تحقق"):
            laws.setdefault(L[1], L)
    for keys, text in concepts:
        m = ENTRY.match(text)
        L = m and laws.get(m[1])
        if not L:
            continue
        g = next((i for i in range(L[3], L[3] + L[4]) if anchors[i] == f"a{m[2]}"), None)
        if g is not None:
            out.append([[("=" if k[0] == "=" else "") + " ".join(filter(None, NONWORD.split(norm(k)))) for k in keys.split("|")], g])
    return out


def build(laws, out, law_title, law_kind, status=None, concepts=()):
    """laws: قائمة كما في build.py (d['meta'] و d['getArticles'])."""
    (out / "ls" / "i").mkdir(parents=True, exist_ok=True)
    (out / "ls" / "t").mkdir(parents=True, exist_ok=True)
    meta_laws, anchors, post = [], [], defaultdict(list)
    gid = 0
    for li, d in enumerate(laws):
        L = d["meta"]
        title = law_title(L["titleAr"])
        arts = d["getArticles"] if isinstance(d["getArticles"], list) else []
        start = gid
        texts = []
        title_toks = set(tokens(title))
        for x in arts:
            n = x.get("articleNumber")
            a = f"a{n}" + ("m" if x.get("bis") else "x" if x.get("dup") else "")  # كما في build.py: المادة المضافة برقم مكرر معرّفها a234x
            lab = f"{n} {x['bis']}" if x.get("bis") else x["label"] if x.get("label") and "blocks" in x else str(n)  # المقدمة والملاحق بأسمائها
            text, amend = x.get("contentAr") or "", notes_of(x)
            if L.get("importedFrom") == "boe" or amend:  # النص الساري كما في صفحة النظام، لا النص الأصلي
                c = consolidate(x, L["id"])
                if c["state"] == "merged":
                    text, amend = c["cur"], c.get("pend", "")
                elif c["state"] == "repealed":
                    text = (c.get("gone") or "أُلغيت هذه المادة") + "."
            body = " ".join(filter(None, [x.get("titleAr") or "", text, amend]))
            anchors.append(a)
            texts.append([lab, x.get("titleAr") or "", body])
            for w in set(tokens(body)) | title_toks:
                post[w].append(gid)
            gid += 1
        meta_laws.append([L["slug"], title, L.get("boeKind") or law_kind(title), start, len(arts), *filter(None, [status and status(L["id"])])])
        (out / "ls" / "t" / f"{li}.json").write_text(json.dumps(texts, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shards = defaultdict(dict)
    for w, ids in post.items():
        prev, enc = 0, []
        for i in ids:
            enc.append(b36(i - prev)); prev = i
        shards[key(w)][w] = ",".join(enc)
    for k, m in shards.items():
        (out / "ls" / "i" / f"{k}.json").write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "ls" / "k.json").write_text(json.dumps(terms(concepts, meta_laws, anchors), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "ls" / "meta.json").write_text(json.dumps({"laws": meta_laws, "a": anchors, "n": gid}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return gid, len(post), len(shards)
