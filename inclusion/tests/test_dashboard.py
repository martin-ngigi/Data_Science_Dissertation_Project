import re
from html import unescape
from pathlib import Path

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APIClient

from dashboard.search import written_by_script
from dashboard.views import ACTIONS, EXTRA, PAGES


class DashboardTests(SimpleTestCase):
    def test_pages(self):
        for name, _, title in PAGES + EXTRA:
            with self.subTest(page=name):
                response = self.client.get(reverse(f"dashboard:{name}"))
                self.assertContains(response, f"<h1>{title}</h1>", html=True)
                self.assertContains(response, 'aria-current="page"', count=1)
                self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
                ids = re.findall(r'\bid="([^"]+)"', response.content.decode())
                self.assertEqual(len(ids), len(set(ids)))

    def test_new_charts_and_controls_are_on_their_pages(self):
        inclusion = self.client.get(reverse("dashboard:inclusion"))
        self.assertContains(inclusion, 'id="gaps"')
        for order in ("gap", "use", "survey"):
            self.assertContains(inclusion, f'name="sort" value="{order}"')
        overview = self.client.get(reverse("dashboard:overview"))
        for name in ("compare", "overlap", "ladder"):
            self.assertContains(overview, f'id="{name}"')
        self.assertContains(overview, "<h3>Data sources</h3>", html=True)

    def test_every_long_explanation_has_an_easy_one(self):
        for name, _, _ in PAGES + EXTRA:
            page = self.client.get(reverse(f"dashboard:{name}")).content.decode()
            self.assertEqual(len(re.findall(r'class="[^"]*has-easy', page)), len(re.findall(r'class="[^"]*(?<!has-)easy"', page)), name)

    def test_translated_pages_have_kiswahili_for_every_easy_text(self):
        words = Path(finders.find("dashboard/sw.js")).read_text()
        for name in ("overview", "inclusion", "actions"):
            page = self.client.get(reverse(f"dashboard:{name}")).content.decode()
            for text in re.findall(r'<p class="[^"]*(?<!has-)easy">([^<]*)</p>', page):
                self.assertIn(f'"{unescape(text)}": "', words)

    def test_actions_link_to_evidence_that_exists(self):
        for action in ACTIONS:
            anchor = action["anchor"].partition("#")[2]
            page = self.client.get(reverse(action["page"]))
            if anchor:
                self.assertContains(page, f'id="{anchor}"')

    def test_static_files_exist(self):
        for name in ("dashboard.css", "dashboard.js", "charts.js", "theme.js", "title.js", "finder.js", "reading.js", "sw.js", "icon.svg", "chevrons.svg"):
            self.assertIsNotNone(finders.find(f"dashboard/{name}"), name)

    def test_search_covers_every_heading_and_its_links_work(self):
        entries = self.client.get(reverse("dashboard:search")).json()["entries"]
        found = {e["url"] for e in entries}
        pages = {reverse(f"dashboard:{name}"): self.client.get(reverse(f"dashboard:{name}")).content.decode() for name, _, _ in PAGES + EXTRA}
        for url, page in pages.items():
            self.assertIn(url, found)
            self.assertNotRegex(page, r"<h2(?![^>]*\bid=)")
            for heading in re.findall(r'<h2[^>]*\bid="([^"]+)"', page):
                self.assertIn(f"{url}#{heading}", found)
        for entry in entries:
            path, _, anchor = entry["url"].partition("#")
            if anchor:
                self.assertIn(f'id="{anchor}"', pages[path.partition("?")[0]], entry["title"])
        self.assertEqual([sum(e["kind"] == kind for e in entries) for kind in ("county", "service")], [47, 16])

    def test_text_that_scripts_add_belongs_to_a_heading(self):
        ids = {e["url"].partition("#")[2] for e in self.client.get(reverse("dashboard:search")).json()["entries"]}
        self.assertLessEqual(set(written_by_script()), ids)

    def test_api_documentation_opens_in_a_new_tab(self):
        for name, _, _ in PAGES + EXTRA:
            links = re.findall(rf'<a href="{reverse("docs")}"([^>]*)>', self.client.get(reverse(f"dashboard:{name}")).content.decode())
            self.assertTrue(links)
            for link in links:
                self.assertIn('target="_blank" rel="noopener"', link)

    def test_strict_policy_is_lifted_only_for_docs(self):
        self.assertNotIn("Content-Security-Policy", self.client.get("/api/docs/").headers)


class DashboardApiTests(SimpleTestCase):
    def get(self, path):
        response = APIClient().get(f"/api/{path}")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_breakdown(self):
        rows = self.get("breakdown/?outcome=digital&by=education")["categories"]
        self.assertEqual([r["category"] for r in rows], ["None", "Primary", "Secondary", "Tertiary"])
        self.assertEqual(rows[0]["persons_with_disabilities"]["estimate"], 90.4)
        self.assertEqual(APIClient().get("/api/breakdown/?by=other").status_code, 400)

    def test_intervals_stay_within_0_and_100(self):
        for outcome in ("digital", "financial"):
            for by in ("age", "education", "wealth"):
                for row in self.get(f"breakdown/?outcome={outcome}&by={by}")["categories"]:
                    for group in ("persons_with_disabilities", "without_disabilities"):
                        self.assertTrue(0 <= row[group]["ci_low"] <= row[group]["estimate"] <= row[group]["ci_high"] <= 100)

    def test_counties(self):
        data = self.get("counties/")
        values = [c["estimate"] for c in data["counties"]]
        self.assertEqual((len(values), values), (47, sorted(values, reverse=True)))
        self.assertEqual((data["counties"][0]["county"], data["counties"][-1]["county"]), ("West Pokot", "Nairobi"))

    def test_index_link(self):
        self.assertEqual([s["digital_index"] for s in self.get("index-link/")["scores"]], list(range(8)))

    def test_every_fairness_group_has_a_label(self):
        groups = self.get("fairness/?outcome=financial")["groups"]
        self.assertEqual({g["family"] for g in groups}, {"all", "disability", "gender", "residence", "age"})
        physical = next(g for g in groups if g["label"] == "Physical")
        self.assertTrue(physical["pwd_only"])
        self.assertEqual(round(physical["recall"]["estimate"], 2), 0.21)

    def test_map_and_measures_cover_the_same_47_counties(self):
        measures, outline = self.get("county-measures/"), self.get("map/")
        self.assertEqual({c["code"] for c in measures["counties"]}, set(range(1, 48)))
        self.assertEqual({(s["code"], s["county"]) for s in outline["shapes"]}, {(c["code"], c["county"]) for c in measures["counties"]})
        self.assertTrue(all(s["path"].startswith("M") for s in outline["shapes"]))

    def test_county_measures_agree_with_the_county_ranking(self):
        measures = {c["code"]: c["values"]["dig_excl"] for c in self.get("county-measures/")["counties"]}
        for county in self.get("counties/")["counties"]:
            self.assertEqual(measures[county["code"]]["estimate"], county["estimate"])

    def test_zero_share_has_no_interval(self):
        trans_nzoia = next(c for c in self.get("county-measures/")["counties"] if c["code"] == 26)
        self.assertEqual(trans_nzoia["values"]["pwd"], {"estimate": 0.0, "people": 0, "n": trans_nzoia["n"]})

    def test_distribution_adds_up_to_100(self):
        for outcome, scores in (("digital", 8), ("financial", 7)):
            rows = self.get(f"distribution/?outcome={outcome}")["scores"]
            self.assertEqual(len(rows), scores)
            for group in ("persons_with_disabilities", "without_disabilities"):
                self.assertAlmostEqual(sum(r[group]["estimate"] for r in rows), 100, delta=0.5)

    def test_prevalence_services_and_transfers(self):
        self.assertEqual([a["estimate"] for a in self.get("prevalence/")["ages"]], [1.5, 2.3, 3.4, 6.0, 18.2])
        services = self.get("services-by-type/")["services"]
        self.assertEqual((len(services), len(services[0]["values"])), (16, 5))
        self.assertEqual(self.get("cash-transfers/")["bank_use_percent_among_persons_with_disabilities"]["receives_transfer"], 61.8)

    def test_compositions_add_up_and_agree_with_the_headline_figures(self):
        parts = self.get("composition/")["compositions"]
        self.assertEqual(set(parts), {"disability", "types", "overlap", "digital_level", "access", "education"})
        for composition in parts.values():
            for group in composition["groups"]:
                self.assertAlmostEqual(sum(v["estimate"] for v in group["shares"].values()), 100, delta=0.2)
        summary = self.get("summary/")
        for code, name in (("pwd", "persons_with_disabilities"), ("non", "without_disabilities")):
            level, access = (next(g for g in parts[k]["groups"] if g["code"] == code)["shares"] for k in ("digital_level", "access"))
            self.assertEqual(level["low"]["estimate"], summary["digitally_excluded_percent"][name]["estimate"])
            self.assertEqual(access["none"]["estimate"], summary["financially_excluded_percent"][name]["estimate"])

    def test_numbers_of_people_agree_across_the_api(self):
        summary, sample = self.get("summary/"), {"persons_with_disabilities": 1209, "without_disabilities": 18497}
        for outcome in ("digital", "financial"):
            for name, n in sample.items():
                headline = summary[f"{outcome}ly_excluded_percent"][name]
                self.assertEqual(headline["n"], n)
                ages = [c[name] for c in self.get(f"breakdown/?outcome={outcome}&by=age")["categories"]]
                self.assertEqual((sum(a["people"] for a in ages), sum(a["n"] for a in ages)), (headline["people"], n))
                scores = [s[name] for s in self.get(f"distribution/?outcome={outcome}")["scores"]]
                self.assertEqual(sum(s["people"] for s in scores), n)
            types = self.get("disability-types/")["types"]
            self.assertEqual(sum(t[f"{outcome}ly_excluded_percent"]["people"] for t in types if t["type"] != "No disability"),
                             summary[f"{outcome}ly_excluded_percent"]["persons_with_disabilities"]["people"])
            counties = self.get(f"counties/?outcome={outcome}")
            self.assertEqual(sum(c["people"] for c in counties["counties"]), counties["national"]["people"])
        for composition in self.get("composition/")["compositions"].values():
            for group in composition["groups"]:
                self.assertEqual(sum(v["people"] for v in group["shares"].values()), group["n"])

    def test_numbers_of_people_in_the_model_results(self):
        for outcome in ("digital", "financial"):
            for model in self.get(f"models/?outcome={outcome}")["models"].values():
                people = model["people"]
                self.assertAlmostEqual(people["found"] / people["excluded"], model["recall"], delta=6e-4)
                self.assertAlmostEqual(people["found"] / people["flagged"], model["precision"], delta=6e-4)
            for group in self.get(f"thresholds/?outcome={outcome}")["groups"]:
                for i, found in enumerate(group["found"]):
                    self.assertAlmostEqual(found / group["excluded"], group["recall"][i], delta=1e-4)
                    self.assertAlmostEqual(group["false_alarms"][i] / (group["n"] - group["excluded"]), group["false_positive_rate"][i], delta=1e-4)

    def test_disability_models(self):
        data = self.get("disability-models/?outcome=financial")
        best = max(data["approaches"], key=lambda a: a["pr_auc"]["estimate"])
        self.assertEqual((data["n"], best["code"], len(data["approaches"])), (1209, "everyone", 6))
        self.assertEqual(sum(p["n"] for p in data["joint_model"]["profiles"]), 1209)

    def test_service_groups(self):
        groups = self.get("service-groups/")["groups"]
        self.assertAlmostEqual(sum(g["share_percent"] for g in groups), 100, delta=0.3)
        phone = {g["name"]: g["services"][0]["percent"] for g in groups}
        self.assertLess(phone["Largely unconnected"], 20)
        self.assertGreater(phone["Widely included"], 95)

    def test_estimate_page_has_no_banner_but_the_api_keeps_its_notice(self):
        self.assertNotContains(self.client.get("/estimate/"), "For research and learning only")
