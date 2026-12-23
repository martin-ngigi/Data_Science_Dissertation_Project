"""Step 3: RQ4-RQ5. Usage: python ml.py dig_excl|fin_excl  -> results/ml_<outcome>.json + npz"""
import sys, json, warnings
import numpy as np, pandas as pd, shap
from sklearn.model_selection import train_test_split, StratifiedKFold, RepeatedStratifiedKFold, RandomizedSearchCV, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score as AP, roc_auc_score as AUC, brier_score_loss, precision_recall_curve
from sklearn.base import clone
from imblearn.pipeline import Pipeline as IPipe
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier
warnings.filterwarnings("ignore"); Y = sys.argv[1]; NJ = 5; SEED = 42
d = pd.read_pickle("results/data.pkl"); y = d[Y].values
CAT = ["dtype", "sex", "educ", "wealth", "marital", "liveli", "res", "county", "dist"]; NUM = ["A18", "id", "finlit", "netweak", "pwd"]
X = pd.concat([d[NUM].astype(float), pd.get_dummies(d[CAT].astype(str), prefix_sep="=").astype(float)], axis=1)
X["A18"] = (X.A18 - X.A18.mean()) / X.A18.std()   # scaling only; no outcome information
X.columns = [c.replace("<", "lt ").replace(">", "gt ").replace("[", "(") for c in X]
parent = np.array([c.split("=")[0] for c in X]); parent[parent == "dtype"] = "pwd"
strat = d[Y].astype(str) + d.pwd.astype(str)
tr, te = train_test_split(np.arange(len(d)), test_size=.2, stratify=strat, random_state=SEED)
Xv = X.values; pos = (y[tr] == 0).sum() / y[tr].sum()
LR = LogisticRegression(max_iter=3000, class_weight="balanced")
RF = RandomForestClassifier(200, class_weight="balanced_subsample", random_state=SEED, n_jobs=1)
XG = XGBClassifier(n_estimators=300, scale_pos_weight=pos, tree_method="hist", eval_metric="logloss", random_state=SEED, n_jobs=1)
G = {"LR": (LR, {"C": [.01, .03, .1, .3, 1, 3]}, 6),
     "RF": (RF, {"max_depth": [8, 12, 16, None], "min_samples_leaf": [3, 5, 10, 20], "max_features": ["sqrt", .2, .3]}, 10),
     "XGB": (XG, {"max_depth": [2, 3, 4, 6], "learning_rate": [.02, .05, .1], "subsample": [.7, .9], "colsample_bytree": [.5, .8], "min_child_weight": [1, 5, 10], "reg_lambda": [1, 5]}, 14)}
cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=SEED); sk = StratifiedKFold(5, shuffle=True, random_state=SEED)
lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))).reshape(-1, 1)
R = {"n_train": len(tr), "n_test": len(te), "prev": float(y.mean()), "models": {}}; P, best, CAL, TH = {}, {}, {}, {}
def at(yy, p, t):
    h = p >= t; tp = (h & (yy == 1)).sum(); pr = tp / max(h.sum(), 1); rc = tp / max(yy.sum(), 1); return [pr, rc, 2 * pr * rc / max(pr + rc, 1e-9), float(h.mean())]
rng = np.random.default_rng(SEED); BI = [rng.integers(0, len(te), len(te)) for _ in range(1000)]
ci = lambda f: [float(np.nanpercentile(v, q)) for v in [[f(b) for b in BI]] for q in (2.5, 97.5)]
for m, (est, grid, it) in G.items():
    s = RandomizedSearchCV(est, grid, n_iter=it, scoring="average_precision", cv=cv, n_jobs=NJ, random_state=SEED).fit(Xv[tr], y[tr]); best[m] = s.best_estimator_
    oof = cross_val_predict(clone(best[m]), Xv[tr], y[tr], cv=sk, method="predict_proba", n_jobs=NJ)[:, 1]
    CAL[m] = LogisticRegression(C=1e6).fit(lg(oof), y[tr]); pr, rc, th = precision_recall_curve(y[tr], oof); f1 = 2 * pr * rc / np.maximum(pr + rc, 1e-9); TH[m] = th[f1[:-1].argmax()]
    p = best[m].predict_proba(Xv[te])[:, 1]; P[m] = p; pc = CAL[m].predict_proba(lg(p))[:, 1]; yt = y[te]; slope = LogisticRegression(C=1e6).fit(lg(pc), yt)
    sm = clone(est).set_params(**s.best_params_, **({"class_weight": None} if m != "XGB" else {"scale_pos_weight": 1}))
    ap_sm = [AP(y[tr][b], IPipe([("s", SMOTE(random_state=SEED)), ("m", clone(sm))]).fit(Xv[tr][a], y[tr][a]).predict_proba(Xv[tr][b])[:, 1]) for a, b in list(sk.split(Xv[tr], y[tr]))[:5]]
    ap_cw = [AP(y[tr][b], oof[b]) for a, b in sk.split(Xv[tr], y[tr])]
    R["models"][m] = dict(params={k: str(v) for k, v in s.best_params_.items()}, cv_ap=[s.best_score_, float(s.cv_results_["std_test_score"][s.best_index_])],
        ap=[AP(yt, p)] + ci(lambda b: AP(yt[b], p[b])), auc=[AUC(yt, p)] + ci(lambda b: AUC(yt[b], p[b])), thr=float(TH[m]), prf=at(yt, p, TH[m]),
        brier_raw=brier_score_loss(yt, p), brier_cal=brier_score_loss(yt, pc), cal_slope=float(slope.coef_[0, 0]), cal_int=float(slope.intercept_[0]), ap_weight=float(np.mean(ap_cw)), ap_smote=float(np.mean(ap_sm)))
    print(Y, m, R["models"][m]["ap"], flush=True)
yt = y[te]
R["diff"] = {f"{a}-{b}": [AP(yt, P[a]) - AP(yt, P[b])] + ci(lambda i: AP(yt[i], P[a][i]) - AP(yt[i], P[b][i])) for a, b in [("RF", "LR"), ("XGB", "LR"), ("XGB", "RF")]}
R["brier_ref"] = float(((yt - y[tr].mean()) ** 2).mean())
# sensitivity: whole enumeration areas held out; sample weights in training
gk = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
R["cluster_cv"] = {m: AP(y, cross_val_predict(clone(best[m]), Xv, y, cv=gk, groups=d.psu, method="predict_proba", n_jobs=NJ)[:, 1]) for m in G}
R["ind_cv"] = {m: AP(y, cross_val_predict(clone(best[m]), Xv, y, cv=sk, method="predict_proba", n_jobs=NJ)[:, 1]) for m in G}
R["weighted"] = {m: [AP(yt, clone(best[m]).fit(Xv[tr], y[tr], sample_weight=d.w_trim.values[tr]).predict_proba(Xv[te])[:, 1])] for m in G}
# permutation importance by parent feature (test set, 10 repeats)
names = list(dict.fromkeys(parent)); R["perm"] = {}
for m in G:
    R["perm"][m] = {}
    for f in names:
        ix = np.where(parent == f)[0]; v = []
        for r in range(10):
            Z = Xv[te].copy(); Z[:, ix] = Z[rng.permutation(len(te))][:, ix]; v.append(AP(yt, P[m]) - AP(yt, best[m].predict_proba(Z)[:, 1]))
        R["perm"][m][f] = [float(np.mean(v)), float(np.std(v))]
# SHAP on XGBoost, test set plus all PWDs in it, summed to parent features
sv = shap.TreeExplainer(best["XGB"]).shap_values(Xv[te]); Sg = np.column_stack([sv[:, parent == f].sum(1) for f in names]); isP = d.pwd.values[te] == 1
R["shap_all"] = dict(zip(names, np.abs(Sg).mean(0).tolist())); R["shap_pwd"] = dict(zip(names, np.abs(Sg[isP]).mean(0).tolist()))
R["shap_dir"] = {c: float(sv[Xv[te][:, i] == 1, i].mean()) for i, c in enumerate(X) if parent[i] not in ("A18", "finlit", "netweak", "county") and (Xv[te][:, i] == 1).sum() > 20}
# RQ5: cross-fitted predictions for every adult, so small disability groups are usable
FP = {}; np_rng = np.random.default_rng(7); psu = pd.factorize(d.psu)[0]; K = psu.max() + 1; GR = {"overall": np.ones(len(d), bool)}
for t in ["None", "Sensory", "Physical", "Cognitive/communication", "Multiple"]: GR["type:" + t] = (d["dtype"] == t).values
GR["pwd:PWD"] = (d.pwd == 1).values
for v in ["sex", "res", "ageg"]:
    for k in sorted(d[v].unique()): GR[f"{v}:{k}"] = (d[v] == k).values; GR[f"PWD {v}:{k}"] = ((d[v] == k) & (d.pwd == 1)).values
BM = [np.bincount(np_rng.integers(0, K, K), minlength=K)[psu] for _ in range(500)]
skf = StratifiedKFold(5, shuffle=True, random_state=99); R["fair"] = {}
def fm(yy, h, pc, w):
    tp = (w * h * yy).sum(); return [tp / max((w * yy).sum(), 1e-9), tp / max((w * h).sum(), 1e-9), (w * h * (1 - yy)).sum() / max((w * (1 - yy)).sum(), 1e-9), (w * pc).sum() / w.sum() - (w * yy).sum() / w.sum()]
for m in G:
    raw = cross_val_predict(clone(best[m]), Xv, y, cv=skf, method="predict_proba", n_jobs=NJ)[:, 1]; pc = CAL[m].predict_proba(lg(raw))[:, 1]; h = (raw >= TH[m]).astype(float); FP[m] = raw; R["fair"][m] = {}
    base = np.array([fm(y[GR["type:None"]], h[GR["type:None"]], pc[GR["type:None"]], b[GR["type:None"]])[0] for b in BM])
    for g, k in GR.items():
        e = fm(y[k], h[k], pc[k], np.ones(k.sum())); bs = np.array([fm(y[k], h[k], pc[k], b[k]) for b in BM]); q = np.percentile(bs, [2.5, 97.5], axis=0)
        gap = np.percentile(bs[:, 0] - base, [2.5, 97.5])
        R["fair"][m][g] = dict(n=int(k.sum()), pos=int(y[k].sum()), recall=[e[0], *q[:, 0]], precision=[e[1], *q[:, 1]], fpr=[e[2], *q[:, 2]], calgap=[e[3], *q[:, 3]], recall_gap=[e[0] - R["fair"][m]["type:None"]["recall"][0] if g != "overall" and "type:None" in R["fair"][m] else 0, *gap], ap=AP(y[k], raw[k]) if y[k].sum() else None, auc=AUC(y[k], raw[k]) if 0 < y[k].sum() < k.sum() else None)
# disability-blind variant
keep = parent != "pwd"; b = cross_val_predict(clone(best["XGB"]), Xv[:, keep], y, cv=skf, method="predict_proba", n_jobs=NJ)[:, 1]
R["blind"] = {g: [AP(y[GR[g]], FP["XGB"][GR[g]]), AP(y[GR[g]], b[GR[g]]), float(((FP["XGB"] >= TH["XGB"])[GR[g]] & (y[GR[g]] == 1)).sum() / y[GR[g]].sum()), float(((b >= TH["XGB"])[GR[g]] & (y[GR[g]] == 1)).sum() / y[GR[g]].sum())] for g in ["overall", "pwd:PWD"]}
np.savez(f"results/ml_{Y}.npz", y=yt, **{"p_" + m: P[m] for m in P}, **{"c_" + m: CAL[m].predict_proba(lg(P[m]))[:, 1] for m in P}, shap=Sg, names=np.array(names), age=d.A18.values[te])
json.dump(R, open(f"results/ml_{Y}.json", "w"), indent=1, default=float); print(Y, "done")
