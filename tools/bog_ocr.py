"""«مستند الحكم» في مبادئ المحكمة الإدارية العليا: اسم الوثيقة من القراءة الضوئية لصورة المقطع (tesseract)،
وأرقام المواد من طبقة نص PDF (الأرقام فيها سليمة وإن تلفت الحروف). لا يُعتمد ربط بمادة إلا إذا اتفق المصدران
في عدد المدخلات وعدد الأرقام في كل مدخل. القراءة الضوئية هنا للتعرّف على الاسم فقط، ولا يُنقل منها نص.
"""
import os, re, subprocess

ART = re.compile(r"(?:\*|©|•|-)?\s*(?:الفقرة\s*\(?[^)]{0,10}\)?\s*من\s*)?(?:الماد[ةه]|المادتان|المادتين|المواد)\s*[\(\)‎‏]*\s*([^()]{0,30}?)\s*[\(\)‎‏]+\s*من\s+(.{4,140}?)\s+(?:ال[صض]ادر|بالمرسوم|بقرار|بالأمر|بشرار|الصادرة|وتعديلاته|،|\.|$)", re.S)


def ocr(path):
    r = subprocess.run(["tesseract", path, "-", "-l", "ara", "--psm", "6"], capture_output=True, text=True, timeout=120,
                       env={**os.environ, "OMP_THREAD_LIMIT": "1"})  # التوازي مع OpenMP يعلّق tesseract
    return re.sub(r"[\u200e\u200f]", "", r.stdout)


def ocr_entries(text):
    t = re.sub(r"\s+", " ", text)
    out = []
    for m in ART.finditer(t):
        grp = m.group(1)
        n = len(re.findall(r"[0-9٠-٩؟]+", grp))
        out.append({"count": n, "name": m.group(2).strip(), "para": m.group(0).lstrip("*©•- ").startswith("الفقرة")})
    return out


def dec(s):
    return "".join(chr(ord(c) + 0x1D) if ord(c) < 0x20 else c for c in s)


def pdf_entries(lines):
    """lines: أسطر طبقة النص داخل المقطع مرتبة من الأعلى. يعيد لكل سطر يبدأ بلفظ المادة أرقامها (أول قوس فيه أرقام بلا «/»)."""
    out = []
    for s in lines:
        s = dec(s)
        m = re.search(r"\(\s*([0-9][0-9\s،,و·\u0600-\u06ff]{0,20}?)\s*\)", s)
        if not m or len(s[:m.start()].strip()) > 18:
            continue
        if "/" in m.group(1):  # مادة/فقرة (35/5): تُحفظ مكانها في الترتيب ولا يُربط بها
            out.append(None)
            continue
        nums = [int(x) for x in re.findall(r"\d{1,3}", m.group(1))]
        if nums:
            out.append(nums)
    return out


if __name__ == "__main__":
    # python3 tools/bog_ocr.py IMG_DIR B.json OUT.json : صور المقاطع {i}.png ومواضعها B (من المتصفح) → {i: {B, ocr}}
    import json, sys
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path
    d, B = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    ids = [i for i, b in B.items() if b and (d / f"{i}.png").exists()]
    with ThreadPoolExecutor(4) as ex:
        texts = list(ex.map(lambda i: ocr(str(d / f"{i}.png")), ids))
    Path(sys.argv[3]).write_text(json.dumps({i: {"B": B[i], "ocr": t} for i, t in zip(ids, texts)}, ensure_ascii=False))
    print(len(ids))
