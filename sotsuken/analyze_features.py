"""Per dataset (proposed, α = 0, prefecture x region): where the two figures disagree, and features of the data.
Writes analyze_features.csv.   .venv/bin/python analyze_features.py

between: share of discordant pairs of lines whose two lines are in different 地方 at that time (the order of the
         places differs); the rest are pairs inside one 地方.
move:    share of (person, time step) where the person changes 地方.
ties:    mean number of orders of the active 地方 that share the smallest K(candidate, R) at a frame, R = the
         previous frame of the 地方 figure (how many place orders are equally good).
single:  share of (地方, frame) holding exactly one person.
"""
import csv, itertools
import gen_dataset as g
import eval_many as E
from storyflow_paper import layout, tree_index, frames_of

def features(d, people):
    ds = d["region"]; t0, frames = frames_of(ds)
    reg = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
    move = sum(a[c] != b[c] for a, b in zip(reg, reg[1:]) for c in a) / (people * (len(reg) - 1))
    single = sum(1 for f in reg for r in set(f.values()) if list(f.values()).count(r) == 1) / sum(len(set(f.values())) for f in reg)
    nreg = sum(len(set(f.values())) for f in reg) / len(reg)
    return move, single, nreg

def ties(ds, r):
    t0, frames = frames_of(ds); out = []
    for t in range(1, len(frames)):
        ref = {c: i for i, c in enumerate(r["time"][t - 1]["order"])}
        loc = {c: ds["sessions"][si]["location"] for si in frames[t] for c in ds["sessions"][si]["members"]}
        act = sorted(set(loc.values()))
        def K(order):
            pos = {x: i for i, x in enumerate(order)}
            return sum(1 for a, b in itertools.combinations(loc, 2) if loc[a] != loc[b] and (pos[loc[a]] - pos[loc[b]]) * (ref[a] - ref[b]) < 0)
        ks = [K(p) for p in itertools.permutations(act)]
        out.append(ks.count(min(ks)))
    return sum(out) / len(out)

if __name__ == "__main__":
    w = csv.writer(open("analyze_features.csv", "w"))
    w.writerow(["condition", "seed", "k", "between", "move", "single", "regions", "ties", "x_storyflow_region", "x_region"])
    for name, people, nframes, tree, n in E.CONDITIONS:
        g.T, g.TREE = nframes, tree
        for seed in range(1, n + 1):
            d = g.make(seed, people)
            A, B = layout(d["prefecture"], 0.0, solve=False), layout(d["region"], 0.0, solve=False)
            t0, frames = frames_of(d["region"]); disc = betw = pairs = 0
            for t, (x, y) in enumerate(zip(A["time"], B["time"])):
                loc = {c: d["region"]["sessions"][si]["location"] for si in frames[t] for c in d["region"]["sessions"][si]["members"]}
                py = {c: i for i, c in enumerate(y["order"])}
                for i, j in itertools.combinations(range(len(x["order"])), 2):
                    a, b = x["order"][i], x["order"][j]; pairs += 1
                    if py[a] > py[b]: disc += 1; betw += loc[a] != loc[b]
            w.writerow([name, seed, round(disc / pairs, 4), round(betw / disc, 3) if disc else "", *[round(v, 3) for v in features(d, people)],
                        round(ties(d["region"], B), 2), layout(d["region"], None, solve=False)["crossings"], B["crossings"]])
