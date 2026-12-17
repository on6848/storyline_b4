"""Is the compaction of storyflow_paper.py the paper's QP (5), solved to its optimum?

    .venv/bin/python check_compaction.py
For every dataset, scale and method:
  1. the output satisfies (5a)-(5d): order kept, aligned lines level, d_in inside a session, >= d_out between sessions
  2. the objective sum (y_ij - y_i,j+1)^2 + beta sum y_ij^2 computed from the output equals the solver's optimum
  3. an interior-point solver (Clarabel; the paper used Mosek's interior-point method) gives the same optimum and
     the same heights as OSQP
"""
import json, numpy as np, osqp, clarabel
from scipy import sparse
import storyflow_paper as sp

captured = {}
class Spy(osqp.OSQP):                     # records the QP that compact() hands to OSQP
    def setup(self, P, q, A, l, u, **kw):
        captured.update(P=P, q=q, A=A, l=l, u=u); return super().setup(P, q, A, l, u, **kw)
osqp.OSQP = Spy

def clarabel_solve(P, q, A, l, u):
    eq = np.isclose(l, u); A = sparse.csc_matrix(A)
    Ae, be = A[eq], u[eq]; Ai, bi = -A[~eq], -l[~eq]            # l <= Ax  ->  -Ax <= -l   (u is +inf there)
    assert np.all(np.isinf(u[~eq]))
    st = clarabel.DefaultSettings(); st.verbose = False
    s = clarabel.DefaultSolver(sparse.csc_matrix(sparse.triu(P)), q, sparse.vstack([Ae, Ai]).tocsc(), np.concatenate([be, bi]),
                               [clarabel.ZeroConeT(int(eq.sum())), clarabel.NonnegativeConeT(int((~eq).sum()))], st).solve()
    return np.array(s.x), str(s.status)

worst = dict(viol=0, obj=0, dy=0); n = 0
for D in ["alpha_demo", "mixed", "mixed2"]:
    for k in ["municipality", "prefecture", "region"]:
        ds = json.load(open(f"dataset/{k}_sessions_{D}.json")); t0, frames = sp.frames_of(ds)
        for alpha in [None, 0.5, 0.25, 0.0]:
            r = sp.layout(ds, alpha); ys = [m["y"] for m in r["time"]]; orders = [m["order"] for m in r["time"]]
            # 1. constraints, recomputed from the output and the data (not from the solver's matrices)
            v = 0.0
            for t, o in enumerate(orders):
                so = {c: si for si in frames[t] for c in ds["sessions"][si]["members"]}
                for a, b in zip(o, o[1:]):
                    gap = ys[t][b] - ys[t][a]
                    v = max(v, abs(gap - sp.D_IN) if so[a] == so[b] else max(0, sp.D_OUT - gap))
                if t + 1 < len(orders):
                    for c in sp.align(sp.sessions_in_order(ds, frames[t], o), sp.sessions_in_order(ds, frames[t + 1], orders[t + 1])):
                        v = max(v, abs(ys[t][c] - ys[t + 1][c]))
            # 2. the paper's objective from the output
            obj = sum((a[c] - b[c]) ** 2 for a, b in zip(ys, ys[1:]) for c in a if c in b) + sp.BETA * sum(x * x for y in ys for x in y.values())
            # 3. interior point on the same QP
            x, status = clarabel_solve(**captured); obj2 = 0.5 * x @ (sparse.csc_matrix(captured["P"]) + sparse.triu(captured["P"], 1).T) @ x
            yo = np.array([ys[t][c] for t, o in enumerate(orders) for c in o])
            n += 1; assert r["qp"]["status"] == "solved" and status == "Solved", (D, k, alpha, r["qp"], status)
            worst["viol"] = max(worst["viol"], v); worst["obj"] = max(worst["obj"], abs(obj - obj2) / obj2); worst["dy"] = max(worst["dy"], float(np.abs(x - yo).max()))
print("QP の数", n)
print("制約 (5a)-(5d) の破れの最大 %.2e（d_in = %d）" % (worst["viol"], sp.D_IN))
print("目的関数の値：OSQP と内点法の相対差の最大 %.2e" % worst["obj"])
print("線の高さ：OSQP と内点法の差の最大 %.4f（d_in = %d）" % (worst["dy"], sp.D_IN))
