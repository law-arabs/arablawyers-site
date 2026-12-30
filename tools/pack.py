"""تجميع نصوص البحث الصغيرة قبل النشر على Cloudflare، حتى لا يبلغ الموقع حد 100,000 ملف.

python3 tools/pack.py        بعد build.py: كل /ds/p/<قسم>/<اسم>.txt في _site ينتقل إلى جزء _site/pk/<slot>.json.gz
الروابط لا تتغير: يعيد cloudflare/worker.js الملف من جزئه بنصه. ودالة slot مطابقة لما في worker.js.
ما زاد على ميغابايت واحد يبقى ملفًا ثابتًا. ولا يُشغَّل في النسخة الاحتياطية على Pages ولا في الفهرسة الدلالية.
"""
import collections, gzip, json, sys
from pathlib import Path

SLOTS, BIG = 1000, 1 << 20


def slot(k, n=SLOTS):
    h = 0
    for c in k:
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return h % n


def main(site):
    out = site / "pk"
    parts, files = collections.defaultdict(dict), []
    for f in sorted((site / "ds/p").rglob("*.txt")):
        if f.stat().st_size <= BIG:
            k = f.relative_to(site / "ds/p").with_suffix("").as_posix()
            parts[slot(k)][k] = f.read_bytes().decode("utf-8")
            files.append(f)
    if not files:
        sys.exit("pack: لا نصوص في ds/p، أو جُمعت من قبل")
    out.mkdir(exist_ok=True)
    for n, v in parts.items():
        (out / f"{n}.json.gz").write_bytes(gzip.compress(json.dumps(v, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    for f in files:  # بعد كتابة الأجزاء كلها
        f.unlink()
    print(f"pack: {len(files)} نصًا في {len(parts)} جزءًا، وأكبرها {max(f.stat().st_size for f in out.iterdir()) >> 10} ك.ب")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "_site")
