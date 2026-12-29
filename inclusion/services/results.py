"""Read-only access to the published results (research/results/*.json)."""
import json
from functools import lru_cache
from pathlib import Path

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

AGE_LABELS = {"18-25": "18–25", "26-35": "26–35", "36-45": "36–45", "46-55": "46–55", "Over 55": "Over 55"}
BREAKDOWNS = {"age": ("ageg", AGE_LABELS),
              "education": ("educ", {k: k for k in ("None", "Primary", "Secondary", "Tertiary")}),
              "wealth": ("wealth", {"Q1": "Poorest", "Q2": "Second", "Q3": "Middle", "Q4": "Fourth", "Q5": "Richest"})}

COUNTY_MEASURES = {
    "dig_excl": ("Digital exclusion", "Adults with none or only one of seven digital indicators."),
    "fin_excl": ("Financial exclusion", "Adults who use neither formal nor informal financial services."),
    "d_net": ("Internet use", "Adults who use the internet."),
    "d_smart": ("Smartphone ownership", "Adults who own a smartphone."),
    "m_money": ("Mobile money", "Adults who use mobile money."),
    "f_bank": ("Bank use", "Adults who use a bank, not counting mobile banking."),
    "pwd": ("Persons with disabilities", "Adults who report a lot of difficulty, or cannot do at all, in at least one of six activities."),
}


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


def people(share, n):
    """How many of the n people interviewed an unweighted share stands for."""
    return {"people": round(share * n), "n": n}


def level(code, group, weight):
    """Share of one group in percent, with the number of people interviewed behind it."""
    s = stats()
    n = s["n"]["pwd"] if group == "pwd" else s["n"]["all"] - s["n"]["pwd"]
    return {**estimate(s["levels"][code][weight][group], 100, 1), **people(s["levels"][code]["w_unw"][group][0], n)}


def summary():
    s = stats()
    w = WEIGHTS["trimmed"]
    return {
        "survey": "2024 FinAccess Household Survey, adults aged 18 and over",
        "sample": {"adults": s["n"]["all"], "persons_with_disabilities": s["n"]["pwd"], "enumeration_areas": s["n"]["psu"]},
        "digitally_excluded_percent": {k: level("dig_excl", g, w)
                                       for k, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))},
        "financially_excluded_percent": {k: level("fin_excl", g, w)
                                         for k, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))},
        "adjusted_odds_ratios": {k: estimate(s["logit"][o][w]["pwd"]) for k, o in OUTCOMES.items()},
        "weighting": "trimmed",
    }


def indicators(group, weight):
    w = WEIGHTS[weight]
    groups = [group] if group else list(INDICATORS)
    return [{"code": c, "label": label, "group": g,
             "persons_with_disabilities": level(c, "pwd", w),
             "without_disabilities": level(c, "non", w)}
            for g in groups for c, label in INDICATORS[g].items()]


def disability_types(weight):
    w = WEIGHTS[weight]
    share = lambda v, o: {**estimate(v[o][w], 100, 1), **people(v[o]["w_unw"][0], v["n"])}
    return [{"type": TYPES[t], "n": v["n"], "digitally_excluded_percent": share(v, "dig_excl"),
             "financially_excluded_percent": share(v, "fin_excl"),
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
    curve = load("chart_data")["pr_curve"]
    excluded = round(r["prev"] * r["n_test"])

    def tested(precision, recall):
        """People in the test set who are excluded, who are flagged, and who are both."""
        found = round(recall * excluded)
        return {"excluded": excluded, "flagged": round(found / precision), "found": found}

    return {"outcome": outcome, "n_train": r["n_train"], "n_test": r["n_test"], "prevalence": round(r["prev"], 4),
            "models": {name: {"pr_auc": estimate(r["models"][m]["ap"]), "roc_auc": estimate(r["models"][m]["auc"]),
                              "precision": round(r["models"][m]["prf"][0], 3), "recall": round(r["models"][m]["prf"][1], 3),
                              "f1": round(r["models"][m]["prf"][2], 3), "brier": round(r["models"][m]["brier_cal"], 4),
                              "people": tested(*r["models"][m]["prf"][:2]),
                              "curve": [{"recall": a, "precision": b} for a, b in zip(curve["recall"], curve[OUTCOMES[outcome]][m])]}
                       for name, m in MODELS.items()}}


APPROACHES = {
    "everyone": ("Everyone", "XGBoost trained on all adults, as used in this dashboard."),
    "others_only": ("Others only", "XGBoost trained only on people without disabilities."),
    "everyone_balanced": ("Balanced", "XGBoost trained on all adults, with both groups given equal weight."),
    "pwd_only_lr": ("Logistic regression", "Logistic regression trained only on persons with disabilities."),
    "pwd_only_xgb": ("XGBoost", "XGBoost trained only on persons with disabilities."),
    "pwd_only_rf": ("Random Forest", "Random Forest trained only on persons with disabilities."),
}
PROFILES = {"digital_only": "Digitally excluded only", "both": "Excluded from both", "financial_only": "Financially excluded only", "neither": "Excluded from neither"}
# names given by the author to the five classes, ordered from fewest to most services
CLASSES = [("Largely unconnected", "Few own a phone and almost none use mobile money."),
           ("Phone and mobile money", "A basic phone and mobile money, but little else."),
           ("SACCO members", "A basic phone, mobile money, a SACCO and formal credit."),
           ("Online, few formal products", "Smartphones and the internet, but rarely a bank or savings."),
           ("Widely included", "Most digital services and several formal products.")]


def disability_models(outcome):
    """Tested on persons with disabilities only: training approaches for one outcome, and the joint model of both outcomes."""
    data = load("pwd_models")
    a, j = data["approaches"][OUTCOMES[outcome]], data["joint"]["pwd"]
    return {"outcome": outcome, "population": "persons with disabilities", "n": a["n"], "excluded": a["excluded"], "prevalence": round(a["prevalence"], 4),
            "approaches": [{"code": k, "label": label, "description": text, "pr_auc": estimate(a["approaches"][k]["ap"], digits=4), "difference_from_everyone": estimate(a["approaches"][k]["ap_diff"]),
                            "roc_auc": round(a["approaches"][k]["auc"], 3), "found_when_flagging_as_many_as_are_excluded": round(a["approaches"][k]["top_n"], 3)}
                           for k, (label, text) in APPROACHES.items()],
            "joint_model": {"accuracy": round(j["models"]["joint_raked"]["accuracy"], 4), "accuracy_of_group_average": round(j["models"]["group_average"]["accuracy"], 4),
                            "log_loss": {k: round(v["log_loss"], 3) for k, v in j["models"].items()},
                            "profiles": [{"code": p, "label": label, "n": j["n"][p], "observed_percent": round(100 * j["observed"][p], 2),
                                          "predicted_percent": round(100 * j["predicted"][p], 2), "predicted_people": round(j["predicted"][p] * a["n"]), "roc_auc": round(j["auc"][p], 2)} for p, label in PROFILES.items()]}}


def service_groups():
    """Latent classes of persons with disabilities, by the services they use."""
    c = load("pwd_models")["classes"]
    label = {k: v for g in ("digital", "digital_finance", "financial") for k, v in INDICATORS[g].items()}
    whole = lambda v: round(100 * v, 2)
    return {"population": "persons with disabilities", "method": "latent class analysis", "stability": round(c["stability_ari"][0], 2),
            "groups": [{"name": name, "description": text, "n": g["n"], "share_percent": whole(g["share"]), "average_age": round(g["about"]["age_mean"]),
                        "about_percent": {k: whole(g["about"][k]) for k in ("female", "rural", "no_schooling", "tertiary", "poorest", "dig_excl", "fin_excl")},
                        "services": [{"code": k, "label": label[k], "percent": whole(v)} for k, v in g["items"].items()]}
                       for (name, text), g in zip(CLASSES, c["groups"], strict=True)]}


def importance(outcome):
    r = ml(outcome)
    rows = [{"factor": label, "mean_abs_shap_all": round(r["shap_all"][k], 4), "mean_abs_shap_pwd": round(r["shap_pwd"][k], 4),
             "permutation_pr_auc_drop": round(r["perm"]["XGB"][k][0], 4)} for k, label in FACTORS.items()]
    return sorted(rows, key=lambda x: -x["mean_abs_shap_all"])


def fairness(outcome, model):
    r = ml(outcome)["fair"][MODELS[model]]
    return [{"group": g, **dict(zip(("family", "label", "pwd_only"), group_label(g))), "n": v["n"], "excluded": v["pos"],
             "recall": {**estimate(v["recall"]), **people(v["recall"][0], v["pos"])}, "precision": estimate(v["precision"]),
             "false_positive_rate": {**estimate(v["fpr"]), **people(v["fpr"][0], v["n"] - v["pos"])}, "small_group": v["pos"] < 30} for g, v in r.items()]


def group_label(code):
    """'PWD ageg:18-25' -> (family, readable label, limited to persons with disabilities)."""
    pwd_only = code.startswith("PWD ")
    if code == "overall":
        return "all", "All adults", False
    family, value = code.removeprefix("PWD ").split(":")
    if family == "pwd":
        return "disability", "All persons with disabilities", True
    family, labels = {"type": ("disability", TYPES), "sex": ("gender", {"Female": "Women", "Male": "Men"}), "res": ("residence", {}),
                      "ageg": ("age", AGE_LABELS)}[family]
    return family, labels.get(value, value), pwd_only or (family == "disability" and value != "None")


def breakdown(outcome, by):
    key, labels = BREAKDOWNS[by]
    data = load("chart_data")[key][OUTCOMES[outcome]]
    return [{"category": label, **{name: percent(data[g][k])
                                   for name, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))}}
            for k, label in labels.items()]


def percent(values):
    """Estimate in percent, and the people interviewed: how many in the group (n) and how many of them it counts (people).
    Normal-approximation limits are kept within 0 to 100; a share of exactly 0 has no usable interval."""
    counts = {"people": values[4], "n": values[3]}
    if values[0] == 0:
        return {"estimate": 0.0, **counts}
    return {**{k: min(100.0, max(0.0, v)) for k, v in estimate(values, 100, 1).items()}, **counts}


def counties(outcome):
    data, code, names = load("chart_data"), OUTCOMES[outcome], county_names()
    rows = [{"code": int(c), "county": names[c], **percent(v[code])} for c, v in data["county"].items()]
    return {"national": percent(data["national"][code]), "counties": sorted(rows, key=lambda x: -x["estimate"])}


def county_measures():
    data, names = load("chart_data"), county_names()
    return {"measures": [{"code": c, "label": label, "description": text} for c, (label, text) in COUNTY_MEASURES.items()],
            "national": {m: percent(data["national"][m]) for m in COUNTY_MEASURES},
            "counties": [{"code": int(c), "county": names[c], "n": v["dig_excl"][3], "values": {m: percent(v[m]) for m in COUNTY_MEASURES}}
                         for c, v in data["county"].items()]}


@lru_cache
def county_map():
    with open(Path(__file__).resolve().parent.parent / "data" / "kenya_counties.json", encoding="utf-8") as fh:
        data = json.load(fh)
    return {**data, "shapes": [{**s, "county": county_names()[str(s["code"])]} for s in data["shapes"]]}


def distribution(outcome):
    index = "dii" if outcome == "digital" else "fii"
    shares, counts = load("chart_data")["distribution"][index], load("chart_data")["distribution_people"][index]
    return [{"score": i, **{name: {"estimate": round(shares[g][i] * 100, 1), "people": counts[g][i], "n": sum(counts[g])}
                            for name, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))}}
            for i in range(len(shares["pwd"]))]


COMPOSITIONS = {
    "disability": ("Adults with and without a disability", {"pwd": "With a disability", "non": "Without a disability"}),
    "types": ("Type of disability", {k: v for k, v in TYPES.items() if k != "None"}),
    "overlap": ("Digital and financial exclusion together", {"digital": "Digitally excluded only", "both": "Excluded from both",
                                                             "financial": "Financially excluded only", "neither": "Excluded from neither"}),
    "digital_level": ("Level of digital inclusion", {"low": "Low (score 0–1)", "middle": "Middle (score 2–4)", "high": "High (score 5–7)"}),
    "access": ("Type of financial service used", {"none": "None", "informal": "Informal only", "formal": "Formal"}),
    "education": ("Education completed", {k: k for k in ("None", "Primary", "Secondary", "Tertiary")}),
}
GROUPS = {"all": "All adults", "pwd": "Persons with disabilities", "non": "Without disabilities"}


def compositions():
    """Shares that add up to 100% within each group."""
    data = load("chart_data")["composition"]
    return {key: {"label": label, "categories": [{"code": c, "label": text} for c, text in categories.items()],
                  "groups": [{"code": g, "label": GROUPS.get(g) or TYPES[g], "n": next(iter(v.values()))[3],
                              "shares": {c: percent(v[c]) for c in categories}} for g, v in data[key].items()]}
            for key, (label, categories) in COMPOSITIONS.items()}


def prevalence():
    return [{"age": AGE_LABELS[a], **percent(v)} for a, v in load("chart_data")["prevalence_by_age"].items()]


def services_by_type():
    data = load("chart_data")["indicator_by_type"]
    return [{"code": c, "label": label, "group": g, "values": {TYPES[t]: percent(data[c][t]) for t in TYPES}}
            for g in ("digital", "digital_finance", "financial") for c, label in INDICATORS[g].items()]


def cash_transfers(weight):
    t = load("transfers")[WEIGHTS[weight]]
    share = {k: round(t[c] * 100, 1) for k, c in (("persons_with_disabilities", "ct_pwd"), ("without_disabilities", "ct_non"))}
    bank = {k: round(t[c] * 100, 1) for k, c in (("no_transfer", "bank_ct0_pwd"), ("receives_transfer", "bank_ct1_pwd"))}
    counts, u, n = load("transfers"), load("transfers")["w_unw"], stats()["n"]
    receives, pwd = counts["n_ct_pwd"], n["pwd"]
    return {"weighting": weight, "receives_transfer_percent": share, "bank_use_percent_among_persons_with_disabilities": bank,
            "people": {"receives_transfer": {"persons_with_disabilities": {"people": receives, "n": pwd},
                                             "without_disabilities": {"people": counts["n_ct"] - receives, "n": n["all"] - pwd}},
                       "bank_use_among_persons_with_disabilities": {"no_transfer": people(u["bank_ct0_pwd"], pwd - receives),
                                                                    "receives_transfer": people(u["bank_ct1_pwd"], receives)}}}


@lru_cache
def county_names():
    with open(settings.ARTIFACTS_DIR / "metadata.json", encoding="utf-8") as fh:
        return json.load(fh)["counties"]


def index_link():
    data = load("chart_data")["dose"]
    return [{"digital_index": int(k), **{name: {**estimate(data[g][k]), "n": data[g][k][3]}
                                         for name, g in (("persons_with_disabilities", "pwd"), ("without_disabilities", "non"))}}
            for k in data["pwd"]]


POLICIES = {
    "single": ("One cut-off", "The same cut-off for everyone, as used in this dashboard."),
    "by_type": ("Cut-off by type", "A lower cut-off for each type of disability that the single cut-off serves worse. It is chosen on some people and tested on others."),
    "single_lower": ("One lower cut-off", "The same cut-off for everyone, low enough to serve every type of disability."),
}
POLICY_GROUPS = {**TYPES, "PWD": "All persons with disabilities", "All": "All adults"}


def mitigation(outcome):
    """Three ways to set the cut-off of the XGBoost model, and what each does for every group."""
    data = load("extensions")[OUTCOMES[outcome]]
    counts = {**data["table"]["n"]}
    counts["PWD"] = [sum(v[i] for t, v in data["table"]["n"].items() if t != "None") for i in (0, 1)]
    counts["All"] = [sum(v[i] for v in data["table"]["n"].values()) for i in (0, 1)]
    return [{"code": p, "label": label, "description": text,
             "groups": [{"group": POLICY_GROUPS[g], "n": counts[g][0], "excluded": counts[g][1], "recall": {**estimate(v["recall"]), **people(v["recall"][0], counts[g][1])}, "precision": estimate(v["precision"]),
                         "false_positive_rate": estimate(v["fpr"]), "flagged": estimate(v["flagged"])} for g, v in data["mitigation"]["policies"][p].items()]}
            for p, (label, text) in POLICIES.items()]


def thresholds(outcome):
    data = load("extensions")[OUTCOMES[outcome]]["table"]
    columns = ("recall", "precision", "false_positive_rate", "flagged")
    return {"model_cutoff": round(100 * data["model_cutoff"]), "cutoffs": [round(100 * c) for c in data["cutoffs"]],
            "groups": [{"type": TYPES[t], "n": data["n"][t][0], "excluded": data["n"][t][1], **{c: [row[i] for row in rows] for i, c in enumerate(columns)},
                        "found": [p[0] for p in data["people"][t]], "false_alarms": [p[1] for p in data["people"][t]]} for t, rows in data["groups"].items()]}


def decomposition(outcome, weight):
    """The gap in exclusion between the groups, in percentage points, split into parts."""
    parts = dict(load("extensions")["decomposition"][OUTCOMES[outcome]][WEIGHTS[weight]])
    return {"gap": estimate(parts.pop("gap"), 100, 1), "parts": [{"factor": k, "points": estimate(v, 100, 1)} for k, v in parts.items()]}


def charts():
    return sorted(p.stem for p in settings.RESULTS_DIR.glob("fig_*.png"))
