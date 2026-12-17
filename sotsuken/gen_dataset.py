"""Synthetic datasets for the multi-granularity storyline (地方 > 都道府県 > 市区町村), in the thesis engine's format.

Each character walks between cities (stay, move within the prefecture, within the region, or anywhere).
The three granularities are the same walk seen through the location tree, so only the session criterion differs.
    python3 gen_dataset.py <n_candidates> <out_dir>    # writes cand_<seed>.json, each {municipality, prefecture, region}
"""
import json
import random
import sys

TREE = [  # 地方 -> 都道府県 -> 市区町村
    ("北海道", [("北海道", ["札幌市", "函館市"])]),
    ("東北", [("宮城県", ["仙台市"]), ("青森県", ["青森市"])]),
    ("関東", [("東京都", ["新宿区", "八王子市"]), ("神奈川県", ["横浜市", "鎌倉市"])]),
    ("関西", [("大阪府", ["大阪市", "堺市"]), ("京都府", ["京都市"])]),
    ("九州", [("福岡県", ["福岡市", "北九州市"])]),
]
CHARS = list("ABCDEFGHIJKL")
T = 8


def build_places():
    locs, tree, city_of = [], {"id": "root", "name": "日本", "children": []}, []
    regions, prefs, cities = [], [], []
    for rname, ps in TREE:
        regions.append(rname)
    for r, (rname, ps) in enumerate(TREE):
        for pname, cs in ps:
            prefs.append((pname, r))
            for c in cs:
                cities.append((c, len(prefs) - 1))
    # ids: regions, then prefectures, then cities (as in the thesis data)
    rid = {i: i for i in range(len(regions))}
    pid = {i: len(regions) + i for i in range(len(prefs))}
    cid = {i: len(regions) + len(prefs) + i for i in range(len(cities))}
    locs = [{"id": rid[i], "name": n} for i, n in enumerate(regions)]
    locs += [{"id": pid[i], "name": n} for i, (n, _) in enumerate(prefs)]
    locs += [{"id": cid[i], "name": n} for i, (n, _) in enumerate(cities)]
    for r in range(len(regions)):
        rn = {"id": rid[r], "children": []}
        for p, (_, pr) in enumerate(prefs):
            if pr != r:
                continue
            pn = {"id": pid[p], "children": [{"id": cid[c], "children": []} for c, (_, cp) in enumerate(cities) if cp == p]}
            rn["children"].append(pn)
        tree["children"].append(rn)
    up = {}  # city index -> (pref index, region index)
    for c, (_, p) in enumerate(cities):
        up[c] = (p, prefs[p][1])
    return locs, tree, cities, up, rid, pid, cid


def walk(rng, cities, up, n_chars):
    n = len(cities)
    pos = [[rng.randrange(n)] for _ in range(n_chars)]
    for t in range(1, T):
        for path in pos:
            c = path[-1]
            u = rng.random()
            same_pref = [x for x in range(n) if up[x][0] == up[c][0] and x != c]
            same_reg = [x for x in range(n) if up[x][1] == up[c][1] and up[x][0] != up[c][0]]
            if u < 0.45:
                nxt = c
            elif u < 0.65 and same_pref:
                nxt = rng.choice(same_pref)
            elif u < 0.8 and same_reg:
                nxt = rng.choice(same_reg)
            else:
                nxt = rng.randrange(n)
            path.append(nxt)
    return pos


def sessions(pos, key):
    """One session = the characters at one place (at this granularity) over a run of frames with the same members."""
    out, open_ = [], {}
    for t in range(T):
        groups = {}
        for ch, path in enumerate(pos):
            groups.setdefault(key(path[t]), []).append(ch)
        nxt = {}
        for loc, mem in groups.items():
            k = (loc, tuple(mem))
            s = open_.get(k)
            if s:
                s["end"] = t + 1
            else:
                s = {"id": len(out), "location": loc, "members": list(mem), "start": t, "end": t + 1}
                out.append(s)
            nxt[k] = s
        open_ = nxt
    return out


def make(seed, n_chars=10):
    rng = random.Random(seed)
    locs, tree, cities, up, rid, pid, cid = build_places()
    pos = walk(rng, cities, up, n_chars)
    chars = [{"id": i, "name": CHARS[i]} for i in range(n_chars)]
    base = {"characters": chars, "locations": locs, "locationTree": tree}
    return {
        "municipality": dict(base, sessions=sessions(pos, lambda c: cid[c])),
        "prefecture": dict(base, sessions=sessions(pos, lambda c: pid[up[c][0]])),
        "region": dict(base, sessions=sessions(pos, lambda c: rid[up[c][1]])),
        "seed": seed,
    }


if __name__ == "__main__":
    n, out = int(sys.argv[1]), sys.argv[2]
    import os
    os.makedirs(out, exist_ok=True)
    for seed in range(1, n + 1):
        d = make(seed)
        # self-check: the coarser sessions are unions of finer ones at every frame
        for t in range(T):
            for s in d["prefecture"]["sessions"]:
                if s["start"] <= t < s["end"]:
                    fine = [x for x in d["municipality"]["sessions"] if x["start"] <= t < x["end"] and set(x["members"]) <= set(s["members"])]
                    assert sorted(m for x in fine for m in x["members"]) == sorted(s["members"])
        json.dump(d, open(f"{out}/cand_{seed}.json", "w"), ensure_ascii=False)
    print("wrote", n, "candidates to", out)
