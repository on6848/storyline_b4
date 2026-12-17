"""Figures for the page from eval_many.csv and eval_q.csv.   .venv/bin/python plot_eval.py"""
import csv, statistics as st, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf"); plt.rcParams["font.family"] = "IPAPGothic"
NAVY, ACC, GRAY, INK = "#1F4E79", "#C8641E", "#8A929C", "#1F2328"
R = list(csv.DictReader(open("eval_q.csv"))); qs = ["0", "0.1", "0.25", "0.5"]
fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200); ser = {}
for m, col, mk, lab in [("StoryFlow", GRAY, "s", "StoryFlow"), ("提案 α=0.25", NAVY, "o", "提案手法 α = 0.25"), ("提案 α=0", ACC, "^", "提案手法 α = 0")]:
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
fig.text(0.012, 0.965, "合成データ 2：同じ地方の中で都道府県が分かれるほど、α = 0 で粒度間の並びが変わる", fontsize=13, color=NAVY, va="top")
fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig("figures/eval_q.png")
