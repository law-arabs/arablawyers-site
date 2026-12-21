#!/usr/bin/env python3
"""يولّد صور أغلفة المقالات (1200×630) بهوية الموقع وأيقونة الموضوع، ومع صورة أصلية للمحامي سامي تختلف بحسب نوع المقال (عدا المقالات المصرية).

الاستخدام: python3 tools/covers.py          (يولّد الأغلفة الناقصة فقط)
           python3 tools/covers.py --all    (يعيد توليد الكل)
المخرجات: static/img/covers/<slug>.jpg — يستخدمها build.py تلقائيًا غلافًا للمقال وصورةً للمشاركة.
يتطلب Chrome أو Chromium (google-chrome) وPillow.
"""
import re, sys, zlib, base64, html, shutil, subprocess, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bgthemes import bg_svg, THEMES as BG_THEMES

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static/img/covers"
FONTS = ROOT / "static/fonts"
CATS = {"egyptian-law": "القانون المصري", "civil-law": "القانون المدني", "labor-law": "نظام العمل", "criminal-law": "القانون الجنائي",
        "commercial-law": "القانون التجاري", "saudi-regulations": "الأنظمة السعودية", "family-law": "الأحوال الشخصية", "bankruptcy-law": "الإفلاس",
        "administrative-law": "القانون الإداري"}
# أيقونات خلفية حسب التصنيف (SVG بسيطة بخط ذهبي)
ICONS = {
    "civil-law": '<path d="M100 20v160M60 180h80M30 60h140M30 60l-25 60h50zM170 60l-25 60h50z"/><circle cx="100" cy="20" r="8"/>',
    "labor-law": '<rect x="30" y="70" width="140" height="100" rx="10"/><path d="M75 70V45h50v25M30 110h140"/>',
    "criminal-law": '<path d="M100 15l70 25v55c0 45-30 75-70 90-40-15-70-45-70-90V40z"/><path d="M70 100l22 22 40-45"/>',
    "commercial-law": '<path d="M20 180h160M35 180V90M75 180V60M115 180V100M155 180V40"/><path d="M30 80l45-30 40 35 45-50"/>',
    "saudi-regulations": '<path d="M50 15h75l35 35v135H50z"/><path d="M125 15v35h35M70 80h70M70 110h70M70 140h45"/>',
}
ICONS["family-law"] = ICONS["civil-law"]
ICONS["bankruptcy-law"] = ICONS["labor-law"]
ICONS["administrative-law"] = ICONS["saudi-regulations"]
ICONS["egyptian-law"] = ICONS["civil-law"]
THEMES = [("#0B1B33", "#1a3462"), ("#0d2236", "#1d4a5e"), ("#141a38", "#33295a"), ("#0B1B33", "#263f6b")]


# خلفية تعبّر عن موضوع المقال: من حقل theme في الرأس، وإلا بالكلمات المفتاحية، وإلا بحسب التصنيف
KEYWORDS = [("consumer", ["مستهلك", "متجر", "شراء", "consumer"]), ("cooperative", ["تعاوني", "cooperative"]),
            ("cyber", ["إلكتروني", "ابتزاز", "سيبر", "cyber", "بيانات"]), ("realestate", ["إيجار", "عقار", "rent", "real-estate"]),
            ("traffic", ["مرور", "مركب", "سيارة", "traffic"]), ("family", ["أسرة", "أحوال شخصية", "زواج", "طلاق", "منزلية", "domestic"]),
            ("money", ["مالية", "مشتريات", "منافسات", "ضريب", "تنفيذ", "دين", "procurement", "financial", "enforcement"]),
            ("work", ["عمل", "عامل", "توطين", "استقالة", "labor", "saudization"]), ("health", ["صح", "طب", "health"]),
            ("travel", ["سفر", "طيران", "travel"])]
CAT_THEME = {"labor-law": "work", "commercial-law": "money", "criminal-law": "court", "civil-law": "court",
             "family-law": "family", "bankruptcy-law": "money", "saudi-regulations": "court", "administrative-law": "court", "egyptian-law": "court"}


TYPE_PHOTOS = {}  # لقطات أصلية للمحامي سامي لكل نوع موضوع: static/img/sami/type/<theme>.jpg


def theme_for(a):
    t = (a.get("theme") or "").strip()
    if t in BG_THEMES or t == "fire":
        return t
    hay = a["title"] + " " + a["slug"]
    for th, kws in KEYWORDS:
        if any(k in hay for k in kws):
            return th
    return CAT_THEME.get(a.get("category"), "court")


def b64(p):
    return base64.b64encode(p.read_bytes()).decode()


def meta(f):
    s = f.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?", s, re.S)
    import yaml
    d = {k: ("" if v is None else str(v)) for k, v in (yaml.safe_load(m.group(1)) or {}).items()}
    d["slug"] = f.stem
    return d


def html_for(a, fonts, cuts):
    h = zlib.crc32(a["slug"].encode())
    photo = h % 2
    layout = (h // 2) % 3
    c1, c2 = THEMES[(h // 6) % len(THEMES)]
    icon = ICONS.get(a.get("category"), ICONS["saudi-regulations"])
    cat = CATS.get(a.get("category"), "")
    title = html.escape(a["title"])
    eg = a.get("jurisdiction") == "eg"
    name = "إعداد: فريق الطلحي للمحاماة"
    role = ("توعية قانونية بالأنظمة" if eg else "المحامي سامي الطلحي · ترخيص 45232")
    site = "arablawyers.xyz" + ("" if eg else " · 0533349886")
    n = len(a["title"])
    fs = 58 if n < 38 else 50 if n < 55 else 44 if n < 70 else 38
    # بلا صورة شخصية (قرار المالك 16 ديسمبر 2026): شارة دائرية فيها أيقونة الموضوع وشعار الموقع
    if eg or len(cuts) < 2:
        ph = (f'<div class="emb"><svg viewBox="0 0 200 200">{icon}</svg></div>'
              f'<img class="logo" src="data:image/png;base64,{cuts[0]}">')
    else:  # صورة المحامي سامي الأصلية بحسب نوع المقال (بطلب المالك 21 ديسمبر 2026): لقطة مختلفة لكل موضوع، دون أي تعديل للوجه
        tp = TYPE_PHOTOS.get(theme_for(a)) or cuts[1]
        ph = (f'<div class="pcard"><img class="pp" src="data:image/jpeg;base64,{tp}"></div>'
              f'<div class="pemb"><svg viewBox="0 0 200 200">{icon}</svg></div>'
              f'<img class="logo lg2" src="data:image/png;base64,{cuts[0]}">')
    deco = '<div class="arc"></div>' if layout == 0 else ('<div class="slab"></div>' if layout == 2 else "")
    return f"""<html dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:Cairo;font-weight:800;src:url(data:font/woff2;base64,{fonts['c8']})}}
@font-face{{font-family:Cairo;font-weight:600;src:url(data:font/woff2;base64,{fonts['c6']})}}
@font-face{{font-family:Cairo;font-weight:800;src:url(data:font/woff2;base64,{fonts['l8']});unicode-range:U+0000-00FF}}
@font-face{{font-family:Cairo;font-weight:600;src:url(data:font/woff2;base64,{fonts['l6']});unicode-range:U+0000-00FF}}
*{{box-sizing:border-box}}
body{{margin:0;width:1200px;height:630px;overflow:hidden;position:relative;font-family:Cairo;color:#fff;
background:radial-gradient(circle at 80% 15%,rgba(201,162,77,.22),transparent 45%),linear-gradient(135deg,{c1},{c2})}}
body:before{{content:"";position:absolute;inset:0;background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.03) 0 2px,transparent 2px 16px)}}
.bgart{{position:absolute;inset:0;width:100%;height:100%;z-index:0;opacity:.95}}
.frame{{position:absolute;inset:16px;border:2px solid rgba(201,162,77,.55);border-radius:6px;pointer-events:none;z-index:5}}
.icon{{position:absolute;right:430px;top:150px;width:330px;height:330px;opacity:.07;z-index:0}}
.icon svg{{width:100%;height:100%;fill:none;stroke:#C9A24D;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}}
.arc{{position:absolute;left:40px;bottom:-120px;width:440px;height:600px;border-radius:220px 220px 0 0;background:linear-gradient(180deg,rgba(201,162,77,.35),rgba(201,162,77,.08));border:3px solid rgba(201,162,77,.7);z-index:1}}
.slab{{position:absolute;left:0;top:0;bottom:0;width:470px;background:linear-gradient(180deg,rgba(201,162,77,.28),rgba(201,162,77,.06));clip-path:polygon(0 0,100% 0,80% 100%,0 100%);z-index:1}}
.emb{{position:absolute;left:85px;top:115px;width:380px;height:380px;border-radius:50%;border:4px solid #C9A24D;background:radial-gradient(circle at 50% 35%,rgba(43,74,124,.9),rgba(11,27,51,.95));box-shadow:0 0 0 16px rgba(201,162,77,.12),0 24px 60px rgba(0,0,0,.45);z-index:2;display:flex;align-items:center;justify-content:center}}
.emb svg{{width:210px;height:210px;fill:none;stroke:#E6C87F;stroke-width:7;stroke-linecap:round;stroke-linejoin:round}}
.logo{{position:absolute;left:230px;top:450px;width:90px;height:90px;border-radius:50%;border:3px solid #C9A24D;z-index:3;background:#0A1730}}
.circle{{position:absolute;left:60px;top:85px;width:430px;height:430px;border-radius:50%;overflow:hidden;border:6px solid #C9A24D;background:radial-gradient(circle at 50% 30%,#2b4a7c,#0B1B33);box-shadow:0 0 0 14px rgba(201,162,77,.15),0 20px 50px rgba(0,0,0,.4);z-index:2}}
.circle img{{position:absolute;left:50%;transform:translateX(-50%);top:30px;height:470px}}
.circle img.pp{{left:0;top:0;transform:none;width:100%;height:100%;object-fit:cover}}
.pcard{{position:absolute;left:62px;top:58px;width:410px;height:514px;border-radius:205px 205px 26px 26px;overflow:hidden;border:6px solid #C9A24D;background:#0B1B33;box-shadow:0 0 0 12px rgba(201,162,77,.14),0 24px 60px rgba(0,0,0,.45);z-index:2}}
.pcard img.pp{{width:100%;height:100%;object-fit:cover;object-position:50% 18%;display:block}}
.pcard:after{{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 62%,rgba(8,19,38,.55))}}
.pemb{{position:absolute;left:392px;top:46px;width:104px;height:104px;border-radius:50%;border:3px solid #C9A24D;background:radial-gradient(circle at 50% 35%,#1d3c6e,#0B1B33);z-index:3;display:flex;align-items:center;justify-content:center;box-shadow:0 8px 24px rgba(0,0,0,.4)}}
.pemb svg{{width:62px;height:62px;fill:none;stroke:#E6C87F;stroke-width:9;stroke-linecap:round;stroke-linejoin:round}}
.logo.lg2{{left:222px;top:520px;width:86px;height:86px}}
.txt{{position:absolute;right:60px;top:56px;bottom:56px;width:640px;display:flex;flex-direction:column;z-index:3}}
.tag{{align-self:flex-start;background:#C9A24D;color:#0B1B33;font-weight:800;font-size:24px;padding:2px 22px;border-radius:999px}}
h1{{font-size:{fs}px;line-height:1.45;margin:22px 0 0;font-weight:800;text-shadow:0 2px 12px rgba(0,0,0,.3)}}
.bar{{width:120px;height:5px;background:#C9A24D;border-radius:3px;margin:22px 0 0}}
.who{{margin-top:auto}}
.name{{font-size:30px;font-weight:800;color:#e2c27a}}
.role{{font-size:22px;font-weight:600;color:#d6dbe6;margin-top:-4px}}
.site{{font-size:20px;color:#C9A24D;direction:ltr;text-align:right;margin-top:6px;font-weight:600}}
</style></head><body>
{bg_svg(theme_for(a), 1200, 630)}<div class="frame"></div>{deco}{ph}
<div class="txt"><span class="tag">{cat}</span><h1>{title}</h1><div class="bar"></div>
<div class="who"><div class="name">{name}</div><div class="role">{role}</div><div class="site">{site}</div></div></div>
</body></html>"""


def custom(a):
    return str(a.get("custom_images", "")).strip().lower() in ("true", "1", "yes")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    regen = "--all" in sys.argv
    arts = [meta(f) for f in sorted((ROOT / "content/articles").glob("*.md"))]
    # custom_images: true في رأس المقال = غلاف مصمم يدويًا (مشهد مولّد + هوية)؛ لا يُعاد توليده ولو مع --all
    todo = [a for a in arts if not custom(a) and (regen or not (OUT / f"{a['slug']}.jpg").exists())]
    if not todo:
        print("no new covers")
        return
    fonts = {"c8": b64(FONTS / "cairo-arabic-800-normal.woff2"), "c6": b64(FONTS / "cairo-arabic-600-normal.woff2"),
             "l8": b64(FONTS / "cairo-latin-800-normal.woff2"), "l6": b64(FONTS / "cairo-latin-600-normal.woff2")}
    cuts = [b64(ROOT / "static/img/logo-300.png"), b64(ROOT / "static/img/sami/sami-portrait.jpg")]
    TYPE_PHOTOS.update({f.stem: b64(f) for f in (ROOT / "static/img/sami/type").glob("*.jpg")})
    from PIL import Image
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or "/opt/pw-browsers/chromium/chrome-linux64/chrome"
    with tempfile.TemporaryDirectory() as td:
        for a in todo:
            hf = Path(td) / "c.html"
            hf.write_text(html_for(a, fonts, cuts), encoding="utf-8")
            png = Path(td) / "c.png"
            subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1200,630", "--virtual-time-budget=2000",
                            f"--screenshot={png}", hf.as_uri()], check=True, capture_output=True)
            Image.open(png).convert("RGB").crop((0, 0, 1200, 630)).save(OUT / f"{a['slug']}.jpg", quality=84, optimize=True, progressive=True)
            print("cover", a["slug"])

if __name__ == "__main__":
    main()
