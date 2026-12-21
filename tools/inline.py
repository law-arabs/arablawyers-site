#!/usr/bin/env python3
"""يولّد صورًا داخلية مشوّقة لكل مقال، تُدرج تلقائيًا في متنه عبر build.py:
  - <slug>-summary.jpg : ملخص مصوّر (أبرز النقاط، أو الأسئلة التي يجيب عنها المقال، أو محاوره) يظهر بعد الافتتاحية.
  - <slug>-s<N>.jpg    : فاصل مصوّر لعنوان القسم رقم N (بحسب موضوع المقال) يظهر فوق القسم.
المخرجات في static/img/inline/. الاستخدام: python3 tools/inline.py [--all]
"""
import re, sys, zlib, html, shutil, subprocess, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from covers import meta, b64, theme_for, CATS, FONTS, ROOT  # noqa: E402
from bgthemes import bg_svg, THEMES as BG_THEMES, P as ICON_PATHS  # noqa: E402

OUT = ROOT / "static/img/inline"
import base64 as _b64
LOGO = _b64.b64encode((ROOT / "static/img/logo-300.png").read_bytes()).decode()
SAMI = _b64.b64encode((ROOT / "static/img/sami/sami-portrait-300.jpg").read_bytes()).decode()  # صورة المحامي الأصلية (21 ديسمبر 2026)  # شعار الموقع بدل الصورة الشخصية (قرار المالك 16 ديسمبر 2026)
SKIP_SECTIONS = ("أسئلة شائعة", "السند النظامي")
TIP_SECTIONS = ("نصائح", "إرشادات", "ماذا تفعل")


def sections(body):
    if not re.search(r"^## ", body, re.M):
        body = re.sub(r"^### ", "## ", body, flags=re.M)
    return [h.strip() for h in re.findall(r"^## (.+)$", body, re.M)]


def plain(t):
    t = re.sub(r"\*\*|__|`", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    return t.strip()


def summary_points(body):
    """يعيد (عنوان البطاقة، [(تسمية، نص)])."""
    pts = re.findall(r"^[-*] \*\*([^*]+?)[:：]?\*\*[:：]?\s*(.+)$", body, re.M)
    if len(pts) >= 3:
        out = []
        for lab, txt in pts[:4]:
            txt = plain(txt)
            txt = re.sub(r"\s*\((المادة|المادتان)[^)]*\)\.?$", "", txt)
            if len(txt) > 118:
                txt = txt[:115].rsplit(" ", 1)[0].rstrip("،,؛") + "…"
            out.append((plain(lab).rstrip(":"), txt))
        return "باختصار", out
    qs = re.findall(r"^\*\*([^*\n]+؟)\*\*\s*$", body, re.M)
    if len(qs) >= 2:
        return "يجيب هذا المقال عن", [("", plain(q)) for q in qs[:4]]
    secs = [s for s in sections(body) if not s.startswith(SKIP_SECTIONS)]
    if len(secs) >= 2:
        return "في هذا المقال", [("", plain(s)) for s in secs[:4]]
    return None, []


def fonts():
    return {"c8": b64(FONTS / "cairo-arabic-800-normal.woff2"), "c6": b64(FONTS / "cairo-arabic-600-normal.woff2"),
            "l8": b64(FONTS / "cairo-latin-800-normal.woff2"), "l6": b64(FONTS / "cairo-latin-600-normal.woff2")}


def head(f, w, h):
    return f"""<html dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:Cairo;font-weight:800;src:url(data:font/woff2;base64,{f['c8']})}}
@font-face{{font-family:Cairo;font-weight:600;src:url(data:font/woff2;base64,{f['c6']})}}
@font-face{{font-family:Cairo;font-weight:800;src:url(data:font/woff2;base64,{f['l8']});unicode-range:U+0000-00FF}}
@font-face{{font-family:Cairo;font-weight:600;src:url(data:font/woff2;base64,{f['l6']});unicode-range:U+0000-00FF}}
*{{box-sizing:border-box}}
body{{margin:0;width:{w}px;height:{h}px;overflow:hidden;position:relative;font-family:Cairo;color:#fff;
background:radial-gradient(circle at 85% 10%,rgba(230,200,127,.16),transparent 45%),linear-gradient(135deg,#0A1730,#132B52 60%,#1C3A6B)}}
.bgart{{position:absolute;inset:0;width:100%;height:100%;opacity:.9}}
.frame{{position:absolute;inset:14px;border:2px solid rgba(201,162,77,.55);border-radius:8px;z-index:5}}
.brand{{position:absolute;left:40px;bottom:30px;z-index:6;font-size:18px;color:#E6C87F;font-weight:600}}
.gold{{background:linear-gradient(135deg,#F0D795,#C9A24D 45%,#A57A28);-webkit-background-clip:text;background-clip:text;color:transparent}}
</style></head><body>"""


def brand_line(a):
    """سطر الهوية أسفل الصورة؛ بلا رقم تواصل على الموضوعات المصرية."""
    return "الطلحي للمحاماة · arablawyers.xyz" + ("" if a.get("jurisdiction") == "eg" else " · للتواصل 0533349886")


def summary_height(a):
    ttl, pts = summary_points(a["body"])
    if not pts:
        return 0
    if all(not lab for lab, _ in pts):
        return 300 + 92 * len(pts)
    return 680


def summary_html(a, f, cut):
    ttl, pts = summary_points(a["body"])
    if not pts:
        return None
    th = theme_for(a)
    numbered = all(not lab for lab, _ in pts)
    items = ""
    for i, (lab, txt) in enumerate(pts, 1):
        lab_h = f'<b>{html.escape(lab)}</b>' if lab else ""
        items += f'<li><span class="n">{i}</span><div>{lab_h}<p>{html.escape(txt)}</p></div></li>'
    rows = 2 if len(pts) > 2 else 1
    cols = "1fr" if numbered else "1fr 1fr"
    H = summary_height(a)
    eg = a.get("jurisdiction") == "eg"
    name = "إعداد: فريق المنصة"
    return head(f, 1200, H) + f"""<style>
.wrap{{position:absolute;inset:44px 48px 40px;z-index:3;display:flex;flex-direction:column}}
.top{{display:flex;align-items:center;gap:16px}}
.kick{{font-size:22px;color:#E6C87F;font-weight:600}}
h1{{font-size:46px;margin:0;line-height:1.3}}
.sub{{font-size:22px;color:#C8D1E2;margin:6px 0 0;font-weight:600;max-width:1000px;line-height:1.5}}
ul{{list-style:none;padding:0;margin:26px 0 0;display:grid;grid-template-columns:{cols};grid-auto-rows:{"auto" if numbered else "1fr"};gap:{12 if numbered else 18}px;{"" if numbered else "flex:1"}}}
li{{display:flex;gap:16px;align-items:{"center" if numbered else "flex-start"};background:rgba(10,23,48,.72);border:1px solid rgba(201,162,77,.45);border-radius:16px;padding:18px 20px}}
.n{{flex:none;width:52px;height:52px;border-radius:50%;background:linear-gradient(135deg,#F0D795,#C9A24D 45%,#A57A28);color:#0A1730;font-weight:800;font-size:28px;display:flex;align-items:center;justify-content:center}}
li b{{display:block;font-size:{26 if not numbered else 0}px;color:#F0D795;line-height:1.35}}
li p{{margin:{4 if not numbered else 0}px 0 0;font-size:{21 if not numbered else 25}px;line-height:1.55;color:#E8ECF4;font-weight:600}}
.who{{position:absolute;left:44px;top:40px;z-index:6;display:flex;align-items:center;gap:12px;direction:rtl}}
.who img{{width:76px;height:76px;border-radius:50%;object-fit:cover;background:#0A1730;border:2px solid #C9A24D}}
.who span{{font-size:18px;color:#E6C87F;font-weight:800;line-height:1.3}}.who small{{display:block;color:#C8D1E2;font-weight:600;font-size:14px}}
</style>{bg_svg(th, 1200, H)}<div class="frame"></div>
<div class="who"><span>{name}<small>{"الطلحي للمحاماة" if a.get("jurisdiction") == "eg" else "الطلحي للمحاماة · 0533349886"}</small></span><img src="{"data:image/png;base64," + LOGO if a.get("jurisdiction") == "eg" else "data:image/jpeg;base64," + SAMI}"></div>
<div class="wrap"><div class="kick">{html.escape(CATS.get(a.get('category'), ''))}</div><h1 class="gold">{ttl}</h1>
<p class="sub">{html.escape(a['title'])}</p><ul>{items}</ul></div><div class="brand">{brand_line(a)}</div></body></html>"""


def banner_html(a, f, heading, idx):
    th = theme_for(a)
    tip = heading.startswith(TIP_SECTIONS)
    paths = BG_THEMES.get(th, (["scales"],))[0] if th in BG_THEMES else ["scales"]
    icon = ICON_PATHS["scales" if tip is False and idx == 0 and "scales" in ICON_PATHS else paths[idx % len(paths)]]
    if tip:
        icon = '<circle cx="100" cy="80" r="45"/><path d="M80 130 H120 M84 150 H116 M100 35 V20 M45 80 H30 M170 80 H155 M60 40 L50 30 M140 40 L150 30"/>'
    lab = "نصيحة عملية" if tip else f"المحور {['الأول','الثاني','الثالث','الرابع','الخامس','السادس'][idx % 6]}"
    n = len(heading)
    fs = 54 if n < 28 else 46 if n < 42 else 38
    return head(f, 1200, 420) + f"""<style>
.ic{{position:absolute;right:70px;top:50%;transform:translateY(-50%);width:230px;height:230px;border-radius:50%;z-index:3;
background:radial-gradient(circle at 35% 30%,#1C3A6B,#0A1730);border:4px solid #C9A24D;box-shadow:0 0 0 14px rgba(201,162,77,.14),0 18px 40px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center}}
.ic svg{{width:140px;height:140px;fill:none;stroke:url(#gg);stroke-width:9;stroke-linecap:round;stroke-linejoin:round}}
.tx{{position:absolute;right:340px;left:60px;top:50%;transform:translateY(-50%);z-index:3}}
.lab{{display:inline-block;background:linear-gradient(135deg,#F0D795,#C9A24D 45%,#A57A28);color:#0A1730;font-weight:800;font-size:22px;padding:2px 20px;border-radius:999px}}
h2{{font-size:{fs}px;line-height:1.4;margin:14px 0 0;font-weight:800;text-shadow:0 2px 14px rgba(0,0,0,.4)}}
.bar{{width:110px;height:5px;border-radius:3px;background:linear-gradient(90deg,#A57A28,#F0D795);margin-top:16px}}
</style>{bg_svg(th, 1200, 420)}<div class="frame"></div>
<div class="ic"><svg viewBox="0 0 200 200"><defs><linearGradient id="gg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F0D795"/><stop offset=".5" stop-color="#C9A24D"/><stop offset="1" stop-color="#A57A28"/></linearGradient></defs>{icon}</svg></div>
<div class="tx"><span class="lab">{lab}</span><h2>{html.escape(plain(heading))}</h2><div class="bar"></div></div>
<div class="brand">{brand_line(a)}</div></body></html>"""


def plan(a):
    """الصور المطلوبة للمقال: [(اسم الملف، نوع، بيانات)]."""
    out = [(f"{a['slug']}-summary.jpg", "summary", None, summary_height(a))] if summary_height(a) else []
    secs = sections(a["body"])
    k = 0
    for i, s in enumerate(secs):
        if s.startswith(SKIP_SECTIONS) or i == 0 and len(secs) > 3:
            continue
        out.append((f"{a['slug']}-s{i + 1}.jpg", "banner", (s, k), 420))
        k += 1
        if k >= 3:
            break
    return out


def render(chrome, td, doc, w, h, dest):
    from PIL import Image
    hf = Path(td) / "i.html"
    hf.write_text(doc, encoding="utf-8")
    png = Path(td) / "i.png"
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=1", f"--window-size={w},{h}", "--virtual-time-budget=2000",
                    f"--screenshot={png}", hf.as_uri()], check=True, capture_output=True)
    Image.open(png).convert("RGB").crop((0, 0, w, h)).save(dest, quality=82, optimize=True, progressive=True)


def custom(a):
    return str(a.get("custom_images", "")).strip().lower() in ("true", "1", "yes")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    regen = "--all" in sys.argv
    arts = []
    for fpath in sorted((ROOT / "content/articles").glob("*.md")):
        a = meta(fpath)
        s = fpath.read_text(encoding="utf-8")
        a["body"] = re.split(r"\n---\n", s, maxsplit=1)[1] if s.startswith("---") else s
        arts.append(a)
    # custom_images: true = فواصل الأقسام مصممة يدويًا؛ يُولَّد الملخص المصوّر وحده
    todo = [(a, p) for a in arts for p in plan(a)
            if not (p[1] == "banner" and custom(a)) and (regen or not (OUT / p[0]).exists())]
    if not todo:
        print("no new inline images")
        return
    f = fonts()

    chrome = shutil.which("google-chrome") or shutil.which("chromium") or "/opt/pw-browsers/chromium/chrome-linux64/chrome"
    with tempfile.TemporaryDirectory() as td:
        for a, (name, kind, data, h) in todo:
            if kind == "summary":
                doc = summary_html(a, f, None)
            else:
                doc = banner_html(a, f, *data)
            if doc:
                render(chrome, td, doc, 1200, h, OUT / name)
                print("inline", name)


if __name__ == "__main__":
    main()
