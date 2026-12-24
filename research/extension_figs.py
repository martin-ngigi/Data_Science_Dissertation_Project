"""Charts for the decomposition of the gap and the repair of the cut-off. Usage: python extension_figs.py -> results/fig_parts.png, fig_mitigation.png"""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999", "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "text.color": "#191919", "axes.labelcolor": "#444", "xtick.color": "#444", "ytick.color": "#191919", "legend.frameon": False})
B, O, GREY = "#257de0", "#f47230", "#8a8a8a"
E = json.load(open("results/extensions.json"))
def save(f, n): f.savefig(f"results/{n}.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(f)

# waterfall: the parts of each gap, one after another
f, axs = plt.subplots(1, 2, figsize=(7.4, 3.7), sharey=True)
order = ["Age", "Education", "Wealth", "Livelihood", "Marital status", "Gender", "Residence", "Not explained"]
for ax, (k, t) in zip(axs, (("dig_excl", "Digital exclusion"), ("fin_excl", "Financial exclusion"))):
    d = {a: 100 * v[0] for a, v in E["decomposition"][k]["w_trim"].items()}; at, rows = 0, []
    for a in order: rows.append((a, at, d[a])); at += d[a]
    rows.append(("Whole gap", 0, d["gap"])); top = d["gap"] * 1.24
    for i, (a, x, v) in enumerate(rows):
        ax.barh(i, v, left=x, height=.62, color=GREY if a == "Not explained" else "#191919" if a == "Whole gap" else O if v > 0 else B)
        if i < len(rows) - 1: ax.plot([x + v] * 2, [i - .31, i + 1.31], color="#bbb", lw=.8, zorder=0)
        ax.text(max(x, x + v) + top * .015, i, f"{v:+.1f}" if a != "Whole gap" else f"{v:.1f}", va="center", fontsize=9.5, bbox=dict(fc="white", ec="none", pad=.5))
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.set_ylim(len(rows) - .4, -.6); ax.set_title(t); ax.set_xlabel("Percentage points"); ax.axvline(0, color="#999", lw=.8); ax.tick_params(axis="y", length=0)
    ax.set_xlim(min(0, min(min(x, x + v) for _, x, v in rows)) * 1.15, top)
f.tight_layout(w_pad=2); save(f, "fig_parts")

# from one cut-off (hollow) to a cut-off for each type (filled)
P = E["fin_excl"]["mitigation"]["policies"]
G = [("None", "No disability"), ("Sensory", "Sensory"), ("Physical", "Physical"), ("Cognitive/communication", "Cognitive or\ncommunication"), ("Multiple", "Multiple"), ("PWD", "All PWDs")]
f, axs = plt.subplots(1, 2, figsize=(7.4, 3.3), sharey=True)
for ax, (m, t, hi) in zip(axs, (("recall", "Excluded people found (recall), %", 108), ("fpr", "False alarms (false positive rate), %", 43))):
    for i, (g, l) in enumerate(G):
        a, b = 100 * P["single"][g][m][0], 100 * P["by_type"][g][m][0]; lo, up = (100 * z for z in P["by_type"][g][m][1:]); c = B if g == "None" else O
        ax.plot([lo, up], [i + .24] * 2, color=c, lw=1, alpha=.7); same = abs(a - b) < .5
        if not same: ax.annotate("", (b, i), (a, i), arrowprops=dict(arrowstyle="-|>", color="#777", lw=1.2, shrinkA=5, shrinkB=5, mutation_scale=10)); ax.text(a - hi * .025, i, f"{a:.0f}", ha="right", va="center", fontsize=9.5)
        ax.scatter([a], [i], s=52, facecolor="white", edgecolor=c, lw=1.6, zorder=3); ax.scatter([b], [i], s=52, color=c, zorder=4)
        ax.text(b + hi * .025, i, f"{b:.0f}", va="center", fontsize=9.5, fontweight="bold")
    ax.set_yticks(range(len(G)), [l for _, l in G]); ax.set_ylim(len(G) - .4, -.6); ax.set_xlim(0, hi); ax.set_title(t); ax.tick_params(axis="y", length=0); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True)
h = [plt.Line2D([], [], marker="o", ls="", mfc="white", mec=O, mew=1.6, ms=7), plt.Line2D([], [], marker="o", ls="", color=O, ms=7), plt.Line2D([], [], color=O, lw=1)]
f.legend(h, ["One threshold for everyone", "Threshold by type", "95% CI, threshold by type"], loc="lower center", ncol=3, bbox_to_anchor=(.55, -.07)); f.tight_layout(w_pad=2); save(f, "fig_mitigation")
