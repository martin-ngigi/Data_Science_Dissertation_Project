"""Step 4: figures from results/*.json and *.npz -> results/fig*.png"""
import json, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_curve
from sklearn.calibration import calibration_curve
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999", "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "text.color": "#191919", "axes.labelcolor": "#444", "xtick.color": "#444", "ytick.color": "#191919", "legend.frameon": False})
B, O, A, G = "#257de0", "#f47230", "#00b894", "#8a8a8a"
S = json.load(open("results/stats.json")); ML = {k: json.load(open(f"results/ml_{k}.json")) for k in ["dig_excl", "fin_excl"]}; Z = {k: np.load(f"results/ml_{k}.npz") for k in ML}
T = {"dig_excl": "Digital exclusion", "fin_excl": "Financial exclusion"}
save = lambda f, n: (f.savefig(f"results/{n}.png", dpi=200, bbox_inches="tight", facecolor="white"), plt.close(f))
# 1 indicators
rows = [("Digital", [("d_phone", "Owns a mobile phone"), ("d_smart", "Owns a smartphone"), ("d_net", "Uses the internet"), ("d_weekly", "Uses it at least weekly"), ("d_apps", "Can use apps"), ("d_trans", "Can transact online"), ("d_egov", "Uses e-government")]),
        ("Digital financial services", [("m_money", "Mobile money"), ("m_credit", "Digital credit"), ("m_bank", "Mobile banking")]),
        ("Financial", [("f_bank", "Bank"), ("f_save", "Formal savings"), ("f_credit", "Formal credit"), ("f_insure", "Insurance"), ("f_pension", "Pension"), ("f_sacco", "SACCO or microfinance")])]
f, ax = plt.subplots(figsize=(6.4, 5.6)); y = 0; yt, yl = [], []
for h, r in rows:
    ax.text(-1, y, h, weight="bold", ha="right", va="center", fontsize=9.5); y -= 1
    for k, l in r:
        q = S["levels"][k]["w_trim"]; p, n = q["pwd"][0] * 100, q["non"][0] * 100
        ax.plot([p, n], [y, y], color="#ccc", lw=2, zorder=1); ax.scatter(n, y, s=52, color=B, zorder=3, edgecolor="w", label="Persons without disabilities" if k == "d_phone" else None); ax.scatter(p, y, s=52, color=O, marker="D", zorder=3, edgecolor="w", label="Persons with disabilities" if k == "d_phone" else None)
        yt.append(y); yl.append(l); y -= 1
    y -= .3
ax.set_yticks(yt, yl); ax.set_xlim(0, 100); ax.set_xlabel("Adults (%), trimmed weights"); ax.grid(axis="x", color="#eee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(.35, -.1), ncol=2, handletextpad=.2); save(f, "fig_indicators")
# 2 forest
f, axs = plt.subplots(1, 2, figsize=(6.6, 3.7), sharey=True)
lab = [("pwd", "Any disability")] + [(t, t) for t in ["Sensory", "Physical", "Cognitive/communication", "Multiple"]]
for ax, o in zip(axs, T):
    for j, (w, c, m, l) in enumerate([("w_unw", G, "s", "Unweighted"), ("w_trim", O, "D", "Trimmed"), ("w_full", B, "o", "Full weight")]):
        for i, (k, _) in enumerate(lab):
            src = S["logit"][o][w]["pwd"] if k == "pwd" else next(v for q, v in S["logit_type"][o][w].items() if f"[T.{k}]" in q)
            yy = -i - (j - 1) * .22; ax.plot(src[1:3], [yy, yy], color=c, lw=2); ax.scatter(src[0], yy, color=c, marker=m, s=34, edgecolor="w", zorder=3, label=l if i == 0 else None)
    ax.axvline(1, color="#666", lw=1, ls="--"); ax.set_xscale("log"); ax.set_xticks([.5, 1, 2, 4], ["0.5", "1", "2", "4"]); ax.minorticks_off(); ax.set_title(T[o]); ax.set_xlabel("Adjusted odds ratio (log scale)")
axs[0].set_yticks([-i for i in range(5)], [l for _, l in lab]); h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(.55, -.07)); f.tight_layout(); save(f, "fig_forest")
# 3 mediation path
f, ax = plt.subplots(figsize=(6.2, 2.7)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6); q = S["mediation"]["pwd|w_trim"]; F = lambda k: "{:.3f} ({:.3f} to {:.3f})".format(*q[k])
for x, y, t in [(1.35, 1, "Digital Inclusion\nIndex (0–7)"), (5, 3.8, "Digital financial\nservices used (0–3)"), (8.65, 1, "Financial Inclusion\nIndex (0–6)")]: ax.text(x, y, t, ha="center", va="center", bbox=dict(boxstyle="round,pad=.5", fc="#eef4fc", ec=B))
for a, b in [((2, 1.75), (3.6, 3.5)), ((6.4, 3.5), (8, 1.75)), ((2.75, 1), (7.2, 1))]: ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.5))
ax.text(2.55, 2.85, "a = " + F("a"), ha="right"); ax.text(7.45, 2.85, "b = " + F("b")); ax.text(5, .62, "direct = " + F("direct"), ha="center", va="top"); ax.text(5, 1.5, "indirect = " + F("indirect"), ha="center"); save(f, "fig_mediation")
# 4 PR curves
f, axs = plt.subplots(1, 2, figsize=(6.6, 3.2), sharey=True); NM = [("LR", "Logistic regression", G, ":"), ("RF", "Random Forest", O, "--"), ("XGB", "XGBoost", B, "-")]
for ax, o in zip(axs, T):
    for m, l, c, ls in NM:
        p, r, _ = precision_recall_curve(Z[o]["y"], Z[o]["p_" + m]); ax.plot(r[p < 1] if 0 else r[:-20], p[:-20], color=c, ls=ls, lw=2, label=l)
    b = Z[o]["y"].mean(); ax.axhline(b, color="#999", lw=1); ax.text(.02, b + .02, f"No-skill baseline {b:.2f}", fontsize=8.5, color="#555"); ax.set(title=T[o], xlabel="Recall", ylim=(0, 1.02), xlim=(0, 1)); ax.grid(color="#eee")
axs[0].set_ylabel("Precision"); h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(.5, -.08)); f.tight_layout(); save(f, "fig_pr")
# 5 SHAP
N = {"educ": "Education", "wealth": "Wealth quintile", "A18": "Age", "county": "County", "sex": "Gender", "liveli": "Livelihood", "finlit": "Financial literacy", "id": "Owns an ID card", "marital": "Marital status", "dist": "Distance to service point", "res": "Residence", "netweak": "Weak network in area", "pwd": "Disability status and type"}
f, axs = plt.subplots(1, 2, figsize=(6.8, 4))
for ax, o in zip(axs, T):
    a, p = ML[o]["shap_all"], ML[o]["shap_pwd"]; ks = sorted(a, key=a.get); yy = np.arange(len(ks)); ax.barh(yy + .2, [a[k] for k in ks], .36, color=B, label="All adults"); ax.barh(yy - .2, [p[k] for k in ks], .36, color=O, label="Persons with disabilities only"); ax.set_yticks(yy, [N[k] for k in ks], fontsize=8.5); ax.set_title(T[o]); ax.set_xlabel("Mean |SHAP| (log-odds)"); ax.tick_params(axis="y", length=0)
h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=2, bbox_to_anchor=(.55, -.06)); f.tight_layout(); save(f, "fig_shap")
# 6 recall by group
gs = [("type:None", "No disability"), ("type:Sensory", "Sensory"), ("type:Physical", "Physical"), ("type:Cognitive/communication", "Cognitive/comm."), ("type:Multiple", "Multiple"), ("PWD sex:Female", "PWD, women"), ("PWD sex:Male", "PWD, men"), ("PWD res:Rural", "PWD, rural"), ("PWD res:Urban", "PWD, urban"), ("PWD ageg:Over 55", "PWD, over 55")]
f, axs = plt.subplots(1, 2, figsize=(6.8, 3.9), sharey=True)
for ax, o in zip(axs, T):
    q = ML[o]["fair"]["XGB"]
    for i, (g, l) in enumerate(gs):
        v = [100 * x for x in q[g]["recall"]]; c = G if i == 0 else O; ax.plot(v[1:], [-i, -i], color=c, lw=2); ax.scatter(v[0], -i, color=c, s=40, edgecolor="w", zorder=3); ax.text(103, -i, f"{q[g]['pos']:,}", va="center", fontsize=8.5, color="#555")
    ax.axvline(100 * q["type:None"]["recall"][0], color="#999", lw=1, ls="--"); ax.set_xlim(0, 100); ax.set_title(T[o]); ax.set_xlabel("Recall (%), 95% interval"); ax.text(103, .9, "Cases", fontsize=8.5, color="#555"); ax.grid(axis="x", color="#eee")
axs[0].set_yticks([-i for i in range(len(gs))], [l for _, l in gs]); f.tight_layout(w_pad=2.5); save(f, "fig_fair")
# 7 calibration
f, axs = plt.subplots(1, 2, figsize=(6.6, 3.2))
for ax, o in zip(axs, T):
    for m, l, c, ls in NM: yv, xv = calibration_curve(Z[o]["y"], Z[o]["c_" + m], n_bins=10, strategy="quantile"); ax.plot(xv, yv, color=c, ls=ls, lw=2, marker="o", ms=4, label=l)
    ax.plot([0, 1], [0, 1], color="#bbb", lw=1); ax.set(title=T[o], xlabel="Predicted risk (recalibrated)", xlim=(0, 1), ylim=(0, 1))
axs[0].set_ylabel("Observed share excluded"); h, l = axs[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(.5, -.08)); f.tight_layout(); save(f, "fig_cal")
