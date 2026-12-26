"""يبني صفحات برنامج المكتب وحدها في _site للاختبار، دون بناء الموقع كله: python3 tools/tests/office_site.py
قواعد المهل ونماذجها من المحتوى نفسه، والإحالة فيها إلى نص المادة مختصرة لأن الأنظمة لا تُبنى هنا."""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import build as B  # noqa: E402

shutil.rmtree(B.OUT, ignore_errors=True)
B.OUT.mkdir()
shutil.copytree(ROOT / "static", B.OUT / "static")
B.build_office()
d = json.loads((ROOT / "content/deadlines.json").read_text(encoding="utf-8"))
for g in d["groups"]:
    for r in g["rules"]:
        for s in r["steps"]:
            s["u"], s["a"] = f'/saudi-laws/{s["law"]}#{s.get("aid") or "a" + str(s["art"])}', f'المادة ({s["art"]}) من {s["law"].replace("_", " ")}'
B.office_data("office-rules", {"checked": d["checked"], "groups": d["groups"]})
sp = importlib.util.spec_from_file_location("templates", ROOT / "tools/templates.py")
T = importlib.util.module_from_spec(sp)
sp.loader.exec_module(T)
B.office_data("office-tpl", {"c": [[c, n] for c, _, n in T.CATS], "t": [{"k": t["k"], "c": t["cat"], "h": t["h"], **T.spec(t)} for t in T.load(ROOT)]})
print("ok", len(list(B.OUT.glob("*.html"))))
