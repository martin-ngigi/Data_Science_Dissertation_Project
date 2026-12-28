"""The fairness repair, the decomposition and the model card must agree with the results they build on."""
from django.test import SimpleTestCase
from rest_framework.test import APIClient


class ExtensionTests(SimpleTestCase):
    def get(self, path):
        response = APIClient().get(f"/api/{path}")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def policies(self, outcome):
        return {p["code"]: {g["group"]: g for g in p["groups"]} for p in self.get(f"mitigation/?outcome={outcome}")["policies"]}

    def test_one_cutoff_gives_the_reported_fairness_results(self):
        for outcome in ("digital", "financial"):
            reported = {g["label"]: g for g in self.get(f"fairness/?outcome={outcome}")["groups"] if g["family"] == "disability"}
            single = self.policies(outcome)["single"]
            for label in ("Physical", "Sensory", "No disability"):
                self.assertAlmostEqual(single[label]["recall"]["estimate"], reported[label]["recall"]["estimate"], places=2)
                self.assertEqual(single[label]["excluded"], reported[label]["excluded"])

    def test_cutoff_by_type_never_finds_fewer_people(self):
        for outcome in ("digital", "financial"):
            p = self.policies(outcome)
            for label, group in p["single"].items():
                self.assertGreaterEqual(p["by_type"][label]["recall"]["estimate"], group["recall"]["estimate"])
        physical = [self.policies("financial")[k]["Physical"] for k in ("single", "by_type")]
        self.assertGreater(physical[1]["false_positive_rate"]["estimate"], physical[0]["false_positive_rate"]["estimate"])

    def test_lower_cutoffs_flag_more_people(self):
        data = self.get("thresholds/?outcome=financial")
        for group in data["groups"]:
            for column in ("recall", "false_positive_rate", "flagged"):
                self.assertEqual(len(group[column]), len(data["cutoffs"]))
                self.assertEqual(group[column], sorted(group[column], reverse=True))

    def test_parts_add_up_to_the_gap(self):
        for outcome in ("digital", "financial"):
            for weight in ("unweighted", "trimmed", "full"):
                data = self.get(f"decomposition/?outcome={outcome}&weight={weight}")
                self.assertAlmostEqual(sum(p["points"]["estimate"] for p in data["parts"]), data["gap"]["estimate"], delta=0.35)
        self.assertEqual(self.get("decomposition/")["gap"]["estimate"], 29.8)

    def test_model_card_states_uses_and_limits(self):
        card = self.get("model-card/")
        for part in ("made_for", "not_for", "data", "limits", "safeguards"):
            self.assertTrue(card[part])
        financial = {g["group"]: g for g in card["performance"][1]["groups"]}
        self.assertEqual(round(financial["Physical"]["recall"], 2), 0.21)
