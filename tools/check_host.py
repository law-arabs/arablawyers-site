"""فحص الموقع قبل نقل الاستضافة وبعده.

python3 tools/check_host.py --limits           حدود Cloudflare على _site (عدد الملفات وحجم الملف)
python3 tools/check_host.py --manifest m.json  بصمات كل روابط sitemap.xml وملفات أساسية من _site
python3 tools/check_host.py --base <عنوان> --from m.json   يطلبها من العنوان ويطابق بصماتها
"""
import argparse, collections, concurrent.futures as cf, gzip, hashlib, json, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "_site"
MAX_FILES, WARN_FILES, MAX_SIZE = 100_000, 90_000, 25 * 1024 * 1024
EXTRA = ["/robots.txt", "/sitemap.xml", "/feed.xml", "/ls/meta.json", "/ds/n.json", "/data/owner-stats.json",
         "/admin/", "/.well-known/security.txt", "/static/style.css", "/account", "/owner"]

WARNING = "عدد الملفات يقترب من حد Cloudflare (100,000)؛ وسّع التجميع في tools/pack.py قبل أي دفعة جديدة"


def count():
    """عدد الملفات في كل قسم، الأكثر أولًا."""
    c = collections.Counter("/".join(f.relative_to(SITE).parts[:-1][:2]) or "/" for f in SITE.rglob("*") if f.is_file())
    return dict(c.most_common())


def room(src):
    c = json.loads(Path(src).read_text(encoding="utf-8"))["files"]
    n = sum(c.values())
    print(f"files: {n} / {MAX_FILES}، والمتبقي {MAX_FILES - n}")
    print("\n".join(f"{v:>7} {k}" for k, v in list(c.items())[:20]))
    if n > WARN_FILES:
        print(f"::error::{WARNING}")
    return n <= WARN_FILES


def limits():
    files = [f for f in SITE.rglob("*") if f.is_file()]
    big = [f for f in files if f.stat().st_size > MAX_SIZE]
    print(f"files: {len(files)} / {MAX_FILES}")
    if len(files) > WARN_FILES:
        print(f"::warning::{WARNING}")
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


def rulings():
    """ثلاثة أحكام يركب العامل cloudflare/worker.js صفحاتها، فلا ملف لها يُطابق."""
    f = SITE / "hukm/index.json"
    ks = json.loads(f.read_text(encoding="utf-8"))["d"][0] if f.is_file() else []
    return [ks[0], ks[len(ks) // 2], ks[-1]] if ks else []


def bog():
    """وثلاثة من أحكام ديوان المظالم (tools/bog_full.py)."""
    f = SITE / "sitemap-bog.xml"
    ks = re.findall(r"/bog/([0-9a-f]{10})<", f.read_text(encoding="utf-8")) if f.is_file() else []
    return [ks[0], ks[len(ks) // 2], ks[-1]] if ks else []


def packed():
    """بصمات نصوص من أجزاء tools/pack.py، يعيدها العامل بروابطها الأصلية."""
    out = {}
    for f in sorted((SITE / "pk").glob("*.json.gz"))[::100]:
        k, t = next(iter(json.loads(gzip.decompress(f.read_bytes())).items()))
        out[f"/ds/p/{k}.txt"] = hashlib.sha256(t.encode()).hexdigest()
    return out


def manifest(out):
    """بصمة كل صفحة منشورة، ليفحص الموقع الحي في مهمة مستقلة لا تؤخر النشر التالي."""
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
    paths = [urllib.parse.urlsplit(x.text.strip()).path or "/" for x in ET.parse(SITE / "sitemap.xml").iter(ns)]
    paths = list(dict.fromkeys(urllib.parse.quote(urllib.parse.unquote(p)) for p in paths + EXTRA if local(p).is_file()))
    Path(out).write_text(json.dumps({"home": local("/").read_text(encoding="utf-8"), "hukm": rulings(), "bog": bog(), "files": count(), "sha": {p: digest(local(p).read_bytes()) for p in paths} | packed()}), encoding="utf-8")
    print(f"manifest: {len(paths)}")
    return True


def digest(body):
    # سكربتا كشف الروبوتات والإحصاء تحقنهما Cloudflare عند التقديم، وليسا من الموقع
    body = re.sub(rb"<script[^>]*>(?:(?!</script>).)*?/cdn-cgi/(?:(?!</script>).)*?</script>", b"", body, flags=re.S)
    body = re.sub(rb'<script[^>]*\ssrc="https://static\.cloudflareinsights\.com/[^>]*></script>\n?', b"", body)
    return hashlib.sha256(body).hexdigest()


def check(base, src, wait=0):
    M = json.loads(Path(src).read_text(encoding="utf-8"))
    paths, sha = list(M["sha"]), M["sha"]
    first = get(base, "/")
    if first[0] != 200:
        print(f"home page: {first[0]} {first[2][:300]!r}")
        return False

    # النسخة الجديدة لا تصل إلى الموقع الحي فورًا بعد النشر
    end = time.time() + wait
    while digest(first[2]) != sha["/"] and time.time() < end:
        time.sleep(15)
        first = get(base, "/")
    if digest(first[2]) != sha["/"]:
        got = first[2].decode("utf-8", "replace")
        i = next((i for i, (x, y) in enumerate(zip(got, M["home"])) if x != y), 0)
        print(f"home differs at {i}:\n  live:  {got[max(0, i - 80):i + 200]!r}\n  built: {M['home'][max(0, i - 80):i + 200]!r}")

    dead = 0
    for sec, dir_, mark, k in [("hukm", "j", "نص الحكم", k) for k in M.get("hukm", [])] + [("bog", "b", "المدونات القضائية", k) for k in M.get("bog", [])]:
        page, text = get(base, f"/{sec}/{k}"), get(base, f"/ds/p/{dir_}/{k}.txt")
        ok = page[0] == text[0] == 200 and f"/{sec}/{k}".encode() in page[2] and mark.encode() in page[2] and len(text[2]) > 100
        dead += not ok
        print(f"ruling {k}: {'ok' if ok else f'{page[0]} {text[0]}'}")

    def one(p):
        code, url, body = get(base, p)
        if code != 200 or urllib.parse.unquote(urllib.parse.urlsplit(url).path) != urllib.parse.unquote(p):
            return f"{code} {p} -> {url}"
        return None if digest(body) == sha[p] else f"differs {p}"

    with cf.ThreadPoolExecutor(8) as ex:
        again = [p for p, x in zip(paths, ex.map(one, paths)) if x]
        if again and wait:
            time.sleep(30)
        bad = [x for x in ex.map(one, again) if x]
    if get(base, "/no-such-page-check")[0] != 404:
        bad.append("404 page: wrong status")
    print(f"checked: {len(paths)}, failed: {len(bad)}")
    print("\n".join(bad[:30]))
    return not bad and not dead


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--limits", action="store_true")
    a.add_argument("--manifest")
    a.add_argument("--room", help="يفشل إذا قلّ المتبقي من حد الملفات عن 10,000")
    a.add_argument("--base")
    a.add_argument("--from", dest="src", default="manifest.json")
    a.add_argument("--wait", type=int, default=0, help="ثوانٍ لانتظار وصول النسخة الجديدة")
    o = a.parse_args()
    ok = (room(o.room) if o.room else True) and (limits() if o.limits else True) and (manifest(o.manifest) if o.manifest else True) and (check(o.base.rstrip("/"), o.src, o.wait) if o.base else True)
    sys.exit(0 if ok else 1)
