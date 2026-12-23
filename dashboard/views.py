from django.views.generic import TemplateView

# (url name, path, title). The pages hold only layout; dashboard.js fills them from the API.
PAGES = [
    ("overview", "", "Overview"),
    ("inclusion", "inclusion/", "Inclusion"),
    ("factors", "factors/", "Factors"),
    ("models", "models/", "Models"),
    ("estimate", "estimate/", "Estimate"),
]


class PageView(TemplateView):
    page = "overview"
    title = "Overview"

    def get_template_names(self):
        return [f"dashboard/{self.page}.html"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(page=self.page, title=self.title, pages=PAGES, **kwargs)
