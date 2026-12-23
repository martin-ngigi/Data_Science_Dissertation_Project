from django.conf import settings
from django.http import FileResponse, Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView

from . import serializers as s
from .permissions import HasPredictKey
from .services import results
from .services.predictor import get_predictor


class ResultView(APIView):
    """Base for read-only results: validates the query, then calls `fetch`."""

    query_class = None

    def fetch(self, **params):
        raise NotImplementedError

    def get(self, request):
        params = {}
        if self.query_class:
            query = self.query_class(data=request.query_params)
            query.is_valid(raise_exception=True)
            params = query.validated_data
        return Response(self.fetch(**params))


def documented(query=None, summary=""):
    return extend_schema(parameters=[query] if query else None, responses=OpenApiTypes.OBJECT, summary=summary)


class IndexView(APIView):
    @documented(summary="List of endpoints")
    def get(self, request):
        names = ("health", "summary", "indicators", "disability-types", "breakdown", "counties", "county-measures", "map",
                 "distribution", "composition", "prevalence", "services-by-type", "cash-transfers", "factors", "mediation", "index-link", "models",
                 "importance", "fairness", "disability-models", "service-groups", "charts", "options", "predict", "predict-batch", "docs")
        return Response({n: reverse(n, request=request) for n in names})


class HealthView(APIView):
    @documented(summary="Checks that results and models can be loaded")
    def get(self, request):
        results.stats()
        return Response({"status": "ok", "models": list(get_predictor().models)})


@extend_schema(tags=["results"])
class SummaryView(ResultView):
    @documented(summary="Headline results")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.summary()


@extend_schema(tags=["results"])
class IndicatorsView(ResultView):
    query_class = s.IndicatorQuery

    @documented(s.IndicatorQuery, "Indicators by disability status (RQ1)")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight, group=None):
        return {"unit": "percent", "weighting": weight, "indicators": results.indicators(group, weight)}


@extend_schema(tags=["results"])
class DisabilityTypesView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Exclusion by type of disability (RQ1)")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return {"weighting": weight, "types": results.disability_types(weight)}


@extend_schema(tags=["results"])
class BreakdownView(ResultView):
    query_class = s.BreakdownQuery

    @documented(s.BreakdownQuery, "Exclusion by age, education or wealth (RQ2)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, by):
        return {"outcome": outcome, "by": by, "unit": "percent", "weighting": "trimmed", "categories": results.breakdown(outcome, by)}


@extend_schema(tags=["results"])
class CountiesView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Exclusion by county, all adults (RQ2)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "unit": "percent", "weighting": "trimmed", **results.counties(outcome)}


@extend_schema(tags=["results"])
class CountyMeasuresView(ResultView):
    @documented(summary="Seven measures for each county, all adults")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", **results.county_measures()}


@extend_schema(tags=["results"])
class MapView(ResultView):
    @documented(summary="Simplified county outlines (SVG paths)")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.county_map()


@extend_schema(tags=["results"])
class DistributionView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Share of people at each index score (RQ1)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "unit": "percent", "weighting": "trimmed", "scores": results.distribution(outcome)}


@extend_schema(tags=["results"])
class CompositionView(ResultView):
    @documented(summary="Parts of a whole: disability, overlap of exclusion, levels, access and education")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "compositions": results.compositions()}


@extend_schema(tags=["results"])
class PrevalenceView(ResultView):
    @documented(summary="Share of adults with a disability, by age")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "ages": results.prevalence()}


@extend_schema(tags=["results"])
class ServicesByTypeView(ResultView):
    @documented(summary="Use of each service by type of disability (RQ1)")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "services": results.services_by_type()}


@extend_schema(tags=["results"])
class CashTransfersView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Cash transfers and bank use (RQ2)")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return results.cash_transfers(weight)


@extend_schema(tags=["results"])
class FactorsView(ResultView):
    query_class = s.FactorQuery

    @documented(s.FactorQuery, "Adjusted odds ratios (RQ2)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, weight):
        return results.odds_ratios(outcome, weight)


@extend_schema(tags=["results"])
class MediationView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Link between digital and financial inclusion (RQ3)")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return results.mediation(weight)


@extend_schema(tags=["results"])
class IndexLinkView(ResultView):
    @documented(summary="Mean financial index at each digital index score, unadjusted (RQ3)")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"weighting": "trimmed", "scores": results.index_link()}


@extend_schema(tags=["models"])
class ModelsView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Test-set performance (RQ4)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return results.model_performance(outcome)


@extend_schema(tags=["models"])
class ImportanceView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "SHAP and permutation importance (RQ4)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "factors": results.importance(outcome)}


@extend_schema(tags=["models"])
class FairnessView(ResultView):
    query_class = s.FairnessQuery

    @documented(s.FairnessQuery, "Performance by group (RQ5)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, model):
        return {"outcome": outcome, "model": model, "groups": results.fairness(outcome, model)}


@extend_schema(tags=["models"])
class DisabilityModelsView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Models tested on persons with disabilities: training approaches and the joint model (RQ4)")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return results.disability_models(outcome)


@extend_schema(tags=["models"])
class ServiceGroupsView(ResultView):
    @documented(summary="Groups of persons with disabilities found from the services they use")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.service_groups()


@extend_schema(tags=["charts"])
class ChartListView(APIView):
    @extend_schema(operation_id="charts_list", responses=OpenApiTypes.OBJECT, summary="Available charts")
    def get(self, request):
        return Response({n: reverse("chart", args=[n], request=request) for n in results.charts()})


@extend_schema(tags=["charts"])
class ChartView(APIView):
    @extend_schema(responses={(200, "image/png"): OpenApiTypes.BINARY}, summary="One chart as PNG")
    def get(self, request, name):
        if name not in results.charts():
            raise Http404
        return FileResponse(open(settings.RESULTS_DIR / f"{name}.png", "rb"), content_type="image/png")


@extend_schema(tags=["prediction"])
class OptionsView(APIView):
    @documented(summary="Accepted values for a prediction request")
    def get(self, request):
        return Response(s.options())


@extend_schema(tags=["prediction"])
class PredictView(APIView):
    permission_classes = [HasPredictKey]
    throttle_scope = "predict"

    @extend_schema(request=s.PersonSerializer, responses=OpenApiTypes.OBJECT, summary="Estimated risk for one person")
    def post(self, request):
        person = s.PersonSerializer(data=request.data)
        person.is_valid(raise_exception=True)
        return Response(get_predictor().predict([person.validated_data])[0])


@extend_schema(tags=["prediction"])
class PredictBatchView(APIView):
    permission_classes = [HasPredictKey]
    throttle_scope = "predict"

    @extend_schema(request=s.BatchSerializer, responses=OpenApiTypes.OBJECT, summary="Estimated risk for up to 100 people")
    def post(self, request):
        batch = s.BatchSerializer(data=request.data)
        batch.is_valid(raise_exception=True)
        return Response({"results": get_predictor().predict(batch.validated_data["people"])})
