"""Synthetic data 2: the share q of people who are in the second 都道府県 of their 地方 is set by hand.

    .venv/bin/python gen_dataset2.py            # the experiment: writes eval_q.csv
Hypothesis under test: under the proposed method at α = 0 the 都道府県 figure and the 地方 figure disagree when
people who share a 地方 but not a 都道府県 leave for different 地方. With q = 0 everyone in a 地方 is in its first
都道府県, so there are no such people; with q = 0.5 they are spread evenly over the two.

4 地方 x 2 都道府県 x 2 市区町村. Each person has two home 地方 and moves between them as in gen_dataset.py
(stay 0.45, other home 0.4, anywhere 0.15); at every step the 都道府県 is the second one with probability q.
"""
import csv, random, sys
import gen_dataset as g

TREE2 = [("東北", [("宮城県", ["仙台市", "石巻市"]), ("青森県", ["青森市", "弘前市"])]),
         ("関東", [("東京都", ["新宿区", "八王子市"]), ("神奈川県", ["横浜市", "鎌倉市"])]),
         ("関西", [("大阪府", ["大阪市", "堺市"]), ("京都府", ["京都市", "宇治市"])]),
         ("九州", [("福岡県", ["福岡市", "北九州市"]), ("熊本県", ["熊本市", "八代市"])])]


def make(seed, q, n_chars=10, frames=8):
    g.TREE, g.T = TREE2, frames
    rng = random.Random(seed)
    locs, tree, cities, up, rid, pid, cid = g.build_places()
    nreg = len(TREE2)
    city_of = lambda r, second: rng.choice([c for c in range(len(cities)) if up[c][1] == r and (up[c][0] % 2 == 1) == second])  # prefs alternate first/second
    pos = []
    for _ in range(n_chars):
        a = rng.randrange(nreg); b = rng.choice([x for x in range(nreg) if x != a]); r = a; path = []
        for t in range(frames):
            if t:
                u = rng.random()
                r = r if u < 0.45 else ((b if r == a else a) if u < 0.85 else rng.randrange(nreg))
            path.append(city_of(r, rng.random() < q))
        pos.append(path)
    chars = [{"id": i, "name": g.CHARS[i]} for i in range(n_chars)]
    base = {"characters": chars, "locations": locs, "locationTree": tree}
    return {"municipality": dict(base, sessions=g.sessions(pos, lambda c: cid[c])),
            "prefecture": dict(base, sessions=g.sessions(pos, lambda c: pid[up[c][0]])),
            "region": dict(base, sessions=g.sessions(pos, lambda c: rid[up[c][1]])), "seed": seed, "q": q}


if __name__ == "__main__":
    from storyflow_paper import layout
    from eval_many import kendall, KEYS
    w = csv.writer(open("eval_q.csv", "w"))
    w.writerow(["q", "seed", "method", "x_muni", "x_pref", "x_region", "k_muni_pref", "k_pref_region"])
    for q in [0, 0.1, 0.25, 0.5]:
        for seed in range(1, 101):
            d = make(seed, q)
            for m, alpha in [("StoryFlow", None), ("提案 α=0.25", 0.25), ("提案 α=0", 0.0)]:
                r = {k: layout(d[k], alpha, solve=False) for k in KEYS}
                w.writerow([q, seed, m] + [r[k]["crossings"] for k in KEYS] + [round(kendall(r["municipality"], r["prefecture"]), 4), round(kendall(r["prefecture"], r["region"]), 4)])
