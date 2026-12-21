#!/usr/bin/env python3
"""إشعار محركات البحث (Bing وYandex وغيرهما عبر IndexNow) بالصفحات الجديدة أو المعدلة بعد النشر.

مجاني ولا يحتاج حسابًا. يقرأ _site/sitemap.xml ويرسل الصفحات التي تاريخ تعديلها اليوم أو أمس،
أو كل الصفحات مع --all. ملف المفتاح يُنشر في جذر الموقع باسم <المفتاح>.txt.
الاستخدام بعد النشر: python3 tools/indexnow.py [--all]
"""
import json, re, sys, datetime, urllib.request
from pathlib import Path

KEY = "8efa954ddd22fb4c63a984c1c7bc7f14"
HOST = "arablawyers.xyz"
SITE = "https://" + HOST
ROOT = Path(__file__).resolve().parent.parent


def urls(all_=False):
    sm = (ROOT / "_site" / "sitemap.xml").read_text(encoding="utf-8")
    today = datetime.date.today()
    keep = {str(today), str(today - datetime.timedelta(days=1))}
    out = []
    for loc, lm in re.findall(r"<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?", sm):
        if all_ or (lm and lm[:10] in keep):
            out.append(loc)
    return out


def main():
    us = urls("--all" in sys.argv)
    if not us:
        print("لا صفحات جديدة")
        return
    for i in range(0, len(us), 10000):
        body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": us[i:i + 10000]}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print("IndexNow", r.status, len(us[i:i + 10000]))
        except Exception as e:  # لا يوقف النشر
            print("IndexNow فشل:", e)


if __name__ == "__main__":
    main()
