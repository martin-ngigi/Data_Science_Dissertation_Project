"""Step 7: refit and export the XGBoost models reported in the dissertation, for use by the API: one for each outcome and the joint model.

Usage: python train_models.py [output_dir]
The refitted models must reproduce the test-set PR-AUC saved by ml.py, otherwise nothing is exported.
"""
import ast, json, pathlib, sys, warnings
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from xgboost import XGBClassifier

from counties import NAMES
from pwd_models import PROFILES, joint_model

warnings.filterwarnings("ignore", category=FutureWarning)
SEED = 42
CAT = ["dtype", "sex", "educ", "wealth", "marital", "liveli", "res", "county", "dist"]
NUM = ["A18", "id", "finlit", "netweak", "pwd"]


def clean(name):
    """Column names as used in ml.py (XGBoost does not accept < > [ in names)."""
    return name.replace("<", "lt ").replace(">", "gt ").replace("[", "(")


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)


def main(out="artifacts"):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    d = pd.read_pickle("results/data.pkl")
    X = pd.concat([d[NUM].astype(float), pd.get_dummies(d[CAT].astype(str), prefix_sep="=").astype(float)], axis=1)
    age_mean, age_sd = float(X.A18.mean()), float(X.A18.std())
    X["A18"] = (X.A18 - age_mean) / age_sd
    X.columns = [clean(c) for c in X]
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    meta = {"features": list(X), "age_mean": age_mean, "age_sd": age_sd, "outcomes": {}}

    for y_name in ("dig_excl", "fin_excl"):
        saved = json.load(open(f"results/ml_{y_name}.json"))["models"]["XGB"]
        y = d[y_name].values
        tr, te = train_test_split(np.arange(len(d)), test_size=.2, stratify=d[y_name].astype(str) + d.pwd.astype(str), random_state=SEED)
        make = lambda: XGBClassifier(n_estimators=300, scale_pos_weight=(y[tr] == 0).sum() / y[tr].sum(), tree_method="hist", eval_metric="logloss",
                                     random_state=SEED, n_jobs=1, **{k: ast.literal_eval(v) for k, v in saved["params"].items()})
        model = make().fit(X.values[tr], y[tr])
        score = average_precision_score(y[te], model.predict_proba(X.values[te])[:, 1])
        if abs(score - saved["ap"][0]) > 1e-6:
            raise SystemExit(f"{y_name}: refit PR-AUC {score:.6f} differs from reported {saved['ap'][0]:.6f}; nothing exported")
        oof = cross_val_predict(make(), X.values[tr], y[tr], cv=folds, method="predict_proba", n_jobs=5)[:, 1]
        cal = LogisticRegression(C=1e6).fit(logit(oof), y[tr])
        model.get_booster().save_model(out / f"{y_name}.json")
        meta["outcomes"][y_name] = {"threshold": saved["thr"], "cal_coef": float(cal.coef_[0, 0]), "cal_intercept": float(cal.intercept_[0]),
                                    "test_pr_auc": score, "prevalence": float(y.mean())}
        print(y_name, "PR-AUC reproduced:", round(score, 6))

    # joint model of the four profiles, fitted on the training part used for digital exclusion
    y = d.dig_excl.values + 2 * d.fin_excl.values
    tr, _ = train_test_split(np.arange(len(d)), test_size=.2, stratify=d.dig_excl.astype(str) + d.pwd.astype(str), random_state=SEED)
    joint_model().fit(X.values[tr], y[tr]).get_booster().save_model(out / "joint.json")
    meta["profiles"] = PROFILES
    meta["counties"] = {str(c): NAMES[str(c)] for c in sorted(d.county.unique())}
    meta["county_weak_network"] = {str(k): float(v) for k, v in d.groupby("county").netweak.mean().items()}
    meta["financial_literacy_range"] = [int(d.finlit.min()), int(d.finlit.max())]
    json.dump(meta, open(out / "metadata.json", "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:2])
