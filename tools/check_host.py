"""فحص الموقع قبل نقل الاستضافة وبعده.

python3 tools/check_host.py --limits           حدود Cloudflare على _site (عدد الملفات وحجم الملف)
python3 tools/check_host.py --base <عنوان>     يطلب كل روابط sitemap.xml وملفات أساسية من العنوان، ويطابق محتواها مع _site
"""
import argparse, concurrent.futures as cf, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "_site"
MAX_FILES, WARN_FILES, MAX_SIZE = 100_000, 85_000, 25 * 1024 * 1024
EXTRA = ["/robots.txt", "/sitemap.xml", "/feed.xml", "/ls/meta.json", "/ds/n.json", "/data/owner-stats.json",
         "/admin/", "/.well-known/security.txt", "/static/style.css", "/account", "/owner"]


def limits():
    files = [f for f in SITE.rglob("*") if f.is_file()]
    big = [f for f in files if f.stat().st_size > MAX_SIZE]
    print(f"files: {len(files)} / {MAX_FILES}")
    if len(files) > WARN_FILES:
        print("::warning::عدد الملفات يقترب من حد Cloudflare؛ انقل النصوص إلى قاعدة بيانات")
    for f in big:
        print("too big:", f)
    return not big and len(files) <= MAX_FILES


def local(path):
    rel = urllib.parse.unquote(path).lstrip("/")
    if path.endswith("/"):
        return SITE / rel / "index.html"
    f = SITE / rel
    return f if f.is_file() else SITE / f"{rel}.html"


def get(base, path):
    # Cloudflare ترفض المعرّف الافتراضي لمكتبة بايثون (403)، فتُعرّف الأداة نفسها باسمها
    req = urllib.request.Request(base + path, headers={"User-Agent": "arablawyers-site-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.geturl(), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.url, e.read()
    except OSError as e:
        return 0, str(e), b""


def check(base, wait=0):
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
    paths = [urllib.parse.urlsplit(x.text.strip()).path or "/" for x in ET.parse(SITE / "sitemap.xml").iter(ns)]
    paths = list(dict.fromkeys(urllib.parse.quote(urllib.parse.unquote(p)) for p in paths + EXTRA if local(p).is_file()))
    first = get(base, "/")
    if first[0] != 200:
        print(f"home page: {first[0]} {first[2][:300]!r}")
        return False

    # النسخة الجديدة لا تصل إلى الموقع الحي فورًا بعد النشر
    end = time.time() + wait
    while time.time() < end and get(base, "/")[2] != (SITE / "index.html").read_bytes():
        time.sleep(15)

    def one(p):
        code, url, body = get(base, p)
        if code != 200 or urllib.parse.unquote(urllib.parse.urlsplit(url).path) != urllib.parse.unquote(p):
            return f"{code} {p} -> {url}"
        return None if body == local(p).read_bytes() else f"differs {p}"

    with cf.ThreadPoolExecutor(8) as ex:
        again = [p for p, x in zip(paths, ex.map(one, paths)) if x]
        if again and wait:
            time.sleep(30)
        bad = [x for x in ex.map(one, again) if x]
    if get(base, "/no-such-page-check")[0] != 404:
        bad.append("404 page: wrong status")
    print(f"checked: {len(paths)}, failed: {len(bad)}")
    print("\n".join(bad[:30]))
    return not bad


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--limits", action="store_true")
    a.add_argument("--base")
    a.add_argument("--wait", type=int, default=0, help="ثوانٍ لانتظار وصول النسخة الجديدة")
    o = a.parse_args()
    ok = (limits() if o.limits else True) and (check(o.base.rstrip("/"), o.wait) if o.base else True)
    sys.exit(0 if ok else 1)
