"""Exploratory check added after the main results: do government cash transfers explain the
higher financial band among PWDs? Usage: python transfers.py file.sav -> results/transfers.json"""
import warnings; warnings.filterwarnings('ignore')
import sys, re, json, numpy as np, pandas as pd, pyreadstat, patsy, statsmodels.formula.api as smf, statsmodels.api as sm
from scipy import stats as st
src = open("stats.py").read(); ns = {}
exec("import numpy as np, pandas as pd\nfrom scipy.optimize import minimize\nfrom scipy.special import expit\n" + src[src.index("def polr"):src.index("f3 = 0") if "f3 = 0" in src else src.index('d["dig3"]')], ns)
CT = re.search(r'^CT = "(.*)"$', src, re.M).group(1)
r, _ = pyreadstat.read_sav(sys.argv[1], usecols=["filt", "S1", "B3A__5", "B3H2", "B3H3"]); r = r[(r.filt == 1) & r.S1.notna()].reset_index(drop=True)
d = pd.read_pickle("results/data.pkl"); assert len(r) == len(d); d["ct"] = r.B3A__5.eq(1).astype(int)
R = {"n_ct": int(d.ct.sum()), "n_ct_pwd": int(d.ct[d.pwd == 1].sum()), "n_opct": int(r.B3H2.eq(1).sum()), "n_ctpwsd": int(r.B3H3.eq(1).sum())}
for w in ["w_unw", "w_trim", "w_full"]:
    q = {f"ct_{g}": float(np.average(d.ct[d.pwd == v], weights=d[w][d.pwd == v])) for g, v in [("pwd", 1), ("non", 0)]}
    for g in (0, 1): q[f"bank_ct{g}_pwd"] = float(np.average(d.f_bank[(d.pwd == 1) & (d.ct == g)], weights=d[w][(d.pwd == 1) & (d.ct == g)]))
    y = np.select([d.fii == 0, d.fii <= 2], [0, 1], 2)
    for nm, f in [("without", "pwd+" + CT), ("with", "pwd+ct+" + CT)]:
        X = patsy.dmatrix(f, d, return_type="dataframe").drop(columns="Intercept"); b, s, _ = ns["polr"](y, X.values, d[w].values, d.psu.values)
        for k in ("pwd", "ct"):
            if k in X: i = list(X).index(k); q[f"ord_{nm}_{k}"] = [*np.exp([b[i], b[i] - 1.96 * s[i], b[i] + 1.96 * s[i]]), 2 * st.norm.sf(abs(b[i] / s[i]))]
        for out in ["f_bank", "fin_excl", "f_insure"]:
            m = smf.glm(f"{out}~{f}", d, family=sm.families.Binomial(), var_weights=d[w]).fit(cov_type="cluster", cov_kwds={"groups": d.psu.values}); c = m.conf_int().loc["pwd"]; q[f"{out}_{nm}"] = [*np.exp([m.params["pwd"], *c]), m.pvalues["pwd"]]
    R[w] = q
json.dump(R, open("results/transfers.json", "w"), indent=1, default=float)
print(R["n_ct"], R["n_ct_pwd"]); [print(w, {k: np.round(v, 3).tolist() for k, v in R[w].items()}) for w in ["w_unw", "w_trim", "w_full"]]
