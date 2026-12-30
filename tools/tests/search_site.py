"""يبني فهرس /ds/ وحده ونصوص الأحكام في مجلد، لاختبار البحث دون بناء الموقع كله (نحو 3 دقائق).
الاستعمال: python3 tools/tests/search_site.py <مجلد>"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bog_full, docsearch, hukm  # noqa: E402

if __name__ == "__main__":
    out = Path(sys.argv[1])
    print(docsearch.build(ROOT, out, None, hukm))
    (out / "j.json").write_text(json.dumps({**{r["k"]: hukm.search_text(r) for r in hukm.load()}, **{k: bog_full.search_text(r) for k, r in bog_full.load().items()}}, ensure_ascii=False), encoding="utf-8")
