from django.conf import settings
from django.http import FileResponse, Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.negotiation import BaseContentNegotiation
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView

from . import serializers as s
from .permissions import HasPredictKey
from .services import results
from .services.model_card import model_card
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


def documented(query=None, summary="", description=""):
    return extend_schema(parameters=[query] if query else None, responses=OpenApiTypes.OBJECT, summary=summary, description=description)


class IndexView(APIView):
    @documented(summary="List of endpoints",
        description="Returns the name and link of each endpoint in this API. A good place to start.")
    def get(self, request):
        names = ("health", "summary", "indicators", "disability-types", "breakdown", "counties", "county-measures", "map",
                 "distribution", "composition", "prevalence", "services-by-type", "cash-transfers", "factors", "mediation", "index-link", "models",
                 "importance", "fairness", "disability-models", "service-groups", "mitigation", "thresholds", "decomposition", "model-card", "charts", "options", "predict", "predict-batch", "docs")
        return Response({n: reverse(n, request=request) for n in names})


class HealthView(APIView):
    @documented(summary="Checks that results and models can be loaded",
        description="Loads the saved results and the prediction models, and returns `ok` if both work. Useful for checking that the "
                    "server is ready.")
    def get(self, request):
        results.stats()
        return Response({"status": "ok", "models": list(get_predictor().models)})


@extend_schema(tags=["results"])
class SummaryView(ResultView):
    @documented(summary="Headline results",
        description="Returns the main findings: the sample size, the share of people digitally and financially excluded with and "
                    "without a disability, and the adjusted odds ratios for disability.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.summary()


@extend_schema(tags=["results"])
class IndicatorsView(ResultView):
    query_class = s.IndicatorQuery

    @documented(s.IndicatorQuery, "Indicators by disability status (RQ1)",
        description="Compares persons with disabilities and people without disabilities on 18 measures, such as owning a phone, using"
                    " mobile money or using a bank. Use `group` to return one set of measures and `weight` to choose the survey "
                    "weighting.")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight, group=None):
        return {"unit": "percent", "weighting": weight, "indicators": results.indicators(group, weight)}


@extend_schema(tags=["results"])
class DisabilityTypesView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Exclusion by type of disability (RQ1)",
        description="Returns digital and financial exclusion and the average score on each index for people with sensory, physical, "
                    "cognitive or communication, and multiple difficulties, and for people without a disability.")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return {"weighting": weight, "types": results.disability_types(weight)}


@extend_schema(tags=["results"])
class BreakdownView(ResultView):
    query_class = s.BreakdownQuery

    @documented(s.BreakdownQuery, "Exclusion by age, education or wealth (RQ2)",
        description="Shows how exclusion changes with a person's background, for people with and without disabilities. Use `by` to "
                    "choose age, education or wealth, and `outcome` to choose digital or financial exclusion.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, by):
        return {"outcome": outcome, "by": by, "unit": "percent", "weighting": "trimmed", "categories": results.breakdown(outcome, by)}


@extend_schema(tags=["results"])
class CountiesView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Exclusion by county, all adults (RQ2)",
        description="Returns the share of adults excluded in each of the 47 counties, from highest to lowest, with the national "
                    "figure. Covers all adults, because too few persons with disabilities were interviewed in each county.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "unit": "percent", "weighting": "trimmed", **results.counties(outcome)}


@extend_schema(tags=["results"])
class CountyMeasuresView(ResultView):
    @documented(summary="Seven measures for each county, all adults",
        description="Returns digital exclusion, financial exclusion, internet use, smartphone ownership, mobile money, bank use and "
                    "the share of persons with disabilities for each county and for Kenya. Used by the dashboard map.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", **results.county_measures()}


@extend_schema(tags=["results"])
class MapView(ResultView):
    @documented(summary="Simplified county outlines (SVG paths)",
        description="Returns the shape of each county so that the map of Kenya can be drawn. It contains no survey results.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.county_map()


@extend_schema(tags=["results"])
class DistributionView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Share of people at each index score (RQ1)",
        description="Returns the percentage of people at each score on the digital index (0 to 7) or the financial index (0 to 6), "
                    "with and without a disability. Use `outcome` to choose the index.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "unit": "percent", "weighting": "trimmed", "scores": results.distribution(outcome)}


@extend_schema(tags=["results"])
class CompositionView(ResultView):
    @documented(summary="Parts of a whole: disability, overlap of exclusion, levels, access and education",
        description="Returns shares that add up to 100% within each group, such as types of disability, or people excluded from "
                    "digital services, financial services, both or neither. Used for the pie and donut charts.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "compositions": results.compositions()}


@extend_schema(tags=["results"])
class PrevalenceView(ResultView):
    @documented(summary="Share of adults with a disability, by age",
        description="Returns the percentage of adults who have a disability in each of five age groups.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "ages": results.prevalence()}


@extend_schema(tags=["results"])
class ServicesByTypeView(ResultView):
    @documented(summary="Use of each service by type of disability (RQ1)",
        description="Returns the percentage of people who use each of 16 digital and financial services or devices, for each type of "
                    "disability and for people without a disability.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"unit": "percent", "weighting": "trimmed", "services": results.services_by_type()}


@extend_schema(tags=["results"])
class CashTransfersView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Cash transfers and bank use (RQ2)",
        description="Returns the share of people who receive a government or charitable cash transfer, and compares bank use among "
                    "persons with disabilities who do and do not receive one.")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return results.cash_transfers(weight)


@extend_schema(tags=["results"])
class FactorsView(ResultView):
    query_class = s.FactorQuery

    @documented(s.FactorQuery, "Adjusted odds ratios (RQ2)",
        description="Shows how strongly disability is linked to exclusion after allowing for age, education, wealth and other "
                    "factors, overall and by type of disability. An odds ratio above 1 means higher odds of exclusion. `stages` shows"
                    " how the figure changes as factors are added, always with full weights.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, weight):
        return results.odds_ratios(outcome, weight)


@extend_schema(tags=["results"])
class MediationView(ResultView):
    query_class = s.WeightQuery

    @documented(s.WeightQuery, "Link between digital and financial inclusion (RQ3)",
        description="Shows how much the financial index rises with one more point on the digital index among persons with "
                    "disabilities, and how much of that link passes through digital financial services. This is an association, not "
                    "proof of cause.")
    def get(self, request):
        return super().get(request)

    def fetch(self, weight):
        return results.mediation(weight)


@extend_schema(tags=["results"])
class IndexLinkView(ResultView):
    @documented(summary="Mean financial index at each digital index score, unadjusted (RQ3)",
        description="Returns the average financial index score for people at each digital index score (0 to 7), with and without a "
                    "disability. Other factors are not taken into account.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return {"weighting": "trimmed", "scores": results.index_link()}


@extend_schema(tags=["models"])
class ModelsView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Test-set performance (RQ4)",
        description="Compares logistic regression, Random Forest and XGBoost on people who were not used in training. Returns PR-AUC,"
                    " ROC-AUC, precision, recall, F1, the Brier score and the points of the precision–recall curve.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return results.model_performance(outcome)


@extend_schema(tags=["models"])
class ImportanceView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "SHAP and permutation importance (RQ4)",
        description="Ranks 13 factors, such as wealth, education and age, by how much they influence the XGBoost predictions, for all"
                    " adults and for persons with disabilities.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "factors": results.importance(outcome)}


@extend_schema(tags=["models"])
class FairnessView(ResultView):
    query_class = s.FairnessQuery

    @documented(s.FairnessQuery, "Performance by group (RQ5)",
        description="Checks whether a model works equally well for different groups by disability, gender, residence and age. Returns"
                    " recall, precision and the false positive rate for each group. `small_group` marks groups with fewer than 30 "
                    "excluded people, whose results are less certain.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, model):
        return {"outcome": outcome, "model": model, "groups": results.fairness(outcome, model)}


@extend_schema(tags=["models"])
class DisabilityModelsView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Models tested on persons with disabilities: training approaches and the joint model (RQ4)",
        description="Compares six ways of training a model, such as on everyone or only on persons with disabilities, and tests each "
                    "on persons with disabilities. Also returns the results of the joint model, which predicts digital and financial "
                    "exclusion together.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return results.disability_models(outcome)


@extend_schema(tags=["models"])
class ServiceGroupsView(ResultView):
    @documented(summary="Groups of persons with disabilities found from the services they use",
        description="Returns five groups found with latent class analysis, from largely unconnected to widely included. Each has its "
                    "size, a short profile and the share of its members using each service.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return results.service_groups()


@extend_schema(tags=["models"])
class MitigationView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Three ways to set the cut-off, by group (RQ5)",
        description="Compares one cut-off for everyone with a separate cut-off for each type of disability and with one lower cut-off for "
                    "everyone. Returns recall, precision, the false positive rate and the share of people flagged for each group.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "model": "xgboost", "policies": results.mitigation(outcome)}


@extend_schema(tags=["models"])
class ThresholdsView(ResultView):
    query_class = s.OutcomeQuery

    @documented(s.OutcomeQuery, "Results at every cut-off, by type of disability (RQ5)",
        description="Returns the share of excluded people found and the share of false alarms for each type of disability when people are "
                    "flagged at different levels of estimated risk. Used by the slider on the Models page.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome):
        return {"outcome": outcome, "model": "xgboost", "unit": "percent of estimated risk", **results.thresholds(outcome)}


@extend_schema(tags=["results"])
class DecompositionView(ResultView):
    query_class = s.FactorQuery

    @documented(s.FactorQuery, "What the gap in exclusion is made of (RQ2)",
        description="Splits the gap in exclusion between persons with disabilities and others into parts that go with age, education, "
                    "wealth and other factors, and a part that is not explained. Uses an Oaxaca–Blinder decomposition. A negative part "
                    "narrows the gap.")
    def get(self, request):
        return super().get(request)

    def fetch(self, outcome, weight):
        return {"outcome": outcome, "weighting": weight, "unit": "percentage points", **results.decomposition(outcome, weight)}


@extend_schema(tags=["models"])
class ModelCardView(ResultView):
    @documented(summary="Model card",
        description="Describes the prediction models in one place: what they are for, what they must not be used for, the data behind them, "
                    "how well they work for each type of disability, and their limits.")
    def get(self, request):
        return super().get(request)

    def fetch(self):
        return model_card()


@extend_schema(tags=["charts"])
class ChartListView(APIView):
    @extend_schema(operation_id="charts_list", responses=OpenApiTypes.OBJECT, summary="Available charts",
        description="Returns the name and link of each saved chart. Use a name from this list with `/api/charts/{name}/`.")
    def get(self, request):
        return Response({n: reverse("chart", args=[n], request=request) for n in results.charts()})


class IgnoreAccept(BaseContentNegotiation):
    """The charts are always PNG files, so a request for image/png must not be refused. Errors are sent as JSON."""

    def select_parser(self, request, parsers):
        return parsers[0]

    def select_renderer(self, request, renderers, format_suffix=None):
        return renderers[0], renderers[0].media_type


@extend_schema(tags=["charts"])
class ChartView(APIView):
    content_negotiation_class = IgnoreAccept

    @extend_schema(responses={(200, "image/png"): OpenApiTypes.BINARY}, summary="One chart as PNG",
        description="Returns one saved chart as a PNG image. Enter a name from `/api/charts/`, for example `fig_access`. An unknown "
                    "name gives a 404 error.")
    def get(self, request, name):
        if name not in results.charts():
            raise Http404
        return FileResponse(open(settings.RESULTS_DIR / f"{name}.png", "rb"), content_type="image/png")


@extend_schema(tags=["prediction"])
class OptionsView(APIView):
    @documented(summary="Accepted values for a prediction request",
        description="Lists the accepted answers for each multiple-choice question, the county codes and the difficulty scale. Check "
                    "it before using `/api/predict/`.")
    def get(self, request):
        return Response(s.options())


@extend_schema(tags=["prediction"])
class PredictView(APIView):
    permission_classes = [HasPredictKey]
    throttle_scope = "predict"

    @extend_schema(request=s.PersonSerializer, responses=OpenApiTypes.OBJECT, summary="Estimated risk for one person",
        description="Takes one person's answers and returns the estimated risk of digital and financial exclusion, the main factors "
                    "behind each estimate, the most likely profile and a comparison with similar people. The answers are not stored. "
                    "For research only, not for decisions about a real person.")
    def post(self, request):
        person = s.PersonSerializer(data=request.data)
        person.is_valid(raise_exception=True)
        return Response(get_predictor().predict([person.validated_data])[0])


@extend_schema(tags=["prediction"])
class PredictBatchView(APIView):
    permission_classes = [HasPredictKey]
    throttle_scope = "predict"

    @extend_schema(request=s.BatchSerializer, responses=OpenApiTypes.OBJECT, summary="Estimated risk for up to 100 people",
        description="Does the same as `/api/predict/` for a list of 1 to 100 people, and returns the results in the same order. The "
                    "answers are not stored. For research only, not for decisions about real people.")
    def post(self, request):
        batch = s.BatchSerializer(data=request.data)
        batch.is_valid(raise_exception=True)
        return Response({"results": get_predictor().predict(batch.validated_data["people"])})
