"""Applies the two XGBoost models from the dissertation to survey-style answers."""
import json
from functools import lru_cache

import numpy as np
import xgboost as xgb
from django.conf import settings

from . import results

NOTICE = ("Research output only. Do not use this estimate to refuse, limit or price a service for any person. "
          "It reflects associations in the 2024 FinAccess survey, not causes.")
DOMAINS = {"seeing": "Sensory", "hearing": "Sensory", "walking": "Physical", "self_care": "Physical",
           "remembering": "Cognitive/communication", "communicating": "Cognitive/communication"}


def disability_type(functioning):
    """Washington Group rule: 'a lot of difficulty' (3) or 'cannot do at all' (4) in at least one domain."""
    severe = [DOMAINS[k] for k, v in functioning.items() if v >= 3]
    return "None" if not severe else severe[0] if len(severe) == 1 else "Multiple"


def column(name):
    return name.replace("<", "lt ").replace(">", "gt ").replace("[", "(")


class Predictor:
    def __init__(self, folder):
        with open(folder / "metadata.json", encoding="utf-8") as fh:
            self.meta = json.load(fh)
        self.position = {f: i for i, f in enumerate(self.meta["features"])}
        self.parent = [f.split("=")[0].replace("dtype", "pwd") for f in self.meta["features"]]
        self.models = {}
        for name, code in results.OUTCOMES.items():
            booster = xgb.Booster()
            booster.load_model(folder / f"{code}.json")
            self.models[name] = booster

    def row(self, a):
        kind = disability_type(a["functioning"])
        county = str(a["county"])
        weak = a.get("area_weak_network_share")
        x = np.zeros(len(self.position))
        numeric = {"A18": (a["age"] - self.meta["age_mean"]) / self.meta["age_sd"], "id": float(a["has_id_card"]),
                   "finlit": a["financial_literacy"], "netweak": self.meta["county_weak_network"][county] if weak is None else weak,
                   "pwd": float(kind != "None")}
        for name, value in numeric.items():
            x[self.position[name]] = value
        categories = {"dtype": kind, "sex": a["gender"], "educ": a["education"], "wealth": a["wealth_quintile"], "marital": a["marital_status"],
                      "liveli": a["livelihood"], "res": a["residence"], "county": county, "dist": a["distance_to_service_point"]}
        for name, value in categories.items():
            x[self.position[column(f"{name}={value}")]] = 1.0
        return x, kind

    def predict(self, people):
        rows, kinds = zip(*(self.row(a) for a in people))
        data = xgb.DMatrix(np.vstack(rows))
        answers = [{"disability_type": results.TYPES[k], "outcomes": {}, "notice": NOTICE} for k in kinds]
        for name, booster in self.models.items():
            info = self.meta["outcomes"][results.OUTCOMES[name]]
            raw = booster.predict(data)
            clipped = np.clip(raw.astype(float), 1e-6, 1 - 1e-6)
            calibrated = 1 / (1 + np.exp(-(info["cal_intercept"] + info["cal_coef"] * np.log(clipped / (1 - clipped)))))
            contributions = booster.predict(data, pred_contribs=True)[:, :-1]
            fairness = results.ml(name)["fair"]["XGB"]
            for i, kind in enumerate(kinds):
                totals = {}
                for parent, value in zip(self.parent, contributions[i]):
                    totals[parent] = totals.get(parent, 0.0) + float(value)
                top = sorted(totals.items(), key=lambda t: -abs(t[1]))[:5]
                group = fairness[f"type:{kind}"]
                answers[i]["outcomes"][name] = {
                    "risk_of_exclusion": round(float(calibrated[i]), 4),
                    "average_risk_in_survey": round(info["prevalence"], 4),
                    "flagged": bool(raw[i] >= info["threshold"]),
                    "main_factors": [{"factor": results.FACTORS[k], "direction": "raises risk" if v > 0 else "lowers risk",
                                      "shap_log_odds": round(v, 3)} for k, v in top],
                    "reliability_for_this_group": {"recall": results.estimate(group["recall"]), "excluded_people_in_evaluation": group["pos"]},
                }
        return answers


@lru_cache
def get_predictor():
    return Predictor(settings.ARTIFACTS_DIR)
