#!/usr/bin/env python3
"""النشرة البريدية اليومية لمشتركي arablawyers.xyz — كبسولات قانونية.

يجمع ما أُضيف إلى الموقع منذ آخر إرسال (الكبسولات، والأنظمة واللوائح، والأوامر والقرارات، ومشاريع الأنظمة)
بمقارنة git بين وسم digest-last وHEAD، ثم يرسل رسالة واحدة لكل مشترك.

المشتركون: حسابات Firebase ذات البريد الموثق التي في users/{uid}.news = true
(أو كل الحسابات ما لم تكن news = false إذا كان newsletter في content/auth.json = "all").

الأسرار (GitHub Actions secrets):
  FIREBASE_SERVICE_ACCOUNT  ملف JSON لحساب الخدمة (Firebase > إعدادات المشروع > حسابات الخدمة)
  SMTP_HOST SMTP_PORT SMTP_USER SMTP_PASS  بيانات خادم الإرسال (Brevo مثلًا: smtp-relay.brevo.com 587)
  MAIL_FROM  عنوان المرسل، مثل: news@arablawyers.xyz

الاستعمال:
  python3 tools/digest.py --preview out.html     # يبني الرسالة فقط دون أي إرسال أو اتصال
  python3 tools/digest.py --test                  # يرسل لحسابات المالك فقط (بصمات owners) ولا يحرّك الوسم
  python3 tools/digest.py --send                  # يرسل للمشتركين ثم يحرّك الوسم digest-last
  --base <commit>  لتحديد نقطة المقارنة يدويًا.
"""
import argparse, hashlib, html, json, os, re, smtplib, subprocess, sys, time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://arablawyers.xyz"
BRAND = "كبسولات قانونية"
TAG = "digest-last"
MAX_PER_SECTION = 12
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def git(*a, check=True):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r.stdout


def show(rev, path):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def enc(p):
    return quote(p, safe="/#")


def ardate(iso):
    try:
        y, m, d = (int(x) for x in str(iso)[:10].split("-"))
        return f"{d} {AR_MONTHS[m - 1]} {y}"
    except Exception:
        return ""


def front(md):
    m = re.match(r"^---\n(.*?)\n---", md, re.S)
    if not m:
        return {}
    try:
        import yaml
        return yaml.safe_load(m.group(1)) or {}
    except Exception:
        out = {}
        for ln in m.group(1).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                out[k.strip()] = v.strip().strip("'\"")
        return out


def base_commit(arg):
    if arg:
        return arg
    if git("tag", "-l", TAG).strip():
        return git("rev-list", "-n1", TAG).strip()
    # أول تشغيل: آخر 24 ساعة
    b = git("rev-list", "-n1", "--before=24 hours ago", "HEAD").strip()
    return b or git("rev-list", "--max-parents=0", "HEAD").split()[0]


def collect(base):
    added = git("diff", "--name-only", "--diff-filter=A", f"{base}..HEAD", "--", "content/articles", "content/orders").split()
    new = {"articles": [], "laws": [], "orders": [], "projects": []}
    for p in sorted(added):
        txt = (ROOT / p).read_text(encoding="utf-8") if (ROOT / p).exists() else None
        if not txt:
            continue
        if p.startswith("content/articles/") and p.endswith(".md"):
            fm = front(txt)
            slug = fm.get("slug") or Path(p).stem
            if fm.get("draft"):
                continue
            new["articles"].append({"title": str(fm.get("title", slug)), "desc": str(fm.get("description", "")),
                                    "url": f"{SITE}/articles/{enc(slug)}", "date": str(fm.get("date", "")),
                                    "img": f"{SITE}/static/img/covers/{enc(slug)}.jpg"})
        elif p.startswith("content/orders/") and p.endswith(".json"):
            d = json.loads(txt)
            new["orders"].append({"title": d.get("title", ""), "meta": " · ".join(x for x in [d.get("type"), d.get("issuer")] if x),
                                  "url": f"{SITE}/orders/{d['uid']}", "date": d.get("greg", "")})
    # الأنظمة: المعرّفات الجديدة في laws-index.json
    old_raw = show(base, "content/laws-index.json")
    cur = json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8")) if old_raw else []  # لا مقارنة إن لم يوجد الفهرس عند نقطة البداية
    seen = {x.get("id") for x in json.loads(old_raw or "[]")}
    for L in cur:
        if L.get("id") in seen or L.get("isActive") is False:
            continue
        t = (L.get("titleAr") or L.get("slug") or "").replace("_", " ")
        new["laws"].append({"title": t, "meta": " · ".join(x for x in [L.get("boeKind"), L.get("boeFolder")] if x),
                            "url": f"{SITE}/saudi-laws/{enc(L['slug'])}"})
    # مشاريع الأنظمة المطروحة لأخذ المرئيات
    po_raw = show(base, "content/projects.json")
    po = json.loads(po_raw or "{}").get("projects", [])
    pc = json.loads((ROOT / "content/projects.json").read_text(encoding="utf-8")).get("projects", []) if po_raw else []
    keys = {(x.get("name"), x.get("entity")) for x in po}
    for x in pc:
        if (x.get("name"), x.get("entity")) in keys:
            continue
        new["projects"].append({"title": x.get("name", ""), "meta": " · ".join(y for y in [x.get("entity"), ("الاستطلاع مفتوح حتى " + ardate(x["ends"])) if x.get("ends") else ""] if y),
                                "url": f"{SITE}/law-projects/"})
    new["articles"].sort(key=lambda a: a["date"], reverse=True)
    new["orders"].sort(key=lambda a: a["date"], reverse=True)
    return new


SECTIONS = [("articles", "💡 كبسولات جديدة", f"{SITE}/articles/"),
            ("laws", "📚 أنظمة ولوائح أُضيفت إلى المكتبة", f"{SITE}/saudi-laws/"),
            ("orders", "📜 أوامر وقرارات وتعاميم", f"{SITE}/orders/"),
            ("projects", "📝 مشاريع أنظمة مطروحة لأخذ المرئيات", f"{SITE}/law-projects/")]


def subject(new):
    lab = {"laws": "أنظمة ولوائح", "orders": "أوامر وقرارات", "articles": "كبسولات", "projects": "مشاريع أنظمة"}
    parts = [f"{lab[k]} ({len(new[k])})" for k in ("laws", "orders", "articles", "projects") if new[k]]
    return "الجديد في كبسولات قانونية: " + "، ".join(parts)


def render(new, unsub_url):
    E = html.escape
    today = ardate(time.strftime("%Y-%m-%d"))
    blocks, text = [], [f"{BRAND} — الجديد ({today})", ""]
    for key, head, more in SECTIONS:
        items = new[key]
        if not items:
            continue
        rows = []
        text.append(head)
        for it in items[:MAX_PER_SECTION]:
            meta = it.get("meta") or ""
            if key == "articles":
                rows.append(f'''<tr><td style="padding:10px 0;border-bottom:1px solid #e6eaf2">
<a href="{E(it['url'])}" style="text-decoration:none;color:#0A2350"><img src="{E(it['img'])}" width="560" alt="" style="display:block;width:100%;max-width:560px;height:auto;border-radius:12px;margin-bottom:8px;border:0">
<b style="font-size:17px;line-height:1.7">{E(it['title'])}</b></a>
<div style="color:#4a5568;font-size:14px;line-height:1.9;margin-top:4px">{E(it['desc'])}</div></td></tr>''')
            else:
                rows.append(f'''<tr><td style="padding:9px 0;border-bottom:1px solid #e6eaf2">
<a href="{E(it['url'])}" style="text-decoration:none;color:#1E4FA8;font-size:15px;font-weight:700;line-height:1.8">{E(it['title'])}</a>
{f'<div style="color:#6b7280;font-size:13px;line-height:1.7">{E(meta)}</div>' if meta else ''}</td></tr>''')
            text.append(f"- {it['title']}\n  {it['url']}")
        extra = len(items) - MAX_PER_SECTION
        more_txt = f"و{extra} غيرها ←" if extra > 0 else "عرض الكل ←"
        blocks.append(f'''<tr><td style="padding:22px 24px 6px"><h2 style="margin:0 0 6px;font-size:18px;color:#0A2350">{head} <span style="color:#F4B631">({len(items)})</span></h2>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0">{''.join(rows)}</table>
<p style="margin:10px 0 0"><a href="{more}" style="color:#1E4FA8;font-weight:700;text-decoration:none">{more_txt}</a></p></td></tr>''')
        text.append(f"{more_txt.replace(' ←', '')}: {more}")
        text.append("")
    text += ["—", "وصلتك هذه الرسالة لأن لك حسابًا في arablawyers.xyz.",
             f"لإيقافها: {unsub_url}"]
    body = f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{BRAND}</title></head>
<body style="margin:0;padding:0;background:#F4F6FB;font-family:Tahoma,Arial,sans-serif;direction:rtl">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F4F6FB"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:620px;background:#fff;border-radius:18px;overflow:hidden;text-align:right" dir="rtl">
<tr><td style="background:#0A2350;padding:22px 24px;color:#fff">
<a href="{SITE}/" style="color:#fff;text-decoration:none"><img src="{SITE}/static/img/apple-touch-icon.png" width="44" height="44" alt="" style="vertical-align:middle;border-radius:10px;border:0"> <b style="font-size:22px;vertical-align:middle">{BRAND}</b></a>
<div style="color:#F4B631;font-size:14px;margin-top:8px">الجديد في المكتبة النظامية والكبسولات · {today}</div></td></tr>
{''.join(blocks)}
<tr><td style="padding:22px 24px"><a href="{SITE}/saudi-laws/" style="display:inline-block;background:#1E4FA8;color:#fff;text-decoration:none;font-weight:700;padding:12px 20px;border-radius:12px">تصفح مكتبة الأنظمة</a></td></tr>
<tr><td style="padding:16px 24px 22px;background:#F4F6FB;color:#6b7280;font-size:12px;line-height:1.9">
المحتوى توعوي عام، والمرجع في النصوص هو مصدرها الرسمي (هيئة الخبراء وجريدة أم القرى).<br>
وصلتك هذه الرسالة لأن لك حسابًا في <a href="{SITE}/" style="color:#1E4FA8">arablawyers.xyz</a>.
<a href="{E(unsub_url)}" style="color:#1E4FA8">إيقاف هذه الرسائل</a></td></tr>
</table></td></tr></table></body></html>'''
    return body, "\n".join(text)


def recipients(mode, owners_only):
    import firebase_admin
    from firebase_admin import auth as fauth, credentials, firestore
    sa = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "")
    if not sa:
        raise SystemExit("FIREBASE_SERVICE_ACCOUNT غير مضبوط")
    firebase_admin.initialize_app(credentials.Certificate(json.loads(sa)))
    db = firestore.client()
    prefs = {d.id: (d.to_dict() or {}).get("news") for d in db.collection("users").stream()}
    owners = set(json.loads((ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    out = []
    page = fauth.list_users()
    while page:
        for u in page.users:
            if not u.email or u.disabled or not u.email_verified:
                continue
            em = u.email.strip().lower()
            if owners_only:
                if hashlib.sha256(em.encode()).hexdigest() in owners:
                    out.append((u.display_name or "", em))
                continue
            p = prefs.get(u.uid)
            if p is True or (mode == "all" and p is not False):
                out.append((u.display_name or "", em))
        page = page.get_next_page()
    return out


def send(rcpts, subj, body_html, body_txt, unsub_url):
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 587)
    user, pw, frm = os.environ["SMTP_USER"], os.environ["SMTP_PASS"], os.environ["MAIL_FROM"]
    s = smtplib.SMTP(host, port, timeout=60)
    s.starttls()
    s.login(user, pw)
    ok = fail = 0
    for i, (name, em) in enumerate(rcpts):
        m = EmailMessage()
        m["Subject"] = subj
        m["From"] = formataddr((BRAND, frm))
        m["To"] = formataddr((name, em)) if name else em
        m["Message-ID"] = make_msgid(domain=frm.split("@")[-1])
        m["List-Unsubscribe"] = f"<{unsub_url}>"
        m.set_content(body_txt)
        m.add_alternative(body_html, subtype="html")
        try:
            s.send_message(m)
            ok += 1
        except Exception as e:
            fail += 1
            print(f"  تعذر الإرسال إلى المستلم {i + 1}: {type(e).__name__}", file=sys.stderr)
        if (i + 1) % 50 == 0:
            time.sleep(2)
    s.quit()
    return ok, fail


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--preview")
    g.add_argument("--test", action="store_true")
    g.add_argument("--send", action="store_true")
    ap.add_argument("--base")
    a = ap.parse_args()
    cfg = json.loads((ROOT / "content/auth.json").read_text(encoding="utf-8"))
    mode = cfg.get("newsletter") or "off"
    base = base_commit(a.base)
    new = collect(base)
    total = sum(len(v) for v in new.values())
    print(f"المقارنة من {base[:9]}: " + ", ".join(f"{k}={len(v)}" for k, v in new.items()))
    unsub = f"{SITE}/account?unsub=1"
    if not total and not a.test:
        print("لا جديد؛ لا إرسال.")
        if a.send:
            git("tag", "-f", TAG, "HEAD")
        return
    if not total:  # اختبار بلا جديد: آخر 3 كبسولات
        new = collect(git("rev-list", "-n1", "--before=3 days ago", "HEAD").strip() or base)
    subj = subject(new)
    body_html, body_txt = render(new, unsub)
    if a.preview:
        Path(a.preview).write_text(body_html, encoding="utf-8")
        print("العنوان:", subj, "\nكُتبت المعاينة في", a.preview)
        return
    if mode == "off" and a.send:
        print("newsletter = off في content/auth.json؛ لا إرسال.")
        return
    rc = recipients(mode, owners_only=a.test)
    print(f"المستلمون: {len(rc)}")
    if not rc:
        if a.send:
            git("tag", "-f", TAG, "HEAD")
        return
    ok, fail = send(rc, ("[تجربة] " if a.test else "") + subj, body_html, body_txt, unsub)
    print(f"أُرسلت {ok}، وتعذر {fail}.")
    if a.send and ok:
        git("tag", "-f", TAG, "HEAD")
    if fail and not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
