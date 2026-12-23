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
Y, M_, V, REST = "#f2a600", "#ee7fac", "#6a4ce2", "#d1d1d6"; RAMP = ["#9dc8f7", "#519ced", "#2370cd", "#0e3d7e"]; BAND3 = [RAMP[0], RAMP[2], RAMP[3]]
def pie(ax, shares, colours, names=None):
    """Clockwise from the top; every slice is labelled with its share."""
    v = [100 * q[0] for q in shares.values()]; assert abs(sum(v) - 100) < .1
    ax.pie(v, colors=colours, startangle=90, counterclock=False, radius=1, wedgeprops=dict(edgecolor="w", linewidth=1.5), labels=[(f"{n}\n" if n else "") + f"{x:.1f}%" for n, x in zip(names or [""] * len(v), v)], labeldistance=1.12, textprops=dict(fontsize=9))
def pies(name, key, labels, colours):
    """One pie for each group with a shared legend."""
    f, axs = plt.subplots(1, 2, figsize=(6.4, 2.9))
    for ax, g, t in zip(axs, ("pwd", "non"), ("Persons with disabilities", "Persons without disabilities")): pie(ax, C["composition"][key][g], colours); ax.set_title(t, loc="center", pad=12)
    f.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in colours], labels=labels, loc="lower center", ncol=len(labels), bbox_to_anchor=(.5, -.06), handlelength=1, handleheight=1, columnspacing=1.4, fontsize=9); f.tight_layout(w_pad=3); save(f, name)

# parts of a whole
pies("fig_overlap", "overlap", ["Digitally excluded only", "Excluded from both", "Financially excluded only", "Neither"], [V, M_, Y, REST])
pies("fig_access", "access", ["None", "Informal only", "Formal"], BAND3)
f, ax = plt.subplots(figsize=(6, 2.8)); q = C["composition"]["education"]
for j, (g, l, c) in enumerate((("pwd", "Persons with disabilities", O), ("non", "Persons without disabilities", B))): b = ax.bar(np.arange(4) + (j - .5) * .4, [100 * x[0] for x in q[g].values()], .37, color=c, label=l); ax.bar_label(b, fmt="%.1f%%", padding=2, fontsize=9)
ax.set(xticks=range(4), xticklabels=["No schooling", "Primary", "Secondary", "Tertiary"], yticks=[]); ax.spines["left"].set_visible(False); legend(f, ax, 2, -.13); save(f, "fig_schooling")
f, ax = plt.subplots(figsize=(6.4, 2.7)); q = C["composition"]["digital_level"]; rows = [("non", "No disability"), ("Sensory", "Sensory"), ("Physical", "Physical"), ("Multiple", "Multiple"), ("Cognitive/communication", "Cognitive or\ncommunication")]; left = np.zeros(len(rows))
for k, l, c, ink in zip(("low", "middle", "high"), ("Low (0–1)", "Moderate (2–4)", "High (5–7)"), BAND3, ("#191919", "w", "w")): v = np.array([100 * q[g][k][0] for g, _ in rows]); b = ax.barh(range(len(rows)), v, .68, left=left, color=c, edgecolor="w", linewidth=1.5, label=l); ax.bar_label(b, labels=[f"{x:.0f}%" for x in v], label_type="center", color=ink, fontsize=9); left += v
ax.set_yticks(range(len(rows)), [l for _, l in rows]); ax.invert_yaxis(); ax.set(xlim=(0, 100), xticks=[]); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]; legend(f, ax, 3, -.06); save(f, "fig_levels")

# prevalence of disability by age, and mix of types
f, axs = plt.subplots(1, 2, figsize=(6.8, 2.9)); P = C["prevalence_by_age"]; v = [100 * P[a][0] for a in P]
b = axs[0].bar(range(len(P)), v, .6, color=B); axs[0].bar_label(b, fmt="%.1f%%", padding=2, fontsize=9); axs[0].set_xticks(range(len(P)), P, fontsize=8.5); axs[0].set(title="Adults with a disability", xlabel="Age group", yticks=[]); axs[0].spines["left"].set_visible(False)
tc = [("Sensory", A), ("Physical", Y), ("Cognitive/communication", M_), ("Multiple", V)]; pie(axs[1], {t: C["composition"]["types"]["pwd"][t] for t, _ in tc}, [c for _, c in tc]); axs[1].set_title("Persons with disabilities by type", loc="center", pad=10)
axs[1].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, c in tc], labels=["Sensory", "Physical", "Cognitive or communication", "Multiple"], loc="upper center", bbox_to_anchor=(.5, .03), ncol=2, fontsize=8, handlelength=1, handleheight=1, columnspacing=1)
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

# map, and digital against financial exclusion by county
import re; from matplotlib.patches import PathPatch; from matplotlib.path import Path as Outline
from matplotlib.colors import ListedColormap, BoundaryNorm
from pathlib import Path
here = Path("kenya_counties.json"); K = json.load(open(here if here.exists() else "../inclusion_api/inclusion/data/kenya_counties.json" if Path("../inclusion_api").exists() else "../inclusion/data/kenya_counties.json"))
f, axs = plt.subplots(1, 2, figsize=(7.2, 4), gridspec_kw={"width_ratios": [1, 1.15]}); ax = axs[0]; cm, nm = ListedColormap(["#cce3fd", "#9dc8f7", "#519ced", "#2370cd", "#0e3d7e"]), BoundaryNorm([0, 15, 30, 45, 60, 75], 5)
for s in K["shapes"]:
    xy, codes = [], []
    for ring in s["path"].split("Z")[:-1]: p = [tuple(map(float, q.split())) for q in re.split("[ML]", ring)[1:]]; xy += p + [p[0]]; codes += [Outline.MOVETO] + [Outline.LINETO] * (len(p) - 1) + [Outline.CLOSEPOLY]
    ax.add_patch(PathPatch(Outline(xy, codes), facecolor=cm(nm(100 * C["county"][str(s["code"])]["dig_excl"][0])), edgecolor="w", lw=.5))
ax.set(xlim=(0, K["width"]), ylim=(K["height"], 0), aspect="equal"); ax.axis("off"); ax.set_title("Digitally excluded (%)")
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=cm(i)) for i in range(5)], labels=[f"{i * 15}–{i * 15 + 15}" for i in range(5)], loc="upper center", bbox_to_anchor=(.5, .02), ncol=5, fontsize=8, handlelength=1, handleheight=1, columnspacing=.8, handletextpad=.4)
ax = axs[1]; P2 = {k: (100 * v["dig_excl"][0], 100 * v["fin_excl"][0]) for k, v in C["county"].items()}; ax.scatter(*zip(*P2.values()), s=38, color=B, alpha=.65, edgecolor="w", lw=.6)
name = {max(P2, key=lambda k: P2[k][0]), min(P2, key=lambda k: P2[k][0]), *sorted(P2, key=lambda k: -P2[k][1])[:3]}
for k in name: right = P2[k][0] > 55; ax.annotate(names[k], P2[k], xytext=(-6 if right else 6, 0), textcoords="offset points", ha="right" if right else "left", va="center", fontsize=8.5)
ax.set(xlim=(0, 80), ylim=(0, 35), xlabel="Digitally excluded (%)", ylabel="Financially excluded (%)"); ax.set_title("Each dot is one county"); ax.grid(color="#eee"); ax.set_axisbelow(True); f.tight_layout(w_pad=2); save(f, "fig_map")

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

# models focused on persons with disabilities
PM = R("pwd_models"); LAB = {"everyone": "Everyone", "others_only": "Others only", "everyone_balanced": "Everyone,\nequal weight", "pwd_only_lr": "PWDs only:\nlogistic", "pwd_only_xgb": "PWDs only:\nXGBoost", "pwd_only_rf": "PWDs only:\nRandom Forest"}
f, axs = plt.subplots(1, 2, figsize=(7.6, 3.1), sharey=True)
for ax, k in zip(axs, T):
    q = PM["approaches"][k]; v = np.array([q["approaches"][a]["ap"] for a in LAB])
    ax.bar(range(6), v[:, 0], .62, color=[O, B, B, A, A, A], zorder=2); ax.vlines(range(6), v[:, 1], v[:, 2], color="#444", lw=1.1, zorder=3); ax.axhline(q["prevalence"], color="#666", ls="--", lw=1, zorder=4)
    for i, w in enumerate(v): ax.text(i, w[2] + .015, f"{w[0]:.2f}", ha="center", fontsize=9)
    ax.set_xticks(range(6), LAB.values(), fontsize=7.5, rotation=40, ha="right", rotation_mode="anchor"); ax.set(title=T[k], ylim=(0, 1.05)); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
axs[0].set_ylabel("PR-AUC"); f.tight_layout(w_pad=2); save(f, "fig_approach")
GN = ["Largely\nunconnected", "Phone and\nmobile money", "SACCO\nmembers", "Online, few\nformal products", "Widely\nincluded"]; q = PM["classes"]["groups"]; I = [i for i in I if i[0] in q[0]["items"]]
M = 100 * np.array([[g["items"][k] for g in q] for k, _ in I]); SOFT = LinearSegmentedColormap.from_list("s", ["#eef5fe", "#b5d4fb", "#6aa5f0"]); f, ax = plt.subplots(figsize=(6.6, 4.7)); ax.imshow(M, cmap=SOFT, vmin=0, vmax=100, aspect="auto")
for i in range(len(I)):
    for j in range(5): ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9.5, color="#191919")
ax.set_xticks(range(5), [f"{n}\n({100 * g['share']:.0f}% of PWDs)" for n, g in zip(GN, q)], fontsize=9); ax.set_yticks(range(len(I)), [l for _, l in I]); ax.xaxis.tick_top(); ax.tick_params(length=0); ax.set_xticks(np.arange(-.5, 5), minor=True); ax.set_yticks(np.arange(-.5, len(I)), minor=True); ax.grid(which="minor", color="w", lw=2); ax.tick_params(which="minor", length=0)
for s in ax.spines.values(): s.set_visible(False)
save(f, "fig_groups")
