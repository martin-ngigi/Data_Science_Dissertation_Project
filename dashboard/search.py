"""The list behind the search field. It is read from the pages themselves, so a new card can be found without further work."""
from html.parser import HTMLParser

from django.template.loader import render_to_string
from django.urls import reverse

from inclusion.services import results
from inclusion.services.model_card import model_card

TEXT = {"p", "h3", "dt", "dd", "li"}


class PageReader(HTMLParser):
    """Collects every h2 that has an id, the section it is in, and the text that follows it."""

    def __init__(self):
        super().__init__()
        self.entries, self.section, self.part, self.inside, self.lead = [], "", None, [], ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h2" and "id" in attrs:
            self.part = "title"
            self.entries.append({"id": attrs["id"], "title": "", "text": [], "is_section": "section" in attrs.get("class", "")})
        elif tag == "p" and attrs.get("class") == "lead":
            self.part = "lead"
        elif tag in TEXT and self.entries and self.part is None:
            self.part = tag
            self.entries[-1]["text"].append("")
        elif tag in ("footer", "noscript"):  # on every page, so of no use for finding one
            self.part = tag
        elif tag in ("a", "span", "strong") and self.part in TEXT:
            self.entries[-1]["text"][-1] += " "

    def handle_endtag(self, tag):
        if tag == "h2" and self.part == "title":
            entry = self.entries[-1]
            if entry["is_section"]:
                self.section = entry["title"].strip()
            entry["section"] = "" if entry["is_section"] else self.section
            self.part = None
        elif tag == self.part or (tag == "p" and self.part == "lead"):
            self.part = None

    def handle_data(self, data):
        if self.part == "title":
            self.entries[-1]["title"] += data
        elif self.part == "lead":
            self.lead += data
        elif self.part in TEXT:
            self.entries[-1]["text"][-1] += data


def written_by_script():
    """Words on the cards that dashboard.js fills from the API, by the id of the heading."""
    card, services = model_card(), ", ".join(label for items in results.INDICATORS.values() for label in items.values())
    models, factors = "Logistic regression, Random Forest, XGBoost", ", ".join(results.FACTORS.values())
    person = "Age, gender, education completed, marital status, main livelihood, household wealth, area, county, nearest financial service, financial literacy, ID card"
    return {
        "map-title": ", ".join(label for label, _ in results.COUNTY_MEASURES.values()), "ladder-title": services, "heatmap-title": services,
        "breakdown-title": "Age, education, wealth", "part-model-comparison": models, "approaches-title": ", ".join(label for label, _ in results.APPROACHES.values()),
        "groups-title": ", ".join(name for name, _ in results.CLASSES), "fairness-title": "Recall by disability, gender, area and age", "alarms-title": "False positive rate by disability, gender, area and age",
        "mitigation-title": ", ".join(label for label, _ in results.POLICIES.values()), "drivers-title": factors, "parts-title": "Age, education, wealth, livelihood, marital status, gender, residence",
        "digital-title": "Digital exclusion of persons with disabilities", "financial-title": "Financial exclusion of persons with disabilities",
        "part-difficulty-with-everyday-activities": "Seeing, hearing, walking or climbing steps, remembering or concentrating, washing or dressing, communicating", "part-about-the-person": person,
        "what-title": f"{card['name']}. {card['type']}.", "for-title": card["made_for"], "not-title": card["not_for"], "data-title": card["data"], "limits-title": card["limits"], "safe-title": card["safeguards"],
    }


def search_index(pages, context):
    """Pages, the cards on them, services and counties: [{kind, title, page, section, text, url}]."""
    found, cards, more = [], [], written_by_script()
    for name, _, label in pages:
        url = reverse(f"dashboard:{name}")
        reader = PageReader()
        reader.feed(render_to_string(f"dashboard/{name}.html", context(name, label)))
        found.append({"kind": "page", "title": label, "page": "", "section": "", "text": [reader.lead.strip()], "url": url})
        cards += [{"kind": "card", "title": e["title"].strip(), "page": label, "section": e["section"],
                   "text": [" ".join(x.split()) for x in e["text"] + ([more[e["id"]]] if isinstance(more.get(e["id"]), str) else more.get(e["id"], [])) if x.strip()], "url": f"{url}#{e['id']}"} for e in reader.entries]
    found.append({"kind": "page", "title": "API documentation", "page": "", "section": "", "url": reverse("docs"), "new_tab": True,
                  "text": ["Every endpoint of the REST API, with a form to try it."]})
    use, overview = reverse("dashboard:inclusion"), reverse("dashboard:overview")
    services = [{"kind": "service", "title": label, "page": "Inclusion", "section": "Use of services", "text": [],
                 "url": f"{use}?outcome={'digital' if group == 'digital' else 'financial'}#services-title"}
                for group, items in results.INDICATORS.items() if group != "summary" for label in items.values()]
    counties = [{"kind": "county", "title": name, "page": "Overview", "section": "Map of Kenya", "text": [], "url": f"{overview}?county={code}#county-name"}
                for code, name in sorted(results.county_names().items(), key=lambda c: c[1])]
    return found + cards + services + counties
