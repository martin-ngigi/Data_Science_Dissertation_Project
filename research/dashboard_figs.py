"""Step 4c: charts that bring the dashboard's views into the dissertation. Usage: python dashboard_figs.py -> results/fig_*.png
Uses only the aggregated results in results/*.json."""
import json, re
from pathlib import Path
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import PathPatch, Circle, FancyBboxPatch, Rectangle
from matplotlib.path import Path as Outline
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999", "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "text.color": "#191919", "axes.labelcolor": "#444", "xtick.color": "#444", "ytick.color": "#191919", "legend.frameon": False})
B, O, REST, INK = "#257de0", "#f47230", "#e4e4e9", "#191919"; BAND3 = ["#9dc8f7", "#2370cd", "#0e3d7e"]; MAP5 = ["#cce3fd", "#9dc8f7", "#519ced", "#2370cd", "#0e3d7e"]
R = lambda n: json.load(open(f"results/{n}.json")); S, C, PM = R("stats"), R("chart_data"), R("pwd_models")
def save(f, n): f.savefig(f"results/{n}.png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(f)

# excluded people out of every ten
f, axs = plt.subplots(2, 2, figsize=(7, 2.7))
for r, (k, t) in enumerate((("dig_excl", "Digitally excluded"), ("fin_excl", "Financially excluded"))):
    for c, (g, l, col) in enumerate((("pwd", "with disabilities", O), ("non", "without disabilities", B))):
        ax = axs[r, c]; v = 100 * S["levels"][k]["w_trim"][g][0]
        for i in range(10):
            for full in (False, True):
                parts = [Circle((i + .5, .93), .2), FancyBboxPatch((i + .24, .12), .52, .52, boxstyle="round,pad=0,rounding_size=.17")]
                for p in parts:
                    p.set(facecolor=col if full else REST, edgecolor="none"); ax.add_patch(p)
                    if full: p.set_clip_path(Rectangle((i + .24, 0), .52 * np.clip(v / 10 - i, 0, 1), 1.4, transform=ax.transData))
        ax.set(xlim=(0, 10), ylim=(0, 1.3), aspect="equal"); ax.axis("off"); ax.set_title(f"{t}, {l}", fontsize=9.5, fontweight="normal"); ax.set_title(f"{v:.1f}%", loc="right", fontsize=11, fontweight="bold")
f.tight_layout(h_pad=1.2, w_pad=3); save(f, "fig_people")

# use of each service among PWDs relative to others
I = [("d_phone", "Mobile phone"), ("m_money", "Mobile money"), ("d_smart", "Smartphone"), ("d_net", "Internet"), ("d_weekly", "Weekly internet"), ("d_apps", "Can use apps"), ("d_trans", "Online transactions"), ("d_egov", "E-government"), ("m_credit", "Digital credit"), ("m_bank", "Mobile banking"), ("f_bank", "Bank"), ("f_save", "Formal savings"), ("f_credit", "Formal credit"), ("f_insure", "Insurance"), ("f_pension", "Pension"), ("f_sacco", "SACCO or microfinance")]
q = sorted(((100 * S["levels"][k]["w_trim"]["pwd"][0] / S["levels"][k]["w_trim"]["non"][0], l, k[0]) for k, l in I)); col = {"d": B, "m": "#8cbcf3", "f": "#8a8a8a"}
f, ax = plt.subplots(figsize=(6.4, 4.4)); ax.barh(range(len(q)), [x[0] for x in q], .66, color=[col[x[2]] for x in q])
for i, x in enumerate(q): ax.text(x[0] + 1.5, i, f"{x[0]:.0f}", va="center", fontsize=9.5, bbox=dict(fc="w", ec="none", pad=.6))
ax.plot([100, 100], [-.6, len(q) - .4], color="#666", lw=1, ls="--", zorder=3); ax.text(100, -1.05, "Equal use", ha="center", va="center", fontsize=9, color="#444"); ax.set_ylim(len(q) - .4, -1.5); ax.set_yticks(range(len(q)), [x[1] for x in q]); ax.set(xlim=(0, 122), xticks=[]); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
f.legend(handles=[Rectangle((0, 0), 1, 1, color=c) for c in col.values()], labels=["Digital", "Digital financial services", "Formal financial"], loc="lower center", ncol=3, bbox_to_anchor=(.55, -.01), handlelength=1, handleheight=1); save(f, "fig_ratio"); print([(l, round(v)) for v, l, _ in q])

# rings: level of digital inclusion by type of disability
G = [("non", "No disability"), ("Sensory", "Sensory"), ("Physical", "Physical"), ("Multiple", "Multiple"), ("Cognitive/communication", "Cognitive or\ncommunication")]
f, axs = plt.subplots(1, 5, figsize=(8, 2.1))
for ax, (g, l) in zip(axs, G):
    v = [100 * C["composition"]["digital_level"][g][k][0] for k in ("low", "middle", "high")]
    ax.pie(v, colors=BAND3, startangle=90, counterclock=False, radius=1, wedgeprops=dict(width=.38, edgecolor="w", linewidth=1.5), labels=[f"{x:.0f}%" for x in v], labeldistance=1.17, textprops=dict(fontsize=8.5))
    ax.text(0, .06, f"{v[0]:.0f}%", ha="center", va="center", fontsize=12, fontweight="bold"); ax.text(0, -.26, "low", ha="center", va="center", fontsize=8.5, color="#444"); ax.text(0, -1.42, l, ha="center", va="top", fontsize=9.5)
f.legend(handles=[Rectangle((0, 0), 1, 1, color=c) for c in BAND3], labels=["Low (0–1)", "Moderate (2–4)", "High (5–7)"], loc="lower center", ncol=3, bbox_to_anchor=(.5, -.24), handlelength=1, handleheight=1); f.tight_layout(w_pad=.3); save(f, "fig_levels")

# four measures on the map
K = json.load(open(next(p for p in map(Path, ("kenya_counties.json", "../inclusion_api/inclusion/data/kenya_counties.json", "../inclusion/data/kenya_counties.json")) if p.exists())))
f, axs = plt.subplots(2, 2, figsize=(7, 8.1)); nm, cm = BoundaryNorm([0, 20, 40, 60, 80, 100.01], 5), ListedColormap(MAP5)
for ax, (k, t) in zip(axs.flat, (("d_smart", "Smartphone ownership"), ("d_net", "Internet use"), ("m_money", "Mobile money use"), ("f_bank", "Bank use"))):
    for s in K["shapes"]:
        xy, codes = [], []
        for ring in s["path"].split("Z")[:-1]: p = [tuple(map(float, z.split())) for z in re.split("[ML]", ring)[1:]]; xy += p + [p[0]]; codes += [Outline.MOVETO] + [Outline.LINETO] * (len(p) - 1) + [Outline.CLOSEPOLY]
        ax.add_patch(PathPatch(Outline(xy, codes), facecolor=cm(nm(100 * C["county"][str(s["code"])][k][0])), edgecolor="w", lw=.5))
    ax.set(xlim=(0, K["width"]), ylim=(K["height"], 0), aspect="equal"); ax.axis("off"); ax.set_title(f"{t}\nKenya: {100 * C['national'][k][0]:.0f}%", loc="center")
f.legend(handles=[Rectangle((0, 0), 1, 1, color=c) for c in MAP5], labels=["0–20%", "20–40%", "40–60%", "60–80%", "80–100%"], loc="lower center", ncol=5, bbox_to_anchor=(.5, -.02), handlelength=1, handleheight=1, columnspacing=1.2); f.tight_layout(h_pad=1.5); save(f, "fig_countymaps")
from counties import NAMES
for k in ("d_smart", "d_net", "m_money", "f_bank"): z = sorted((100 * v[k][0], NAMES[c]) for c, v in C["county"].items()); print(k, [(n, round(x, 1)) for x, n in z[:2] + z[-2:]])

# joint model: share of each true profile that was named correctly
J = PM["joint"]["pwd"]; m = np.array(J["confusion"]); P = {"digital_only": 1, "neither": 0, "financial_only": 2, "both": 3}; L = {"digital_only": "Digitally\nexcluded only", "neither": "Excluded\nfrom neither", "both": "Excluded\nfrom both", "financial_only": "Financially\nexcluded only"}
f, axs = plt.subplots(1, 4, figsize=(7.4, 2.2))
for ax, k in zip(axs, L):
    i = P[k]; hit, n = m[i, i], m[i].sum(); assert n == J["n"][k]
    ax.pie([hit, n - hit], colors=[O, REST], startangle=90, counterclock=False, wedgeprops=dict(width=.27, edgecolor="w", linewidth=1)); ax.text(0, .02, f"{100 * hit / n:.0f}%", ha="center", va="center", fontsize=14, fontweight="bold"); ax.text(0, -1.2, f"{L[k]}\n({hit} of {n})", ha="center", va="top", fontsize=9.5); print(k, hit, n)
f.tight_layout(w_pad=1); save(f, "fig_profiles")

# architecture, with the place of the survey file and the repository
f, ax = plt.subplots(figsize=(7.4, 2.9)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 5); G_ = "#8a8a8a"
def box(x, y, t, fc="#eef4fc", ec=B): ax.text(x, y, t, ha="center", va="center", fontsize=9, bbox=dict(boxstyle="round,pad=.5", fc=fc, ec=ec))
def arrow(a, b): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", color="#444", lw=1.4))
arrow((2.35, 3.9), (3.2, 3.9)); arrow((1.2, 3.1), (1.2, 1.9)); arrow((2.35, 1.1), (3.2, 1.1)); arrow((5.1, 3.9), (6.4, 3.0)); arrow((5.1, 1.1), (6.4, 2.0)); arrow((8.75, 2.5), (9.85, 2.5)); arrow((9.85, 2.2), (8.75, 2.2))
box(1.2, 3.9, "Survey file\n(analysis only)", "#f5f5f5", G_); box(1.2, 1.1, "Trained XGBoost\nmodels", "#f5f5f5", G_); box(4.15, 3.9, "Saved results\nand charts"); box(4.15, 1.1, "Predictor with\nSHAP reasons"); box(7.55, 2.5, "Django REST\nFramework\nvalidation, limits,\nno storage"); box(10.9, 2.35, "Dashboard\n(five pages)", "#f5f5f5", G_); save(f, "fig_api")
