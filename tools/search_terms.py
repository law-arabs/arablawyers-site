"""قاموس البحث بالمعنى وقائمة اختباره. الشرح: docs/SEARCH.md

  python3 tools/search_terms.py          # كل عبارة في القاموس منقولة من نص مادتها النافذ، ولم يُلغ نظامها
  python3 tools/search_terms.py live URL # ترتيب مادة كل مصطلح في العامل المنشور (يُشغَّل من Actions)
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from consolidate import consolidate  # noqa: E402

ENTRY = re.compile(r"^(.+?)، المادة (\d+): (.+)$", re.S)


def norm(t):
    return re.sub(r"\s+", " ", re.sub("[\u064B-\u0652\u0640]", "", t or "")).strip()


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def check():
    status = load("content/law-status.json")
    names = {}
    for x in load("content/laws-index.json"):
        names.setdefault((x.get("titleAr") or "").replace("_", " "), []).append(x)
    arts, bad, soon, n = {}, [], {}, 0

    def text(law, num):  # نص المادة النافذ في كل نسخة من النظام غير ملغاة
        out = []
        for x in names.get(law, []):
            i = x["id"]
            if i not in arts:
                arts[i] = {}
                for a in load(f"content/laws/{i}.json").get("getArticles") or []:
                    c = consolidate(a, i)
                    if c["state"] != "repealed":
                        arts[i].setdefault(str(a.get("articleNumber")), []).append(c["cur"] if c["state"] == "merged" else a.get("contentAr") or "")
            s = status.get(str(i), {})
            if s.get("k") == "repealed":
                end = date.fromisoformat(s["pub"]) + timedelta(days=s.get("days", 0)) if s.get("pub") else None
                if not end or end <= date.today():
                    continue
                soon[law] = end
            out += arts[i].get(num, [])
        return [norm(t) for t in out]

    for keys, value in load("content/search-concepts.json")["map"]:
        m = ENTRY.match(value)
        if not m:  # مدخل قديم بلا مادة محددة
            continue
        n += 1
        t = text(m[1], m[2])
        for part in m[3].split(" … "):
            if not any(norm(part) in x for x in t):
                bad.append(f"{keys.split('|')[0]}: ليست في نص {m[1]} م{m[2]}: {part[:80]}")
    for law, end in sorted(soon.items()):
        print(f"تنبيه: يُلغى {law} نحو {end}، فتُراجع مداخله حينئذ")
    print(*bad, sep="\n")
    print(f"المداخل المتحقق منها: {n}، والمخالف: {len(bad)}")
    return 1 if bad else 0


def live(url):
    same = lambda t, law: t == law or t.startswith((law + " ول", law + " وأ"))

    def rank(x):
        rq = urllib.request.Request(f"{url.rstrip('/')}/q?" + urllib.parse.urlencode({"q": x["q"], "l": 10, "d": 5}), headers={"User-Agent": "altalhi-check", "Origin": "https://arablawyers.xyz"})
        with urllib.request.urlopen(rq, timeout=60) as r:
            res = json.load(r).get("l", [])
        return next((i for i, a in enumerate(res, 1) if same(a["t"], x["law"]) and str(a["a"]).split()[0] in x["art"]), 0)

    d = load("search/test/terms.json")
    for k in ("terms", "readers"):
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(rank, d[k]))
        for x, g in zip(d[k], got):
            if g != 1:
                print(f"{g or 'غائبة'} | {x['q']} | {x['law']} م{x['art'][0]} | المتوقع {x['after'] or 'غائبة'}")
        print(f"{k}: الأولى {sum(g == 1 for g in got)} من {len(got)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["live"]:
        live(sys.argv[2])
    else:
        sys.exit(check())
