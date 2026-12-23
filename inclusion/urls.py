from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.IndexView.as_view(), name="index"),
    path("health/", v.HealthView.as_view(), name="health"),
    path("summary/", v.SummaryView.as_view(), name="summary"),
    path("indicators/", v.IndicatorsView.as_view(), name="indicators"),
    path("disability-types/", v.DisabilityTypesView.as_view(), name="disability-types"),
    path("factors/", v.FactorsView.as_view(), name="factors"),
    path("mediation/", v.MediationView.as_view(), name="mediation"),
    path("models/", v.ModelsView.as_view(), name="models"),
    path("importance/", v.ImportanceView.as_view(), name="importance"),
    path("fairness/", v.FairnessView.as_view(), name="fairness"),
    path("charts/", v.ChartListView.as_view(), name="charts"),
    path("charts/<slug:name>/", v.ChartView.as_view(), name="chart"),
    path("options/", v.OptionsView.as_view(), name="options"),
    path("predict/", v.PredictView.as_view(), name="predict"),
    path("predict/batch/", v.PredictBatchView.as_view(), name="predict-batch"),
]
