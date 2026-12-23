from rest_framework import serializers

from .services import results
from .services.predictor import get_predictor


class WeightQuery(serializers.Serializer):
    weight = serializers.ChoiceField(choices=list(results.WEIGHTS), default="trimmed")


class IndicatorQuery(WeightQuery):
    group = serializers.ChoiceField(choices=list(results.INDICATORS), required=False)


class OutcomeQuery(serializers.Serializer):
    outcome = serializers.ChoiceField(choices=list(results.OUTCOMES), default="digital")


class BreakdownQuery(OutcomeQuery):
    by = serializers.ChoiceField(choices=list(results.BREAKDOWNS), default="age")


class FactorQuery(OutcomeQuery, WeightQuery):
    pass


class FairnessQuery(OutcomeQuery):
    model = serializers.ChoiceField(choices=list(results.MODELS), default="xgboost")


class FunctioningSerializer(serializers.Serializer):
    """Washington Group Short Set: 1 no difficulty, 2 some, 3 a lot, 4 cannot do at all."""

    seeing = serializers.IntegerField(min_value=1, max_value=4)
    hearing = serializers.IntegerField(min_value=1, max_value=4)
    walking = serializers.IntegerField(min_value=1, max_value=4)
    remembering = serializers.IntegerField(min_value=1, max_value=4)
    self_care = serializers.IntegerField(min_value=1, max_value=4)
    communicating = serializers.IntegerField(min_value=1, max_value=4)


class PersonSerializer(serializers.Serializer):
    functioning = FunctioningSerializer()
    age = serializers.IntegerField(min_value=18, max_value=110)
    gender = serializers.ChoiceField(choices=["Female", "Male"])
    education = serializers.ChoiceField(choices=["None", "Primary", "Secondary", "Tertiary"])
    wealth_quintile = serializers.ChoiceField(choices=["Q1", "Q2", "Q3", "Q4", "Q5"], help_text="Q1 is the poorest fifth.")
    marital_status = serializers.ChoiceField(choices=["Single", "Married", "Divorced/separated", "Widowed"])
    livelihood = serializers.ChoiceField(choices=["Agriculture", "Employed", "Casual", "Own business", "Dependent", "Other"])
    residence = serializers.ChoiceField(choices=["Rural", "Urban"])
    county = serializers.IntegerField(min_value=1, max_value=47, help_text="County code, see /api/options/.")
    distance_to_service_point = serializers.ChoiceField(choices=["<1km", "1-3km", "3-5km", ">5km", "Unknown"], default="Unknown")
    has_id_card = serializers.BooleanField()
    financial_literacy = serializers.IntegerField(min_value=0, max_value=3, help_text="Number of literacy questions answered correctly.")
    area_weak_network_share = serializers.FloatField(min_value=0, max_value=1, required=False, allow_null=True,
                                                     help_text="Share of neighbours reporting weak coverage. The county average is used if omitted.")


class BatchSerializer(serializers.Serializer):
    people = PersonSerializer(many=True, allow_empty=False, max_length=100)


def options():
    fields = PersonSerializer().fields
    choices = {n: list(f.choices) for n, f in fields.items() if isinstance(f, serializers.ChoiceField)}
    return {**choices, "county": get_predictor().meta["counties"],
            "functioning": {"1": "No difficulty", "2": "Some difficulty", "3": "A lot of difficulty", "4": "Cannot do at all"}}
