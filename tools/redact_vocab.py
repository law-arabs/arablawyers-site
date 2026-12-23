#!/usr/bin/env python3
"""مفردات الحجب: static/redact-vocab.txt.
الكلمات المعتادة في الأنظمة والأحكام المنشورة. الكلمة التي لا ترد فيها يشتبه أنها اسم، فيحجبها المتصفح ويُظهرها السائل إن حُجبت خطأً.
الكلمة التي يغلب ورودها بجوار «بن» تُستبعد من المفردات لأنها اسم. الملف كلمات مفردة، فلا يدل على شخص.
يُعاد عند الحاجة: python3 tools/redact_vocab.py ثم: cd assistant && node eval/redact.js"""
import collections, glob, gzip, re
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AR = re.compile("[\u0621-\u064A]{2,}")
COMMON = "واتساب تويتر سناب شات تيك توك إنستقرام فيسبوك يوتيوب سمسار متعسف شاليه كفيل طليقي طليقتي بلاك ابتزاز سلفة كاش أونلاين متجر توصيل كفالتي راتب بونص أوفرتايم كورونا سستم أبشر ناجز إيجار قوى مساند سيزر دفعة عربون ميك أب كوفيرة صالون جيم بلايستيشن آيفون جوال لابتوب بنشر ورشة تشليح ونيت دينا جمس فيلا دوبلكس روف مسبح حوش بلكونة سباك كهربائي دهان بلاط راتبه راتبي لخص لخصي اشرح تعليماتك متتاليتين مرضيتين وصفة صداع حمية"
SON = {"بن", "ابن", "بنت", "ال"}


def norm(s):
    return re.sub("[\u064B-\u0652\u0640]", "", s).translate(str.maketrans("أإآٱىة", "ااااي" + "ه"))


PRE = re.compile("^(?:[وف])?(?:ال|لل|[بلكس]ال|[بلكس])?(.{3,})$")


def bare(w):  # الكلمة بلا سوابق، مطابقة لما في static/redact.js
    return PRE.match(w).group(1) if PRE.match(w) else w


def count(p):
    raw = Path(p).read_bytes()
    t = AR.findall(norm((gzip.decompress(raw) if p.endswith(".gz") else raw).decode("utf-8", "ignore")))
    near = collections.Counter(t[i + d] for i, w in enumerate(t) if w in SON for d in (-1, 1) if 0 <= i + d < len(t))
    return collections.Counter(t), near, "/content/laws/" in p


def main():
    files = [p for d in ("laws", "orders", "articles", "commentary", "precedents", "moj-ahkam")
             for p in glob.glob(str(ROOT / "content" / d / "**/*.*"), recursive=True) if p.endswith((".json", ".gz", ".md"))]
    all_, near, law = collections.Counter(), collections.Counter(), collections.Counter()
    with Pool(4) as pool:
        for a, b, is_law in pool.imap_unordered(count, files, 16):
            all_.update(a)
            near.update(b)
            if is_law:
                law.update(a)
    words = {w for w, n in all_.items() if (n >= 12 or law[w] >= 4) and near[w] / n < 0.08 and w not in SON}
    # كلمات ترد في أسئلة الناس وتقل في النصوص الرسمية
    words |= set(norm(COMMON).split())
    stems = sorted({bare(w) for w in words if len(w) > 2})
    (ROOT / "static/redact-vocab.txt").write_text("\n".join(stems), encoding="utf-8")
    names = sorted(((n, w) for w, n in near.items() if n >= 6 and n / all_[w] >= 0.08), reverse=True)
    print(len(files), "ملف،", len(words), "كلمة،", len(stems), "في الملف")
    return names


if __name__ == "__main__":
    N = main()
    print("أسماء استُبعدت:", " ".join(w for _, w in N[:40]))
