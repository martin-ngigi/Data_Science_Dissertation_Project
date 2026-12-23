from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.IndexView.as_view(), name="index"),
    path("health/", v.HealthView.as_view(), name="health"),
    path("summary/", v.SummaryView.as_view(), name="summary"),
    path("indicators/", v.IndicatorsView.as_view(), name="indicators"),
    path("disability-types/", v.DisabilityTypesView.as_view(), name="disability-types"),
    path("breakdown/", v.BreakdownView.as_view(), name="breakdown"),
    path("counties/", v.CountiesView.as_view(), name="counties"),
    path("county-measures/", v.CountyMeasuresView.as_view(), name="county-measures"),
    path("map/", v.MapView.as_view(), name="map"),
    path("distribution/", v.DistributionView.as_view(), name="distribution"),
    path("composition/", v.CompositionView.as_view(), name="composition"),
    path("prevalence/", v.PrevalenceView.as_view(), name="prevalence"),
    path("services-by-type/", v.ServicesByTypeView.as_view(), name="services-by-type"),
    path("cash-transfers/", v.CashTransfersView.as_view(), name="cash-transfers"),
    path("factors/", v.FactorsView.as_view(), name="factors"),
    path("mediation/", v.MediationView.as_view(), name="mediation"),
    path("index-link/", v.IndexLinkView.as_view(), name="index-link"),
    path("models/", v.ModelsView.as_view(), name="models"),
    path("importance/", v.ImportanceView.as_view(), name="importance"),
    path("fairness/", v.FairnessView.as_view(), name="fairness"),
    path("disability-models/", v.DisabilityModelsView.as_view(), name="disability-models"),
    path("service-groups/", v.ServiceGroupsView.as_view(), name="service-groups"),
    path("charts/", v.ChartListView.as_view(), name="charts"),
    path("charts/<slug:name>/", v.ChartView.as_view(), name="chart"),
    path("options/", v.OptionsView.as_view(), name="options"),
    path("predict/", v.PredictView.as_view(), name="predict"),
    path("predict/batch/", v.PredictBatchView.as_view(), name="predict-batch"),
]
