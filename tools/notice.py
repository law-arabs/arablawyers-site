"""إشعار لمرة واحدة لكل أصحاب الحسابات الموثقة: تحديث سياسة الخصوصية وجهة التحكم في البيانات.

  python3 tools/notice.py --count   # يعدّ المستلمين فقط، دون أي إرسال
  python3 tools/notice.py --test    # يرسل لحسابات المالك فقط (بصمات owners)
  python3 tools/notice.py --send    # يرسل لكل الحسابات الموثقة غير الموقوفة
"""
import argparse
import hashlib
import json
import os
import smtplib
import sys
import time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from html import escape as E
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND = "كبسولات قانونية"
SUBJECT = "تحديث سياسة الخصوصية في \"كبسولات قانونية\""
TEXT = """مرحبًا {name}،

حدّثنا سياسة الخصوصية في موقع "كبسولات قانونية" (المحامون العرب سابقًا) بتاريخ 17 ديسمبر 2026، وصار المحامي سامي شاكر الطلحي، المرخص بمزاولة مهنة المحاماة برقم 45232، هو جهة التحكم في بياناتك الشخصية التي يعالجها الموقع.

لم يتغير ما نجمعه من بيانات ولا الغرض من معالجتها. والسياسة كاملة في: https://arablawyers.xyz/privacy

ويمكنك من صفحة "حسابي" الاطلاع على بياناتك أو حذف حسابك أو إيقاف رسائل الجديد: https://arablawyers.xyz/account

مع التحية،
فريق "كبسولات قانونية"
"""


def html(text):
    paras = "".join(f'<p style="margin:0 0 14px">{E(p).replace(chr(10), "<br>")}</p>' for p in text.strip().split("\n\n"))
    for u in ("https://arablawyers.xyz/privacy", "https://arablawyers.xyz/account"):
        paras = paras.replace(u, f'<a href="{u}" style="color:#1E4FA8">{u}</a>')
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><body style="margin:0;background:#F4F6FA">'
            f'<div dir="rtl" style="max-width:600px;margin:0 auto;padding:24px;font:16px/1.8 Tahoma,Arial,sans-serif;color:#1A2433;background:#fff">'
            f'{paras}</div></body></html>')


def recipients(owners_only):
    import firebase_admin
    from firebase_admin import auth as fauth, credentials
    sa = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "")
    if not sa:
        raise SystemExit("FIREBASE_SERVICE_ACCOUNT غير مضبوط")
    firebase_admin.initialize_app(credentials.Certificate(json.loads(sa)))
    owners = set(json.loads((ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    out, seen = [], set()
    page = fauth.list_users()
    while page:
        for u in page.users:
            if not u.email or u.disabled or not u.email_verified:
                continue
            em = u.email.strip().lower()
            if em in seen:
                continue
            if owners_only and hashlib.sha256(em.encode()).hexdigest() not in owners:
                continue
            seen.add(em)
            out.append((u.display_name or "", em))
        page = page.get_next_page()
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--count", action="store_true")
    g.add_argument("--test", action="store_true")
    g.add_argument("--send", action="store_true")
    a = ap.parse_args()
    rc = recipients(owners_only=a.test)
    print(f"المستلمون: {len(rc)}")
    if a.count or not rc:
        return
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 587)
    frm = os.environ["MAIL_FROM"]
    s = smtplib.SMTP(host, port, timeout=60)
    s.starttls()
    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
    ok = fail = 0
    for i, (name, em) in enumerate(rc):
        body = TEXT.format(name=name.strip() or "بك")
        m = EmailMessage()
        m["Subject"] = ("[تجربة] " if a.test else "") + SUBJECT
        m["From"] = formataddr((BRAND, frm))
        m["To"] = formataddr((name, em)) if name else em
        m["Message-ID"] = make_msgid(domain=frm.split("@")[-1])
        m.set_content(body)
        m.add_alternative(html(body), subtype="html")
        try:
            s.send_message(m)
            ok += 1
        except Exception as e:
            fail += 1
            print(f"  تعذر الإرسال إلى المستلم {i + 1}: {type(e).__name__}", file=sys.stderr)
        if (i + 1) % 50 == 0:
            time.sleep(2)
    s.quit()
    print(f"أُرسلت {ok}، وتعذر {fail}.")
    if fail and not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
