"""البحث بالمعنى: تجهيز النصوص وحساب متجهاتها وتعبئتها لعامل البحث (search/).

المتجهات من نموذج bge-m3 في Workers AI، ويحسبها العامل نفسه (POST /embed)، فالسؤال
والنصوص من نموذج واحد. لا يتصل هذا الملف إلا بالعامل.

  python3 tools/semantic.py export            # من _site: النصوص في .sem/items.jsonl
  python3 tools/semantic.py embed URL KEY     # المتجهات، وما لم يتغير نصه من .sem/cache
  python3 tools/semantic.py pack              # search/assets: v.bin وrows.json وp.bin

ومقاطع تسبيب الأحكام لعامل search/reasons (للمساعد وحده) بالأوامر نفسها وبعدها reasons:
  python3 tools/semantic.py export reasons | embed URL KEY reasons | pack reasons

الشرح: docs/SEARCH.md («البحث بالمعنى»).
"""
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "_site"
WORK = ROOT / ".sem"
DIM = 256        # بعد خفض الأبعاد (PCA) من 1024
MAXC = 1600      # أطول نص يُرسل لكل وثيقة بالحروف
BATCH = 40
CACHE = {"items": "cache", "reasons": "cache-reasons"}
CHUNK = 500     # سجلات العرض في كل ملف
PIECE = 900      # طول مقطع التسبيب بالحروف
MOST = 8         # أكثر مقاطع الحكم الواحد: ذاكرة العامل 128 م.ب، والمتجهات فيها كلها
REASONS = re.compile(r"\n\s*(?:الأسباب|أسباب القرار|أسباب الحكم)\b|تأسيس[اًا]+ على (?:الوقائع|ما جرى)|وبعد سماع الدعوى|وباطلاع لجنة الاستئناف|وحيث اطلعت لجنة|(?:ف|^)?بناء على ما تقدم|بعد دراسة")


def clean(t):
    t = re.sub(r"<[^>]+>", " ", str(t or ""))
    return re.sub(r"\s+", " ", t).strip()


def snip(t, n=220):
    t = clean(t)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def export():
    WORK.mkdir(exist_ok=True)
    items = []
    meta = json.loads((SITE / "ls/meta.json").read_text(encoding="utf-8"))
    anchors = meta["a"]
    for li, L in enumerate(meta["laws"]):
        slug, title, kind, start, cnt = L[:5]
        st = (L[5] if len(L) > 5 and isinstance(L[5], dict) else {}).get("st", "")
        texts = json.loads((SITE / f"ls/t/{li}.json").read_text(encoding="utf-8"))
        for j, (lab, head, body) in enumerate(texts):
            body = clean(body)
            if not body:
                continue
            g = start + j
            items.append({
                "k": "l", "t": title, "a": lab, "u": f"/saudi-laws/{slug}#{anchors[g]}", "s": snip(body), "x": kind,
                "st": st, "e": f"{title}، المادة {lab}{(' (' + clean(head) + ')') if head else ''}: {body}"[:MAXC],
            })
    # نصوص أحكام /hukm/ ليست ملفات مستقلة، بل في أجزاء _site/hk (tools/hukm.py)
    judg = {}
    for p in (SITE / "hk").glob("*.json.gz"):
        for k, r in json.loads(gzip.decompress(p.read_bytes())).items():
            s = [x[1] for x in r["s"] if x[0] in "sj"] or [x[1] for x in r["s"]]
            judg[f"/ds/p/j/{k}.txt"] = " ".join(s)[:MAXC * 2]
    dm = json.loads((SITE / "ds/meta.json").read_text(encoding="utf-8"))
    types = dm["types"]
    for c in range((dm["n"] + dm["chunk"] - 1) // dm["chunk"]):
        for j, r in enumerate(json.loads((SITE / f"ds/r/{c}.json").read_text(encoding="utf-8"))):
            typ, title, sub, sn, url = r[0], r[1], r[2], r[3], r[4]
            text = ""
            if len(r) > 7 and r[7]:
                p = SITE / r[7].lstrip("/")
                if r[7] in judg:
                    text = clean(judg[r[7]])
                elif p.exists():
                    text = clean(p.read_text(encoding="utf-8"))
            body = " ".join(filter(None, [clean(sn), text]))
            items.append({
                "k": "d", "t": clean(title), "a": "", "u": url, "s": snip(sn or text), "x": types[typ] if isinstance(typ, int) and typ < len(types) else "",
                "n": c * dm["chunk"] + j,  # رقمها في فهرس /ds/، يقرأ به المساعد نصها
                "st": clean(sub), "e": f"{clean(title)}. {clean(sub)}. {body}"[:MAXC],
            })
    with (WORK / "items.jsonl").open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"export: {sum(i['k'] == 'l' for i in items)} مادة، {sum(i['k'] == 'd' for i in items)} وثيقة")


def pieces(text, size=PIECE):
    """مقاطع النص بمواضعها: ينتهي كل مقطع عند سطر أو وقف قرب آخره، وما قل عن ثلث المقطع يلحق بما قبله."""
    out, a = [], 0
    while a < len(text):
        b = min(len(text), a + size)
        if len(text) - b < size // 3:
            b = len(text)
        else:
            near = [text.rfind(x, a + size // 2, b) for x in ("\n", ".", "؛", "،")]
            cut = next((i for i in near if i > 0), -1)
            b = cut + 1 if cut > 0 else (text.rfind(" ", a, b) + 1 or b)
        out.append((a, b))
        a = b
    return out


def export_reasons():
    """مقاطع أسباب الأحكام ومنطوقها، ومع كل مقطع مسار نص الحكم وموضعه فيه ليقتبسه المساعد من أصله."""
    WORK.mkdir(exist_ok=True)
    texts = {}
    for p in (SITE / "hk").glob("*.json.gz"):
        for k, r in json.loads(gzip.decompress(p.read_bytes())).items():
            # النص نفسه الذي يخدمه الموقع في /ds/p/j/ (search_text في tools/hukm.py): الأسباب والمنطوق والاستئناف
            s = [x[1] for x in r["s"] if x[0] in "sj"] or [x[1] for x in r["s"]]
            texts[f"/ds/p/j/{k}.txt"] = "\n".join(s + ([x[1] for x in r["a"]["s"]] if r.get("a") else []))
    dm = json.loads((SITE / "ds/meta.json").read_text(encoding="utf-8"))
    n = rulings = 0
    seen = set()
    with (WORK / "reasons.jsonl").open("w", encoding="utf-8") as f:
        for c in range((dm["n"] + dm["chunk"] - 1) // dm["chunk"]):
            for r in json.loads((SITE / f"ds/r/{c}.json").read_text(encoding="utf-8")):
                if r[0] != 0 or not r[4].startswith("/") or len(r) < 8 or not r[7]:
                    continue
                text = texts.get(r[7])
                if text is None:
                    p = SITE / r[7].lstrip("/")
                    text = p.read_text(encoding="utf-8") if p.exists() else ""
                title = clean(r[1])
                m = re.search(r" في (.+?) رقم \S+$", title)      # موضوع الدعوى، لا المحكمة ولا الرقم
                about, got = m.group(1) if m else title, 0
                start = 0
                if "/ds/p/j/" not in r[7]:  # نصها كامل بوقائعه: يُبدأ من الأسباب إن عُرف موضعها
                    m = REASONS.search(text)
                    start = m.start() if m else len(text) // 2
                for a, b in pieces(text[start:])[:MOST]:
                    a, b = a + start, b + start
                    body = clean(text[a:b])
                    if len(body) < 120 or (k := h(body)) in seen:  # العبارات المكررة بنصها لا تدل على حكم بعينه
                        continue
                    seen.add(k)
                    got += 1
                    # المواضع بوحدات UTF-16 كما يعدها JavaScript، ولا رموز فوق النطاق الأساسي في النصوص إلا نادرًا
                    f.write(json.dumps({"r": [r[4], title, clean(r[2]), r[7], len(text[:a].encode("utf-16-le")) // 2, len(text[a:b].encode("utf-16-le")) // 2], "e": f"{about}. {body}"}, ensure_ascii=False) + "\n")
                n += got
                rulings += got > 0
    print(f"export: {n} مقطعًا من {rulings} حكمًا")


def h(t):
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


def embed(url, key, name="items"):
    items = [json.loads(x) for x in (WORK / f"{name}.jsonl").open(encoding="utf-8")]
    cdir = WORK / CACHE[name]
    cdir.mkdir(parents=True, exist_ok=True)
    cache = {}
    for p in cdir.glob("*.npz"):
        z = np.load(p)
        cache.update(zip(z["k"].tolist(), z["v"]))
    need = sorted({h(i["e"]): i["e"] for i in items if h(i["e"]) not in cache}.items())
    print(f"embed: {len(items)} نص، المحفوظ {len(items) - len(need)}، الجديد {len(need)}")
    batches = [need[i:i + BATCH] for i in range(0, len(need), BATCH)]

    def call(b):
        body = json.dumps({"texts": [t for _, t in b]}).encode("utf-8")
        for attempt in range(6):
            try:
                rq = urllib.request.Request(url.rstrip("/") + "/embed", data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "altalhi-semantic/1.0"})
                with urllib.request.urlopen(rq, timeout=120) as r:
                    v = json.loads(r.read())["v"]
                assert len(v) == len(b)
                return [(k, np.asarray(x, dtype=np.float16)) for (k, _), x in zip(b, v)]
            except Exception as e:  # noqa: BLE001
                body = e.read()[:200].decode("utf-8", "replace") if hasattr(e, "read") else ""
                print("retry", attempt, type(e).__name__, str(e)[:120], body, flush=True)
                time.sleep(3 * (attempt + 1))
        raise RuntimeError("embed failed")

    done, part = 0, []
    with ThreadPoolExecutor(6) as ex:
        for res in ex.map(call, batches):
            part += res
            done += len(res)
            if len(part) >= 4000 or done == len(need):
                np.savez(cdir / f"{int(time.time() * 1000)}.npz", k=np.array([k for k, _ in part]), v=np.stack([v for _, v in part]))
                print(f"  {done}/{len(need)}", flush=True)
                part = []
    # ضغط الذاكرة المحفوظة في ملف واحد، بلا ما لم يعد مستعملًا
    cache = {}
    for p in cdir.glob("*.npz"):
        z = np.load(p)
        cache.update(zip(z["k"].tolist(), z["v"]))
    used = sorted({h(i["e"]) for i in items})
    for p in cdir.glob("*.npz"):
        p.unlink()
    np.savez(cdir / "all.npz", k=np.array(used), v=np.stack([cache[k] for k in used]))


def pack(name="items"):
    OUT = ROOT / "search" / {"items": "assets", "reasons": "reasons/assets"}[name]
    items = [json.loads(x) for x in (WORK / f"{name}.jsonl").open(encoding="utf-8")]
    z = np.load(WORK / CACHE[name] / "all.npz")
    cache = dict(zip(z["k"].tolist(), range(len(z["k"]))))
    V = z["v"].astype(np.float32)[[cache[h(i["e"])] for i in items]]
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    mu = V.mean(0)
    X = V - mu
    rng = np.random.default_rng(0)
    S = X[rng.choice(len(X), min(len(X), 30000), replace=False)]
    _, _, vt = np.linalg.svd(S, full_matrices=False)
    P = vt[:DIM].T.astype(np.float32)                      # 1024×DIM
    Y = X @ P
    Y /= np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9
    Q = np.clip(np.round(Y * 127), -127, 127).astype(np.int8)
    if OUT.exists():
        for f in OUT.rglob("*"):
            if f.is_file():
                f.unlink()
    (OUT / "r").mkdir(parents=True, exist_ok=True)
    # ملفات العامل الثابتة حدها 25 م.ب، فتُقسم المتجهات أجزاءً
    parts = []
    for c in range(0, len(Q), 60000):
        parts.append(f"v{c // 60000}.bin")
        (OUT / parts[-1]).write_bytes(Q[c:c + 60000].tobytes())
    (OUT / "p.bin").write_bytes(np.concatenate([mu.astype(np.float32), P.ravel()]).tobytes())
    (OUT / "k.bin").write_bytes(bytes(1 if i.get("k") == "d" else 0 for i in items))
    rows = [i["r"] for i in items] if name == "reasons" else [[i["k"], i["t"], i["a"], i["u"], snip(i["s"], 200), i["x"], snip(i["st"], 160), *([i["n"]] if "n" in i else [])] for i in items]
    for c in range(0, len(rows), CHUNK):
        (OUT / "r" / f"{c // CHUNK}.json").write_text(json.dumps(rows[c:c + CHUNK], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ver = hashlib.sha1(Q.tobytes()[:1 << 20] + str(len(rows)).encode()).hexdigest()[:10]
    (OUT / "meta.json").write_text(json.dumps({"dim": DIM, "n": len(rows), "chunk": CHUNK, "ver": ver, "parts": parts}), encoding="utf-8")
    print(f"pack: {len(rows)} متجهًا × {DIM}، {Q.nbytes >> 20} م.ب في {len(parts)} ملف، الإصدار {ver}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    name = "reasons" if sys.argv[-1] == "reasons" else "items"
    if cmd == "export":
        export_reasons() if name == "reasons" else export()
    elif cmd == "embed":
        embed(sys.argv[2], sys.argv[3], name)
    elif cmd == "pack":
        pack(name)
    else:
        sys.exit(__doc__)
