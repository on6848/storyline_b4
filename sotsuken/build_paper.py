"""Layouts for the page, made by storyflow_paper.py.

    .venv/bin/python build_paper.py mixed layouts_mixed.json
versions.storyflow: StoryFlow as in the paper (no α; the same layout under every α key, so the page reads both alike).
versions.proposed:  the proposed extension for α = 0.00 .. 1.00 by 0.05.
versions.lanes:     nested lanes (no α): each scale carries "lanes" = {location id: [top, bottom]}, the same for all scales.
tradeoff: per adjacent pair of scales and α, the crossings of the two figures (also divided by their maximum
over α) and the mean normalised Kendall distance between the two orders at the same time.
"""
import json, sys
from storyflow_paper import layout, layout_lanes, crossings_between

KEYS = ["municipality", "prefecture", "region"]
ALPHAS = [i / 20 for i in range(21)]
name, path = sys.argv[1], sys.argv[2]
data = {k: json.load(open(f"dataset/{k}_sessions_{name}.json")) for k in KEYS}


def run(alpha):
    r = {k: layout(data[k], alpha) for k in KEYS}
    assert all(r[k]["qp"]["status"] == "solved" and r[k]["qp"]["violation"] < 1e-4 for k in KEYS), (alpha, [r[k]["qp"] for k in KEYS])
    return {k: {"timeStart": r[k]["timeStart"], "crossings": r[k]["crossings"], "time": r[k]["time"]} for k in KEYS}


def kendall(a, b):
    ks = []
    for x, y in zip(a["time"], b["time"]):
        n = len([c for c in x["order"] if c in y["order"]])
        if n > 1: ks.append(crossings_between(x["order"], y["order"]) / (n * (n - 1) / 2))
    return sum(ks) / len(ks) if ks else 0


def tradeoff(layouts):
    out = []
    for a, b in [(0, 1), (1, 2)]:
        pts = [{"alpha": al, "cross": layouts[f"{al:.2f}"][KEYS[a]]["crossings"] + layouts[f"{al:.2f}"][KEYS[b]]["crossings"],
                "k": kendall(layouts[f"{al:.2f}"][KEYS[a]], layouts[f"{al:.2f}"][KEYS[b]])} for al in ALPHAS]
        mx = max(p["cross"] for p in pts) or 1
        for p in pts: p["c"] = p["cross"] / mx
        out.append(pts)
    return out


def run_lanes():
    r = {k: layout_lanes(data[k], data["municipality"]) for k in KEYS}
    assert all(r[k]["qp"]["status"] == "solved" and r[k]["qp"]["violation"] < 1e-3 for k in KEYS), [r[k]["qp"] for k in KEYS]
    return {k: {"timeStart": r[k]["timeStart"], "crossings": r[k]["crossings"], "time": r[k]["time"], "lanes": {str(l): v for l, v in r[k]["lanes"].items()}} for k in KEYS}


sf = run(None)
ln = run_lanes()
lanes = {f"{a:.2f}": ln for a in ALPHAS}
storyflow = {f"{a:.2f}": sf for a in ALPHAS}
proposed = {f"{a:.2f}": run(a) for a in ALPHAS}
assert [m["order"] for k in KEYS for m in proposed["1.00"][k]["time"]] == [m["order"] for k in KEYS for m in sf[k]["time"]]  # α = 1 is StoryFlow
out = {"note": "storyflow_paper.py: StoryFlow (Liu et al. 2013, section 5) and the proposed extension",
       "versions": {"storyflow": {"layouts": storyflow, "tradeoff": tradeoff(storyflow)}, "proposed": {"layouts": proposed, "tradeoff": tradeoff(proposed)},
                    "lanes": {"layouts": lanes, "tradeoff": tradeoff(lanes)}}}
json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":"))
print("wrote", path)
for a in ["0.00", "0.25", "0.50", "0.75", "1.00"]:
    print(" α", a, [proposed[a][k]["crossings"] for k in KEYS], [round(p["k"], 3) for t in out["versions"]["proposed"]["tradeoff"] for p in t if f"{p['alpha']:.2f}" == a])
