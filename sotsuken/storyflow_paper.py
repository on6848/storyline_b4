"""StoryFlow (Liu et al. 2013, TVCG 19(12)) rebuilt from section 5 of the paper, with two extensions:
the per-frame location order (alpha) and the proposed nested lanes (layout_lanes).

    .venv/bin/python storyflow_paper.py            # self-check
    from storyflow_paper import layout             # layout(dataset) = StoryFlow; layout(dataset, alpha) = per-frame location order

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

Per-frame location order (alpha given): the order of sibling locations is chosen anew at every frame of every sweep.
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
    """Per-frame location order: per parent, the order of the active sibling locations with the smallest S (see the top)."""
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
    """alpha None: StoryFlow as in the paper. alpha in [0, 1]: the per-frame location order (alpha = 1 gives StoryFlow)."""
    t0, frames = frames_of(ds)
    H, path = order_locations(ds, frames)
    kids = tree_index(ds["locationTree"])[0]
    orders, x, trips = order_frames(ds, frames, H, path, kids, alpha)
    ys, qp = compact(ds, frames, orders) if solve else ([None] * len(orders), None)
    wig = sum(1 for a, b in zip(ys, ys[1:]) for c in a if c in b and abs(a[c] - b[c]) > 1e-3) if solve else None
    return {"timeStart": t0, "crossings": x, "wiggles": wig, "roundTrips": trips, "qp": qp, "locRank": H,
            "time": [{"order": o, "y": y} for o, y in zip(orders, ys)]}


# ---------- nested lanes: every location keeps one y interval, at every time and every granularity ----------
# Least gap between sibling lanes by depth (地方, 都道府県, 市区町村). On the page d_in (36 units) is 20px, and the band of
# the proposed method reaches 6px past its lane plus 1px of outline (14px per gap); the gaps leave 10px between the
# bands of two cities, 30px between prefectures and 40px between regions.
_PX = 20 / 36
LANE_GAP = [(14 + 40) / _PX, (14 + 30) / _PX, (14 + 10) / _PX]
D_SIB = LANE_GAP[2]   # least gap between lines in sibling places (same parent); other places: the lane gap of their level
W_STAY, W_HEIGHT, W_LANE, W_MOVE = 1000.0, 30.0, 30.0, 1.0   # keep unmoved lines level, then keep the figure low and every lane
                                                          # as narrow as its lines allow, then shorten the moves


def lane_order(data, H, path, kids):
    """StoryFlow's location order, improved: per parent, try every order of its children (up to 7) and keep the
    one with the fewest crossings that the lane order alone forces, summed over the scales; repeat until stable."""
    trans = []
    for ds in data.values():
        t0, frames = frames_of(ds)
        loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        for a, b in zip(loc, loc[1:]):
            for x, y in itertools.combinations([c for c in a if c in b], 2):
                if a[x] != a[y] and b[x] != b[y]: trans.append((path[a[x]], path[a[y]], path[b[x]], path[b[y]]))
    def forced(H):
        key = lambda p: [H[x] for x in p]
        return sum((key(a) < key(b)) != (key(c) < key(d)) for a, b, c, d in trans)
    best, cur, improved = dict(H), forced(H), True
    while improved:
        improved = False
        for parent, ch in kids.items():
            if not 2 <= len(ch) <= 7: continue
            for perm in itertools.permutations(ch):
                cand = dict(best); cand.update({c: i for i, c in enumerate(perm)}); v = forced(cand)
                if v < cur: cur, best, improved = v, cand, True
    return best


# geographic order, north to south: regions, and prefectures by their JIS code (01 北海道 ... 47 沖縄県)
GEO_REGION = ["北海道", "東北", "関東", "中部", "関西", "近畿", "中国", "四国", "九州", "沖縄"]
GEO_PREF = {n: i for i, n in enumerate("北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 "
    "新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 "
    "広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split())}


def geo_order(fine, kids, path):
    """Regions and prefectures in geographic order (names not in the tables keep the order of the tree)."""
    name = {l["id"]: l["name"] for l in fine["locations"]}
    H = {c: i for ch in kids.values() for i, c in enumerate(ch)}
    for parent, ch in kids.items():
        def rank(c):
            n = name.get(c, "")
            if len(path.get(c, [])) == 1 and n in GEO_REGION: return (0, GEO_REGION.index(n))
            if len(path.get(c, [])) == 2 and n in GEO_PREF: return (0, GEO_PREF[n])
            return (1, H[c])
        for i, c in enumerate(sorted(ch, key=rank)): H[c] = i
    return H


def lane_order_total(data, H, path, kids, only_depth=None):
    """Refine a location order by the crossings of the whole figures: per parent, try every order of its children
    (up to 7) and keep the one with the fewest crossings summed over the scales, the lines placed optimally inside
    the places (exact_orders); repeat until stable."""
    fr = {k: frames_of(ds)[1] for k, ds in data.items()}
    total = lambda H: sum(exact_orders(ds, fr[k], H, path)[1] for k, ds in data.items())
    best, cur, improved = dict(H), total(H), True
    while improved:
        improved = False
        for parent, ch in kids.items():
            if not 2 <= len(ch) <= 7: continue
            if only_depth is not None and len(path.get(ch[0], [])) != only_depth: continue   # reorder this level only
            for perm in itertools.permutations(ch):
                cand = dict(best); cand.update({c: i for i, c in enumerate(perm)})
                if cand == best: continue
                v = total(cand)
                if v < cur: cur, best, improved = v, cand, True
    return best


def exact_lane_order(data, path, kids, H0, free=None):
    """The location order with the fewest crossings summed over the scales, exactly (one integer program).
    Variables: z[p, q] = 1 if sibling place p is above q (transitive among siblings), and, per scale and frame,
    x[a, b] = 1 if line a is above line b for two lines in the same place. Two lines in different places take the
    order of the sibling places where their paths part. c >= |order at t - order at t+1| counts a crossing.
    free: a function parent -> bool; the children of other parents keep the order H0 (e.g. geographic order).
    Returns the location order (rank among siblings)."""
    import numpy as np
    from scipy import sparse
    from scipy.optimize import milp, LinearConstraint, Bounds
    free = free or (lambda parent: True)
    used = {p for ds in data.values() for s in ds["sessions"] for p in path[s["location"]]}
    par = {c: p for p, ch in kids.items() for c in ch}
    var, rows, lo, hi, ncross = {}, [], [], [], [0]
    def z(p, q):          # term: 1 if p above q (siblings)
        if not free(par[p]): return int(H0[p] < H0[q])
        if p > q: return ("neg", z(q, p))
        return ("v", var.setdefault(("z", p, q), len(var)))
    def lin(term):
        if isinstance(term, int): return {}, term
        if term[0] == "neg": d, c0 = lin(term[1]); return {k: -v for k, v in d.items()}, 1 - c0
        return {term[1]: 1}, 0
    for parent, ch in kids.items():   # transitivity among siblings
        sib = sorted(c for c in ch if c in used)
        if free(parent):
            for a, b in itertools.combinations(sib, 2): z(a, b)      # every sibling pair has a variable
            for a, b, c in itertools.combinations(sib, 3):
                d = {}
                for term, sgn in ((z(a, b), 1), (z(b, c), 1), (z(a, c), -1)):
                    dd, c0 = lin(term)
                    for k, v in dd.items(): d[k] = d.get(k, 0) + sgn * v
                rows.append(d); lo.append(0); hi.append(1)
    cost = {}
    for name, ds in data.items():
        t0, frames = frames_of(ds)
        loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        def x(t, a, b):
            la, lb = loc[t][a], loc[t][b]
            if la != lb:
                i = next(i for i, (p1, p2) in enumerate(zip(path[la], path[lb])) if p1 != p2)
                return z(path[la][i], path[lb][i])
            if a > b: return ("neg", x(t, b, a))
            return ("v", var.setdefault((name, t, a, b), len(var)))
        for t, f in enumerate(frames):    # transitivity inside a place
            by = {}
            for c in loc[t]: by.setdefault(loc[t][c], []).append(c)
            for mem in by.values():
                for a, b, c in itertools.combinations(sorted(mem), 3):
                    d = {}
                    for term, sgn in ((x(t, a, b), 1), (x(t, b, c), 1), (x(t, a, c), -1)):
                        dd, c0 = lin(term)
                        for k, v in dd.items(): d[k] = d.get(k, 0) + sgn * v
                    rows.append(d); lo.append(0); hi.append(1)
        for t in range(len(frames) - 1):
            for a, b in itertools.combinations(sorted(set(loc[t]) & set(loc[t + 1])), 2):
                (d0, c0), (d1, c1) = lin(x(t, a, b)), lin(x(t + 1, a, b))
                if not d0 and not d1: ncross[0] += c0 != c1; continue     # fixed by the frozen orders
                k = ("c", name, t, a, b); ci = var.setdefault(k, len(var)); cost[ci] = 1
                for sgn in (1, -1):
                    d = {i: sgn * v for i, v in d0.items()}
                    for i, v in d1.items(): d[i] = d.get(i, 0) - sgn * v
                    d[ci] = d.get(ci, 0) - 1
                    rows.append(d); lo.append(-np.inf); hi.append(-sgn * (c0 - c1))
    n = len(var)
    A = sparse.lil_matrix((len(rows), n))
    for i, d in enumerate(rows):
        for k, v in d.items(): A[i, k] = v
    cvec = np.zeros(n)
    for k, w in cost.items(): cvec[k] = w
    res = milp(cvec, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=np.ones(n), bounds=Bounds(0, 1))
    assert res.status == 0, res.message
    X = res.x
    exact_lane_order.optimum = round(res.fun) + ncross[0]        # the proven minimum of the summed crossings
    H = dict(H0)
    for parent, ch in kids.items():
        sib = [c for c in ch if c in used]
        if not free(parent) or len(sib) < 2: continue
        above = lambda p, q: (lambda d, c0: c0 + sum(v * round(X[i]) for i, v in d.items()))(*lin(z(p, q)))
        for i, c in enumerate(sorted(sib, key=lambda c: -sum(above(c, o) for o in sib if o != c))): H[c] = i
    return H


def exact_orders(ds, frames, H, path, entry_rule=True):
    """The order of lines at every frame with the fewest crossings, given the location order H (places fixed).
    Integer program: x[t,a,b] = 1 if a is above b at frame t, for two lines in the same place at t (lines in different
    places have the order of their places); transitivity inside a place; c >= |x[t] - x[t+1]| counts a crossing.
    Assumes one session per place and frame, as in these datasets (a session then is the lines of a place).
    entry_rule True: among the orders with the fewest crossings, prefer Tanahashi & Ma's placement (2012, 5.3): a line
    that enters a place from a place above goes above the lines that stay there, one from below goes below them.
    Each break of the rule costs eps < 1 / (number of such pairs), so it never trades a crossing."""
    import numpy as np
    from scipy import sparse
    from scipy.optimize import milp, LinearConstraint, Bounds
    loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
    assert all(len({ds["sessions"][si]["location"] for si in f}) == len(f) for f in frames), "one session per place"
    key = lambda l: [H[p] for p in path[l]]
    var, cost, rows, lo, hi = {}, [], [], [], []
    def x(t, a, b):  # 1 if a above b at t: a variable, or a constant (int) when the places decide it
        if loc[t][a] != loc[t][b]: return int(key(loc[t][a]) < key(loc[t][b]))
        if a > b: r = x(t, b, a); return ("neg", r)
        return ("v", var.setdefault((t, a, b), len(var)))   # a variable; a bare int is a constant
    def lin(term):   # term -> (coef dict, constant)
        if isinstance(term, int): return {}, term
        if term[0] == "neg": d, c0 = lin(term[1]); return {k: -v for k, v in d.items()}, 1 - c0
        return {term[1]: 1}, 0
    cvars = []
    for t in range(len(frames) - 1):
        for a, b in itertools.combinations(sorted(set(loc[t]) & set(loc[t + 1])), 2):
            (d0, c0), (d1, c1) = lin(x(t, a, b)), lin(x(t + 1, a, b))
            if not d0 and not d1: cost.append(("const", int(c0 != c1))); continue
            k = len(cvars); cvars.append(k)
            for sgn in (1, -1):   # c >= sgn (x0 - x1)
                coef = {("x", i): sgn * v for i, v in d0.items()}
                for i, v in d1.items(): coef[("x", i)] = coef.get(("x", i), 0) - sgn * v
                coef[("c", k)] = -1
                rows.append(coef); lo.append(-np.inf); hi.append(-sgn * (c0 - c1))
    for t, f in enumerate(frames):        # transitivity inside a place
        by = {}
        for c in loc[t]: by.setdefault(loc[t][c], []).append(c)
        for mem in by.values():
            for a, b, c in itertools.combinations(sorted(mem), 3):
                ab, bc, ac = var[(t, a, b)], var[(t, b, c)], var[(t, a, c)]
                rows.append({("x", ab): 1, ("x", bc): 1, ("x", ac): -1}); lo.append(0); hi.append(1)
    rule = []          # (variable term that should be 1, ...) for every entering line and staying line of a place
    if entry_rule:
        for t in range(1, len(frames)):
            for c in loc[t]:
                if c not in loc[t - 1] or loc[t - 1][c] == loc[t][c]: continue
                from_above = key(loc[t - 1][c]) < key(loc[t][c])
                for o in loc[t]:
                    if o != c and loc[t][o] == loc[t][c] and o in loc[t - 1] and loc[t - 1][o] == loc[t][c]:
                        rule.append(x(t, c, o) if from_above else x(t, o, c))     # c above o / o above c
    nx, nc = len(var), len(cvars)
    col = lambda k: k[1] if k[0] == "x" else nx + k[1]
    A = sparse.lil_matrix((len(rows), nx + nc))
    for i, coef in enumerate(rows):
        for k, v in coef.items(): A[i, col(k)] = v
    cvec = np.concatenate([np.zeros(nx), np.ones(nc)])
    eps = 1.0 / (len(rule) + 1)
    for term in rule:                       # cost eps * (1 - term)
        d, c0 = lin(term)
        for i, vv in d.items(): cvec[i] -= eps * vv
    if nx + nc:
        res = milp(cvec, constraints=LinearConstraint(A.tocsr(), lo, hi) if rows else None, integrality=np.ones(nx + nc),
                   bounds=Bounds(0, 1))
        assert res.status == 0, res.message
        xs = res.x
    else: xs = np.zeros(0)   # every order is decided by the places
    orders = []
    for t, f in enumerate(frames):
        cs = list(loc[t])
        above = lambda a, b: (lambda d, c0: c0 + sum(v * round(xs[i]) for i, v in d.items()))(*lin(x(t, a, b)))
        orders.append(sorted(cs, key=lambda c: (key(loc[t][c]), -sum(above(c, o) for o in cs if o != c and loc[t][o] == loc[t][c]))))
    crossings = sum(crossings_between(a, b) for a, b in zip(orders, orders[1:]))
    return orders, crossings


def layout_lanes(data, order="tree", share=False, shift=30.0, in_lane=True, exact=True):
    """Nested lanes for all scales at once. data: {scale name: dataset}, all with the same location tree.
    shift (plan B): None keeps every coarse band centred on its lane (plan A). A number w lets a coarser scale
    move its bands: each coarser scale gets its own bands in the same order, with the same gaps, its own height
    (minimised with W_HEIGHT), and w |centre of the band - centre of the lane| per place. in_lane True keeps
    every band inside the place's lane (the place never leaves its own range).
    share True: two sibling lanes that are never occupied at the same time may overlap (their bands are never drawn
    at the same time), so a parent need not hold every child side by side.
    order "geo": regions and prefectures north to south (geo_order), cities in the order with the fewest crossings.
    order "tree": the lanes follow the order of the location tree as given (e.g. north to south), so the height
    in the figure has a geographic meaning. order "crossings": the order with the fewest crossings (lane_order).
    One linear program places the lanes (the same for every scale) and the lines of every scale:
      a line lies inside the lane of its location; a child's lane lies inside its parent's; sibling lanes follow
      the lane order with at least LANE_GAP between them; d_in inside a session, >= d_out between sessions.
      min  W_STAY sum |dy| of lines that stay in their location + W_HEIGHT (height of the figure)
           + W_LANE sum (bottom - top) over the lanes + W_MOVE sum |dy| of lines that move.
    The lane term keeps a place no wider than its lines need: a place one person at a time visits gets a lane of width 0.
    Bands per scale (plan A): the lane of a place holds the lanes of all its descendants, which a coarse scale does not
    need. So each scale draws a place as a band centred on the place's lane, only as wide as that scale's lines need
    (half-width h >= 0, minimised with W_LANE): the centre of a place is the same at every scale and every time, the
    width depends on the scale. Lines of a scale lie in the band of their location; the band lies in the lane.
    Compacting each scale on its own instead would move a place by up to tens of line gaps between scales.
    The absolute value (not the square) keeps unmoved lines exactly level."""
    import numpy as np
    from scipy import sparse
    from scipy.optimize import linprog
    fine = max(data.values(), key=lambda ds: len({s["location"] for s in ds["sessions"]}))
    kids, path = tree_index(fine["locationTree"])
    if order == "tree": H = {c: i for ch in kids.values() for i, c in enumerate(ch)}
    elif order == "geo":                       # regions and prefectures north to south; cities with the fewest crossings
        H0 = geo_order(fine, kids, path)
        H = exact_lane_order(data, path, kids, H0, free=lambda parent: len(path.get(parent, [])) == 2)
    else: H = exact_lane_order(data, path, kids, order_locations(fine, frames_of(fine)[1])[0])
    used = {p for s in fine["sessions"] for p in path[s["location"]]}
    var = {}
    def v(key):
        return var.setdefault(key, len(var))
    for l in used: v(("T", l)); v(("B", l))
    v("height")
    cost, ub, ub_b, eq, eq_b = {}, [], [], [], []
    le = lambda coef, b: (ub.append(coef), ub_b.append(b))            # sum coef <= b
    for l in used:
        le([(v(("T", l)), 1), (v(("B", l)), -1)], 0)
        if len(path[l]) > 1:
            par = path[l][-2]
            le([(v(("T", par)), 1), (v(("T", l)), -1)], 0); le([(v(("B", l)), 1), (v(("B", par)), -1)], 0)
        else:
            le([(v(("B", l)), 1), (v("height"), -1)], 0); le([(v(("T", l)), -1)], 0)   # 0 <= top, bottom <= height
    occ = {}   # location node -> frames (indices of the finest dataset) where someone is below it
    for t, f in enumerate(frames_of(fine)[1]):
        for si in f:
            for p in path[fine["sessions"][si]["location"]]: occ.setdefault(p, set()).add(t)
    for parent, ch in kids.items():
        sib = sorted((c for c in ch if c in used), key=lambda c: H[c])
        pairs = [(a, b) for i, a in enumerate(sib) for b in sib[i + 1:] if occ[a] & occ[b]] if share else list(zip(sib, sib[1:]))
        for a, b in pairs:
            le([(v(("B", a)), 1), (v(("T", b)), -1)], -LANE_GAP[min(len(path[a]) - 1, len(LANE_GAP) - 1)])
    cost[v("height")] = W_HEIGHT
    for l in used: cost[v(("B", l))] = cost.get(v(("B", l)), 0) + W_LANE; cost[v(("T", l))] = cost.get(v(("T", l)), 0) - W_LANE
    out = {}
    for name, ds in data.items():
        t0, frames = frames_of(ds)
        if exact: orders, x = exact_orders(ds, frames, H, path); trips = 0
        else: orders, x, trips = order_frames(ds, frames, H, path, kids, None)
        loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        ses = [{c: si for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        y = lambda c, t: v((name, c, t))
        places = {loc[t][c] for t in range(len(orders)) for c in loc[t]}
        if shift is not None and ds is not fine:                              # plan B: free bands at a coarser scale
            bt = lambda l: v((name, "bt", l)); bb = lambda l: v((name, "bb", l))
            top, bot = v((name, "top")), v((name, "bot")); cost[bot] = cost.get(bot, 0) + W_HEIGHT; cost[top] = cost.get(top, 0) - W_HEIGHT
            for l in places:
                le([(bt(l), 1), (bb(l), -1)], 0); le([(top, 1), (bt(l), -1)], 0); le([(bb(l), 1), (bot, -1)], 0)
                cost[bb(l)] = cost.get(bb(l), 0) + W_LANE; cost[bt(l)] = cost.get(bt(l), 0) - W_LANE
                a = v((name, "shift", l)); cost[a] = shift                     # a >= |(bt+bb)/2 - (T+B)/2|
                le([(bt(l), .5), (bb(l), .5), (v(("T", l)), -.5), (v(("B", l)), -.5), (a, -1)], 0)
                le([(bt(l), -.5), (bb(l), -.5), (v(("T", l)), .5), (v(("B", l)), .5), (a, -1)], 0)
                if in_lane: le([(v(("T", l)), 1), (bt(l), -1)], 0); le([(bb(l), 1), (v(("B", l)), -1)], 0)
            seq = sorted(places, key=lambda l: [H[p] for p in path[l]])
            for a_, b_ in zip(seq, seq[1:]):
                depth = next(i for i, (x1, x2) in enumerate(zip(path[a_], path[b_])) if x1 != x2)
                le([(bb(a_), 1), (bt(b_), -1)], -LANE_GAP[min(depth, len(LANE_GAP) - 1)])
            band_of = lambda l: ([(bt(l), 1)], [(bb(l), 1)])
        else:
            band_of = None
        for l in ([] if band_of else places):                                 # plan A: the band of l = centre of the lane +- h
            h = v((name, "h", l)); cost[h] = cost.get(h, 0) + 2 * W_LANE
            le([(h, -1)], 0)
            le([(v(("T", l)), 2), (v(("B", l)), -1), (v(("T", l)), -1), (h, 2)], 0)   # centre - h >= top: (T+B)/2 - h >= T
        for t, o in enumerate(orders):
            for c in o:
                l = loc[t][c]
                if band_of:
                    le([(v((name, "bt", l)), 1), (y(c, t), -1)], 0); le([(y(c, t), 1), (v((name, "bb", l)), -1)], 0)
                else:
                    h = v((name, "h", l))           # (T+B)/2 - h <= y <= (T+B)/2 + h
                    le([(v(("T", l)), 0.5), (v(("B", l)), 0.5), (h, -1), (y(c, t), -1)], 0)
                    le([(y(c, t), 1), (v(("T", l)), -0.5), (v(("B", l)), -0.5), (h, -1)], 0)
                if t + 1 < len(orders) and c in loc[t + 1]:
                    d = v((name, "d", c, t)); cost[d] = W_STAY if loc[t][c] == loc[t + 1][c] else W_MOVE
                    le([(y(c, t), 1), (y(c, t + 1), -1), (d, -1)], 0); le([(y(c, t), -1), (y(c, t + 1), 1), (d, -1)], 0)
            for a, b in zip(o, o[1:]):
                if ses[t][a] == ses[t][b]: eq.append([(y(b, t), 1), (y(a, t), -1)]); eq_b.append(D_IN)
                else:
                    la, lb = loc[t][a], loc[t][b]
                    if la == lb: gap = D_OUT          # two sessions in one place
                    else:
                        depth = next((i for i, (p1, p2) in enumerate(zip(path[la], path[lb])) if p1 != p2), len(path[la]) - 1)
                        gap = D_SIB if path[la][:-1] == path[lb][:-1] else LANE_GAP[min(depth, len(LANE_GAP) - 1)]
                    le([(y(b, t), -1), (y(a, t), 1)], -gap)
        out[name] = (t0, orders, x, trips)
    n = len(var)
    def mat(rows):
        r, c, d = zip(*[(i, k, val) for i, coef in enumerate(rows) for k, val in coef])
        return sparse.csr_matrix((d, (r, c)), shape=(len(rows), n))
    cvec = np.zeros(n)
    for k, w in cost.items(): cvec[k] = w
    res = linprog(cvec, A_ub=mat(ub), b_ub=ub_b, A_eq=mat(eq) if eq else None, b_eq=eq_b if eq else None,
                  bounds=[(None, None)] * n, method="highs")
    assert res.status == 0, res.message
    lanes = {l: (float(res.x[var[("T", l)]]), float(res.x[var[("B", l)]])) for l in used}
    extent = (min(a for a, b in lanes.values()), max(b for a, b in lanes.values()))
    result = {}
    for name, (t0, orders, x, trips) in out.items():
        bands = {}
        for (key, val) in var.items():
            if isinstance(key, tuple) and len(key) == 3 and key[0] == name and key[1] == "h":
                l = key[2]; c = sum(lanes[l]) / 2; hh = float(res.x[val]); bands[l] = (c - hh, c + hh)
            if isinstance(key, tuple) and len(key) == 3 and key[0] == name and key[1] == "bt":
                l = key[2]; bands[l] = (float(res.x[val]), float(res.x[var[(name, "bb", l)]]))
        ext = (extent[0], max(b for a, b in bands.values()) if (shift is not None and data[name] is not fine) else extent[1])
        ys = [{c: float(res.x[var[(name, c, t)]]) for c in o} for t, o in enumerate(orders)]
        wig = sum(1 for a, b in zip(ys, ys[1:]) for c in a if c in b and abs(a[c] - b[c]) > 1e-3)
        result[name] = {"timeStart": t0, "crossings": x, "wiggles": wig, "roundTrips": trips, "qp": {"status": "solved", "violation": 0.0},
                        "lanes": bands, "places": lanes, "extent": ext, "locRank": H, "time": [{"order": o, "y": yy} for o, yy in zip(orders, ys)]}
    return result


W_DRIFT = 10.0   # a band that moves between two times costs this much per unit


def layout_flex(data, order="crossings", tau=2 * D_IN, fixed_fine=False):
    # tau: one number for every scale, or {scale name: number} (e.g. larger for coarser scales, which have fewer bands)
    # fixed_fine True: the finest scale keeps one fixed lane per place for all times (it has the most bands, so its
    # places must not move); its lane centres are the references, and only the coarser scales move within tau.
    """Nested places whose bands may move a little over time (order kept, position near a reference).
    Every location node gets one reference height R, the same at every scale: the references keep the location
    order, leaves at least d_in apart, and a parent's reference lies between its first and last leaf. At each scale
    and time, the band of an occupied place is centred within tau of its reference and is only as wide as its lines
    at that time; bands of the places occupied at the same time keep the order with the gaps of their level.
    Bands of empty places are not drawn and need no room, so the figure can be lower than with fixed lanes.
      min W_STAY |dy| (staying lines) + W_HEIGHT (height of each scale) + W_LANE (band widths)
          + W_DRIFT |band centre moves between times| + W_MOVE |dy| (moving lines)."""
    import numpy as np
    from scipy import sparse
    from scipy.optimize import linprog
    fine = max(data.values(), key=lambda ds: len({s["location"] for s in ds["sessions"]}))
    kids, path = tree_index(fine["locationTree"])
    if order == "geo": H = lane_order_total(data, geo_order(fine, kids, path), path, kids, only_depth=3)
    else: H = lane_order_total(data, lane_order(data, order_locations(fine, frames_of(fine)[1])[0], path, kids), path, kids)
    used = {p for s in fine["sessions"] for p in path[s["location"]]}
    key = lambda l: [H[p] for p in path[l]]
    var, cost, ub, ub_b, eq, eq_b = {}, {}, [], [], [], []
    v = lambda k: var.setdefault(k, len(var))
    le = lambda coef, b: (ub.append(coef), ub_b.append(b))
    def gap_of(a, b):   # least gap between places a and b, by the level where their paths part
        if a == b: return D_OUT
        if path[a][:-1] == path[b][:-1]: return D_SIB
        depth = next((i for i, (p1, p2) in enumerate(zip(path[a], path[b])) if p1 != p2), len(path[a]) - 1)
        return LANE_GAP[min(depth, len(LANE_GAP) - 1)]
    leaves = sorted((l for l in used if not any(c in used for c in kids.get(l, []))), key=key)
    for a, b in zip(leaves, leaves[1:]): le([(v(("R", a)), 1), (v(("R", b)), -1)], -D_IN)
    for l in used:
        below = [x for x in leaves if l in path[x]]
        if l not in below:
            le([(v(("R", below[0])), 1), (v(("R", l)), -1)], 0); le([(v(("R", l)), 1), (v(("R", below[-1])), -1)], 0)
    le([(v(("R", leaves[0])), -1)], 0)                                       # references start at 0
    out = {}
    for name, ds in data.items():
        t0, frames = frames_of(ds)
        orders, x = exact_orders(ds, frames, H, path)
        loc = [{c: ds["sessions"][si]["location"] for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        ses = [{c: si for si in f for c in ds["sessions"][si]["members"]} for f in frames]
        y = lambda c, t: v((name, c, t)); top, bot = v((name, "top")), v((name, "bot"))
        tau_s = tau[name] if isinstance(tau, dict) else tau
        if fixed_fine and ds is fine:                  # one lane per place: same band at every time, places in order
            for l in leaves:
                LT, LB = v(("LT", l)), v(("LB", l))
                le([(LT, 1), (LB, -1)], 0); le([(top, 1), (LT, -1)], 0); le([(LB, 1), (bot, -1)], 0)
                cost[LB] = cost.get(LB, 0) + W_LANE; cost[LT] = cost.get(LT, 0) - W_LANE
                eq.append([(LT, .5), (LB, .5), (v(("R", l)), -1)]); eq_b.append(0)       # reference = lane centre
            for a_, b_ in zip(leaves, leaves[1:]): le([(v(("LB", a_)), 1), (v(("LT", b_)), -1)], -gap_of(a_, b_))
        cost[bot] = cost.get(bot, 0) + W_HEIGHT; cost[top] = cost.get(top, 0) - W_HEIGHT
        for t, o in enumerate(orders):
            occ = sorted({loc[t][c] for c in o}, key=key)
            for l in occ:
                bt, bb, R = v((name, "bt", l, t)), v((name, "bb", l, t)), v(("R", l))
                if fixed_fine and ds is fine:
                    eq.append([(bt, 1), (v(("LT", l)), -1)]); eq_b.append(0); eq.append([(bb, 1), (v(("LB", l)), -1)]); eq_b.append(0)
                le([(bt, 1), (bb, -1)], 0); le([(top, 1), (bt, -1)], 0); le([(bb, 1), (bot, -1)], 0)
                cost[bb] = cost.get(bb, 0) + W_LANE; cost[bt] = cost.get(bt, 0) - W_LANE
                le([(bt, .5), (bb, .5), (R, -1)], tau_s); le([(bt, -.5), (bb, -.5), (R, 1)], tau_s)      # |centre - R| <= tau
                if t + 1 < len(orders) and l in {loc[t + 1][c] for c in orders[t + 1]}:
                    d = v((name, "drift", l, t)); cost[d] = W_DRIFT
                    bt2, bb2 = v((name, "bt", l, t + 1)), v((name, "bb", l, t + 1))
                    le([(bt, .5), (bb, .5), (bt2, -.5), (bb2, -.5), (d, -1)], 0); le([(bt, -.5), (bb, -.5), (bt2, .5), (bb2, .5), (d, -1)], 0)
            for a_, b_ in zip(occ, occ[1:]):
                le([(v((name, "bb", a_, t)), 1), (v((name, "bt", b_, t)), -1)], -gap_of(a_, b_))
            for c in o:
                l = loc[t][c]
                le([(v((name, "bt", l, t)), 1), (y(c, t), -1)], 0); le([(y(c, t), 1), (v((name, "bb", l, t)), -1)], 0)
                if t + 1 < len(orders) and c in loc[t + 1]:
                    dd = v((name, "d", c, t)); cost[dd] = W_STAY if loc[t][c] == loc[t + 1][c] else W_MOVE
                    le([(y(c, t), 1), (y(c, t + 1), -1), (dd, -1)], 0); le([(y(c, t), -1), (y(c, t + 1), 1), (dd, -1)], 0)
            for a_, b_ in zip(o, o[1:]):
                if ses[t][a_] == ses[t][b_]: eq.append([(y(b_, t), 1), (y(a_, t), -1)]); eq_b.append(D_IN)
                else: le([(y(b_, t), -1), (y(a_, t), 1)], -gap_of(loc[t][a_], loc[t][b_]))
        out[name] = (t0, orders, x, loc)
    n = len(var)
    def mat(rows):
        r, c, d = zip(*[(i, k, val) for i, coef in enumerate(rows) for k, val in coef])
        return sparse.csr_matrix((d, (r, c)), shape=(len(rows), n))
    cvec = np.zeros(n)
    for k, w in cost.items(): cvec[k] = w
    res = linprog(cvec, A_ub=mat(ub), b_ub=ub_b, A_eq=mat(eq) if eq else None, b_eq=eq_b if eq else None, bounds=[(None, None)] * n, method="highs")
    assert res.status == 0, res.message
    X = res.x; ref = {l: float(X[var[("R", l)]]) for l in used}
    lo = min(float(X[var[(name, "top")]]) for name in data)
    result = {}
    for name, (t0, orders, x, loc) in out.items():
        ys = [{c: float(X[var[(name, c, t)]]) for c in o} for t, o in enumerate(orders)]
        bands_t = [{l: (float(X[var[(name, "bt", l, t)]]), float(X[var[(name, "bb", l, t)]])) for l in {loc[t][c] for c in o}} for t, o in enumerate(orders)]
        wig = sum(1 for a, b in zip(ys, ys[1:]) for c in a if c in b and abs(a[c] - b[c]) > 1e-3)
        result[name] = {"timeStart": t0, "crossings": x, "wiggles": wig, "qp": {"status": "solved", "violation": 0.0}, "ref": ref,
                        "bandsT": bands_t, "extent": (lo, float(X[var[(name, "bot")]])), "locRank": H,
                        "time": [{"order": o, "y": yy} for o, yy in zip(orders, ys)]}
    return result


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
    # per-frame location order: lines a | b swap locations between two frames. StoryFlow keeps the locations and crosses once;
    # α = 0 swaps the locations instead.
    tree = {"id": "root", "children": [{"id": 0, "children": []}, {"id": 1, "children": []}]}
    ds = {"characters": [{"id": 0}, {"id": 1}], "locations": [{"id": 0}, {"id": 1}], "locationTree": tree,
          "sessions": [{"location": 0, "members": [0], "start": 0, "end": 1}, {"location": 1, "members": [1], "start": 0, "end": 1},
                       {"location": 1, "members": [0], "start": 1, "end": 2}, {"location": 0, "members": [1], "start": 1, "end": 2}]}
    assert layout(ds)["crossings"] == 1 and layout(ds, alpha=1)["crossings"] == 1 and layout(ds, alpha=0)["crossings"] == 0
    # nested lanes: the two lines swap places, so both must move; each stays inside its place's lane
    r = layout_lanes({"only": ds})["only"]; la = r["lanes"]
    assert r["qp"]["status"] == "solved" and r["wiggles"] == 2
    assert all(la[l][0] - 1e-6 <= m["y"][c] <= la[l][1] + 1e-6 for m, where in zip(r["time"], [{0: 0, 1: 1}, {0: 1, 1: 0}]) for c, l in where.items())
    print("ok")


if __name__ == "__main__":
    demo()
