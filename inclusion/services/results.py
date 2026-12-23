"""Read-only access to the published results (research/results/*.json)."""
import json
from functools import lru_cache

from django.conf import settings

WEIGHTS = {"unweighted": "w_unw", "trimmed": "w_trim", "full": "w_full"}
OUTCOMES = {"digital": "dig_excl", "financial": "fin_excl"}
MODELS = {"logistic_regression": "LR", "random_forest": "RF", "xgboost": "XGB"}
INDICATORS = {
    "digital": {"d_phone": "Owns a mobile phone", "d_smart": "Owns a smartphone", "d_net": "Uses the internet",
                "d_weekly": "Uses the internet at least weekly", "d_apps": "Can use apps to access services",
                "d_trans": "Can carry out online transactions", "d_egov": "Uses online government services"},
    "digital_finance": {"m_money": "Mobile money", "m_credit": "Digital credit", "m_bank": "Mobile banking"},
    "financial": {"f_bank": "Uses a bank", "f_save": "Formal savings", "f_credit": "Formal, non-digital credit",
                  "f_insure": "Insurance", "f_pension": "Pension", "f_sacco": "SACCO or microfinance"},
    "summary": {"dig_excl": "Digitally excluded", "fin_excl": "Financially excluded"},
}
FACTORS = {"educ": "Education", "wealth": "Wealth", "A18": "Age", "county": "County", "sex": "Gender", "liveli": "Livelihood",
           "finlit": "Financial literacy", "id": "ID card", "marital": "Marital status", "dist": "Distance to service point",
           "res": "Residence", "netweak": "Weak network in area", "pwd": "Disability"}
TYPES = {"None": "No disability", "Sensory": "Sensory", "Physical": "Physical",
         "Cognitive/communication": "Cognitive or communication", "Multiple": "Multiple"}


@lru_cache
def load(name):
    with open(settings.RESULTS_DIR / f"{name}.json", encoding="utf-8") as fh:
        return json.load(fh)


def stats():
    return load("stats")


def ml(outcome):
    return load(f"ml_{OUTCOMES[outcome]}")


def estimate(values, scale=1, digits=3):
    """[estimate, low, high, ...] -> labelled dictionary."""
    return dict(zip(("estimate", "ci_low", "ci_high"), (round(v * scale, digits) for v in values[:3])))


def summary():
    s = stats()
    w = WEIGHTS["trimmed"]
    return {
        "survey": "2024 FinAccess Household Survey, adults aged 18 and over",
        "sample": {"adults": s["n"]["all"], "persons_with_disabilities": s["n"]["pwd"], "enumeration_areas": s["n"]["psu"]},
        "digitally_excluded_percent": {k: estimate(s["levels"]["dig_excl"][w][g], 100, 1)
                                       for k, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))},
        "financially_excluded_percent": {k: estimate(s["levels"]["fin_excl"][w][g], 100, 1)
                                         for k, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))},
        "adjusted_odds_ratios": {k: estimate(s["logit"][o][w]["pwd"]) for k, o in OUTCOMES.items()},
        "weighting": "trimmed",
    }


def indicators(group, weight):
    s, w = stats()["levels"], WEIGHTS[weight]
    groups = [group] if group else list(INDICATORS)
    return [{"code": c, "label": label, "group": g,
             "persons_with_disabilities": estimate(s[c][w]["pwd"], 100, 1),
             "without_disabilities": estimate(s[c][w]["non"], 100, 1)}
            for g in groups for c, label in INDICATORS[g].items()]


def disability_types(weight):
    w = WEIGHTS[weight]
    return [{"type": TYPES[t], "n": v["n"], "digitally_excluded_percent": estimate(v["dig_excl"][w], 100, 1),
             "financially_excluded_percent": estimate(v["fin_excl"][w], 100, 1),
             "digital_index": estimate(v["dii"][w]), "financial_index": estimate(v["fii"][w])}
            for t, v in stats()["bytype"].items()]


def odds_ratios(outcome, weight):
    s, o, w = stats(), OUTCOMES[outcome], WEIGHTS[weight]
    by_type = {TYPES[t]: estimate(v) for t in TYPES for k, v in s["logit_type"][o][w].items() if f"[T.{t}]" in k and t != "None"}
    return {"outcome": outcome, "weighting": weight, "any_disability": estimate(s["logit"][o][w]["pwd"]),
            "by_disability_type": by_type,
            "stages": {"weighting": "full", "unadjusted": estimate(s["logit"][o]["crude"]["pwd"]),
                       "age_adjusted": estimate(s["logit"][o]["age_only"]["pwd"]),
                       "fully_adjusted": estimate(s["logit"][o]["w_full"]["pwd"])}}


def mediation(weight):
    m = stats()["mediation"][f"pwd|{WEIGHTS[weight]}"]
    return {"population": "persons with disabilities", "weighting": weight,
            "note": "Association with the financial index of one more point on the digital index. Not a causal estimate.",
            **{k: estimate(m[k]) for k in ("total", "direct", "indirect")}, "share_mediated": round(m["prop"][0], 3)}


def model_performance(outcome):
    r = ml(outcome)
    return {"outcome": outcome, "n_train": r["n_train"], "n_test": r["n_test"], "prevalence": round(r["prev"], 4),
            "models": {name: {"pr_auc": estimate(r["models"][m]["ap"]), "roc_auc": estimate(r["models"][m]["auc"]),
                              "precision": round(r["models"][m]["prf"][0], 3), "recall": round(r["models"][m]["prf"][1], 3),
                              "f1": round(r["models"][m]["prf"][2], 3), "brier": round(r["models"][m]["brier_cal"], 4)}
                       for name, m in MODELS.items()}}


def importance(outcome):
    r = ml(outcome)
    rows = [{"factor": label, "mean_abs_shap_all": round(r["shap_all"][k], 4), "mean_abs_shap_pwd": round(r["shap_pwd"][k], 4),
             "permutation_pr_auc_drop": round(r["perm"]["XGB"][k][0], 4)} for k, label in FACTORS.items()]
    return sorted(rows, key=lambda x: -x["mean_abs_shap_all"])


def fairness(outcome, model):
    r = ml(outcome)["fair"][MODELS[model]]
    return [{"group": g, "n": v["n"], "excluded": v["pos"], "recall": estimate(v["recall"]), "precision": estimate(v["precision"]),
             "false_positive_rate": estimate(v["fpr"]), "small_group": v["pos"] < 30} for g, v in r.items()]


def charts():
    return sorted(p.stem for p in settings.RESULTS_DIR.glob("fig_*.png"))
