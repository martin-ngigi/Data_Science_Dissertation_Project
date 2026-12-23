"""Applies the XGBoost models from the dissertation to survey-style answers."""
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


def comparisons(a):
    """Similar people who differ in one answer. They show how the model behaves, not what would happen to this person."""
    out = {}
    if disability_type(a["functioning"]) != "None":
        out["Has no disability"] = {"functioning": dict.fromkeys(DOMAINS, 1)}
    if a["education"] in ("None", "Primary"):
        out["Finished secondary school"] = {"education": "Secondary"}
    if a["financial_literacy"] < 3:
        out["Answers all three financial questions correctly"] = {"financial_literacy": 3}
    if not a["has_id_card"]:
        out["Has an ID card"] = {"has_id_card": True}
    if a["distance_to_service_point"] != "<1km":
        out["Lives within 1 km of a financial service"] = {"distance_to_service_point": "<1km"}
    return [(label, {**a, **change}) for label, change in out.items()]


def fit_margins(table, digital, financial, rounds=50):
    """Scales the four profile shares (neither, digital, financial, both) to agree with the two single-outcome risks."""
    t = np.clip(np.asarray(table, float), 1e-9, None).reshape(2, 2)  # rows: financial no/yes, columns: digital no/yes
    for _ in range(rounds):
        t = t * np.array([1 - digital, digital]) / t.sum(axis=0)
        t = t * np.array([[1 - financial], [financial]]) / t.sum(axis=1, keepdims=True)
    return t.reshape(-1)


def calibrate(raw, info):
    clipped = np.clip(raw.astype(float), 1e-6, 1 - 1e-6)
    return 1 / (1 + np.exp(-(info["cal_intercept"] + info["cal_coef"] * np.log(clipped / (1 - clipped)))))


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
        self.joint = xgb.Booster()
        self.joint.load_model(folder / "joint.json")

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
        similar = [(i, label, other) for i, a in enumerate(people) for label, other in comparisons(a)]
        other_data = xgb.DMatrix(np.vstack([self.row(other)[0] for _, _, other in similar])) if similar else None
        for answer in answers:
            answer["similar_people"] = []
        for i, label, _ in similar:
            answers[i]["similar_people"].append({"difference": label})
        for name, booster in self.models.items():
            info = self.meta["outcomes"][results.OUTCOMES[name]]
            raw = booster.predict(data)
            calibrated = calibrate(raw, info)
            if similar:
                risks = iter(calibrate(booster.predict(other_data), info))
                for answer in answers:
                    for person in answer["similar_people"]:
                        person[name] = round(float(next(risks)), 4)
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
        for answer, table in zip(answers, self.joint.predict(data)):
            shares = fit_margins(table, *(answer["outcomes"][k]["risk_of_exclusion"] for k in ("digital", "financial")))
            answer["profile"] = [{"code": code, "label": results.PROFILES[code], "probability": round(float(p), 4)} for code, p in zip(self.meta["profiles"], shares)]
        return answers


@lru_cache
def get_predictor():
    return Predictor(settings.ARTIFACTS_DIR)
