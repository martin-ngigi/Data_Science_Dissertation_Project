"""Model card for the two XGBoost models, following Mitchell et al. (2019). The figures come from the saved results."""
from . import results


def model_card():
    card = {
        "name": "Digital and financial exclusion models",
        "type": "Two XGBoost classifiers, one for each kind of exclusion, with recalibrated risks",
        "made_for": ["Research on which adults in Kenya are likely to be digitally or financially excluded.",
                     "Checking whether such models work equally well for different types of disability.",
                     "Teaching and discussion about fairness in machine learning."],
        "not_for": ["Deciding whether a person gets a loan, an account, insurance or a benefit.",
                    "Setting the price or limit of any service.",
                    "Finding out whether someone has a disability.",
                    "Use in other countries, or with children under 18."],
        "data": ["2024 FinAccess Household Survey: 19,706 adults, of whom 1,209 have a disability.",
                 "Disability follows the Washington Group questions: a lot of difficulty, or cannot do at all, in at least one of six activities.",
                 "Four fifths of the people were used for training and one fifth for testing. Fairness was tested on predictions for people not used in training.",
                 "Answers used: disability, age, gender, education, wealth, marital status, livelihood, area, county, ID card, distance to a service, financial knowledge and network quality."],
        "limits": ["The financial model misses many excluded people, above all those with physical disabilities.",
                   "The digital model raises many false alarms among persons with disabilities.",
                   "Some groups are small, so their results are uncertain.",
                   "The models show patterns and not causes. They were tested only on people from the same survey."],
        "safeguards": ["Answers sent to the Estimate page are not stored.",
                       "Every estimate shows its main reasons and how well the model works for that type of disability.",
                       "Results should be checked again for each type of disability before any other use."],
        "performance": [],
    }
    for outcome in results.OUTCOMES:
        test = results.model_performance(outcome)["models"]["xgboost"]
        groups = {g["label"]: g for g in results.fairness(outcome, "xgboost") if g["family"] in ("all", "disability")}
        card["performance"].append({"outcome": outcome, "pr_auc": test["pr_auc"]["estimate"], "roc_auc": test["roc_auc"]["estimate"], "precision": test["precision"], "recall": test["recall"],
                                    "groups": [{"group": k, "excluded": g["excluded"], "recall": g["recall"]["estimate"], "false_positive_rate": g["false_positive_rate"]["estimate"]} for k, g in groups.items()]})
    return card
