"""الربط بين وثائق مكتبة الأنظمة: الإحالات إلى مواد أنظمة أخرى، والنظام الأم لكل لائحة.

كل الربط آلي من النص المنشور، ولا يُضاف رابط إلا إذا طابق اسم الوثيقة المذكورة عنوانها في المكتبة
مطابقة تامة (مع حدود الكلمة)، وكانت المادة المحال إليها موجودة فيها.
"""
import re
from urllib.parse import quote

AR = "\u0621-\u064A"
NAME_START = ("نظام ", "النظام ", "اللائحة ", "لائحة ", "قواعد ", "القواعد ", "تعليمات ", "التعليمات ", "ضوابط ", "الضوابط ")
SUFFIXES = (" ولائحته التنفيذية", " ولوائحه التنفيذية", " ولائحتها التنفيذية", " ولوائحها التنفيذية")
# ما يجوز أن يلي اسم الوثيقة حتى يُعد الاسم تامًا (لا جزءًا من اسم أطول غير موجود في المكتبة)
STOP = {"الصادر", "الصادرة", "الصادرين", "ولائحته", "ولوائحه", "ولائحتها", "ولوائحها", "و", "أو", "في", "على", "من", "إلى", "أن", "بما",
        "وفق", "وفقا", "وفقًا", "عند", "متى", "إذا", "ما", "التي", "الذي", "المشار", "المذكور", "المعدل", "المعدلة", "رقم", "بالمرسوم",
        "بموجب", "ذاته", "نفسه", "واللائحة", "ولائحة", "والأنظمة", "والنظام", "ونظام", "أي", "كما", "حسب", "بحسب", "مع", "تحت", "دون",
        "لا", "وما", "فيما", "بشأن", "عليه", "عليها", "به", "بها", "له", "لها", "هذا", "هذه", "حتى", "بعد", "قبل"}
KIND_REG = ("لائحة", "اللائحة", "قواعد", "القواعد", "تعليمات", "التعليمات", "ضوابط", "الضوابط", "الإجراءات", "دليل")
_SEG = re.compile(r"(<a\b.*?</a>|<[^>]+>)", re.S)


def enc(s):
    return quote(s)


def _clean(t):
    t = (t or "").replace("_", " ").strip()
    return re.sub(r"\s*\d+$", "", t).strip()


def _score(L, nums):
    lid = L.get("id") or 0
    src = 3 if L.get("importedFrom") == "boe" else 2 if (L.get("importedFrom") == "pdf" or 4000000 <= lid < 6000000) else 1
    return (src, len(nums))


class Index:
    def __init__(self, laws, ordinal):
        self.ordinal = ordinal
        self.by_slug = {}
        cand = {}
        for d in laws:
            L = d["meta"]
            arts = d["getArticles"] if isinstance(d.get("getArticles"), list) else []
            nums = {x["articleNumber"] for x in arts if isinstance(x.get("articleNumber"), int) and not x.get("bis") and not x.get("dup")}
            if L.get("seqNumbers"):
                nums = set()
            t = _clean(L["titleAr"])
            self.by_slug[L["slug"]] = {"slug": L["slug"], "title": t, "nums": nums, "meta": L, "arts": arts}
            names = {t} | {t[: -len(s)] for s in SUFFIXES if t.endswith(s)}
            for nm in names:
                if nm.startswith(NAME_START) and len(nm.split()) >= 2:
                    cand.setdefault(nm, []).append((_score(L, nums), L["slug"]))
        self.names = {nm: max(v)[1] for nm, v in cand.items()}
        alts = "|".join(re.escape(n) for n in sorted(self.names, key=len, reverse=True))
        self.name_re = re.compile(rf"(?<![{AR}])({alts})(?![{AR}])")
        # «المادة (12) من نظام ...» و«المادة الثانية عشرة من النظام»
        self.ref_re = re.compile(
            rf"(?<![{AR}])(?:[وبل]|ول|وب)?(الماد[ةه]|المادتين|المادتان)\s*(?:رقم\s*)?"
            rf"(\(\s*\d{{1,3}}\s*\)|\d{{1,3}}(?!\d)|\(?[{AR}]+(?:\s+[{AR}]+){{0,4}}?\)?)"
            rf"(\s*(?:،\s*)?(?:من|في|ب)\s+)(النظام|{alts})(?![{AR}])")
        self.parent, self.children, self.rule = {}, {}, {}
        for s, e in self.by_slug.items():
            p = self._find_parent(e)
            if p and p != s:
                self.parent[s] = p
                self.children.setdefault(p, []).append(s)

    # ---------- النظام الأم ----------
    def _name_at(self, text):
        m = self.name_re.match(text)
        if m and self._ok_after(text[m.end():]):
            return m.group(1)
        return None

    def _ok_after(self, rest):
        r = rest.lstrip()
        if not r or not re.match(rf"[{AR}]", r):
            return True
        w = re.match(rf"[{AR}]+", r).group()
        return w in STOP

    def _find_parent(self, e):
        t = e["title"]
        if not t.startswith(KIND_REG):
            return None
        m = re.match(r"^(?:اللائحة|لائحة)\s+التنفيذية\s+(?:ل|لـ)(نظام .+)$", t)
        if m:
            nm = m.group(1)
            for n2 in (nm, *(nm[: -len(s)] for s in SUFFIXES if nm.endswith(s))):
                if n2 in self.names and self.names[n2] != e["slug"]:
                    self.rule[e["slug"]] = 1
                    return self.names[n2]
        # اسم نظام في عنوان اللائحة: «لائحة ... في تطبيق نظام المنافسات والمشتريات الحكومية»
        hits = [m.group(1) for m in self.name_re.finditer(t) if m.group(1).startswith(("نظام ", "النظام ")) and self.names[m.group(1)] != e["slug"]]
        if hits:
            self.rule[e["slug"]] = 2
            return self.names[max(hits, key=len)]
        # تعريف «النظام» في أول المواد: «يقصد بـ(النظام) ... نظام السوق المالية الصادر ...»
        for x in e["arts"][:3]:
            c = x.get("contentAr") or ""
            for m in re.finditer(r"[\(«\"“]?\s*النظام\s*[\)»\"”]?\s*(?:أينما وردت?[^:،.\n]{0,40})?\s*[:،]?\s*(?:هو\s+|يقصد به\s+)?(نظام\s)", c):
                nm = self._name_at(c[m.start(1):])
                if nm and self.names[nm] != e["slug"]:
                    self.rule[e["slug"]] = 3
                    return self.names[nm]
        # اللائحة تستعمل «النظام» علمًا، ونظام واحد يغلب ذكره فيها غلبة ظاهرة
        full = "\n".join(x.get("contentAr") or "" for x in e["arts"])
        # عُرِّف «النظام» صراحةً باسم ليس في المكتبة: لا تخمين
        if re.search(r"(?:^|[\n\-–\d)])\s*[\(«\"]?النظام[\)»\"]?\s*\*?\s*:\s*\S", "\n".join(x.get("contentAr") or "" for x in e["arts"][:3])):
            return None
        if len(re.findall(rf"(?<![{AR}])(?:[وبل]|لل)?النظام(?![{AR}]| الأساس| العام|\s+ال[{AR}]*ي(?![{AR}]))", full)) >= 3:
            import collections
            c = collections.Counter(self.names[m.group(1)] for m in self.name_re.finditer(full)
                                    if m.group(1).startswith(("نظام ", "النظام ")) and self.names[m.group(1)] != e["slug"])
            top = c.most_common(2)
            if top and top[0][1] >= 3 and (len(top) == 1 or top[0][1] >= 3 * top[1][1]):
                self.rule[e["slug"]] = 4
                return top[0][0]
        return None

    # ---------- الروابط داخل النص ----------
    def _target(self, name, self_slug):
        if name == "النظام":
            return self.parent.get(self_slug)
        s = self.names.get(name)
        return s if s and s != self_slug else None

    def refs(self, text, self_slug):
        """الإحالات إلى مواد وثائق أخرى في نص خام: [(slug, n)]."""
        out = []
        for m in self.ref_re.finditer(text or ""):
            r = self._resolve(m, self_slug)
            if r and r[1]:
                out.append(r)
        return out

    def _resolve(self, m, self_slug):
        name = m.group(4)
        if not self._ok_after(m.string[m.end():]):
            return None
        tgt = self._target(name, self_slug)
        if not tgt:
            return None
        raw = m.group(2).strip()
        dm = re.fullmatch(r"\(?\s*(\d{1,3})\s*\)?", raw)
        n = int(dm.group(1)) if dm else self.ordinal(raw)
        return (tgt, n if n in self.by_slug[tgt]["nums"] else None)

    def link(self, html, self_slug, bare=True):
        """يربط في HTML (خارج الروابط والوسوم): الإحالة إلى مادة في وثيقة أخرى بموضعها، وأول ذكر لاسم كل وثيقة أخرى بصفحتها."""
        parts = _SEG.split(html)
        seen = set()
        for i, seg in enumerate(parts):
            if not seg or seg.startswith("<"):
                continue

            def ref(m):
                r = self._resolve(m, self_slug)
                if not r:
                    return m.group(0)
                tgt, n = r
                href = f"/saudi-laws/{enc(tgt)}" + (f"#a{n}" if n else "")
                if n:
                    seen.add(tgt)
                    return f'<a class="lawref" href="{href}">{m.group(0)}</a>'
                return m.group(0)
            seg = self.ref_re.sub(ref, seg)
            if bare:
                sub = _SEG.split(seg)
                for j, s2 in enumerate(sub):
                    if not s2 or s2.startswith("<"):
                        continue

                    def nm(m):
                        tgt = self.names.get(m.group(1))
                        if not tgt or tgt == self_slug or tgt in seen or not self._ok_after(s2[m.end():]):
                            return m.group(0)
                        seen.add(tgt)
                        return f'<a class="lawref" href="/saudi-laws/{enc(tgt)}">{m.group(1)}</a>'
                    sub[j] = self.name_re.sub(nm, s2)
                seg = "".join(sub)
            parts[i] = seg
        return "".join(parts)
