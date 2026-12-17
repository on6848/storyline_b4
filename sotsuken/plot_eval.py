"""Figures for the page from eval_many.csv and eval_q.csv (the per-frame location order).   .venv/bin/python plot_eval.py"""
import csv, statistics as st, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"); plt.rcParams["font.family"] = "IPAPGothic"
NAVY, ACC, GRAY, INK = "#1F4E79", "#C8641E", "#8A929C", "#1F2328"
R = list(csv.DictReader(open("eval_q.csv"))); qs = ["0", "0.1", "0.25", "0.5"]
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200); ser = {}
for m, col, mk, lab in [("StoryFlow", GRAY, "s", "StoryFlow"), ("提案 α=0.25", NAVY, "o", "場所の入れ替え α = 0.25"), ("提案 α=0", ACC, "^", "場所の入れ替え α = 0")]:
    y = [st.mean(float(r["k_pref_region"]) for r in R if r["q"] == q and r["method"] == m) for q in qs]; ser[m] = y
    ax.plot(range(4), y, color=col, lw=3, marker=mk, ms=9, zorder=3); ax.text(3.08, y[-1], lab, color=col, fontsize=12, va="center")
n = [sum(float(r["k_pref_region"]) > 0.2 for r in R if r["q"] == q and r["method"] == "提案 α=0") for q in qs]
for i, (v, k) in enumerate(zip(ser["提案 α=0"], n)):
    if i: ax.annotate("0.2 超 %d 個" % k, (i, v), (i, v + 0.022), ha="center", fontsize=11, color=ACC)
ax.annotate("q = 0：同じ地方の人は全員同じ都道府県\n→ 2 枚の図の並びは同じ（変化率 0）", xy=(0.03, 0.001), xytext=(1.55, 0.012), fontsize=11.5, color=INK,
            arrowprops=dict(arrowstyle="->", color=INK, lw=1.4), bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=INK, lw=1.4), va="center")
ax.set_xticks(range(4)); ax.set_xticklabels(qs, fontsize=12); ax.set_xlim(-0.25, 4.25); ax.set_ylim(-0.005, 0.2)
ax.set_xlabel("q：同じ地方の中で、2 つ目の都道府県にいる人の割合", fontsize=12, color=INK)
ax.set_ylabel("都道府県の図と地方の図の並びの変化率（100 個の平均）", fontsize=12, color=INK)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
ax.grid(axis="y", color="#E6E9ED", lw=1); ax.set_axisbelow(True)
fig.text(0.012, 0.965, "合成データ 2：同じ地方の中で都道府県が分かれるほど、場所の入れ替え（α = 0）で粒度間の並びが変わる", fontsize=13, color=NAVY, va="top")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig("figures/eval_q.png")


# figure 6: 300 datasets, crossings against StoryFlow and the change between scales
R = list(csv.DictReader(open("eval_many.csv"))); by = {(r["condition"], r["seed"], r["method"]): r for r in R}
keys = sorted({(r["condition"], r["seed"]) for r in R})
tot = lambda r: sum(int(r[k]) for k in ["x_muni", "x_pref", "x_region"])
kk = lambda r: (float(r["k_muni_pref"]) + float(r["k_pref_region"])) / 2
fig, ax = plt.subplots(figsize=(10, 6.2), dpi=200); pts = {}
for m, col, mk in [("StoryFlow", GRAY, "s"), ("提案 α=0.25", NAVY, "o"), ("提案 α=0", ACC, "^")]:
    x = [tot(by[c + (m,)]) / tot(by[c + ("StoryFlow",)]) for c in keys]; y = [kk(by[c + (m,)]) for c in keys]; pts[m] = (x, y)
    ax.scatter(x, y, s=22, color=col, alpha=.55, marker=mk, linewidths=0, zorder=3 if m != "StoryFlow" else 2)
ax.axhline(0.2, color=GRAY, lw=1, ls=(0, (4, 4)), zorder=1)
ax.text(0.305, 0.207, "並びの変化率 0.2", color="#4A515A", fontsize=10, va="bottom")
ax.set_xlim(0.3, 1.2); ax.set_ylim(-0.02, 0.72)
ax.set_xlabel("交差数（StoryFlow を 1 としたときの比。3 つの粒度の合計）", fontsize=12, color=INK)
ax.set_ylabel("粒度間の並びの変化率（2 組の平均）", fontsize=12, color=INK)
for sp_ in ["top", "right"]: ax.spines[sp_].set_visible(False)
ax.grid(axis="y", color="#E6E9ED", lw=1); ax.set_axisbelow(True)
def label(txt, xy, xytext, col):
    ax.annotate(txt, xy=xy, xytext=xytext, color=col, fontsize=11.5, ha="left", va="center",
                arrowprops=dict(arrowstyle="->", color=col, lw=1.6), bbox=dict(boxstyle="round,pad=0.4", fc="white", ec=col, lw=1.6))
n02 = lambda m: sum(v > 0.2 for v in pts[m][1])
label("StoryFlow（300 個）\n変化率の平均 %.2f" % st.mean(pts["StoryFlow"][1]), (1.0, 0.05), (1.02, 0.30), "#4A515A")
label("場所の入れ替え α = 0.25\n交差数 平均 %.2f 倍\n変化率 平均 %.2f、0.2 超は %d 個" % (st.mean(pts["提案 α=0.25"][0]), st.mean(pts["提案 α=0.25"][1]), n02("提案 α=0.25")), (0.72, 0.03), (0.74, 0.47), NAVY)
label("場所の入れ替え α = 0\n交差数 平均 %.2f 倍\n変化率 平均 %.2f、0.2 超は %d 個" % (st.mean(pts["提案 α=0"][0]), st.mean(pts["提案 α=0"][1]), n02("提案 α=0")), (0.55, 0.42), (0.32, 0.63), ACC)
fig.text(0.012, 0.965, "合成データ 300 個：時刻ごとの場所の入れ替えは交差数を約 3 割減らす。α = 0 では一部のデータで粒度間の並びが大きく変わる", fontsize=12, color=NAVY, va="top")
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig("figures/eval_many.png")
