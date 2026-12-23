"""Framework and workflow diagrams -> results/fig_framework.png, fig_pipeline.png"""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Arial"
def box(ax, x, y, t, fc="#eef4fc", ec="#257de0", s=10): ax.text(x, y, t, ha="center", va="center", fontsize=s, bbox=dict(boxstyle="round,pad=.55", fc=fc, ec=ec))
ar = lambda ax, a, b, **k: ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.4, **k))
f, ax = plt.subplots(figsize=(6.6, 3.4)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 5.6)
ar(ax, (2.15, 3), (3.15, 3)); ar(ax, (4.6, 3), (5.15, 3)); ar(ax, (7.3, 3), (8.2, 3))
ar(ax, (1.1, 3.55), (8.9, 3.55), connectionstyle="arc3,rad=-.28"); ax.text(5, 5.15, "Direct association", ha="center", fontsize=9, color="#444")
ar(ax, (3.9, 2.45), (8.7, 2.45), connectionstyle="arc3,rad=.18")
for x, t in [(1.1, "Disability\nstatus and type"), (3.85, "Digital\ninclusion"), (6.27, "Digital financial\nservices"), (8.9, "Financial\ninclusion")]: box(ax, x, 3, t)
box(ax, 5, .55, "Age, gender, education, wealth, livelihood, marital status and location (may influence every step)", "#f5f5f5", "#8a8a8a", 9)
f.savefig("results/fig_framework.png", dpi=200, bbox_inches="tight", facecolor="w")
f, ax = plt.subplots(figsize=(9.6, 1.9)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 3)
L = ["Survey data\n20,871 interviews", "Cleaning and\nleakage checks\n19,706 adults", "Indices and\noutcomes", "Statistics\n(RQ1–RQ3)", "Models and\nSHAP (RQ4)", "Fairness\naudit (RQ5)"]
for i, t in enumerate(L):
    box(ax, 1 + 2 * i, 1.5, t, s=9)
    if i < 5: ar(ax, (1.76 + 2 * i, 1.5), (2.24 + 2 * i, 1.5))
f.savefig("results/fig_pipeline.png", dpi=200, bbox_inches="tight", facecolor="w")
