"""Step 2: RQ1-RQ3. Usage: python stats.py  -> results/stats.json"""
import json, warnings
import numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats as st
from scipy.optimize import minimize
from scipy.special import expit
warnings.filterwarnings("ignore")
d = pd.read_pickle("results/data.pkl"); R = {}
WS = ["w_unw", "w_trim", "w_full", "w_drop1"]
DI = [c for c in d if c.startswith("d_")]; FI = [c for c in d if c.startswith("f_") ]; MI = ["m_money", "m_credit", "m_bank"]
np.random.seed(42)
pcode = pd.factorize(d.psu)[0]; nP = pcode.max() + 1
pstrat = d.groupby(pcode).stratum.first().values

def lin_se(z):
    """Taylor-linearised SE of a total of z: PSUs within county x residence strata."""
    t = np.bincount(pcode, z, nP); v = 0
    for s in np.unique(pstrat):
        a = t[pstrat == s]; k = len(a); v += k / (k - 1) * ((a - a.mean()) ** 2).sum()
    return np.sqrt(v)
def mean_ci(y, m, w):
    m = m.values if hasattr(m, "values") else m
    W = (w * m).sum(); p = (w * m * y).sum() / W
    se = lin_se((w * m * (y - p) / W).values); return [p, p - 1.96 * se, p + 1.96 * se]
def diff(y, g, w):
    a, b = g == 1, g == 0; pa = np.average(y[a], weights=w[a]); pb = np.average(y[b], weights=w[b])
    z = w * a * (y - pa) / w[a].sum() - w * b * (y - pb) / w[b].sum(); se = lin_se(z.values)
    return [pa - pb, se, 2 * st.norm.sf(abs((pa - pb) / se))]
def rao_scott(y, g, w):
    """Rao-Scott corrected Pearson chi-square, 2x2 (one df, so the correction is a single design effect)."""
    W = w.sum(); n = len(y); p1 = (w * y).sum() / W; q1 = (w * g).sum() / W; p11 = (w * y * g).sum() / W
    dl = p11 - p1 * q1; x2 = n * dl ** 2 / (p1 * (1 - p1) * q1 * (1 - q1))
    z = w / W * ((y - p1) * (g - q1) - dl); lam = lin_se(z.values) ** 2 / (p1 * (1 - p1) * q1 * (1 - q1) / n)
    f = x2 / lam; return [f, st.f.sf(f, 1, nP - len(np.unique(pstrat)))]

# ---- RQ1
R["n"] = dict(all=len(d), pwd=int(d.pwd.sum()), psu=int(nP))
R["levels"] = {}
for y in DI + FI + MI + ["dig_excl", "fin_excl", "dii", "fii", "dfs"]:
    r = {}
    for w in WS:
        r[w] = dict(pwd=mean_ci(d[y], d.pwd == 1, d[w]), non=mean_ci(d[y], d.pwd == 0, d[w]), diff=diff(d[y], d.pwd, d[w]))
        if d[y].nunique() == 2: r[w]["rs"] = rao_scott(d[y], d.pwd, d[w])
    R["levels"][y] = r
R["bytype"] = {t: dict(n=int((d["dtype"] == t).sum()), **{y: {w: mean_ci(d[y], d["dtype"] == t, d[w]) for w in WS} for y in ["dii", "fii", "dig_excl", "fin_excl", "d_phone", "m_money"]})
               for t in ["None", "Sensory", "Physical", "Cognitive/communication", "Multiple"]}
R["bygroup"] = {f"{v}:{k}": dict(n=int(((d[v] == k) & (d.pwd == 1)).sum()), **{y: mean_ci(d[y], (d[v] == k) & (d.pwd == 1), d.w_full) for y in ["dii", "fii", "dig_excl", "fin_excl"]})
                for v in ["sex", "res", "ageg"] for k in sorted(d[v].unique())}
alpha = lambda X: X.shape[1] / (X.shape[1] - 1) * (1 - X.var(ddof=1).sum() / X.sum(axis=1).var(ddof=1))
def mca(X):
    Z = np.column_stack([np.column_stack([X[c] == 0, X[c] == 1]) for c in X]).astype(float); P = Z / Z.sum()
    r, c = P.sum(1), P.sum(0); U, s, Vt = np.linalg.svd((P - np.outer(r, c)) / np.sqrt(np.outer(r, c)), full_matrices=False)
    k = X.shape[1]; e = s ** 2; adj = (k / (k - 1) * (e[e > 1 / k] - 1 / k)) ** 2; avg = k / (k - 1) * ((e ** 2).sum() - (2 * k - k) / k ** 2)
    return U[:, 0] * s[0], float(adj[0] / avg)
R["reliab"] = {}
for nm, X in [("dii", d[DI]), ("fii", d[FI])]:
    sc, share = mca(X); it = {c: float(np.corrcoef(X[c], X.drop(columns=c).sum(axis=1))[0, 1]) for c in X}
    R["reliab"][nm] = dict(alpha=alpha(X), alpha_pwd=alpha(X[d.pwd == 1]), mca_corr=abs(np.corrcoef(sc, X.sum(axis=1))[0, 1]), mca_dim1=share, item_rest=it)

# ---- RQ2 logistic
CT = "C(ageg)+C(sex,Treatment('Male'))+C(res,Treatment('Rural'))+C(educ,Treatment('None'))+C(wealth,Treatment('Q1'))+C(marital,Treatment('Married'))+C(liveli,Treatment('Agriculture'))"
def logit(f, w, data=d):
    data = data[data[w] > 0].reset_index(drop=True)
    return smf.glm(f, data, family=sm.families.Binomial(), var_weights=data[w]).fit(cov_type="cluster", cov_kwds={"groups": data.psu.values})
def ors(m, keep=None):
    ci = m.conf_int(); return {k: [float(np.exp(m.params[k])), float(np.exp(ci.loc[k, 0])), float(np.exp(ci.loc[k, 1])), float(m.pvalues[k])] for k in m.params.index if k != "Intercept" and (keep is None or keep in k)}
R["logit"], R["logit_type"], R["inter"], R["def_sens"] = {}, {}, {}, {}
for y in ["dig_excl", "fin_excl"]:
    R["logit"][y] = {"crude": ors(logit(f"{y}~pwd", "w_full")), "crude_unw": ors(logit(f"{y}~pwd", "w_unw")), "age_only": ors(logit(f"{y}~pwd+C(ageg)", "w_full"), "pwd"), **{w: ors(logit(f"{y}~pwd+{CT}", w)) for w in WS}}
    R["logit_type"][y] = {w: ors(logit(f"{y}~C(dtype,Treatment('None'))+{CT}".replace("dtype", "dty"), w, d.assign(dty=d["dtype"])), "dty") for w in WS}
    R["def_sens"][y] = {k: {w: ors(logit(f"{y}~{k}+{CT}", w), k)[k] for w in WS} for k in ["pwd_some", "PWD"]}
    for v, t in [("sex", "pwd:C(sex,Treatment('Male'))"), ("res", "pwd:C(res,Treatment('Rural'))")]:
        R["inter"][f"{y}|{v}"] = {w: list(ors(logit(f"{y}~pwd+{CT}+{t}", w), "pwd:").values())[0] for w in WS}

# ---- RQ2 ordinal (weighted proportional odds, cluster-robust sandwich)
import patsy
def polr(yv, X, w, g):
    n, p = X.shape; K = yv.max()
    def parts(t):
        c = np.r_[-np.inf, np.cumsum(np.r_[t[0], np.exp(t[1:K])]), np.inf]; e = X @ t[K:]
        Fu, Fl = expit(c[yv + 1] - e), expit(c[yv] - e); return Fu, Fl, np.clip(Fu - Fl, 1e-12, 1)
    def sc(t):
        Fu, Fl, P = parts(t); fu, fl = Fu * (1 - Fu) / P, Fl * (1 - Fl) / P; S = np.zeros((n, K + p))
        S[:, 0] = fu * (yv < K) - fl * (yv > 0)
        for j in range(1, K): S[:, j] = np.exp(t[j]) * (fu * ((yv >= j) & (yv < K)) - fl * (yv - 1 >= j))
        S[:, K:] = -(fu - fl)[:, None] * X; return S
    f = lambda t: (-(w * np.log(parts(t)[2])).sum() / n, -(w[:, None] * sc(t)).sum(0) / n)
    t0 = np.zeros(K + p); q = np.cumsum(np.bincount(yv, w))[:-1] / w.sum(); lq = np.log(q / (1 - q)); t0[0] = lq[0]; t0[1:K] = np.log(np.diff(lq))
    o = minimize(f, t0, jac=True, method="BFGS", options=dict(maxiter=2000, gtol=1e-7)); t = o.x; h = 1e-5
    H = np.array([(f(t + h * e)[1] - f(t - h * e)[1]) / (2 * h) for e in np.eye(len(t))]) * n
    G = pd.DataFrame(w[:, None] * sc(t)).groupby(g).sum().values; Hi = np.linalg.inv(H); V = Hi @ (G.T @ G) @ Hi
    return t[K:], np.sqrt(np.diag(V))[K:], float(np.abs(o.jac).max())
d["dig3"] = np.select([d.dii <= 1, d.dii <= 4], [0, 1], 2); d["fin3"] = np.select([d.fii == 0, d.fii <= 2], [0, 1], 2)
R["bands"] = {b: {k: [mean_ci((d[b] == j).astype(int), d.pwd == v, d.w_full) for j in range(3)] for k, v in [("pwd", 1), ("non", 0)]} for b in ["dig3", "fin3"]}
Xd = patsy.dmatrix("pwd+" + CT, d, return_type="dataframe").drop(columns="Intercept"); R["ordinal"], R["po_check"] = {}, {}
for b in ["dig3", "fin3"]:
    R["ordinal"][b] = {}
    for w in WS:
        be, se, gr = polr(d[b].values, Xd.values, d[w].values, d.psu.values)
        R["ordinal"][b][w] = dict(grad=gr, or_={c: [np.exp(x), np.exp(x - 1.96 * s), np.exp(x + 1.96 * s), 2 * st.norm.sf(abs(x / s))] for c, x, s in zip(Xd.columns, be, se)})
    R["po_check"][b] = [ors(logit(f"I(({b}>={j})*1)~pwd+{CT}", "w_full"), "pwd")["pwd"] for j in (1, 2)]

# ---- RQ3 mediation: DII -> DFS -> FII, percentile cluster bootstrap
C = patsy.dmatrix(CT, d, return_type="dataframe").values
def med(X, M, Y, C, w, ix=None):
    s = np.sqrt(w)[:, None]
    A = np.linalg.lstsq(np.column_stack([X, C]) * s, M * s[:, 0], rcond=None)[0]
    B = np.linalg.lstsq(np.column_stack([X, M, C]) * s, Y * s[:, 0], rcond=None)[0]
    return np.array([A[0], B[1], B[0] + A[0] * B[1], B[0], A[0] * B[1], A[0] * B[1] / (B[0] + A[0] * B[1])])
def boot_med(mask, w, med_col="dfs", B=1000, ycol="fii"):
    q = np.where(mask)[0]; X, M, Y, c, ww, p = d.dii.values[q].astype(float), d[med_col].values[q].astype(float), d[ycol].values[q].astype(float), C[q], d[w].values[q], pd.factorize(pcode[q])[0]
    est = med(X, M, Y, c, ww); k = p.max() + 1; bs = []
    for _ in range(B):
        mult = np.bincount(np.random.randint(0, k, k), minlength=k)[p]; j = mult > 0; bs.append(med(X[j], M[j], Y[j], c[j], ww[j] * mult[j]))
    lo, hi = np.nanpercentile(bs, [2.5, 97.5], axis=0); return {n: [e, l, h] for n, e, l, h in zip(["a", "b", "total", "direct", "indirect", "prop"], est, lo, hi)}
P1 = (d.pwd == 1).values
R["mediation"] = {**{f"pwd|{w}": boot_med(P1, w, B=2000) for w in WS}, "pwd|money_only": boot_med(P1, "w_full", "m_money"), "all|w_full": boot_med(P1 | True, "w_full", B=300), "non|w_full": boot_med(~P1, "w_full", B=300)}
# disability gap in FII decomposed (serial): pwd -> DII -> DFS -> FII
def serial(ix, w):
    s = np.sqrt(w)[:, None]; g = d.pwd.values[ix].astype(float); D, M, Y, c = d.dii.values[ix], d.dfs.values[ix], d.fii.values[ix], C[ix]
    L = lambda A, y: np.linalg.lstsq(A * s, y * s[:, 0], rcond=None)[0]
    a = L(np.column_stack([g, c]), D)[0]; m = L(np.column_stack([g, D, c]), M); y = L(np.column_stack([g, D, M, c]), Y); t = L(np.column_stack([g, c]), Y)[0]
    return [t, y[0], a * y[1], m[0] * y[2], a * m[1] * y[2], a]
ix0 = np.arange(len(d)); R["serial"] = {}
for w in WS:
    e = serial(ix0, d[w].values); bs = []
    for _ in range(200):
        mult = np.bincount(np.random.randint(0, nP, nP), minlength=nP)[pcode]; j = np.where(mult > 0)[0]; bs.append(serial(j, d[w].values[j] * mult[j]))
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0); R["serial"][w] = {n: [a, b, c] for n, a, b, c in zip(["total", "direct", "via_digital", "via_dfs", "via_digital_dfs", "pwd_on_dii"], e, lo, hi)}
json.dump(R, open("results/stats.json", "w"), indent=1, default=float); print("stats done")
