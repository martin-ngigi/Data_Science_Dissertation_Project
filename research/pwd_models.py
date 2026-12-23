"""Step 6: models that focus on persons with disabilities (PWDs). Usage: python pwd_models.py -> results/pwd_models.json

A  Training approach: does a model for PWDs learn better from everyone, from others only, or from PWDs only?
B  Joint model: digital and financial exclusion predicted together as four profiles.
C  Latent class analysis: groups of PWDs with similar use of digital and financial services.
"""
import ast, json, warnings
import numpy as np, pandas as pd
from scipy.special import logsumexp
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, average_precision_score as AP, roc_auc_score as AUC
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")
SEED, REPEATS, BOOT = 42, 5, 1000
d = pd.read_pickle("results/data.pkl")
CAT = ["dtype", "sex", "educ", "wealth", "marital", "liveli", "res", "county", "dist"]; NUM = ["A18", "id", "finlit", "netweak", "pwd"]
X = pd.concat([d[NUM].astype(float), pd.get_dummies(d[CAT].astype(str), prefix_sep="=").astype(float)], axis=1)
X["A18"] = (X.A18 - X.A18.mean()) / X.A18.std()
X = X.values; P = d.pwd.values == 1
PARAMS = {y: {k: ast.literal_eval(v) for k, v in json.load(open(f"results/ml_{y}.json"))["models"]["XGB"]["params"].items()} for y in ("dig_excl", "fin_excl")}
rng = np.random.default_rng(SEED); psu = pd.factorize(d.psu[P])[0]; K = psu.max() + 1
# whole sampled areas are resampled, as in ml.py
DRAWS = [np.repeat(np.arange(P.sum()), np.bincount(rng.integers(0, K, K), minlength=K)[psu]) for _ in range(BOOT)]
interval = lambda v: [float(np.percentile(v, q)) for q in (2.5, 97.5)]


def booster(y, name, **extra):
    return XGBClassifier(**{**dict(n_estimators=300, tree_method="hist", eval_metric="logloss", random_state=SEED, n_jobs=6,
                                   scale_pos_weight=(y == 0).sum() / y.sum()), **PARAMS[name], **extra})


def top_n(y, p):
    """Share of excluded people found when as many people are flagged as are truly excluded."""
    n = int(y.sum()); return y[np.argsort(-p, kind="stable")[:n]].mean()


def approaches(name):
    y = d[name].values; yp = y[P]; out = {}
    for r in range(REPEATS):
        oof = {}
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=100 + r).split(X, d[name].astype(str) + d.pwd.astype(str)):
            te = te[P[te]]; own, others = tr[P[tr]], tr[~P[tr]]
            inner = StratifiedKFold(5, shuffle=True, random_state=SEED)
            balance = np.where(P[tr], (~P[tr]).sum() / P[tr].sum(), 1.0)
            small = lambda est, grid: GridSearchCV(est, grid, scoring="average_precision", cv=inner, n_jobs=6).fit(X[own], y[own])
            fits = {
                "everyone": booster(y[tr], name).fit(X[tr], y[tr]),
                "everyone_balanced": booster(y[tr], name).fit(X[tr], y[tr], sample_weight=balance),
                "others_only": booster(y[others], name).fit(X[others], y[others]),
                "pwd_only_xgb": small(booster(y[own], name, n_jobs=1, n_estimators=150), {"max_depth": [2, 3], "learning_rate": [.03, .1], "min_child_weight": [1, 5]}),
                "pwd_only_rf": small(RandomForestClassifier(300, class_weight="balanced_subsample", random_state=SEED), {"min_samples_leaf": [3, 5, 10], "max_features": ["sqrt", .3]}),
                "pwd_only_lr": small(LogisticRegression(max_iter=3000, class_weight="balanced"), {"C": [.01, .03, .1, .3, 1]}),
            }
            for k, m in fits.items():
                oof.setdefault(k, np.full(len(d), np.nan))[te] = m.predict_proba(X[te])[:, 1]
        for k, v in oof.items(): out.setdefault(k, []).append(v[P])
    mean = lambda f, k, b=slice(None): float(np.mean([f(yp[b], p[b]) for p in out[k]]))
    boot = {k: np.array([mean(AP, k, b) for b in DRAWS[:300]]) for k in out}
    res = {k: dict(ap=[mean(AP, k), *interval(boot[k])], auc=mean(AUC, k), top_n=mean(top_n, k),
                   ap_diff=[mean(AP, k) - mean(AP, "everyone"), *interval(boot[k] - boot["everyone"])]) for k in out}
    print(name, {k: [round(x, 3) for x in v["ap"] + v["ap_diff"]] + [round(v["auc"], 3), round(v["top_n"], 3)] for k, v in res.items()}, flush=True)
    return dict(n=int(P.sum()), excluded=int(yp.sum()), prevalence=float(yp.mean()), approaches=res)


# ---------- B. joint model ----------
PROFILES = ["neither", "digital_only", "financial_only", "both"]
joint = d.dig_excl.values + 2 * d.fin_excl.values
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))).reshape(-1, 1)


def joint_model():
    return XGBClassifier(objective="multi:softprob", n_estimators=300, max_depth=3, learning_rate=.05, subsample=.9, colsample_bytree=.5, min_child_weight=5,
                         reg_lambda=5, tree_method="hist", eval_metric="mlogloss", random_state=SEED, n_jobs=6)


def rake(q, digital, financial, rounds=50):
    """Scale the 2 x 2 table of each person so that its margins equal the two single-outcome risks (iterative proportional fitting)."""
    t = np.clip(q, 1e-9, None).copy()
    for _ in range(rounds):
        s = t[:, 1] + t[:, 3]; t[:, [1, 3]] *= (digital / s)[:, None]; t[:, [0, 2]] *= ((1 - digital) / (t[:, 0] + t[:, 2]))[:, None]
        s = t[:, 2] + t[:, 3]; t[:, [2, 3]] *= (financial / s)[:, None]; t[:, [0, 1]] *= ((1 - financial) / (t[:, 0] + t[:, 1]))[:, None]
    return t


def joint_evaluation():
    q = np.zeros((len(d), 4)); m = {k: np.zeros(len(d)) for k in PARAMS}; base = np.zeros((len(d), 4))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=7).split(X, pd.Series(joint).astype(str) + d.pwd.astype(str)):
        q[te] = joint_model().fit(X[tr], joint[tr]).predict_proba(X[te])
        for g in (P, ~P): base[te[g[te]]] = np.bincount(joint[tr[g[tr]]], minlength=4) / g[tr].sum()
        for k in PARAMS:
            y = d[k].values; est = booster(y[tr], k)
            inner = cross_val_predict(est, X[tr], y[tr], cv=StratifiedKFold(5, shuffle=True, random_state=SEED), method="predict_proba")[:, 1]
            cal = LogisticRegression(C=1e6).fit(logit(inner), y[tr])
            m[k][te] = cal.predict_proba(logit(est.fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]))[:, 1]
    dg, fn = m["dig_excl"], m["fin_excl"]
    separate = np.column_stack([(1 - dg) * (1 - fn), dg * (1 - fn), (1 - dg) * fn, dg * fn])
    preds = {"group_average": base, "separate_models": separate, "joint": q, "joint_raked": rake(q, dg, fn)}
    loss = lambda t, g: -np.log(np.clip(t[g][np.arange(g.sum()), joint[g]], 1e-9, 1))
    res = {}
    for g_name, g in (("pwd", P), ("all", np.ones(len(d), bool))):
        r = {k: dict(log_loss=float(loss(t, g).mean()), accuracy=float((t[g].argmax(1) == joint[g]).mean())) for k, t in preds.items()}
        t = preds["joint_raked"]
        res[g_name] = dict(models=r, auc={p: float(AUC(joint[g] == i, t[g][:, i])) for i, p in enumerate(PROFILES)}, observed={p: float((joint[g] == i).mean()) for i, p in enumerate(PROFILES)},
                           predicted={p: float(t[g][:, i].mean()) for i, p in enumerate(PROFILES)}, n={p: int((joint[g] == i).sum()) for i, p in enumerate(PROFILES)},
                           confusion=[[int(((joint[g] == a) & (t[g].argmax(1) == b)).sum()) for b in range(4)] for a in range(4)])
        if g_name == "pwd":
            for a, b in (("joint_raked", "separate_models"), ("joint_raked", "group_average")):
                diff = loss(preds[a], g) - loss(preds[b], g); res[g_name][f"{a}-{b}"] = [float(diff.mean()), *interval([diff[i].mean() for i in DRAWS])]
    print(json.dumps(res["pwd"], default=float)[:1500], flush=True)
    return res


# ---------- C. latent classes ----------
ITEMS = ["d_phone", "d_smart", "d_net", "d_apps", "d_trans", "d_egov", "m_money", "m_bank", "m_credit", "f_bank", "f_save", "f_credit", "f_insure", "f_pension", "f_sacco"]


def lca(Y, k, starts, seed):
    g = np.random.default_rng(seed); best = (-np.inf,)
    for _ in range(starts):
        share, prob = np.full(k, 1 / k), g.uniform(.2, .8, (k, Y.shape[1])); old = -np.inf
        for _ in range(500):
            lp = np.log(share) + Y @ np.log(prob).T + (1 - Y) @ np.log(1 - prob).T; total = logsumexp(lp, axis=1); post = np.exp(lp - total[:, None])
            share = post.mean(0); prob = np.clip((post.T @ Y) / post.sum(0)[:, None], 1e-4, 1 - 1e-4); ll = total.sum()
            if ll - old < 1e-6: break
            old = ll
        if ll > best[0]: best = (ll, share, prob, post)
    return best


def classes():
    p = d[P].reset_index(drop=True); Y = p[ITEMS].values.astype(float); n, j = Y.shape; w = p.w_trim.values; fits, table = {}, {}
    for k in range(1, 8):
        fits[k] = lca(Y, k, 60, SEED + k); size = k - 1 + k * j; post = fits[k][3]
        table[k] = dict(bic=float(-2 * fits[k][0] + size * np.log(n)), smallest=float(fits[k][1].min()), entropy=float(1 + (post * np.log(np.clip(post, 1e-12, 1))).sum() / (n * np.log(k))) if k > 1 else None)
        print(k, table[k], flush=True)
    return p, Y, w, fits, table


def describe(p, Y, w, fit, k):
    _, share, prob, post = fit; order = np.argsort((prob).sum(1)); post, prob = post[:, order], prob[order]; who = post.argmax(1); out = []
    ari = []
    for b in range(100):
        i = np.random.default_rng(b).integers(0, len(Y), len(Y)); f = lca(Y[i], k, 5, b)
        lp = np.log(f[1]) + Y @ np.log(f[2]).T + (1 - Y) @ np.log(1 - f[2]).T; ari.append(adjusted_rand_score(who, lp.argmax(1)))
    avg = lambda v, c: float((post[:, c] * w * v).sum() / (post[:, c] * w).sum())
    for c in range(k):
        out.append(dict(share=float((post[:, c] * w).sum() / w.sum()), n=int((who == c).sum()), items={i: avg(p[i].values, c) for i in ITEMS},
                        about={"age_mean": avg(p.A18.values, c), "female": avg((p.sex == "Female").values, c), "rural": avg((p.res == "Rural").values, c), "no_schooling": avg((p.educ == "None").values, c), "tertiary": avg((p.educ == "Tertiary").values, c),
                               "poorest": avg((p.wealth.isin(["Q1"])).values, c), "richest": avg((p.wealth.isin(["Q5"])).values, c), "id_card": avg(p.id.values, c), "dig_excl": avg(p.dig_excl.values, c), "fin_excl": avg(p.fin_excl.values, c)},
                        types={t: avg((p["dtype"] == t).values, c) for t in ("Sensory", "Physical", "Cognitive/communication", "Multiple")}))
    return dict(k=k, groups=out, certainty=float(post.max(1).mean()), stability_ari=[float(np.median(ari)), *interval(ari)])


if __name__ == "__main__":
    R = {"approaches": {k: approaches(k) for k in PARAMS}, "joint": joint_evaluation()}
    p, Y, w, fits, table = classes(); k = min(table, key=lambda i: table[i]["bic"])
    R["classes"] = {**describe(p, Y, w, fits[k], k), "selection": table}
    json.dump(R, open("results/pwd_models.json", "w"), indent=1, default=float)
    for g in R["classes"]["groups"]: print(round(g["share"], 3), g["n"], {a: round(b, 2) for a, b in {**g["items"], **g["about"], **g["types"]}.items()})
    print("ari", R["classes"]["stability_ari"], "certainty", R["classes"]["certainty"])
