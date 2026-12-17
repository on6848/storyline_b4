"""StoryFlow against the proposed extension on many synthetic datasets (gen_dataset.py), under varied conditions.

    .venv/bin/python eval_many.py > eval_many.csv
One row per dataset and method: crossings per scale, the mean normalised Kendall distance between adjacent
scales (municipality x prefecture, prefecture x region), and whether every QP solved.
"""
import csv, sys
import gen_dataset as g
from storyflow_paper import layout, crossings_between

KEYS = ["municipality", "prefecture", "region"]
BASE_TREE = g.TREE
WIDE_TREE = [(r, [(p, [p + "A市"] + ([p + "B市"] if i % 2 else [])) for i, p in enumerate(ps)]) for r, ps in [
    ("北海道", ["北海道"]), ("東北", ["青森県", "岩手県", "宮城県", "秋田県"]), ("関東", ["東京都", "神奈川県", "埼玉県", "千葉県", "茨城県"]),
    ("関西", ["大阪府", "京都府", "兵庫県", "奈良県"]), ("九州", ["福岡県", "佐賀県", "長崎県", "熊本県"])]]
CONDITIONS = [  # name, people, frames, tree, datasets
    ("基本（10人・8時刻）", 10, 8, BASE_TREE, 100), ("6人", 6, 8, BASE_TREE, 50), ("12人", 12, 8, BASE_TREE, 50),
    ("16時刻", 10, 16, BASE_TREE, 50), ("都道府県が多い木", 10, 8, WIDE_TREE, 50)]
METHODS = [("StoryFlow", None), ("提案 α=0.75", 0.75), ("提案 α=0.5", 0.5), ("提案 α=0.25", 0.25), ("提案 α=0", 0.0)]


def kendall(a, b):
    ks = []
    for x, y in zip(a["time"], b["time"]):
        n = len(x["order"])
        if n > 1: ks.append(crossings_between(x["order"], y["order"]) / (n * (n - 1) / 2))
    return sum(ks) / len(ks)


if __name__ == "__main__":
    w = csv.writer(sys.stdout)
    w.writerow(["condition", "seed", "method", "x_muni", "x_pref", "x_region", "k_muni_pref", "k_pref_region", "qp_solved"])
    for name, people, frames, tree, n in CONDITIONS:
        g.T, g.TREE = frames, tree
        for seed in range(1, n + 1):
            d = g.make(seed, people)
            for m, alpha in METHODS:
                r = {k: layout(d[k], alpha) for k in KEYS}
                w.writerow([name, seed, m] + [r[k]["crossings"] for k in KEYS] + [round(kendall(r["municipality"], r["prefecture"]), 4), round(kendall(r["prefecture"], r["region"]), 4),
                            int(all(r[k]["qp"]["status"] == "solved" and r[k]["qp"]["violation"] < 1e-4 for k in KEYS))])
            sys.stdout.flush()
