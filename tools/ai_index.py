"""فهرس المساعد الذكي (غير مفعّل).

يبني من مكتبة الأنظمة في content/ ملفًا بصيغة JSON Lines، كل سطر فيه مادة واحدة:
النظام، ورقم المادة، ونصها، ورابط صفحتها في الموقع، والمصدر الرسمي وجهته.
يعتمد عليه المساعد لاحقًا في الاسترجاع (RAG): يُبحث في الفهرس أولًا، ثم يُرسل إلى
النموذج ما يُسترجع من مواد فقط، فيجيب بالإحالة إلى المادة ورابطها، ولا يجيب من غير نص.

لا يتصل هذا الملف بأي خدمة خارجية، ولا يُشغَّل في سير النشر، ولا يُنشر ناتجه.
التشغيل:  python3 tools/ai_index.py  [مسار الإخراج]   (الافتراضي: ai-index/laws.jsonl خارج _site)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://arablawyers.xyz"
SRC = {"boe": "هيئة الخبراء بمجلس الوزراء", "uqn": "جريدة أم القرى", "ncar": "المركز الوطني للوثائق والمحفوظات",
       "moj": "البوابة القانونية لوزارة العدل", "mawani": "الهيئة العامة للموانئ", "tga": "الهيئة العامة للنقل"}


def clean(t):
    t = re.sub(r"<[^>]+>", " ", str(t or ""))
    return re.sub(r"\s+", " ", t).strip()


def main(out):
    index = json.loads((ROOT / "content/laws-index.json").read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    n_laws = n_arts = 0
    with out.open("w", encoding="utf-8") as f:
        for L in index:
            p = ROOT / f"content/laws/{L['id']}.json"
            if not p.exists():
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            arts = d.get("getArticles") if isinstance(d.get("getArticles"), list) else []
            title = clean(L.get("titleAr", "")).replace("_", " ")
            src_name = SRC.get(L.get("importedFrom")) or (L.get("pdfPublisher") if L.get("importedFrom") == "pdf" else None)
            n_laws += 1
            for a in arts:
                text = clean(a.get("contentAr"))
                if not text:
                    continue
                num = str(a.get("articleNumber") or "").strip()
                f.write(json.dumps({
                    "id": f"{L['id']}:{a.get('id')}",
                    "law": title,
                    "article": num,
                    "text": text,
                    "url": f"{SITE}/saudi-laws/{L['slug']}" + (f"#a{num}" + ("m" if a.get("bis") else "x" if a.get("dup") else "") if num.isdigit() else ""),
                    "source": L.get("sourceUrl"),
                    "source_name": src_name,
                    "updated": L.get("updatedAt"),
                }, ensure_ascii=False) + "\n")
                n_arts += 1
    print(f"ai index: {n_laws} laws, {n_arts} articles -> {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "ai-index/laws.jsonl")
