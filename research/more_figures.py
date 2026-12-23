"""Step 4b: further charts. Usage: python more_figures.py -> results/fig_*.png"""
import json
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from sklearn.metrics import confusion_matrix, precision_recall_curve
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999", "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "text.color": "#191919", "axes.labelcolor": "#444", "xtick.color": "#444", "ytick.color": "#191919", "legend.frameon": False})
B, O, A, G = "#257de0", "#f47230", "#00b894", "#8a8a8a"
BLUES = LinearSegmentedColormap.from_list("b", ["#f3f8fe", "#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
R = lambda n: json.load(open(f"results/{n}.json"))
S, C, TR = R("stats"), R("chart_data"), R("transfers"); ML = {k: R(f"ml_{k}") for k in ("dig_excl", "fin_excl")}; Z = {k: np.load(f"results/ml_{k}.npz") for k in ML}
T = {"dig_excl": "Digital exclusion", "fin_excl": "Financial exclusion"}; GR = [("non", "Persons without disabilities", B, "o"), ("pwd", "Persons with disabilities", O, "D")]
def save(f, n): f.savefig(f"results/{n}.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(f)
def legend(f, ax, n, y=-.07): h, l = ax.get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=n, bbox_to_anchor=(.5, y))
def ci(ax, x, v, c, m, scale=100, **k):
    v = np.array([q[:3] for q in v]) * scale; ax.vlines(x, v[:, 1].clip(0), v[:, 2], color=c, lw=1.6); return ax.plot(x, v[:, 0], color=c, marker=m, ms=6, mec="w", lw=2, **k)

# prevalence of disability by age, and mix of types
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.9)); P = C["prevalence_by_age"]; v = [100 * P[a][0] for a in P]
b = axs[0].bar(range(len(P)), v, .6, color=B); axs[0].bar_label(b, fmt="%.1f%%", padding=2, fontsize=9); axs[0].set_xticks(range(len(P)), P, fontsize=8.5); axs[0].set(title="Adults with a disability", xlabel="Age group", yticks=[]); axs[0].spines["left"].set_visible(False)
q = [(t, S["bytype"][t]["n"]) for t in ("Cognitive/communication", "Physical", "Multiple", "Sensory")]; b = axs[1].barh([t.replace("/", " or\n").replace("Multiple", "Multiple") for t, _ in q], [n for _, n in q], .6, color=O); axs[1].bar_label(b, padding=3, fontsize=9); axs[1].set(title="Persons with disabilities by type", xlabel="Number in sample", xticks=[]); axs[1].spines["bottom"].set_visible(False); axs[1].tick_params(axis="y", length=0)
f.tight_layout(w_pad=2); save(f, "fig_prevalence")

# distribution of the two indices
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.9), sharey=True)
for ax, (i, t) in zip(axs, (("dii", "Digital index (0–7)"), ("fii", "Financial index (0–6)"))):
    for j, (g, l, c, _) in enumerate(GR): v = 100 * np.array(C["distribution"][i][g]); ax.bar(np.arange(len(v)) + (j - .5) * .42, v, .38, color=c, label=l)
    ax.set(title=t, xlabel="Score", xticks=range(len(v))); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
axs[0].set_ylabel("Adults (%)"); f.tight_layout(); legend(f, axs[0], 2, -.09); save(f, "fig_distribution")

# heatmap: indicator by type of disability
I = [("d_phone", "Mobile phone"), ("d_smart", "Smartphone"), ("d_net", "Internet"), ("d_weekly", "Weekly internet"), ("d_apps", "Can use apps"), ("d_trans", "Online transactions"), ("d_egov", "E-government"), ("m_money", "Mobile money"), ("m_credit", "Digital credit"), ("m_bank", "Mobile banking"), ("f_bank", "Bank"), ("f_save", "Formal savings"), ("f_credit", "Formal credit"), ("f_insure", "Insurance"), ("f_pension", "Pension"), ("f_sacco", "SACCO or microfinance")]
Ty = ["None", "Sensory", "Physical", "Multiple", "Cognitive/communication"]
M = 100 * np.array([[C["indicator_by_type"][k][t][0] for t in Ty] for k, _ in I]); f, ax = plt.subplots(figsize=(6.2, 5.2)); ax.imshow(M, cmap=BLUES, vmin=0, vmax=100, aspect="auto")
for i in range(len(I)):
    for j in range(len(Ty)): ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9.5, color="w" if M[i, j] > 48 else "#191919")
ax.set_xticks(range(len(Ty)), ["No\ndisability", "Sensory", "Physical", "Multiple", "Cognitive or\ncommunication"]); ax.set_yticks(range(len(I)), [l for _, l in I]); ax.xaxis.tick_top(); ax.tick_params(length=0); ax.set_xticks(np.arange(-.5, len(Ty)), minor=True); ax.set_yticks(np.arange(-.5, len(I)), minor=True); ax.grid(which="minor", color="w", lw=2); ax.tick_params(which="minor", length=0)
for s in ax.spines.values(): s.set_visible(False)
save(f, "fig_heatmap")

# exclusion by age, education and wealth
f, axs = plt.subplots(2, 3, figsize=(7, 4.8), sharey="row")
for r, o in enumerate(T):
    for c_, (v, t) in enumerate((("ageg", "Age"), ("educ", "Education"), ("wealth", "Wealth fifth"))):
        ax = axs[r, c_]
        for j, (g, l, c, m) in enumerate(GR): q = C[v][o][g]; ci(ax, np.arange(len(q)) + (j - .5) * .12, list(q.values()), c, m, label=l)
        ax.set_xticks(range(len(q)), [{"Over 55": "55+", "Q1": "Poorest", "Q5": "Richest"}.get(k, k).replace("Q", "") for k in q], fontsize=7.5); ax.grid(axis="y", color="#eee"); ax.set_ylim(0, 102 if r == 0 else 50); ax.set_xlim(-.4, len(q) - .6)
        if r == 0: ax.set_title(t)
    axs[r, 0].set_ylabel(T[o] + " (%)")
f.tight_layout(); legend(f, axs[0, 0], 2, -.05); save(f, "fig_gradients")

# county differences
from counties import NAMES as names; f, axs = plt.subplots(1, 2, figsize=(7, 7.6), gridspec_kw={"wspace": .45})
order = sorted(C["county"], key=lambda k: C["county"][k]["dig_excl"][0])
for ax, part, off in ((axs[0], order[23:], 0), (axs[1], order[:23], 0)):
    for i, k in enumerate(part, 24 - len(part)): q = [100 * x for x in C["county"][k]["dig_excl"][:3]]; ax.plot([max(q[1], 0), q[2]], [i, i], color="#b6d5f8", lw=3, solid_capstyle="round"); ax.scatter(q[0], i, color=B, s=34, edgecolor="w", zorder=3)
    ax.set_yticks(range(24 - len(part), 24), [names[k] for k in part], fontsize=8.5); ax.axvline(100 * C["national"]["dig_excl"][0], color="#666", lw=1, ls="--"); ax.set_xlim(0, 100); ax.set_ylim(-.7, 23.7); ax.set_xlabel("Digitally excluded (%)"); ax.grid(axis="x", color="#eee"); ax.tick_params(axis="y", length=0)
axs[0].set_title("Higher exclusion"); axs[1].set_title("Lower exclusion"); save(f, "fig_county")

# odds ratio as controls are added
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.4), sharey=True, sharex=True); St = [("crude", "Unadjusted"), ("age_only", "Age added"), ("w_full", "All controls added")]
for ax, o in zip(axs, T):
    for i, (k, _) in enumerate(St): q = S["logit"][o][k]["pwd"]; ax.plot(q[1:3], [-i, -i], color=O, lw=2); ax.scatter(q[0], -i, color=O, marker="D", s=46, edgecolor="w", zorder=3); ax.text(q[0], -i + .2, f"{q[0]:.2f}", ha="center", fontsize=9)
    ax.axvline(1, color="#666", lw=1, ls="--"); ax.set_xscale("log"); ax.set_xticks([1, 2, 3, 4], ["1", "2", "3", "4"]); ax.minorticks_off(); ax.set_title(T[o]); ax.set_xlabel("Odds ratio (log scale)")
axs[0].set_yticks([0, -1, -2], [l for _, l in St]); axs[0].set_ylim(-2.4, .6); f.tight_layout(); save(f, "fig_stages")

# cash transfers
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.6), gridspec_kw={"width_ratios": [1, 1.3]}); q = TR["w_trim"]
b = axs[0].bar(["No transfer", "Receives\na transfer"], [100 * q["bank_ct0_pwd"], 100 * q["bank_ct1_pwd"]], .55, color=[G, B]); axs[0].bar_label(b, fmt="%.0f%%", padding=2); axs[0].set(title="PWDs who use a bank", yticks=[], ylim=(0, 75)); axs[0].spines["left"].set_visible(False)
for i, (w, l) in enumerate((("w_unw", "Unweighted"), ("w_trim", "Trimmed"), ("w_full", "Full weight"))):
    for j, (k, c, m, t) in enumerate((("ord_without_pwd", O, "D", "Before"), ("ord_with_pwd", B, "o", "After adding transfers"))): v = TR[w][k]; y = -i - (j - .5) * .28; axs[1].plot(v[1:3], [y, y], color=c, lw=2); axs[1].scatter(v[0], y, color=c, marker=m, s=40, edgecolor="w", zorder=3, label=t if i == 0 else None)
axs[1].axvline(1, color="#666", lw=1, ls="--"); axs[1].set_xscale("log"); axs[1].set_xticks([1, 1.5, 2], ["1", "1.5", "2"]); axs[1].minorticks_off(); axs[1].set_ylim(-2.45, .45); axs[1].set_yticks([0, -1, -2], ["Unweighted", "Trimmed", "Full weight"]); axs[1].set_title("Odds of a higher financial band"); axs[1].set_xlabel("PWD odds ratio (log scale)"); axs[1].legend(loc="upper center", bbox_to_anchor=(.45, -.27), ncol=2, handletextpad=.2); f.tight_layout(); save(f, "fig_transfers")

# financial index at each digital score
f, ax = plt.subplots(figsize=(6, 3.2))
for j, (g, l, c, m) in enumerate(GR): ci(ax, np.arange(8) + (j - .5) * .12, list(C["dose"][g].values()), c, m, 1, label=l)
ax.set(xlabel="Digital index score", ylabel="Mean financial index", ylim=(0, None)); ax.grid(axis="y", color="#eee"); ax.legend(loc="upper left"); save(f, "fig_dose")

# confusion matrices
f, axs = plt.subplots(1, 2, figsize=(6.4, 2.9))
for ax, o in zip(axs, T):
    m = confusion_matrix(Z[o]["y"], Z[o]["p_XGB"] >= ML[o]["models"]["XGB"]["thr"]); share = m / m.sum(1, keepdims=True); ax.imshow(share, cmap=BLUES, vmin=0, vmax=1)
    for i in range(2):
        for j in range(2): ax.text(j, i, f"{m[i, j]:,}\n{100 * share[i, j]:.0f}%", ha="center", va="center", color="w" if share[i, j] > .48 else "#191919")
    ax.set_xticks([0, 1], ["Not flagged", "Flagged"]); ax.set_yticks([0, 1], ["Not excluded", "Excluded"]); ax.set_title(T[o]); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
f.tight_layout(w_pad=2); save(f, "fig_confusion")

# threshold trade-off
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.8), sharey=True)
for ax, o in zip(axs, T):
    p, r, th = precision_recall_curve(Z[o]["y"], Z[o]["p_XGB"]); ax.plot(th[:-20], 100 * p[:-21], color=B, lw=2, label="Precision"); ax.plot(th[:-20], 100 * r[:-21], color=O, lw=2, ls="--", label="Recall"); t = ML[o]["models"]["XGB"]["thr"]; ax.axvline(t, color="#666", lw=1, ls=":"); ax.text(t - .015, 3, f"Chosen: {t:.2f}", rotation=90, ha="right", fontsize=8.5, color="#444"); ax.set(title=T[o], xlabel="Decision threshold (raw score)", xlim=(0, 1), ylim=(0, 102)); ax.grid(color="#eee")
axs[0].set_ylabel("%"); f.tight_layout(); legend(f, axs[0], 2, -.09); save(f, "fig_threshold")

# SHAP by age
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.8), sharey=True)
for ax, o in zip(axs, T):
    i = list(Z[o]["names"]).index("A18"); a, s = Z[o]["age"], Z[o]["shap"][:, i]; ax.scatter(a, s, s=5, color=B, alpha=.18, lw=0, rasterized=True); ax.axhline(0, color="#666", lw=1, ls="--"); ax.set(title=T[o], xlabel="Age (years)", xlim=(17, 100)); ax.grid(color="#eee")
axs[0].set_ylabel("SHAP value for age (log-odds)"); f.tight_layout(); save(f, "fig_shap_age")

# recall and false alarms by age group
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.9), sharey=True); Ag = ["18-25", "26-35", "36-45", "46-55", "Over 55"]
for ax, o in zip(axs, T):
    q = ML[o]["fair"]["XGB"]
    for k, l, c, m, j in (("recall", "Recall", B, "o", -.06), ("fpr", "False positive rate", O, "D", .06)): ci(ax, np.arange(5) + j, [q[f"ageg:{a}"][k] for a in Ag], c, m, label=l)
    ax.set_xticks(range(5), Ag, fontsize=8.5); ax.set(title=T[o], xlabel="Age group", ylim=(0, 102)); ax.grid(axis="y", color="#eee")
axs[0].set_ylabel("%"); f.tight_layout(); legend(f, axs[0], 2, -.09); save(f, "fig_fair_age")

# architecture of the API
f, ax = plt.subplots(figsize=(7.4, 2.9)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 5)
def box(x, y, t, fc="#eef4fc", ec=B, s=9): ax.text(x, y, t, ha="center", va="center", fontsize=s, bbox=dict(boxstyle="round,pad=.5", fc=fc, ec=ec))
def arrow(a, b): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.4))
arrow((2.35, 3.9), (3.2, 3.9)); arrow((2.35, 1.1), (3.2, 1.1)); arrow((5.1, 3.9), (6.4, 3.0)); arrow((5.1, 1.1), (6.4, 2.0)); arrow((8.75, 2.5), (9.85, 2.5)); arrow((9.85, 2.2), (8.75, 2.2))
box(1.2, 3.9, "Survey file\n(stays local)", "#f5f5f5", G); box(1.2, 1.1, "Trained XGBoost\nmodels", "#f5f5f5", G); box(4.15, 3.9, "Saved results\nand charts"); box(4.15, 1.1, "Predictor with\nSHAP reasons"); box(7.55, 2.5, "Django REST\nFramework\nvalidation, limits,\nno storage"); box(10.9, 2.35, "Client: website\nor mobile app", "#f5f5f5", G); save(f, "fig_api")
print("charts done")
