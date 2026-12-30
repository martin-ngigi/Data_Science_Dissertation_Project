from functools import lru_cache

from django.conf import settings
from django.http import JsonResponse
from django.views.generic import TemplateView, View

from .search import search_index

# (url name, path, title). The pages hold only layout; dashboard.js fills them from the API.
PAGES = [
    ("overview", "", "Overview"),
    ("inclusion", "inclusion/", "Inclusion"),
    ("factors", "factors/", "Factors"),
    ("models", "models/", "Models"),
    ("estimate", "estimate/", "Estimate"),
    ("actions", "actions/", "Actions"),
]
# reached from the foot of the sidebar and from the Models, Estimate and Actions pages
EXTRA = [("card", "model-card/", "Model card")]

# The recommendations of the dissertation (Section 5.5). dashboard.js adds the figure for each one from the API.
ACTIONS = [
    {"id": "devices", "title": "Make smartphones and digital skills affordable", "page": "dashboard:inclusion", "anchor": "",
     "text": "Offer low-cost or pay-as-you-go accessible phones together with training, through disability organisations and older people’s groups. Start in the counties with the most digital exclusion.",
     "easy": "Help people get a phone they can use. Teach them how to use it.", "who": "Phone companies, the government and disability organisations"},
    {"id": "design", "title": "Design for people who find it hard to remember or communicate", "page": "dashboard:overview", "anchor": "#types-digital-title",
     "text": "Use simple menus, voice and picture options, longer time limits and support from a trusted agent, with safeguards against abuse.",
     "easy": "Make services simple. Use pictures and voice. Give people more time.", "who": "Banks, mobile money providers and the Central Bank of Kenya"},
    {"id": "identity", "title": "Remove barriers to getting an ID card", "page": "dashboard:models", "anchor": "?outcome=financial#drivers-title",
     "text": "Try mobile registration and home visits for people who cannot travel, first in a few counties.",
     "easy": "Help people get an ID card. Visit people who cannot travel.", "who": "The National Registration Bureau and county offices"},
    {"id": "transfers", "title": "Build on cash-transfer accounts", "page": "dashboard:factors", "anchor": "#transfer-bank-title",
     "text": "Use enrolment and payment days to give accessible information about savings and health insurance. Taking part must stay a free choice.",
     "easy": "Many people get cash support in a bank account. Tell them about savings too.", "who": "Social protection agencies and the banks that pay the transfers"},
    {"id": "audit", "title": "Check prediction models for each type of disability", "page": "dashboard:models", "anchor": "?outcome=financial#mitigation-title",
     "text": "Publish the share of people found and the false alarms for each type before a model is used, consider a separate cut-off for groups that are missed, and never use a score to refuse a service.",
     "easy": "Test computer models with every group. Never use them to say no to a person.", "who": "Any organisation that uses such a model, and its regulator"},
    {"id": "survey", "title": "Collect better data", "page": "dashboard:card", "anchor": "",
     "text": "Ask whether phones, applications and branches are accessible, and include more persons with disabilities in the survey.",
     "easy": "Ask more persons with disabilities. Ask them what is hard to use.", "who": "The FinAccess survey team and the National Council for Persons with Disabilities"},
]


def page_context(page, title):
    return {"page": page, "title": title, "pages": PAGES, "actions": ACTIONS if page == "actions" else None}


@lru_cache
def saved_index():
    return search_index(PAGES + EXTRA, page_context)


class SearchView(View):
    """Everything that the search field can find. While developing, the pages are read again each time."""

    def get(self, request):
        return JsonResponse({"entries": search_index(PAGES + EXTRA, page_context) if settings.DEBUG else saved_index()})


class PageView(TemplateView):
    page = "overview"
    title = "Overview"

    def get_template_names(self):
        return [f"dashboard/{self.page}.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(**page_context(self.page, self.title), **kwargs)
