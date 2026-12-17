"""Add the version "paper" (storyflow_paper.py) to a layouts file made by precompute.js.

    .venv/bin/python build_paper.py mixed layouts_mixed.json
Same shape as the other versions: layouts for α = 0.00 .. 1.00 by 0.05 (each scale on its own), and the
trade-off as the demo's Plot Tradeoff (both scales get the finer scale's α = 1 orders as the hierarchy order H).
"""
import json, sys
from storyflow_paper import layout, crossings_between

KEYS = ["municipality", "prefecture", "region"]
name, path = sys.argv[1], sys.argv[2]
data = {k: json.load(open(f"dataset/{k}_sessions_{name}.json")) for k in KEYS}
slim = lambda r: {"timeStart": r["timeStart"], "crossings": r["crossings"], "time": r["time"]}


def kendall(a, b):
    com = [c for c in a if c in b]; n = len(com)
    return crossings_between(a, b) / (n * (n - 1) / 2) if n > 1 else None


def pair(A, B):
    base = layout(A, 1.0, solve=False)["baseOrders"]
    pts = []
    for w in [0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        a, b = layout(A, 1 - w, base, solve=False), layout(B, 1 - w, base, solve=False)
        ks = [k for k in (kendall(x["order"], y["order"]) for x, y in zip(a["time"], b["time"])) if k is not None]
        pts.append({"alpha": round(1 - w, 2), "cw": w, "cross": a["crossings"] + b["crossings"], "k": sum(ks) / len(ks) if ks else 0})
    mx = max(p["cross"] for p in pts) or 1
    for p in pts: p["c"] = p["cross"] / mx
    return sorted(pts, key=lambda p: p["alpha"])


out = json.load(open(path))
layouts = {}
for i in range(21):
    a = i / 20
    layouts[f"{a:.2f}"] = {k: slim(layout(data[k], a)) for k in KEYS}
    bad = [k for k in KEYS if layout(data[k], a)["qp"]["status"] != "solved"]
    assert not bad, (a, bad)
out["versions"]["paper"] = {"layouts": layouts, "tradeoff": [pair(data["municipality"], data["prefecture"]), pair(data["prefecture"], data["region"])]}
json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
print("wrote", path, {a: [layouts[a][k]["crossings"] for k in KEYS] for a in ["0.00", "0.50", "1.00"]})
for p in out["versions"]["paper"]["tradeoff"]: print([(q["alpha"], round(q["c"], 2), round(q["k"], 3)) for q in p])
