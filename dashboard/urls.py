from django.urls import path

from .views import EXTRA, PAGES, PageView, SearchView

app_name = "dashboard"
urlpatterns = [path(route, PageView.as_view(page=name, title=title), name=name) for name, route, title in PAGES + EXTRA]
urlpatterns.append(path("search.json", SearchView.as_view(), name="search"))
