import copy
import json

import numpy as np
from django.conf import settings
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from inclusion import urls
from inclusion.services import results
from inclusion.services.predictor import disability_type, get_predictor

PERSON = {
    "functioning": {"seeing": 1, "hearing": 1, "walking": 3, "remembering": 1, "self_care": 1, "communicating": 1},
    "age": 62, "gender": "Female", "education": "Primary", "wealth_quintile": "Q2", "marital_status": "Widowed",
    "livelihood": "Agriculture", "residence": "Rural", "county": 15, "distance_to_service_point": "3-5km",
    "has_id_card": True, "financial_literacy": 1,
}


class ApiTestCase(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def person(self, **changes):
        return {**copy.deepcopy(PERSON), **changes}


class ResultEndpointTests(ApiTestCase):
    def test_every_read_endpoint_responds(self):
        for name in ("", "health/", "summary/", "indicators/", "disability-types/", "factors/", "mediation/", "models/",
                     "importance/", "fairness/", "charts/", "options/", "schema/", "docs/"):
            with self.subTest(endpoint=name):
                self.assertEqual(self.client.get(f"/api/{name}").status_code, 200)

    def test_summary_matches_dissertation(self):
        data = self.client.get("/api/summary/").json()
        self.assertEqual(data["sample"], {"adults": 19706, "persons_with_disabilities": 1209, "enumeration_areas": 1849})
        self.assertEqual(data["digitally_excluded_percent"]["persons_with_disabilities"]["estimate"], 61.5)
        self.assertEqual(round(data["adjusted_odds_ratios"]["financial"]["estimate"], 2), 1.40)

    def test_filters(self):
        data = self.client.get("/api/indicators/?group=digital&weight=full").json()
        self.assertEqual((data["weighting"], len(data["indicators"])), ("full", 7))
        financial = self.client.get("/api/fairness/?outcome=financial&model=random_forest").json()
        self.assertEqual((financial["outcome"], financial["model"]), ("financial", "random_forest"))

    def test_unknown_filter_is_rejected(self):
        self.assertEqual(self.client.get("/api/factors/?outcome=other").status_code, 400)

    def test_every_endpoint_is_described_in_the_documentation(self):
        paths = self.client.get("/api/schema/", headers={"accept": "application/vnd.oai.openapi+json"}).json()["paths"]
        self.assertEqual(len(paths), len(urls.urlpatterns))
        for path, operations in paths.items():
            for method, operation in operations.items():
                with self.subTest(endpoint=f"{method} {path}"):
                    self.assertTrue(operation.get("summary"))
                    self.assertTrue(operation.get("description"))

    def test_chart_accepts_a_request_for_png(self):
        """The interactive documentation sends this header."""
        response = self.client.get("/api/charts/fig_access/", headers={"accept": "image/png"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG"))
        missing = self.client.get("/api/charts/fig_missing/", headers={"accept": "image/png"})
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing["Content-Type"], "application/json")

    def test_charts(self):
        response = self.client.get("/api/charts/fig_heatmap/")
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(b"".join(response.streaming_content).startswith(b"\x89PNG"))
        self.assertEqual(self.client.get("/api/charts/fig_missing/").status_code, 404)


class PredictionTests(ApiTestCase):
    def test_prediction(self):
        response = self.client.post("/api/predict/", self.person(), format="json")
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data["disability_type"], "Physical")
        self.assertIn("Do not use", data["notice"])
        for outcome in ("digital", "financial"):
            self.assertTrue(0 < data["outcomes"][outcome]["risk_of_exclusion"] < 1)
            self.assertEqual(len(data["outcomes"][outcome]["main_factors"]), 5)
        self.assertEqual(data["outcomes"]["financial"]["reliability_for_this_group"]["excluded_people_in_evaluation"], 33)

    def test_profile_agrees_with_the_two_risks(self):
        data = self.client.post("/api/predict/", self.person(), format="json").json()
        share = {p["code"]: p["probability"] for p in data["profile"]}
        self.assertAlmostEqual(sum(share.values()), 1, places=3)
        self.assertAlmostEqual(share["digital_only"] + share["both"], data["outcomes"]["digital"]["risk_of_exclusion"], places=3)
        self.assertAlmostEqual(share["financial_only"] + share["both"], data["outcomes"]["financial"]["risk_of_exclusion"], places=3)

    def test_similar_people(self):
        data = self.client.post("/api/predict/", self.person(), format="json").json()
        self.assertEqual([p["difference"] for p in data["similar_people"]][0], "Has no disability")
        same = self.client.post("/api/predict/", self.person(functioning=dict.fromkeys(PERSON["functioning"], 1)), format="json").json()
        self.assertEqual(data["similar_people"][0]["digital"], same["outcomes"]["digital"]["risk_of_exclusion"])

    def test_batch_equals_single(self):
        people = [self.person(), self.person(age=24, education="Tertiary", residence="Urban", county=47)]
        batch = self.client.post("/api/predict/batch/", {"people": people}, format="json").json()["results"]
        for one, together in zip(people, batch):
            self.assertEqual(self.client.post("/api/predict/", one, format="json").json(), together)

    def test_invalid_input(self):
        cases = {"age": 17, "county": 48, "gender": "x", "financial_literacy": 4,
                 "functioning": {**PERSON["functioning"], "seeing": 5}}
        for field, value in cases.items():
            with self.subTest(field=field):
                response = self.client.post("/api/predict/", self.person(**{field: value}), format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())

    def test_batch_limits(self):
        for people in ([], [self.person()] * 101):
            self.assertEqual(self.client.post("/api/predict/batch/", {"people": people}, format="json").status_code, 400)

    @override_settings(PREDICT_API_KEY="test-key")
    def test_api_key(self):
        self.assertEqual(self.client.post("/api/predict/", self.person(), format="json").status_code, 403)
        ok = self.client.post("/api/predict/", self.person(), format="json", headers={"X-API-Key": "test-key"})
        self.assertEqual(ok.status_code, 200)

    def test_rate_limit(self):
        codes = [self.client.post("/api/predict/", {}, format="json").status_code for _ in range(61)]
        self.assertEqual((codes[59], codes[60]), (400, 429))


class ModelTests(SimpleTestCase):
    def test_washington_group_rule(self):
        base = dict.fromkeys(PERSON["functioning"], 2)
        self.assertEqual(disability_type(base), "None")
        self.assertEqual(disability_type({**base, "hearing": 3}), "Sensory")
        self.assertEqual(disability_type({**base, "communicating": 4}), "Cognitive/communication")
        self.assertEqual(disability_type({**base, "walking": 3, "self_care": 3}), "Multiple")

    def test_contributions_add_up_to_the_score(self):
        import xgboost as xgb
        p = get_predictor()
        row, _ = p.row(PERSON)
        data = xgb.DMatrix(row.reshape(1, -1))
        for booster in p.models.values():
            total = booster.predict(data, pred_contribs=True)[0].sum()
            self.assertAlmostEqual(float(total), float(booster.predict(data, output_margin=True)[0]), places=3)

    def test_models_are_those_reported(self):
        for outcome, code in results.OUTCOMES.items():
            with open(settings.RESULTS_DIR / f"ml_{code}.json", encoding="utf-8") as fh:
                reported = json.load(fh)["models"]["XGB"]["ap"][0]
            self.assertTrue(np.isclose(get_predictor().meta["outcomes"][code]["test_pr_auc"], reported))
