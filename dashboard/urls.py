from django.urls import path

from .views import EXTRA, PAGES, PageView

app_name = "dashboard"
urlpatterns = [path(route, PageView.as_view(page=name, title=title), name=name) for name, route, title in PAGES + EXTRA]
