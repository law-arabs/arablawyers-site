"""يربط ريلات يوتيوب المنشورة بالمقالات: يقرأ ملفات طابور الريلز، ولكل ريل منشور
على يوتيوب يتضمن نصه رابط مقال من الموقع يضيف video وvideo_date وvideo_title إلى رأس ذلك المقال
إن لم يكن له فيديو. الاستعمال: python3 tools/link_reels.py [مجلد الطابور]"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files/capsules-v2/reels/queue")
ART = ROOT / "content/articles"


def yt_id(u):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", u or "")
    return m.group(1) if m else None


def q(s):
    return "'" + s.replace("'", "''") + "'"


n = 0
for f in sorted(Q.glob("*.json")):
    try:
        items = json.loads(f.read_text(encoding="utf-8")).get("items", [])
    except Exception as e:
        print("تخطي", f.name, e)
        continue
    for it in items:
        vid = yt_id((it.get("links") or {}).get("youtube"))
        m = re.search(r"arablawyers\.xyz/articles/([\w؀-ۿ-]+)", it.get("youtube", "") + " " + it.get("facebook", ""))
        slug = (it.get("article") or "").strip().strip("/").split("/")[-1] or (m.group(1) if m else "")
        if not (vid and slug):
            continue
        p = ART / f"{slug}.md"
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        head = s.split("\n---", 1)[0] if s.startswith("---") else ""
        if re.search(r"^video:", head, re.M):
            continue
        add = f"video: {q(vid)}\nvideo_date: {q(f.stem)}\n" + (f"video_title: {q(it['youtube_title'])}\n" if it.get("youtube_title") else "")
        i = s.index("\n---", 3) + 1
        p.write_text(s[:i] + add + s[i:], encoding="utf-8")
        n += 1
        print("ربط", vid, "←", p.name)
print("روابط جديدة:", n)
