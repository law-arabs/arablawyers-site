"""دردشة خدمة العملاء: يحوّل content/support.json إلى /data/support.json، ويملأ الأسعار والمدد من ملفاتها.

يوقف البناء إن بقي متغير بلا قيمة، أو أشار جواب إلى جواب أو خدمة غير موجودة، أو فُتح النموذج اللغوي (ai.live) قبل اعتماد ملحق تقويم الأثر.
الشرح: docs/SUPPORT.md
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTIONS = {"@tech", "@lawyer", "@check", "@report", "@clear", "@brief"}
KEYS = {"id", "g", "t", "a", "k", "b", "s", "svc", "card"}
PRIVACY = ("أفهم سؤالك داخل متصفحك، وما ينرسل لنا ولا لأي جهة. وتبقى المحادثة في هذا التبويب بس، لين تقفله أو تمسحها.\n\n"
           "ولو نقلت نص منها لنموذج الطلب، ما ينرسل إلا إذا ضغطت الإرسال هناك.")
PRIVACY_AI = ("أفهم سؤالك داخل متصفحك أول. وإذا ما لقيت له جواب جاهز أسألك قبل ما أرسله لنموذج Claude من شركة Anthropic خارج المملكة، "
              "بعد حجب الأرقام والبريد. والأسماء ما تنحجب، فلا تكتب اسم. وما نحفظ السؤال ولا الجواب، وتبقى المحادثة في هذا التبويب لين تقفله أو تمسحها.")


def fail(m):
    raise SystemExit(f"content/support.json: {m}")


def load():
    return json.loads((ROOT / "content/support.json").read_text(encoding="utf-8"))


def values(sv, of, ask, auth, office):
    """قيم المتغيرات {…}. office: بيانات الشركة من build.py."""
    v = {"hours": of["trial_hours"], "seats": of["trial_seats"], "reply": sv["reply_days"], "free": auth["free_articles"], "asks": ask["limits"]["user"], "payment": sv["payment"], **office}
    for s in sv["services"]:
        v[s["id"] + ".price"] = s["price"]
        v[s["id"] + ".sar"] = re.search(r"[\d,]+", s["price"]).group() if re.search(r"\d", s["price"]) else ""
    for p in sv["plans"]:
        v[p["id"] + ".price"] = p["price"]
    return {k: str(x) for k, x in v.items()}


def build(cfg, sv, of, ask, auth, office):
    ai = cfg["ai"]
    if ai["live"] and not ai.get("dpia"):
        fail("لا يُفتح النموذج اللغوي (ai.live) قبل اعتماد المحامي المسؤول لملحق تقويم الأثر (dpia)")
    v = {**values(sv, of, ask, auth, office), "chat-privacy": PRIVACY_AI if ai["live"] else PRIVACY}

    def fill(t):
        def one(m):
            if m.group(1) not in v:
                fail(f"متغير غير معروف {m.group()}")
            return v[m.group(1)]
        return re.sub(r"\{([^{}]+)\}", one, t)

    svc, ids, out = {s["id"]: s for s in sv["services"]}, [e["id"] for e in cfg["entries"]], {}
    if len(set(ids)) != len(ids):
        fail("معرّف مكرر")
    ref = lambda x: x in ids or x in ACTIONS or (x.startswith("@e:") and x[3:] in ids)
    for e in cfg["entries"]:
        if set(e) - KEYS or not e.get("t") or not (e.get("a") or e.get("svc")):
            fail(f"حقول ناقصة أو غير معروفة في {e.get('id')}")
        a = e.get("a")
        if e.get("svc"):
            if e["svc"] not in svc:
                fail(f"خدمة غير موجودة {e['svc']}")
            s = svc[e["svc"]]
            a = f"{s['desc']}\n\n- **السعر:** {s['price']}.\n- **المدة:** {s['time']}.\n- **المطلوب منك:** {s['docs']}.\n- **ما تشمل:** {s['out']}."
        for x in e.get("s", []):
            if not ref(x):
                fail(f"اقتراح غير موجود {x} في {e['id']}")
        b = [[fill(n), fill(h)] for n, h in e.get("b", [])]
        for n, h in b:
            if not (ref(h) or re.fullmatch(r"tel:\+\d{8,15}", h) or re.fullmatch(r"/[\w/?=&#.-]*", h)):
                fail(f"رابط غير صالح {h} في {e['id']}")
        out[e["id"]] = {"t": e["t"], "g": e["g"], "a": fill(a), **({"b": b} if b else {}), **({"s": e["s"]} if e.get("s") else {}), **({"card": e["card"]} if e.get("card") else {})}
    for x in cfg["topics"] + [i for _, l in cfg["pages"] for i in l]:
        if not ref(x):
            fail(f"معرّف غير موجود {x}")
    line = {p["id"]: p["line"].replace("{name}", of["name"]) for p in of["plans"]}
    cards = {"prices": [[s["title"], s["price"], s["time"], f"/request?s={s['id']}"] for s in sv["services"]],
             "plans": [[p["title"], p["price"], [p["desc"], line.get(p["id"], "")], f"/request?s={p['id']}"] for p in sv["plans"]],
             "start": [["عندي مكتب محاماة", "برنامج المكتب وتجربته", "/law-office"], ["عندي قضية أو عقد", "الخدمات وأسعارها", "/services"], ["أدوّر على نظام أو حكم", "البحث في المكتبة", "/search"],
                       ["أبغى أحسب مستحقاتي أو مهلة", "الحاسبات", "/tools/"], ["أبغى نموذج جاهز", "عقود ودعاوى وخطابات", "/templates/"], ["عندي سؤال في النظام", "المساعد النظامي", "/assistant"]]}
    return {"name": cfg["name"], "sub": cfg["sub"], "phone": office["phone"], "tel": office["tel"], "reply": sv["reply_days"], "topics": cfg["topics"], "pages": cfg["pages"], "e": out, "cards": cards,
            "call": [svc["consult-call"]["price"], svc["opinion"]["price"]], "ai": {"live": True, "url": ai["endpoint"]} if ai["live"] else {"live": False}}


def links(data):
    """روابط الموقع الداخلية في الأجوبة والبطاقات، ليتحقق البناء من وجود صفحاتها."""
    hs = [h for e in data["e"].values() for _, h in e.get("b", [])] + [r[-1] for c in data["cards"].values() for r in c]
    return sorted({re.split(r"[?#]", h)[0] for h in hs if h.startswith("/")})
