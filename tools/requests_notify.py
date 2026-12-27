"""تنبيه المالك بطلبات الخدمة الجديدة (Firestore requests/{id}) برسالة بريد واحدة تجمعها.

  python3 tools/requests_notify.py           # يرسل التنبيه ثم يعلّم الطلبات notified=true
  python3 tools/requests_notify.py --dry     # يعدّ الطلبات الجديدة فقط دون إرسال

لا يعمل إلا إذا كانت live=true في content/services.json. المستلمون: حسابات المالك (بصمات owners في content/auth.json)
الموثقة في Firebase. الرسالة لا تحمل تفاصيل الطلب ولا جوال العميل؛ تُقرأ من تبويب «طلبات الخدمة» في /owner.
"""
import argparse
import hashlib
import json
import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND = "الطلحي للمحاماة"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    sv = json.loads((ROOT / "content/services.json").read_text(encoding="utf-8"))
    if not sv.get("live"):
        print("الخدمات غير مفعّلة (live=false)، لا شيء يُفحص.")
        return
    sa = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "")
    if not sa:
        raise SystemExit("FIREBASE_SERVICE_ACCOUNT غير مضبوط")
    import firebase_admin
    from firebase_admin import auth as fauth, credentials, firestore
    firebase_admin.initialize_app(credentials.Certificate(json.loads(sa)))
    db = firestore.client()
    names = {s["id"]: s["title"] for s in sv["services"]} | {"support": "بلاغ عن الموقع"}
    new = [d for d in db.collection("requests").where("status", "==", "new").stream() if not (d.to_dict() or {}).get("notified")]
    print(f"طلبات جديدة لم يُنبَّه إليها: {len(new)}")
    if not new or a.dry:
        return
    owners = set(json.loads((ROOT / "content/auth.json").read_text(encoding="utf-8")).get("owners") or [])
    to, page = [], fauth.list_users()
    while page:
        for u in page.users:
            if u.email and u.email_verified and not u.disabled and hashlib.sha256(u.email.strip().lower().encode()).hexdigest() in owners:
                to.append(u.email.strip().lower())
        page = page.get_next_page()
    if not to:
        raise SystemExit("لا حساب مالك موثق في Firebase")
    lines = []
    for d in new:
        x = d.to_dict()
        at = x.get("at")
        lines.append(f"- {names.get(x.get('svc'), x.get('svc'))}: {x.get('subject', '')}" + (f" ({at:%Y-%m-%d %H:%M} UTC)" if at else ""))
    body = (f"وصل {len(new)} طلب خدمة جديد:\n\n" + "\n".join(lines) +
            "\n\nالتفاصيل وبيانات التواصل وتغيير الحالة في لوحة المالك: https://arablawyers.xyz/owner#rq\n")
    frm = os.environ["MAIL_FROM"]
    m = EmailMessage()
    m["Subject"] = f"طلبات خدمة جديدة ({len(new)}) | {BRAND}"
    m["From"] = formataddr((BRAND, frm))
    m["To"] = ", ".join(sorted(set(to)))
    m["Message-ID"] = make_msgid(domain=frm.split("@")[-1])
    m.set_content(body)
    s = smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT") or 587), timeout=60)
    s.starttls()
    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
    s.send_message(m)
    s.quit()
    b = db.batch()
    for d in new:
        b.update(d.reference, {"notified": True})
    b.commit()
    print("أُرسل التنبيه وعُلّمت الطلبات.")


if __name__ == "__main__":
    main()
