"""Why some datasets change a lot between scales under the proposed method at α = 0: per frame, is one figure the
other turned upside down? Writes analyze_flips.csv (one row per dataset and adjacent pair of scales).

    .venv/bin/python analyze_flips.py
k: normalised Kendall distance of the two orders at one time. An order and its mirror image have k = 1, so
min(k, 1 - k) is the distance left after allowing a flip of that frame.
"""
import csv, sys
import gen_dataset as g
import eval_many as E   # the same conditions; importing runs nothing because of the guard below
from storyflow_paper import layout, crossings_between

def frame_k(a, b):
    out = []
    for x, y in zip(a["time"], b["time"]):
        n = len(x["order"]); out.append(crossings_between(x["order"], y["order"]) / (n * (n - 1) / 2))
    return out

if __name__ == "__main__":
    w = csv.writer(open("analyze_flips.csv", "w"))
    w.writerow(["condition", "seed", "pair", "k_mean", "k_mean_flip_allowed", "frames", "frames_flipped", "x_a", "x_b"])
    for name, people, frames, tree, n in E.CONDITIONS:
        g.T, g.TREE = frames, tree
        for seed in range(1, n + 1):
            d = g.make(seed, people)
            r = {k: layout(d[k], 0.0, solve=False) for k in E.KEYS}
            for a, b in [("municipality", "prefecture"), ("prefecture", "region")]:
                ks = frame_k(r[a], r[b])
                w.writerow([name, seed, a[:4] + "x" + b[:4], round(sum(ks) / len(ks), 4), round(sum(min(k, 1 - k) for k in ks) / len(ks), 4),
                            len(ks), sum(k > 0.5 for k in ks), r[a]["crossings"], r[b]["crossings"]])
