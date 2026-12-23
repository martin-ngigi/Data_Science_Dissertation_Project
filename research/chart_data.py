"""Step 4a: survey-weighted estimates used only for charts. Usage: python chart_data.py -> results/chart_data.json"""
import json
import numpy as np, pandas as pd

d = pd.read_pickle("results/data.pkl"); W = "w_trim"
psu = pd.factorize(d.psu)[0]; n_psu = psu.max() + 1; stratum = d.groupby(psu).stratum.first().values


def estimate(y, mask):
    """Weighted mean with a linearised 95% CI (areas within county-by-residence strata)."""
    w = d[W].values * mask; total = w.sum(); mean = (w * y).sum() / total
    scores = np.bincount(psu, w * (y - mean) / total, n_psu); var = 0
    for s in np.unique(stratum):
        a = scores[stratum == s]; var += len(a) / (len(a) - 1) * ((a - a.mean()) ** 2).sum() if len(a) > 1 else 0
    se = var ** .5; return [mean, mean - 1.96 * se, mean + 1.96 * se, int(mask.sum())]


pwd = {"pwd": (d.pwd == 1).values, "non": (d.pwd == 0).values}
out = {"prevalence_by_age": {a: estimate(d.pwd.values, (d.ageg == a).values) for a in sorted(d.ageg.unique())}}
for v in ("ageg", "educ", "wealth"):
    levels = [x for x in sorted(d[v].unique()) if x != "NS"]
    out[v] = {o: {g: {x: estimate(d[o].values, m & (d[v] == x).values) for x in levels} for g, m in pwd.items()} for o in ("dig_excl", "fin_excl")}
types = ["None", "Sensory", "Physical", "Multiple", "Cognitive/communication"]
indicators = [c for c in d if c.startswith(("d_", "m_", "f_"))]
out["indicator_by_type"] = {c: {t: estimate(d[c].values, (d["dtype"] == t).values) for t in types} for c in indicators}
out["distribution"] = {i: {g: [estimate((d[i] == k).values.astype(float), m)[0] for k in range(top + 1)] for g, m in pwd.items()} for i, top in (("dii", 7), ("fii", 6))}
out["dose"] = {g: {str(k): estimate(d.fii.values, m & (d.dii == k).values) for k in range(8)} for g, m in pwd.items()}
everyone = np.ones(len(d), bool)
out["county"] = {str(c): {o: estimate(d[o].values, (d.county == c).values) for o in ("dig_excl", "fin_excl")} for c in sorted(d.county.unique())}
out["national"] = {o: estimate(d[o].values, everyone) for o in ("dig_excl", "fin_excl")}
json.dump(out, open("results/chart_data.json", "w"), indent=1); print("chart data done")
