#!/usr/bin/env python3
"""ينقل دفعة أنظمة من هيئة الخبراء جُمعت بـ tools/boe_multi.js.

الاستعمال: tools/boe_bulk.py JSON1 [JSON2 ...]
كل JSON ناتج get_page_text محفوظ لجزء معروض بـ window.__show(k). تُجمع الأجزاء بالترتيب، ويُقسم النص عند أسطر
«@@LAW|GUID|البصمة|المسار»، ثم يُمرَّر كل نظام إلى import_boe.py الذي يتحقق من البصمة كاملة قبل الحفظ.
المجال من مسار الصفحة، ونوع الوثيقة من القسم (أنظمة عادية، لوائح، تنظيمات، أنظمة أساسية).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = Path("/tmp/boe/bulk")
KINDS = [("أنظمة أساسية", "أساسي"), ("أنظمة عادية", "نظام"), ("لوائح", "لائحة"), ("تنظيمات", "تنظيم")]


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    parts = []
    for f in sys.argv[1:]:
        for x in json.load(open(f)):  # ملف get_page_text واحد أو ناتج browser_batch بعدة أجزاء بالترتيب
            if "@@END" in x.get("text", ""):
                t = x["text"].split("\n---\n", 1)[1]
                parts.append(t[:t.index("\n@@END")])
    allt = "".join(parts)
    cat = json.loads((ROOT / "content/boe-catalog.json").read_text(encoding="utf-8"))
    folders = sorted({c[0] for c in cat}, key=len, reverse=True)
    laws, cur = [], None
    for ln in allt.split("\n"):
        if ln.startswith("@@LAW|"):
            _, g, h, st, crumb = ln.split("|", 4)
            cur = {"g": g, "h": h, "st": st, "crumb": crumb, "lines": []}
            laws.append(cur)
        elif cur is not None:
            cur["lines"].append(ln)
    ok, bad = [], []
    for L in laws:
        while L["lines"] and L["lines"][-1] == "":
            L["lines"].pop()
        f = TMP / f"{L['g']}.txt"
        f.write_text("\n".join(L["lines"]) + "\n", encoding="utf-8")
        if "ملغ" in L["st"] or "لاغ" in L["st"]:
            bad.append(f"{L['g']} | {L['lines'][0][3:] if L['lines'] else ''} | تُرك: الحالة في الهيئة «{L['st']}»")
            continue
        folder = next((x for x in folders if x in L["crumb"]), "")
        kind = next((k for w, k in KINDS if w in L["crumb"][:60]), "نظام")
        r = subprocess.run([sys.executable, str(ROOT / "tools/import_boe.py"), str(f), L["g"], L["h"], "--folder", folder, "--kind", kind, "--status", L["st"]],
                           capture_output=True, text=True, cwd=ROOT)
        out = (r.stdout + r.stderr).strip().splitlines()
        msg = out[-1] if out else ""
        lid = next((w for w in msg.split() if w.isdigit() and w.startswith("6") and len(w) == 7), None)
        if r.returncode == 0 and lid:
            (ROOT / "content/boe-src" / f"{lid}.txt").write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
            ok.append(msg)
        else:
            bad.append(f"{L['g']} | {L['lines'][0][3:] if L['lines'] else ''} | {msg}")
    print(f"نُقل {len(ok)} من {len(laws)}")
    for m in ok:
        print("  ✓", m)
    for m in bad:
        print("  ✗", m)
    with open("/tmp/boe/bulk_fail.log", "a", encoding="utf-8") as fh:
        fh.write("".join(m + "\n" for m in bad))


if __name__ == "__main__":
    main()
