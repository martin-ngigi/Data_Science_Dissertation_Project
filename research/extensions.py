"""Step 9: further checks on the main results. Usage: python extensions.py [artifacts dir] -> results/extensions.json
Runs after train_models.py, because it uses the calibration saved there.

A  Mitigation: can a separate threshold for each type of disability repair the uneven recall of the XGBoost models?
B  Threshold table: people found and false alarms for each type at any cut-off (used by the dashboard).
C  Decomposition: how much of the gap between the groups goes with age, education, wealth and so on?
D  Holm correction for the many comparisons, and E-values for unmeasured confounding.
"""
import ast, json, pathlib, sys, warnings
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")
d = pd.read_pickle("results/data.pkl"); ST = json.load(open("results/stats.json")); OUT = {}
TYPES = ["None", "Sensory", "Physical", "Cognitive/communication", "Multiple"]
CAT = ["dtype", "sex", "educ", "wealth", "marital", "liveli", "res", "county", "dist"]; NUM = ["A18", "id", "finlit", "netweak", "pwd"]
X = pd.concat([d[NUM].astype(float), pd.get_dummies(d[CAT].astype(str), prefix_sep="=").astype(float)], axis=1)
X["A18"] = (X.A18 - X.A18.mean()) / X.A18.std(); X = X.values
ARTIFACTS = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "../artifacts")
dt = d["dtype"].values; psu = pd.factorize(d.psu)[0]; K = psu.max() + 1
rng = np.random.default_rng(42); draws = lambda n: [np.bincount(rng.integers(0, K, K), minlength=K)[psu].astype(float) for _ in range(n)]
ci = lambda v: [float(q) for q in np.nanpercentile(v, [2.5, 97.5])]


def scores(name):
    """The same cross-fitted predictions as in ml.py (RQ5), checked against the recall saved there."""
    r = json.load(open(f"results/ml_{name}.json")); m = r["models"]["XGB"]; y = d[name].values
    tr, _ = train_test_split(np.arange(len(d)), test_size=.2, stratify=d[name].astype(str) + d.pwd.astype(str), random_state=42)
    est = XGBClassifier(n_estimators=300, scale_pos_weight=(y[tr] == 0).sum() / y[tr].sum(), tree_method="hist", eval_metric="logloss", random_state=42, n_jobs=1,
                        **{k: ast.literal_eval(v) for k, v in m["params"].items()})
    p = cross_val_predict(est, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=99), method="predict_proba", n_jobs=5)[:, 1]
    for t in TYPES:
        k = (dt == t) & (y == 1); assert abs((p[k] >= m["thr"]).mean() - r["fair"]["XGB"]["type:" + t]["recall"][0]) < 1e-9, t
    return y, p, m["thr"]


def rates(y, h, w):
    tp = (w * h * y).sum(); return [tp / max((w * y).sum(), 1e-9), tp / max((w * h).sum(), 1e-9), (w * h * (1 - y)).sum() / max((w * (1 - y)).sum(), 1e-9), (w * h).sum() / w.sum()]


def cutoff(y, p, w, target):
    """Highest cut-off at which at least `target` of the excluded people are found."""
    k = (y == 1) & (w > 0); o = np.argsort(-p[k]); c = np.cumsum(w[k][o]) / w[k].sum(); return p[k][o][min(np.searchsorted(c, target - 1e-12), len(o) - 1)]


def by_type(y, p, thr, w, seed):
    """Flags with a cut-off for each type. It is chosen on four fifths of the people and applied to the rest, and only ever lowered."""
    h = (p >= thr).astype(float)
    for a, b in StratifiedKFold(5, shuffle=True, random_state=seed).split(p, pd.Series(dt) + y.astype(str)):
        n = dt[a] == "None"; target = rates(y[a][n], (p[a][n] >= thr) * 1., w[a][n])[0]
        for t in TYPES[1:]:
            i, j = a[dt[a] == t], b[dt[b] == t]
            h[j] = p[j] >= min(thr, cutoff(y[i], p[i], w[i], target))
    return h


def mitigation(y, p, thr):
    one = np.ones(len(y)); GR = {t: dt == t for t in TYPES} | {"PWD": dt != "None", "All": dt != ""}; B = draws(500)
    reach = min(cutoff(y[GR[t]], p[GR[t]], one[GR[t]], rates(y[GR["None"]], (p[GR["None"]] >= thr) * 1., one[GR["None"]])[0]) for t in TYPES[1:])
    H = {"single": [(p >= thr) * 1.], "by_type": [by_type(y, p, thr, one, s) for s in range(20)], "single_lower": [(p >= min(thr, reach)) * 1.]}
    HB = {"single": lambda w, s: H["single"][0], "by_type": lambda w, s: by_type(y, p, thr, w, s), "single_lower": lambda w, s: H["single_lower"][0]}
    out = {}
    for k, hs in H.items():
        bs = {g: [] for g in GR}
        for s, w in enumerate(B):
            h = HB[k](w, s)
            for g, m in GR.items(): bs[g].append(rates(y[m], h[m], w[m]))
        out[k] = {}
        for g, m in GR.items():
            e = np.mean([rates(y[m], h[m], one[m]) for h in hs], axis=0); q = np.array(bs[g])
            out[k][g] = {n: [float(e[i]), *ci(q[:, i])] for i, n in enumerate(["recall", "precision", "fpr", "flagged"])}
    return {"threshold": float(thr), "lower_threshold": float(min(thr, reach)), "policies": out}


def table(y, p, name):
    """Rates at each calibrated risk from 1% to 95%, on the scale shown to users."""
    m = json.load(open(ARTIFACTS / "metadata.json"))["outcomes"][name]; q = np.clip(p, 1e-6, 1 - 1e-6)
    risk = 1 / (1 + np.exp(-(m["cal_intercept"] + m["cal_coef"] * np.log(q / (1 - q))))); t0 = 1 / (1 + np.exp(-(m["cal_intercept"] + m["cal_coef"] * np.log(m["threshold"] / (1 - m["threshold"])))))
    cuts = sorted({round(c, 2) for c in np.arange(.02, .92, .02)} | {round(float(t0), 2)})
    return {"model_cutoff": round(float(t0), 2), "cutoffs": cuts, "groups": {t: [[round(float(v), 4) for v in rates(y[dt == t], (risk[dt == t] >= c) * 1., np.ones((dt == t).sum()))] for c in cuts] for t in TYPES},
            "people": {t: [[int((y[dt == t] * (risk[dt == t] >= c)).sum()), int(((1 - y[dt == t]) * (risk[dt == t] >= c)).sum())] for c in cuts] for t in TYPES},  # found, false alarms
            "n": {t: [int((dt == t).sum()), int(y[dt == t].sum())] for t in TYPES}}


for name in ("dig_excl", "fin_excl"):
    y, p, thr = scores(name); OUT[name] = {"mitigation": mitigation(y, p, thr), "table": table(y, p, name)}
    for k, v in OUT[name]["mitigation"]["policies"].items(): print(name, k, {g: [[round(z, 3) for z in x[m]] for m in ("recall", "precision", "fpr", "flagged")] for g, x in v.items()}, flush=True)

# ---------- C. decomposition ----------
PARTS = {"Age": "ageg", "Education": "educ", "Wealth": "wealth", "Livelihood": "liveli", "Marital status": "marital", "Gender": "sex", "Residence": "res"}
Z = {k: pd.get_dummies(d[c], drop_first=True).astype(float).values for k, c in PARTS.items()}
Zm = np.column_stack(list(Z.values())); edge = np.cumsum([0] + [z.shape[1] for z in Z.values()]); P = d.pwd.values.astype(float)


def decompose(y, w):
    """Oaxaca-Blinder split of the gap, with pooled coefficients from a linear model that includes disability."""
    k = w > 0; s = np.sqrt(w[k])[:, None]; A = np.column_stack([np.ones(k.sum()), P[k], Zm[k]])
    b = np.linalg.lstsq(A * s, y[k] * s[:, 0], rcond=None)[0]
    mean = lambda v, g: np.average(v[P == g], weights=w[P == g], axis=0); dx = (mean(Zm, 1) - mean(Zm, 0)) * b[2:]
    return np.r_[mean(y, 1) - mean(y, 0), [dx[i:j].sum() for i, j in zip(edge, edge[1:])], b[1]]


OUT["decomposition"] = {}; B = draws(1000)
for name in ("dig_excl", "fin_excl", "dii", "fii"):
    OUT["decomposition"][name] = {}
    for wn in ("w_unw", "w_trim", "w_full"):
        y, w = d[name].values.astype(float), d[wn].values; e = decompose(y, w); assert abs(e[0] - e[1:].sum()) < 1e-9
        bs = np.array([decompose(y, w * b) for b in B[:1000 if wn == "w_trim" else 200]]); keys = ["gap", *PARTS, "Not explained"]
        OUT["decomposition"][name][wn] = {k: [float(e[i]), *ci(bs[:, i])] for i, k in enumerate(keys)}
    print(name, {k: [round(x, 4) for x in v] for k, v in OUT["decomposition"][name]["w_trim"].items()}, flush=True)


# ---------- D. many comparisons and unmeasured confounding ----------
def holm(p):
    k = sorted(p, key=p.get); out, top = {}, 0
    for i, n in enumerate(k): top = max(top, min(1, (len(k) - i) * p[n])); out[n] = top
    return out


ind = [k for k in ST["levels"] if k != "dfs"]
fam = {"indicators": {k: (ST["levels"][k]["w_trim"].get("rs") or [0, ST["levels"][k]["w_trim"]["diff"][2]])[1] for k in ind},
       "types": {f"{y}|{k}": v[3] for y in ("dig_excl", "fin_excl") for k, v in ST["logit_type"][y]["w_trim"].items()},
       "main": {f"{y}|{w}": ST["logit"][y][w]["pwd"][3] for y in ("dig_excl", "fin_excl") for w in ("w_trim",)}}
OUT["holm"] = {f: {k: [v[k], h] for k, h in holm(v).items()} for f, v in fam.items()}


def evalue(o, common):
    """VanderWeele and Ding (2017). For a common outcome the odds ratio is first turned into an approximate risk ratio."""
    rr = [np.sqrt(v) if common else v for v in o[:3]]; f = lambda r: float(r + np.sqrt(r * (r - 1))) if r > 1 else 1.0
    return {"rr": rr[0], "point": f(rr[0]), "limit": f(rr[1])}


OUT["evalue"] = {y: {w: evalue(ST["logit"][y][w]["pwd"], y == "dig_excl") for w in ("w_unw", "w_trim", "w_full")} for y in ("dig_excl", "fin_excl")}
for y in ("dig_excl", "fin_excl"):   # how strong are the measured factors on the same scale?
    OUT["evalue"][y]["measured"] = {k: v[0] for k, v in ST["logit"][y]["w_trim"].items()}
print(json.dumps(OUT["holm"], indent=0, default=float)); print(OUT["evalue"])
json.dump(OUT, open("results/extensions.json", "w"), indent=1, default=float)
