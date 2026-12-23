from django.urls import include, path
from django.views.decorators.csp import csp_override
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("", include("dashboard.urls")),
    path("api/", include("inclusion.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # The interactive documentation loads its assets from a CDN, so the strict policy does not apply to it.
    path("api/docs/", csp_override({})(SpectacularSwaggerView.as_view(url_name="schema")), name="docs"),
]
