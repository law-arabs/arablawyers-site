#!/usr/bin/env python3
"""تنبيهات المشترك بالبريد: ما تغيّر أو صدر فيما يتابعه، والتذكير بمواعيده. رسالة واحدة لكل مشترك في اليوم على الأكثر.

- المتابعة (users/{uid}/follows): وثيقة بعينها، أو موضوع، أو عبارة في العنوان.
- المواد المحفوظة (users/{uid}/items): إذا تغيّر نص مادة حفظها المشترك في المكتبة نُبّه إليها ولو لم يتابع النظام.
- مكاتب المحاماة (offices): تذكير العضو بعدد مواعيده ومهامه وتواريخها إذا فعّله المكتب، وتذكير عميل المكتب بجلسته وبالمستجد إذا وافق
  من صفحة قضيته (portal.ok). المحتوى معمّى فلا تُذكر أي تفاصيل، والرسالة منفصلة عن رسالة المتابعة.
- المواعيد (users/{uid}/deadlines): قبل الموعد بسبعة أيام وثلاثة ويوم وفي يومه، بتوقيت الرياض.
يُرسل للبريد الموثق وحده، ما لم يوقف صاحبه التنبيهات (users/{uid}.alerts = false)، ولو أوقف رسالة الجديد.
التغيّر يُقاس بين وسم alerts-last وHEAD على ما هو معروض في المكتبة؛ فالعبارة «تغيّر النص المعروض» لا «عُدّل النظام»،
لأن التغيير قد يكون تصحيحًا أو استكمالًا للنص. لا يُقرأ من ملاحظات المشترك شيء، ولا يُطبع بريد أحد في السجل.

  python3 tools/alerts.py --preview out.html [--base <commit>]   # مثال ببيانات افتراضية، بلا اتصال
  python3 tools/alerts.py --test | --send
"""
import argparse, datetime, hashlib, html, json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import digest as G  # noqa: E402

TAG = "alerts-last"
UNSUB = f"{G.SITE}/account?unsub=1a"
WHEN = {0: "اليوم", 1: "غدًا", 3: "بعد ثلاثة أيام", 7: "بعد سبعة أيام"}
MAX = 15
E = html.escape


def norm(t):
    """للمقارنة: بلا تشكيل ولا تطويل ولا مسافات (كبصمة build.law_fp)."""
    return re.sub(r"[\s\u064b-\u0652\u0640\u200e\u200f]+", "", t or "")


def fold(t):
    """لمطابقة العبارات في العناوين: توحيد الهمزات والتاء المربوطة والألف المقصورة."""
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t or "").replace("_", " ")
    t = re.sub(r"[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", t).strip()


def arts(raw):
    d = json.loads(raw)
    L = (d.get("law") or {}).get("law") or d.get("law") or {}
    out = {}
    for x in d["getArticles"] if isinstance(d.get("getArticles"), list) else []:
        n = x.get("articleNumber")
        aid = f'a{n}' + ("m" if x.get("bis") else "x" if x.get("dup") else "")
        lab = f'المادة ({n}{" " + str(x["bis"]) if x.get("bis") else ""})'
        out[aid] = (lab, (x.get("contentAr") or "").strip(), "\n".join(filter(None, [x.get("amendAr"), x.get("amendLater")])).strip())
    return L, out


def law_changes(base):
    """الوثائق التي تغيّر نصها: {slug: {title, url, arts: [{aid, label, what, old, new}]}}"""
    res = {}
    for p in G.git("-c", "core.quotepath=off", "diff", "--name-only", "--diff-filter=M", f"{base}..HEAD", "--", "content/laws").splitlines():
        old, cur = G.show(base, p), G.show("HEAD", p)
        if not p.endswith(".json") or not old or not cur:
            continue
        try:
            (_, a), (L, b) = arts(old), arts(cur)
        except (ValueError, KeyError):
            continue
        ch = []
        for aid, (lab, txt, am) in b.items():
            if aid not in a:
                ch.append({"aid": aid, "label": lab, "what": "أُضيفت", "old": "", "new": txt})
                continue
            _, t0, m0 = a[aid]
            if norm(txt) != norm(t0):
                ch.append({"aid": aid, "label": lab, "what": "تغيّر نصها", "old": t0, "new": txt})
            elif norm(am) != norm(m0):
                ch.append({"aid": aid, "label": lab, "what": "تغيّر بيان تعديلها", "old": m0, "new": am})
        ch += [{"aid": aid, "label": v[0], "what": "لم تعد معروضة", "old": v[1], "new": ""} for aid, v in a.items() if aid not in b]
        if ch and L.get("slug"):
            res[L["slug"]] = {"title": (L.get("titleAr") or L["slug"]).replace("_", " "), "url": f"{G.SITE}/saudi-laws/{G.enc(L['slug'])}", "arts": ch}
    return res


def new_docs(base):
    """ما أُضيف إلى المكتبة: [{title, url, kind, topics}]"""
    out = []
    old_raw = G.show(base, "content/laws-index.json")
    if old_raw:
        seen = {x.get("id") for x in json.loads(old_raw)}
        guess = None
        for L in json.loads((G.ROOT / "content/laws-index.json").read_text(encoding="utf-8")):
            if L.get("id") in seen or L.get("isActive") is False:
                continue
            t = (L.get("titleAr") or L["slug"]).replace("_", " ")
            f = L.get("boeFolder")
            if not f:
                if guess is None:
                    sys.path.insert(0, str(G.ROOT))
                    from build import guess_folder as guess  # المجال المعروض في المكتبة نفسه
                f = guess(t)
            out.append({"title": t, "url": f"{G.SITE}/saudi-laws/{G.enc(L['slug'])}", "kind": L.get("boeKind") or "وثيقة", "topics": [f]})
    for p in G.git("diff", "--name-only", "--diff-filter=A", f"{base}..HEAD", "--", "content/orders").split():
        if p.endswith(".json"):
            d = json.loads((G.ROOT / p).read_text(encoding="utf-8"))
            out.append({"title": d.get("title", ""), "url": f"{G.SITE}/orders/{d['uid']}", "kind": d.get("type") or "قرار", "topics": d.get("topics") or []})
    return out


def match(follows, items, deadlines, changes, docs, today):
    """ما يخص مشتركًا واحدًا: (التغييرات، الجديد، المواعيد)"""
    laws, seen = {}, set()
    news = []
    for f in follows:
        k, key = f.get("kind"), str(f.get("key") or "")
        if k == "law" and key in changes:
            laws[key] = changes[key]["arts"]
        name = fold(f.get("title") or key)
        for d in docs:
            t = fold(d["title"])
            hit = (k == "topic" and key in d["topics"]) or (k == "word" and len(fold(key)) >= 3 and fold(key) in t) or (k == "law" and len(name) >= 8 and name in t)
            if hit and d["url"] not in seen:
                seen.add(d["url"])
                news.append({**d, "why": f.get("title") or key})
    for it in items:  # مادة محفوظة تغيّر نصها
        s = it.get("law")
        if s in changes and s not in {f.get("key") for f in follows if f.get("kind") == "law"}:
            mine = [a for a in changes[s]["arts"] if a["aid"] == it.get("aid")]
            if mine:
                laws.setdefault(s, []).extend(mine)
    due = []
    for d in deadlines:
        try:
            n = (datetime.date.fromisoformat(str(d.get("date"))) - today).days
        except ValueError:
            continue
        if n in WHEN and not d.get("done"):
            due.append({**d, "n": n})
    return laws, news, sorted(due, key=lambda d: d["n"])


def pair(old, new, n=420):
    """مقتطفا «قبل» و«الآن» من موضع أول اختلاف، حتى يظهر التغيير في المواد الطويلة. نقل حرفي مع … عند القص."""
    if not old or not new or max(len(old), len(new)) <= n:
        return clip(old, n), clip(new, n)
    i = next((k for k, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
    i = max(0, i - 80)
    i = new.rfind(" ", 0, i) + 1 if i else 0
    return tuple(("… " if i else "") + clip(t[i:], n) for t in (old, new))


def clip(t, n=420):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def subject(laws, news, due):
    if due:
        return f"تذكير بموعد {WHEN[due[0]['n']]}: {clip(due[0]['title'], 70)}"
    if laws:
        return "تغيّر في نص ما تتابعه: " + clip("، ".join(CH[s]["title"] for s in laws), 90)
    return f"جديد فيما تتابعه ({len(news)})"


CH = {}


def render(laws, news, due):
    B, T = [], []

    def sec(h, rows):
        B.append(f'<tr><td style="padding:20px 24px 6px"><h2 style="margin:0 0 6px;font-size:18px;color:#0A2350">{h}</h2><table role="presentation" width="100%" cellspacing="0" cellpadding="0">{"".join(rows)}</table></td></tr>')
    TD = '<tr><td style="padding:9px 0;border-bottom:1px solid #e6eaf2">'
    A = 'style="text-decoration:none;color:#1E4FA8;font-size:15px;font-weight:700;line-height:1.8"'
    SM = 'style="color:#4a5568;font-size:13px;line-height:1.9"'
    if due:
        T.append("مواعيدك")
        rows = []
        for d in due:
            rows.append(f'{TD}<b style="font-size:16px;color:#0A2350">{E(d["title"])}</b> <span style="background:#FFF3D1;border-radius:99px;padding:2px 10px;font-size:13px">{WHEN[d["n"]]}</span><div {SM}>{E(G.ardate(d["date"]))}{(" · " + E(clip(d["basis"], 300))) if d.get("basis") else ""}</div></td></tr>')
            T.append(f'- {d["title"]}: {G.ardate(d["date"])} ({WHEN[d["n"]]})')
        rows.append(f'<tr><td {SM}><p style="margin:10px 0 0">تحقق من الموعد في أوراق القضية. هذا التذكير مساعدة إضافية، ولا يُعتمد عليه وحده في حفظ المواعيد.</p></td></tr>')
        sec("⏳ مواعيدك", rows)
    if laws:
        T.append("تغيّر النص المعروض في المكتبة")
        rows = []
        for s, ch in laws.items():
            L = CH[s]
            rows.append(f'{TD}<a href="{E(L["url"])}" {A}>{E(L["title"])}</a>')
            T.append(f'- {L["title"]}: {L["url"]}')
            for a in ch[:MAX]:
                old, new = pair(a["old"], a["new"])
                rows.append(f'<div style="margin:8px 0;font-size:14px;line-height:1.9"><a href="{E(L["url"])}#{a["aid"]}" style="color:#0A2350;font-weight:700">{E(a["label"])}</a>: {a["what"]}'
                            + (f'<div {SM}><b>قبل:</b> {E(old)}</div>' if old else "") + (f'<div {SM}><b>الآن:</b> {E(new)}</div>' if new else "") + "</div>")
                T.append(f'  {a["label"]}: {a["what"]}')
            if len(ch) > MAX:
                rows.append(f'<div {SM}>و{len(ch) - MAX} مادة أخرى في صفحة الوثيقة.</div>')
            rows.append("</td></tr>")
        rows.append(f'<tr><td {SM}><p style="margin:10px 0 0">قد يكون التغيّر تعديلًا نظاميًا أو تصحيحًا للنص المنقول. راجع بيان التعديل تحت المادة ومصدره الرسمي قبل الاستناد إليه.</p></td></tr>')
        sec("🔔 تغيّر النص المعروض في المكتبة", rows)
    if news:
        T.append("جديد فيما تتابعه")
        rows = []
        for d in news[:MAX]:
            rows.append(f'{TD}<a href="{E(d["url"])}" {A}>{E(d["title"])}</a><div {SM}>{E(d["kind"])} · تتابع: {E(clip(d["why"], 80))}</div></td></tr>')
            T.append(f'- {d["title"]}\n  {d["url"]}')
        if len(news) > MAX:
            rows.append(f'<tr><td {SM}>و{len(news) - MAX} غيرها في المكتبة.</td></tr>')
        sec("📚 جديد فيما تتابعه", rows)
    today = G.ardate(riyadh().isoformat())
    T += ["", "ملفاتك ومتابعاتك: " + G.SITE + "/account", "لإيقاف التنبيهات: " + UNSUB]
    body = f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{G.BRAND}</title></head>
<body style="margin:0;padding:0;background:#F4F6FB;font-family:Tahoma,Arial,sans-serif;direction:rtl">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F4F6FB"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:620px;background:#fff;border-radius:18px;overflow:hidden;text-align:right" dir="rtl">
<tr><td style="background:#0A2350;padding:20px 24px;color:#fff"><a href="{G.SITE}/" style="color:#fff;text-decoration:none"><b style="font-size:20px">{G.BRAND}</b></a>
<div style="color:#F4B631;font-size:14px;margin-top:6px">تنبيهات ملفاتك · {today}</div></td></tr>
{"".join(B)}
<tr><td style="padding:20px 24px"><a href="{G.SITE}/account" style="display:inline-block;background:#1E4FA8;color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:12px">افتح ملفاتك</a></td></tr>
<tr><td style="padding:16px 24px 22px;background:#F4F6FB;color:#6b7280;font-size:12px;line-height:1.9">وصلتك هذه الرسالة لأنك تتابع وثيقة أو موضوعًا، أو حفظت مادة، أو سجّلت موعدًا في حسابك. <a href="{UNSUB}" style="color:#1E4FA8">إيقاف التنبيهات</a></td></tr>
</table></td></tr></table></body></html>'''
    return body, "\n".join(T)


def riyadh():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).date()


def base_commit(arg):
    if arg:
        return arg
    if G.git("tag", "-l", TAG).strip():
        return G.git("rev-list", "-n1", TAG).strip()
    return G.git("rev-parse", "HEAD").strip()  # أول تشغيل: من الآن فصاعدًا، ولا تنبيه عمّا سبق إطلاق الخاصية


def load_users(owners_only, need_items):
    import firebase_admin
    from firebase_admin import auth as fauth, credentials, firestore
    if not firebase_admin._apps:  # الاختبار المحلي يهيئ تطبيقه على المحاكي قبل الاستدعاء
        firebase_admin.initialize_app(credentials.Certificate(json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])))
    db = firestore.client()
    off = {d.id for d in db.collection("users").select(["alerts"]).stream() if (d.to_dict() or {}).get("alerts") is False}
    data = {}

    def add(coll, fields):
        for d in db.collection_group(coll).select(fields).stream():
            p = d.reference.path.split("/")
            if p[0] == "users" and p[1] not in off:
                data.setdefault(p[1], {}).setdefault(coll, []).append(d.to_dict())
    add("follows", ["kind", "key", "title"])
    add("deadlines", ["title", "date", "basis", "done"])
    if need_items:
        add("items", ["law", "aid"])  # معرّف المادة وحده، دون الملاحظات والتظليل
    owners = set(json.loads((G.ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    page = fauth.list_users()
    while page:
        for u in page.users:
            if u.uid not in data or not u.email or u.disabled or not u.email_verified:
                continue
            em = u.email.strip().lower()
            if owners_only and hashlib.sha256(em.encode()).hexdigest() not in owners:
                continue
            yield u.display_name or "", em, data[u.uid]
        page = page.get_next_page()


# ---------- برنامج إدارة المكتب: تذكير الأعضاء والعملاء ----------
def office_mail(title, paras, link, label, foot):
    """رسالة قصيرة بلا أي تفصيل من القضية: (html، نص)"""
    P = "".join(f'<p style="margin:0 0 12px;font-size:16px;line-height:1.9">{E(x)}</p>' for x in paras)
    body = f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title></head>
<body style="margin:0;padding:20px 10px;background:#F4F6FB;font-family:Tahoma,Arial,sans-serif;direction:rtl"><table role="presentation" align="center" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#fff;border-radius:16px;text-align:right" dir="rtl"><tr><td style="padding:24px">
<h1 style="margin:0 0 14px;font-size:20px;color:#0A2350">{E(title)}</h1>{P}
{f'<p style="margin:18px 0"><a href="{link}" style="display:inline-block;background:#1E4FA8;color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:12px">{E(label)}</a></p>' if link else ""}
<p style="margin:18px 0 0;color:#6b7280;font-size:13px;line-height:1.9">{E(foot)} <a href="{UNSUB}" style="color:#1E4FA8">إيقاف التنبيهات</a></p></td></tr></table></body></html>'''
    return body, "\n".join([title, "", *paras, "", link or "", foot, "لإيقاف التنبيهات: " + UNSUB])


def cnt(n, one, two, few, many):
    return one if n == 1 else two if n == 2 else f"{n} {few}" if n <= 10 else f"{n} {many}"


def member_mail(c):
    """c: {أيام: {"event": n, "task": n}}"""
    rows = []
    for n in sorted(c):
        x = [cnt(c[n]["event"], "موعد", "موعدان", "مواعيد", "موعدًا")] if c[n].get("event") else []
        x += [cnt(c[n]["task"], "مهمة", "مهمتان", "مهام", "مهمة")] if c[n].get("task") else []
        rows.append(f"{WHEN[n]}: " + " و".join(x))
    return ("تذكير بمواعيد مكتبك " + WHEN[min(c)], *office_mail("مواعيدك ومهامك في المكتب", rows + ["افتح برنامج المكتب لمعرفة التفاصيل، وتحقق من المواعيد في أوراق القضية."],
            G.SITE + "/office#cal", "افتح المكتب", "وصلتك هذه الرسالة لأن مكتبك فعّل تذكير أعضائه."))


def client_mail(office, dates, fresh):
    who = office or "مكتب المحاماة الذي يتولى قضيتك"
    ps = [f"لديك جلسة {WHEN[n]}، {G.ardate(d)}." for n, d in dates] + (["نشر المكتب مستجدًا في صفحة قضيتك."] if fresh else [])
    return ((f"تذكير بجلسة {WHEN[dates[0][0]]}" if dates else "مستجد في قضيتك") + f": {clip(who, 60)}", *office_mail(who, ps + ["افتح التفاصيل من الرابط الخاص الذي أرسله لك المكتب، أو تواصل معه مباشرة."],
            "", "", "وصلتك هذه الرسالة لأنك وافقت عليها من صفحة قضيتك."))


def msg_mail(n):
    return ("رسالة جديدة من عميل", *office_mail("رسائل العملاء", ["في مكتبك " + cnt(n, "محادثة", "محادثتان", "محادثات", "محادثة") + " فيها رسائل من عملاء لم تُقرأ بعد."],
            G.SITE + "/office", "افتح المكتب", "وصلتك هذه الرسالة لأن مكتبك فعّل تذكير أعضائه، وأنت من نشر صفحة العميل."))


def backup_mail(days):
    p = f"مضى {cnt(days, 'يوم', 'يومان', 'أيام', 'يومًا')} على آخر نسخة احتياطية لمكتبك." if days else "لم تُنزَّل نسخة احتياطية لمكتبك بعد."
    return ("تذكير بالنسخة الاحتياطية لمكتبك", *office_mail("النسخة الاحتياطية", [p, "بيانات مكتبك معمّاة، ولا نحتفظ بنسخة أخرى منها. افتح «الإعدادات» ثم «النسخ والاستيراد»، ونزّل نسخة واحفظها في مكان آمن."],
            G.SITE + "/office#set", "نزّل نسخة", "وصلتك هذه الرسالة لأنك مدير المكتب، والتذكير بالبريد مفعّل فيه."))


# حدود خطة Spark المجانية لقاعدة البيانات كلها، ومتوسط حجم السجل المعمّى مع فهارسه (تقدير)
FREE = {"mb": 1024, "reads": 50000}
KB = {"recs": 2.5, "fin": 2.5, "log": 1.5, "portal": 6}
STEPS = (60, 80, 95)


def capacity(db, now):
    """{mb, reads, offices}: تقدير حجم القاعدة، وقراءات فتح المكاتب في آخر 24 ساعة. بالعدّ وحده، دون قراءة السجلات."""
    kb, by, reads, n = 0.0, 0, 0, 0

    def count(q):
        return int(q.count().get()[0][0].value)
    for o in db.collection("offices").select([]).stream():
        n += 1
        r = o.reference
        c = {k: count(r.collection(k)) for k in ("recs", "fin", "log")}
        kb += sum(c[k] * KB[k] for k in c)
        by += ((r.collection("usage").document("files").get().to_dict() or {}).get("b")) or 0
        for d in r.collection("log").where("at", ">=", now - datetime.timedelta(days=1)).select(["act", "n"]).stream():
            x = d.to_dict()
            if x.get("act") == "open":  # n: ما نُزّل عند الفتح، وصفر إذا فُتح بعد قفل
                reads += x["n"] if x.get("n") is not None else c["recs"] + c["fin"]
    kb += count(db.collection("portal")) * KB["portal"]
    return {"mb": round(kb / 1024 + by / 1048576, 1), "reads": reads, "offices": n}


def capacity_mail(c, step):
    return (f"قاعدة بيانات الموقع بلغت {step}% من حد الخطة المجانية", *office_mail("سعة قاعدة البيانات", [
        f"المساحة: نحو {c['mb']} من {FREE['mb']} ميغابايت.", f"قراءات فتح المكاتب في آخر يوم: نحو {c['reads']} من {FREE['reads']}.", f"عدد المكاتب: {c['offices']}.",
        "الأرقام تقديرية. وعند بلوغ الحد قد يتوقف الحفظ أو فتح المكاتب، فراجع الاستهلاك وقرر الترقية قبل ذلك."],
        "https://console.firebase.google.com/project/arablawyers-site/usage", "الاستهلاك في Firebase", "رسالة تشغيل لمالك الموقع."))


def owner_mails():
    """بريد مالك الموقع من حسابات الدخول، بمطابقة البصمات في content/auth.json"""
    from firebase_admin import auth as fauth
    own = set(json.loads((G.ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    return [(u.display_name or "", u.email.strip().lower()) for u in fauth.list_users().iterate_all()
            if u.email and u.email_verified and not u.disabled and hashlib.sha256(u.email.strip().lower().encode()).hexdigest() in own]


def office_jobs(owners_only, today):
    """[(الاسم، البريد، العنوان، html، نص)]، ودالة تثبّت وقت آخر إرسال للمستجدات (system/alerts، لا يقرؤه أحد من المتصفح)."""
    from firebase_admin import auth as fauth, firestore
    db = firestore.client()
    now = datetime.datetime.now(datetime.timezone.utc)
    dates = {(today + datetime.timedelta(days=n)).isoformat(): n for n in WHEN}
    off = {d.id for d in db.collection("users").select(["alerts"]).stream() if (d.to_dict() or {}).get("alerts") is False}
    owners = set(json.loads((G.ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    jobs, live, team, msgs = [], {}, {}, {}

    def person(get, key):
        try:
            u = get(key)
        except (fauth.UserNotFoundError, ValueError):
            return None
        em = (u.email or "").strip().lower()
        ok = em and u.email_verified and not u.disabled and u.uid not in off and (not owners_only or hashlib.sha256(em.encode()).hexdigest() in owners)
        return (u.display_name or "", em) if ok else None
    for o in db.collection("offices").select(["until", "uids", "roles", "rem", "closing", "at"]).stream():
        x = o.to_dict() or {}
        live[o.id] = bool(x.get("until") and x["until"] > now and not x.get("closing"))
        if not live[o.id] or not x.get("rem"):
            continue
        team[o.id] = x["uids"]
        per = {}
        for r in o.reference.collection("recs").where("rd", "in", list(dates)).select(["t", "rd", "ru", "del"]).stream():
            d = r.to_dict()
            for uid in (d.get("ru") or []) if not d.get("del") else []:
                if uid in x["uids"]:
                    k = per.setdefault(uid, {}).setdefault(dates[d["rd"]], {})
                    k[d["t"]] = k.get(d["t"], 0) + 1
        for uid, c in per.items():
            p = person(fauth.get_user, uid)
            if p:
                jobs.append((*p, *member_mail(c)))
        # النسخة الاحتياطية: بعد أسبوعين من آخر نسخة أو من إنشاء المكتب، ثم كل ثلاثين يومًا، لمديري المكتب الذي فيه سجلات
        ex = [d.to_dict() for d in o.reference.collection("log").where("act", "==", "export").select(["t", "at"]).stream()]
        bk = max((e["at"] for e in ex if e.get("t") == "backup" and e.get("at")), default=None)
        days = (now - (bk or x.get("at") or now)).days
        if (days == 14 or days and days % 30 == 0) and o.reference.collection("recs").limit(1).get():
            for uid in [u for u in x["uids"] if (x.get("roles") or {}).get(u) == "admin"]:
                p = person(fauth.get_user, uid)
                if p:
                    jobs.append((*p, *backup_mail(days if bk else 0)))
    st = db.collection("system").document("alerts")
    sys0 = st.get().to_dict() or {}
    last = sys0.get("last") or now
    for s in db.collection("portal").where("ok", "==", True).select(["oid", "email", "rd", "on", "nt", "by", "cm", "ord"]).stream():
        d = s.to_dict()
        due = sorted((dates[x], x) for x in d.get("rd") or [] if x in dates)
        fresh = bool(d.get("nt") and d["nt"] > last)
        p = person(fauth.get_user_by_email, d["email"]) if (due or fresh) and live.get(d["oid"]) else None
        if p:
            jobs.append((*p, *client_mail(d.get("on"), due, fresh)))
        # رسالة من العميل بعد آخر إرسال ولم يفتحها المكتب: تنبيه واحد لناشر الصفحة بعدد المحادثات وحده
        if d.get("cm") and d["cm"] > last and not (d.get("ord") and d["ord"] >= d["cm"]) and d.get("by") in team.get(d["oid"], []):
            msgs[d["by"]] = msgs.get(d["by"], 0) + 1
    for uid, n in msgs.items():
        p = person(fauth.get_user, uid)
        if p:
            jobs.append((*p, *msg_mail(n)))
    # سعة القاعدة: رسالة لمالك الموقع عند تجاوز كل درجة (60 ثم 80 ثم 95 من المئة)، ومرة كل أسبوع ما بقي فوقها
    c = capacity(db, now)
    pct = max(c["mb"] / FREE["mb"], c["reads"] / FREE["reads"]) * 100
    step, cap = max((s for s in STEPS if pct >= s), default=0), {"step": 0, "at": now}
    old = sys0.get("cap") or {}
    if step and (step > old.get("step", 0) or (now - old["at"]).days >= 7):
        jobs += [(*o, *capacity_mail(c, step)) for o in owner_mails()]
        cap = {"step": step, "at": now}
    elif step:
        cap = {"step": step, "at": old["at"]}
    return jobs, lambda: st.set({"last": now, "cap": cap})


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--preview")
    g.add_argument("--test", action="store_true")
    g.add_argument("--send", action="store_true")
    ap.add_argument("--base")
    a = ap.parse_args()
    base = base_commit(a.base)
    CH.update(law_changes(base))
    docs = new_docs(base)
    today = riyadh()
    print(f"المقارنة من {base[:9]}: وثائق تغيّر نصها {len(CH)}، ووثائق جديدة {len(docs)}")
    if a.preview:
        fl = [{"kind": "law", "key": s, "title": CH[s]["title"]} for s in list(CH)[:2]] + [{"kind": "topic", "key": t, "title": t} for t in {t for d in docs[:3] for t in d["topics"][:1]}]
        dl = [{"title": "آخر يوم لتقديم الاستئناف (مثال)", "date": (today + datetime.timedelta(days=3)).isoformat(), "basis": "المادة (187) من نظام المرافعات الشرعية."}]
        r = match(fl, [], dl, CH, docs, today)
        Path(a.preview).write_text(render(*r)[0], encoding="utf-8")
        print("العنوان:", subject(*r))
        return
    ok = fail = 0
    for name, em, d in load_users(a.test, bool(CH)):
        r = match(d.get("follows", []), d.get("items", []), d.get("deadlines", []), CH, docs, today)
        if not any(r):
            continue
        h, t = render(*r)
        o, f = G.send([(name, em)], ("[تجربة] " if a.test else "") + subject(*r), h, t, UNSUB)
        ok, fail = ok + o, fail + f
    print(f"تنبيهات أُرسلت: {ok}، وتعذر: {fail}.")
    jobs, mark = office_jobs(a.test, today)
    ofail = 0
    for name, em, sub, h, t in jobs:
        ofail += G.send([(name, em)], ("[تجربة] " if a.test else "") + sub, h, t, UNSUB)[1]
    print(f"تنبيهات المكاتب: {len(jobs)}، وتعذر: {ofail}.")
    if a.send and not (ofail and ofail == len(jobs)):
        mark()
    fail += ofail
    if a.send and not (fail and not ok):
        G.git("tag", "-f", TAG, "HEAD")
    if fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
