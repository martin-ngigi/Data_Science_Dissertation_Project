"""The four diagrams in plain black and white -> results/fig_framework, fig_pipeline, fig_api, fig_mediation (.png).
Run last: it replaces the versions drawn by extra_figs.py, figures.py, more_figures.py and dashboard_figs.py."""
import json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams["font.family"] = "Arial"
def page(w, h):
    f = plt.figure(figsize=(w, h)); ax = f.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set(xlim=(0, w), ylim=(0, h)); return f, ax   # units: inches
def box(ax, x, y, w, h, t, s=9): ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="white", ec="black", lw=.9)); ax.text(x, y, t, ha="center", va="center", fontsize=s, color="black", linespacing=1.25)
def arrow(ax, a, b, **k): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color="black", lw=.9, shrinkA=0, shrinkB=0, mutation_scale=9, **k))
def save(f, n): f.savefig(f"results/{n}.png", dpi=300, facecolor="white"); plt.close(f)

# conceptual framework
f, ax = page(6.1, 2.75); y = 1.55; X = [.65, 2.2, 3.85, 5.45]; W = [1.2, 1.0, 1.3, 1.2]
for x, w, t in zip(X, W, ["Disability\nstatus and type", "Digital\ninclusion", "Digital financial\nservices", "Financial\ninclusion"]): box(ax, x, y, w, .52, t)
for i in range(3): arrow(ax, (X[i] + W[i] / 2, y), (X[i + 1] - W[i + 1] / 2, y))
ax.plot([X[0], X[0], 5.6], [y + .26, 2.35, 2.35], color="black", lw=.9); arrow(ax, (5.6, 2.35), (5.6, y + .26)); ax.text(3.1, 2.42, "Direct association", ha="center", va="bottom", fontsize=9)
ax.plot([X[1], X[1], 5.6], [y - .26, .98, .98], color="black", lw=.9); arrow(ax, (5.6, .98), (5.6, y - .26))
box(ax, 3.05, .35, 5.6, .5, "Age, gender, education, wealth, livelihood, marital status and location\n(may influence every step)"); save(f, "fig_framework")

# workflow
f, ax = page(6.1, .95); w, g = .87, .16; T = ["Survey data\n20,871\ninterviews", "Cleaning and\nleakage checks\n19,706 adults", "Indices and\noutcomes", "Statistics\n(RQ1–RQ3)", "Models and\nSHAP (RQ4)", "Fairness\naudit (RQ5)"]
for i, t in enumerate(T):
    x = .04 + w / 2 + i * (w + g); box(ax, x, .475, w, .66, t, 8)
    if i < 5: arrow(ax, (x + w / 2, .475), (x + w / 2 + g, .475))
save(f, "fig_pipeline")

# web service
f, ax = page(5.7, 2.0); a, b, c, d = .65, 2.1, 3.7, 5.1; hi, lo, mid = 1.6, .4, 1.0
box(ax, a, hi, 1.15, .5, "Survey file\n(analysis only)"); box(ax, a, lo, 1.15, .5, "Trained XGBoost\nmodels", 8.5); box(ax, b, hi, 1.15, .5, "Saved results\nand charts"); box(ax, b, lo, 1.15, .5, "Predictor with\nSHAP reasons")
box(ax, c, mid, 1.3, .85, "Django REST\nFramework\nvalidation, limits,\nno storage"); box(ax, d, mid, 1.0, .5, "Dashboard\n(seven pages)")
arrow(ax, (a + .575, hi), (b - .575, hi)); arrow(ax, (a, hi - .25), (a, lo + .25)); arrow(ax, (a + .575, lo), (b - .575, lo))
for y0, y1 in ((hi, 1.425), (lo, .575)): ax.plot([b + .575, c], [y0, y0], color="black", lw=.9); arrow(ax, (c, y0), (c, y1))
arrow(ax, (c + .65, mid + .1), (d - .5, mid + .1)); arrow(ax, (d - .5, mid - .1), (c + .65, mid - .1)); save(f, "fig_api")

# mediation paths
q = json.load(open("results/stats.json"))["mediation"]["pwd|w_trim"]; F = lambda k: "{:.3f} ({:.3f} to {:.3f})".format(*q[k])
f, ax = page(5.9, 2.3); l, m, r, lo, hi = .7, 2.95, 5.2, .6, 1.98
box(ax, l, lo, 1.3, .52, "Digital Inclusion\nIndex (0–7)"); box(ax, m, hi, 1.45, .52, "Digital financial\nservices used (0–3)"); box(ax, r, lo, 1.3, .52, "Financial Inclusion\nIndex (0–6)")
arrow(ax, (l, lo + .26), (m - .725, hi)); arrow(ax, (m + .725, hi), (r, lo + .26)); arrow(ax, (l + .65, lo), (r - .65, lo))
ax.text(.02, 1.5, "a = " + F("a"), fontsize=8.5); ax.text(5.88, 1.5, "b = " + F("b"), ha="right", fontsize=8.5)
ax.text(m, lo + .1, "indirect = " + F("indirect"), ha="center", va="bottom", fontsize=8.5); ax.text(m, lo - .1, "direct = " + F("direct"), ha="center", va="top", fontsize=8.5); save(f, "fig_mediation")
