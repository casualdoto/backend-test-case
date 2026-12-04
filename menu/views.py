from django.db.models import Exists, OuterRef, Prefetch
from rest_framework.generics import ListAPIView
from rest_framework.renderers import JSONRenderer

from .models import Food, FoodCategory
from .serializers import FoodListSerializer


class FoodListView(ListAPIView):
    serializer_class = FoodListSerializer
    renderer_classes = (JSONRenderer,)
    pagination_class = None

    def get_queryset(self):
        published_foods = Food.objects.filter(is_publish=True).order_by("pk")
        foods_with_additional = published_foods.prefetch_related(
            Prefetch(
                "additional",
                queryset=published_foods,
                to_attr="published_additional",
            )
        )

        return FoodCategory.objects.filter(
            Exists(published_foods.filter(category_id=OuterRef("pk")))
        ).prefetch_related(
            Prefetch("food", queryset=foods_with_additional, to_attr="published_foods")
        )
