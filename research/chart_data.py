"""Step 4a: survey-weighted estimates used only for charts. Usage: python chart_data.py -> results/chart_data.json"""
import json
import numpy as np, pandas as pd

d = pd.read_pickle("results/data.pkl"); W = "w_trim"
psu = pd.factorize(d.psu)[0]; n_psu = psu.max() + 1; stratum = d.groupby(psu).stratum.first().values


def estimate(y, mask):
    """Weighted mean with a linearised 95% CI (areas within county-by-residence strata), then the number of people interviewed.
    For a yes-or-no measure the last value is how many of them answered yes, without weights."""
    w = d[W].values * mask; total = w.sum(); mean = (w * y).sum() / total
    scores = np.bincount(psu, w * (y - mean) / total, n_psu); var = 0
    for s in np.unique(stratum):
        a = scores[stratum == s]; var += len(a) / (len(a) - 1) * ((a - a.mean()) ** 2).sum() if len(a) > 1 else 0
    se = var ** .5; yes = [int(y[mask].sum())] if set(np.unique(y)) <= {0, 1} else []
    return [mean, mean - 1.96 * se, mean + 1.96 * se, int(mask.sum()), *yes]


pwd = {"pwd": (d.pwd == 1).values, "non": (d.pwd == 0).values}
out = {"prevalence_by_age": {a: estimate(d.pwd.values, (d.ageg == a).values) for a in sorted(d.ageg.unique())}}
for v in ("ageg", "educ", "wealth"):
    levels = [x for x in sorted(d[v].unique()) if x != "NS"]
    out[v] = {o: {g: {x: estimate(d[o].values, m & (d[v] == x).values) for x in levels} for g, m in pwd.items()} for o in ("dig_excl", "fin_excl")}
types = ["None", "Sensory", "Physical", "Multiple", "Cognitive/communication"]
indicators = [c for c in d if c.startswith(("d_", "m_", "f_"))]
out["indicator_by_type"] = {c: {t: estimate(d[c].values, (d["dtype"] == t).values) for t in types} for c in indicators}
out["distribution"] = {i: {g: [estimate((d[i] == k).values.astype(float), m)[0] for k in range(top + 1)] for g, m in pwd.items()} for i, top in (("dii", 7), ("fii", 6))}
out["distribution_people"] = {i: {g: [int((d[i][m] == k).sum()) for k in range(top + 1)] for g, m in pwd.items()} for i, top in (("dii", 7), ("fii", 6))}
out["dose"] = {g: {str(k): estimate(d.fii.values, m & (d.dii == k).values) for k in range(8)} for g, m in pwd.items()}
everyone = np.ones(len(d), bool)
county_measures = ("dig_excl", "fin_excl", "d_net", "d_smart", "m_money", "f_bank", "pwd")  # all adults
out["county"] = {str(c): {o: estimate(d[o].values, (d.county == c).values) for o in county_measures} for c in sorted(d.county.unique())}
out["national"] = {o: estimate(d[o].values, everyone) for o in county_measures}
# parts of a whole, for pie charts and stacked bars: every person is in exactly one category
band = np.select([d.dii <= 1, d.dii <= 4], ["low", "middle"], "high")
overlap = np.select([(d.dig_excl == 1) & (d.fin_excl == 1), d.dig_excl == 1, d.fin_excl == 1], ["both", "digital", "financial"], "neither")
access = d.Overall_Access_fnl.map({1: "formal", 2: "informal", 3: "none"}).values
by_group = {**pwd, **{t: (d["dtype"] == t).values for t in types[1:]}}
def shares(values, order, groups): return {g: {k: estimate((values == k).astype(float), m) for k in order} for g, m in groups.items()}
out["composition"] = {
    "disability": shares(np.where(d.pwd == 1, "pwd", "non"), ["pwd", "non"], {"all": everyone}),
    "types": shares(d["dtype"].values, types[1:], {"pwd": pwd["pwd"]}),
    "overlap": shares(overlap, ["digital", "both", "financial", "neither"], pwd),
    "digital_level": shares(band, ["low", "middle", "high"], by_group),
    "access": shares(access, ["none", "informal", "formal"], by_group),
    "education": shares(d.educ.values, ["None", "Primary", "Secondary", "Tertiary"], pwd)}
# precision at each level of recall on the test set; below 10% recall the curve rests on too few people to be stable
RECALL = np.arange(10, 101, 2) / 100
out["pr_curve"] = {"recall": RECALL.tolist()}
for o in ("dig_excl", "fin_excl"):
    z = np.load(f"results/ml_{o}.npz"); y = z["y"]; out["pr_curve"][o] = {}
    for m in ("LR", "RF", "XGB"):
        hits = np.cumsum(y[np.argsort(-z["p_" + m], kind="stable")]); need = np.searchsorted(hits, np.ceil(RECALL * hits[-1] - 1e-9))
        out["pr_curve"][o][m] = (hits[need] / (need + 1)).round(4).tolist()
json.dump(out, open("results/chart_data.json", "w"), indent=1); print("chart data done")
