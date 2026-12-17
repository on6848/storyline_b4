"""StoryFlow (Liu et al. 2013, TVCG 19(12)) rebuilt from section 5 of the paper, and the proposed extension.

    .venv/bin/python storyflow_paper.py            # self-check
    from storyflow_paper import layout             # layout(dataset) = StoryFlow; layout(dataset, alpha) = proposed

Input: {characters, locations, sessions:[{location, members, start, end}], locationTree}.
Output: {timeStart, crossings, wiggles, qp, time:[{order:[char ids top to bottom], y:{char: y}}]}.

StoryFlow, as the paper writes it (5.1-5.4):
  5.2  location nodes: greedy, under one parent the node with the most entities first, each next node at the
       position with the fewest crossings against the placed ones, ties to the top. The order holds for all frames
       (the authors' code does the same: LocationTreeReorder.cs, LocationTreeCalculator.cs).
  5.2  sessions and entities: barycenter sweeps forth and back, at most 20 round trips, until the crossing
       number is stable. Entity weight = its order in the reference frame, session weight = the mean.
  5.3  session alignment: weighted LCS with sim = straight + 0.1(1 - |i/m - j/n|).
  5.4  QP: min sum (y_ij - y_i,j+1)^2 + beta sum y_ij^2, beta = 1, with (5a)-(5d), d_in = 3 LineWidth, d_out = 9 LineWidth.
What the paper leaves open is marked FILL.

Proposed extension (alpha given): the order of sibling locations is chosen anew at every frame of every sweep.
A candidate order of the locations under one parent gets
    S = (1 - alpha) * K(candidate, R) + alpha * K(candidate, H)
  R: the order of the lines in the reference frame (the neighbouring time). K(candidate, R) is the share of pairs
     of lines, in different locations under this parent, that the candidate puts the other way round than R:
     the crossings the candidate causes.
  H: the hierarchy order, StoryFlow's one order of the locations. It does not depend on the granularity, so
     following it keeps the figures of different granularities alike.
alpha = 1 is StoryFlow; alpha = 0 follows the neighbouring time only.
"""
import itertools

LINE_WIDTH = 12          # d_in = 36 as in the 卒研 engine, so the page's scale is unchanged
D_IN, D_OUT = 3 * LINE_WIDTH, 9 * LINE_WIDTH
BETA, ALPHA_ALIGN, MAX_ROUND_TRIPS = 1.0, 0.1, 20


# ---------- 5.1 relationship tree ----------
def frames_of(ds):
    t0 = min(s["start"] for s in ds["sessions"]); t1 = max(s["end"] for s in ds["sessions"])
    return t0, [[i for i, s in enumerate(ds["sessions"]) if s["start"] <= t < s["end"]] for t in range(t0, t1)]


def tree_index(tree):
    """children ids per node id, and for every location id its path of ancestors from the top."""
    kids, path = {}, {}
    def walk(n, p):
        kids[n["id"]] = [c["id"] for c in n.get("children", [])]
        for c in n.get("children", []):
            path[c["id"]] = p + [c["id"]]; walk(c, p + [c["id"]])
    walk(tree, [])
    return kids, path


# ---------- 5.2 part 1: location nodes ----------
def order_locations(ds, frames):
    """rank[loc id] = position among its siblings (0 = top), one order for all frames."""
    kids, path = tree_index(ds["locationTree"])
    where = []  # per frame: char -> path of its session's location
    for f in frames:
        w = {}
        for si in f:
            for c in ds["sessions"][si]["members"]:
                w[c] = path[ds["sessions"][si]["location"]]
        where.append(w)
    rank = {}
    for parent, ch in kids.items():
        if len(ch) < 2:
            for i, c in enumerate(ch): rank[c] = i
            continue
        depth = len(path[ch[0]]) - 1
        sib = [{c: (p[depth] if len(p) > depth and p[depth] in ch else None) for c, p in w.items()} for w in where]
        size = {c: sum(1 for w in sib for v in w.values() if v == c) for c in ch}
        trans = []  # (sibling of a at t, at t+1, sibling of b at t, at t+1) for every pair of lines in both frames
        for a, b in zip(sib, sib[1:]):
            both = [c for c in a if a[c] is not None and b.get(c) is not None]
            trans += [(a[x], b[x], a[y], b[y]) for x, y in itertools.combinations(both, 2)]
        def crossings(order):
            pos = {c: i for i, c in enumerate(order)}
            return sum(1 for a0, a1, b0, b1 in trans
                       if a0 in pos and a1 in pos and b0 in pos and b1 in pos
                       and (pos[a0] - pos[b0]) * (pos[a1] - pos[b1]) < 0)
        placed = []
        for c in sorted(ch, key=lambda c: -size[c]):  # most entities first; FILL: ties keep the tree order
            best = None
            for p in range(len(placed) + 1):
                cand = placed[:p] + [c] + placed[p:]
                x = crossings(cand)
                if best is None or x < best[0]: best = (x, cand)  # ties: the top position
            placed = best[1]
        for i, c in enumerate(placed): rank[c] = i
    return rank, path


# ---------- 5.2 part 2: sessions and entities ----------
def sort_keep_unweighted(items, weight):
    """Stable sort by weight; items without a weight keep their slot (FILL: Gansner 1993)."""
    slots = [i for i, x in enumerate(items) if weight(x) is not None]
    out = list(items)
    for i, x in zip(slots, sorted((items[i] for i in slots), key=weight)): out[i] = x
    return out


def choose_ranks(ds, f, H, path, kids, ref_rank, alpha, limit=7):
    """Proposed: per parent, the order of the active sibling locations with the smallest S (see the top)."""
    under = {}  # location node -> lines below it in this frame
    for si in f:
        for p in path[ds["sessions"][si]["location"]]:
            under.setdefault(p, []).extend(ds["sessions"][si]["members"])
    rank = dict(H)
    for parent, ch in kids.items():
        act = sorted((c for c in ch if c in under), key=lambda c: H[c])
        if len(act) < 2: continue
        pairs = [(a, b, sum(1 for x in under[a] for y in under[b] if x in ref_rank and y in ref_rank and ref_rank[x] < ref_rank[y]),
                  sum(1 for x in under[a] for y in under[b] if x in ref_rank and y in ref_rank and ref_rank[x] > ref_rank[y]))
                 for a, b in itertools.combinations(act, 2)]   # (a, b, lines of a above b in R, below b in R)
        n_r = max(1, sum(u + d for _, _, u, d in pairs)); n_h = len(pairs)
        def S(order):
            pos = {c: i for i, c in enumerate(order)}
            kr = sum(d if pos[a] < pos[b] else u for a, b, u, d in pairs)   # pairs put the other way round than R
            kh = sum(1 for a, b, _, _ in pairs if pos[a] > pos[b])           # act is in H order
            return (1 - alpha) * kr / n_r + alpha * kh / n_h
        if len(act) <= limit:
            best = min(itertools.permutations(act), key=S)   # ties: the first, the one closest to H
        else:  # ponytail: greedy insertion above `limit` siblings; exhaustive search is 8! and up
            best = []
            for c in act:
                best = min((best[:p] + [c] + best[p:] for p in range(len(best) + 1)), key=S)
        for i, c in enumerate(best): rank[c] = i
    return rank


def frame_order(ds, f, loc_key, prev, weight_of):
    """Order of one frame: locations fixed (loc_key), sessions in a location and entities in a session by weight.
    prev: the frame's current order (ties and unweighted items keep it)."""
    cur = {c: i for i, c in enumerate(prev)}
    by_loc = {}
    for si in f: by_loc.setdefault(ds["sessions"][si]["location"], []).append(si)
    out = []
    for loc in sorted(by_loc, key=loc_key):
        sess = []
        for si in by_loc[loc]:
            mem = sorted(ds["sessions"][si]["members"], key=lambda c: cur[c])
            mem = sort_keep_unweighted(mem, weight_of)
            ws = [weight_of(c) for c in mem if weight_of(c) is not None]
            sess.append((mem, sum(ws) / len(ws) if ws else None, min(cur[c] for c in mem)))
        sess.sort(key=lambda s: s[2])
        sess = sort_keep_unweighted(sess, lambda s: s[1])
        for mem, _, _ in sess: out += mem
    return out


def crossings_between(a, b):
    pb = {c: i for i, c in enumerate(b)}
    com = [c for c in a if c in pb]
    return sum(1 for i in range(len(com)) for j in range(i + 1, len(com)) if pb[com[i]] > pb[com[j]])


def order_frames(ds, frames, H, path, kids, alpha):
    key_of = lambda rank: (lambda loc: [rank[p] for p in path[loc]])
    char_ix = {c["id"]: i for i, c in enumerate(ds["characters"])}
    # FILL: the first ordering is the input order of the characters, within the hierarchy
    orders = []
    for f in frames:
        chars = sorted((c for si in f for c in ds["sessions"][si]["members"]), key=lambda c: char_ix[c])
        orders.append(frame_order(ds, f, key_of(H), chars, lambda c: char_ix[c]))

    def step(t, ref):
        rr = {c: i + 1 for i, c in enumerate(orders[ref])}
        rank = H if alpha is None else choose_ranks(ds, frames[t], H, path, kids, rr, alpha)
        orders[t] = frame_order(ds, frames[t], key_of(rank), orders[t], rr.get)

    crossings = lambda: sum(crossings_between(a, b) for a, b in zip(orders, orders[1:]))
    last, trips = None, 0
    for trips in range(1, MAX_ROUND_TRIPS + 1):
        for t in range(1, len(frames)): step(t, t - 1)
        for t in range(len(frames) - 2, -1, -1): step(t, t + 1)
        x = crossings()
        if x == last: break  # the crossing number is stable
        last = x
    return orders, crossings(), trips


# ---------- 5.3 alignment ----------
def sessions_in_order(ds, f, order):
    pos = {c: i for i, c in enumerate(order)}
    ss = [sorted(ds["sessions"][si]["members"], key=lambda c: pos[c]) for si in f]
    return sorted(ss, key=lambda m: pos[m[0]])


def straight(l, r):
    """The lines of l and r made straight by moving the session once: the largest group with one offset.
    FILL: ties take the smaller |offset|, then the smaller offset."""
    off = {}
    for i, c in enumerate(l):
        if c in r: off.setdefault(i - r.index(c), []).append(c)
    if not off: return []
    return off[min(off, key=lambda d: (-len(off[d]), abs(d), d))]


def align(L, R):
    """Weighted LCS over the two session sequences; returns the lines to keep at the same height."""
    m, n = len(L), len(R)
    M = [[0.0] * (n + 1) for _ in range(m + 1)]
    sim = [[len(straight(L[i], R[j])) + ALPHA_ALIGN * (1 - abs((i + 1) / m - (j + 1) / n)) for j in range(n)] for i in range(m)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            M[i][j] = max(M[i - 1][j - 1] + sim[i - 1][j - 1], M[i - 1][j], M[i][j - 1])
    i, j, lines = m, n, []
    while i > 0 and j > 0:  # FILL: trace back diagonal, then up, then left
        if M[i][j] == M[i - 1][j - 1] + sim[i - 1][j - 1]:
            lines += straight(L[i - 1], R[j - 1]); i -= 1; j -= 1
        elif M[i][j] == M[i - 1][j]: i -= 1
        else: j -= 1
    return lines


# ---------- 5.4 compaction ----------
def compact(ds, frames, orders):
    import numpy as np, osqp
    from scipy import sparse
    ix = {}
    for t, o in enumerate(orders):
        for c in o: ix[(c, t)] = len(ix)
    n = len(ix)
    P = np.zeros((n, n)); rows, lo, hi = [], [], []
    def con(coef, l, u):
        r = np.zeros(n)
        for k, v in coef: r[k] = v
        rows.append(r); lo.append(l); hi.append(u)
    for i in range(n): P[i, i] += 2 * BETA                      # β Σ y²
    aligned = 0
    for t, o in enumerate(orders):
        sess_of = {c: si for si in frames[t] for c in ds["sessions"][si]["members"]}
        for a, b in zip(o, o[1:]):                               # (5a) with (5c) or (5d); y grows downwards
            same = sess_of[a] == sess_of[b]
            con([(ix[(b, t)], 1), (ix[(a, t)], -1)], D_IN if same else D_OUT, D_IN if same else np.inf)
        if t + 1 < len(orders):
            for c in o:                                          # wiggle: lines in both frames (FILL)
                if (c, t + 1) in ix:
                    i, j = ix[(c, t)], ix[(c, t + 1)]
                    P[i, i] += 2; P[j, j] += 2; P[i, j] -= 2; P[j, i] -= 2
            for c in align(sessions_in_order(ds, frames[t], o), sessions_in_order(ds, frames[t + 1], orders[t + 1])):
                con([(ix[(c, t)], 1), (ix[(c, t + 1)], -1)], 0, 0); aligned += 1   # (5b)
    A = sparse.csc_matrix(np.array(rows)) if rows else sparse.csc_matrix((0, n))
    s = osqp.OSQP()
    s.setup(sparse.csc_matrix(np.triu(P)), np.zeros(n), A, np.array(lo), np.array(hi), verbose=False,
            eps_abs=1e-7, eps_rel=1e-7, max_iter=2000000, polishing=True, rho=1.0, sigma=1e-4, scaling=0)
    res = s.solve()
    y = res.x
    viol = float(max(0, (np.array(lo) - A @ y).max(), (A @ y - np.array(hi)).max())) if rows else 0.0
    ys = [{c: float(y[ix[(c, t)]]) for c in o} for t, o in enumerate(orders)]
    return ys, {"status": res.info.status, "violation": viol, "aligned": aligned}


def layout(ds, alpha=None, solve=True):
    """alpha None: StoryFlow as in the paper. alpha in [0, 1]: the proposed extension (alpha = 1 gives StoryFlow)."""
    t0, frames = frames_of(ds)
    H, path = order_locations(ds, frames)
    kids = tree_index(ds["locationTree"])[0]
    orders, x, trips = order_frames(ds, frames, H, path, kids, alpha)
    ys, qp = compact(ds, frames, orders) if solve else ([None] * len(orders), None)
    wig = sum(1 for a, b in zip(ys, ys[1:]) for c in a if c in b and abs(a[c] - b[c]) > 1e-3) if solve else None
    return {"timeStart": t0, "crossings": x, "wiggles": wig, "roundTrips": trips, "qp": qp, "locRank": H,
            "time": [{"order": o, "y": y} for o, y in zip(orders, ys)]}


# ---------- nested lanes: every location keeps one y interval, at every time and every granularity ----------
LANE_GAP = [2.0 * D_OUT, 1.5 * D_OUT, D_OUT]   # gap between sibling lanes by depth (地方, 都道府県, 市区町村, ...)


def compute_lanes(ds_fine):
    """lanes[location id] = (top, bottom) for every node of the location tree, from the finest dataset.
    A leaf is as tall as its largest crowd needs ((n - 1) d_in); a parent spans its children, in StoryFlow's
    location order, with gaps. So a coarser place always has room for everyone in it, and a place has the same
    interval whichever granularity is drawn. Leaves nobody visits get no lane."""
    t0, frames = frames_of(ds_fine)
    H, path = order_locations(ds_fine, frames)
    kids = tree_index(ds_fine["locationTree"])[0]
    crowd = {}
    for f in frames:
        for si in f:
            s = ds_fine["sessions"][si]; crowd[s["location"]] = max(crowd.get(s["location"], 0), len(s["members"]))
    lanes = {}
    def place(node, top, depth):
        ch = sorted(kids.get(node, []), key=lambda c: H[c])
        if not ch:
            if node not in crowd: return None
            lanes[node] = (top, top + (crowd[node] - 1) * D_IN); return lanes[node][1]
        y, used = top, False
        for c in ch:
            b = place(c, y, depth + 1)
            if b is not None: y = b + LANE_GAP[min(depth, len(LANE_GAP) - 1)]; used = True
        if not used: return None
        bottom = y - LANE_GAP[min(depth, len(LANE_GAP) - 1)]
        if node != ds_fine["locationTree"]["id"]: lanes[node] = (top, bottom)
        return bottom
    place(ds_fine["locationTree"]["id"], 0.0, 0)
    return lanes, H, path


STAY_WEIGHT = 20.0   # a line that stays in its place should not move: its movement costs this much more


def layout_lanes(ds, ds_fine):
    """Lines stay inside the lane of their location. Order: StoryFlow's (locations fixed, barycenter sweeps).
    Heights: a linear program, min sum w |y_ij - y_i,j+1| with w = STAY_WEIGHT where the line stays in its
    location and 1 where it moves, subject to d_in inside a session, >= d_out between sessions, and
    lane top <= y <= lane bottom. The absolute value (not the square) keeps unmoved lines exactly level: a
    square would shift every neighbour a little to shorten one line's jump."""
    import numpy as np
    from scipy import sparse
    from scipy.optimize import linprog
    lanes, H, path = compute_lanes(ds_fine)
    t0, frames = frames_of(ds)
    kids = tree_index(ds["locationTree"])[0]
    orders, x, trips = order_frames(ds, frames, H, path, kids, None)
    loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
    ses = [{c: si for si in f for c in ds["sessions"][si]["members"]} for f in frames]
    ix = {(c, t): i for i, (c, t) in enumerate((c, t) for t, o in enumerate(orders) for c in o)}
    segs = [(c, t) for t, o in enumerate(orders[:-1]) for c in o if (c, t + 1) in ix]
    n, m = len(ix), len(segs)
    cost = np.concatenate([np.zeros(n), [STAY_WEIGHT if loc[t][c] == loc[t + 1][c] else 1.0 for c, t in segs]])
    ub, ub_b, eq, eq_b = [], [], [], []
    def row(coef):
        r = sparse.lil_matrix((1, n + m))
        for k, v in coef: r[0, k] = v
        return r
    for k, (c, t) in enumerate(segs):                        # d_k >= |y(c,t) - y(c,t+1)|
        i, j = ix[(c, t)], ix[(c, t + 1)]
        ub += [row([(i, 1), (j, -1), (n + k, -1)]), row([(i, -1), (j, 1), (n + k, -1)])]; ub_b += [0, 0]
    for t, o in enumerate(orders):
        for a, b in zip(o, o[1:]):
            if ses[t][a] == ses[t][b]: eq.append(row([(ix[(b, t)], 1), (ix[(a, t)], -1)])); eq_b.append(D_IN)
            else: ub.append(row([(ix[(b, t)], -1), (ix[(a, t)], 1)])); ub_b.append(-D_OUT)
    bounds = [lanes[loc[t][c]] for t, o in enumerate(orders) for c in o] + [(0, None)] * m
    res = linprog(cost, A_ub=sparse.vstack(ub).tocsr(), b_ub=ub_b, A_eq=sparse.vstack(eq).tocsr() if eq else None, b_eq=eq_b if eq else None,
                  bounds=bounds, method="highs")
    y = res.x[:n]
    ys = [{c: float(y[ix[(c, t)]]) for c in o} for t, o in enumerate(orders)]
    wig = sum(1 for a, b in zip(ys, ys[1:]) for c in a if c in b and abs(a[c] - b[c]) > 1e-3)
    return {"timeStart": t0, "crossings": x, "wiggles": wig, "roundTrips": trips, "qp": {"status": "solved" if res.status == 0 else res.message, "violation": 0.0},
            "lanes": lanes, "locRank": H, "time": [{"order": o, "y": yy} for o, yy in zip(orders, ys)]}


def demo():
    # Fig. 5 of the paper: reference frame a b | c d (two sessions); the current frame starts as d c | b a
    # in sessions B = {c, d}, A = {a, b}. After sorting: no crossings.
    tree = {"id": "root", "children": [{"id": 0, "children": []}]}
    ds = {"characters": [{"id": i} for i in range(4)], "locations": [{"id": 0}], "locationTree": tree,
          "sessions": [{"location": 0, "members": [0, 1], "start": 0, "end": 2}, {"location": 0, "members": [3, 2], "start": 0, "end": 2}]}
    r = layout(ds)
    assert r["crossings"] == 0 and r["qp"]["status"] == "solved" and r["qp"]["violation"] < 1e-6, r
    y = r["time"][0]["y"]
    assert abs(y[1] - y[0] - D_IN) < 1e-5 and abs(y[2] - y[1] - D_OUT) < 1e-5, y   # (5c), (5d) tight
    assert r["wiggles"] == 0
    # straight: sessions [A, B, C] and [A, C] share one offset for A only (C has offset 1): 1 line, not 2
    assert straight([0, 1, 2], [0, 2]) == [0]
    assert straight([0, 1, 2], [1, 2]) == [1, 2]
    # Fig. 4 of the paper: under one parent the largest location first, then the fewest crossings
    tree = {"id": "root", "children": [{"id": i, "children": []} for i in range(3)]}
    ds = {"characters": [{"id": i} for i in range(4)], "locations": [{"id": i} for i in range(3)], "locationTree": tree,
          "sessions": [{"location": 0, "members": [0, 1], "start": 0, "end": 1}, {"location": 2, "members": [2], "start": 0, "end": 1},
                       {"location": 1, "members": [3], "start": 0, "end": 1},
                       {"location": 0, "members": [0], "start": 1, "end": 2}, {"location": 2, "members": [1, 2, 3], "start": 1, "end": 2}]}
    r = layout(ds)
    assert r["qp"]["status"] == "solved"
    assert [m["order"] for m in layout(ds, alpha=1)["time"]] == [m["order"] for m in r["time"]]   # α = 1 is StoryFlow
    # proposed: lines a | b swap locations between two frames. StoryFlow keeps the locations and crosses once;
    # α = 0 swaps the locations instead.
    tree = {"id": "root", "children": [{"id": 0, "children": []}, {"id": 1, "children": []}]}
    ds = {"characters": [{"id": 0}, {"id": 1}], "locations": [{"id": 0}, {"id": 1}], "locationTree": tree,
          "sessions": [{"location": 0, "members": [0], "start": 0, "end": 1}, {"location": 1, "members": [1], "start": 0, "end": 1},
                       {"location": 1, "members": [0], "start": 1, "end": 2}, {"location": 0, "members": [1], "start": 1, "end": 2}]}
    assert layout(ds)["crossings"] == 1 and layout(ds, alpha=1)["crossings"] == 1 and layout(ds, alpha=0)["crossings"] == 0
    # nested lanes: the two lines swap places, so both must move; each stays inside its place's lane
    r = layout_lanes(ds, ds); la = r["lanes"]
    assert r["qp"]["status"] == "solved" and r["wiggles"] == 2
    assert all(la[l][0] - 1e-6 <= m["y"][c] <= la[l][1] + 1e-6 for m, where in zip(r["time"], [{0: 0, 1: 1}, {0: 1, 1: 0}]) for c, l in where.items())
    print("ok")


if __name__ == "__main__":
    demo()
