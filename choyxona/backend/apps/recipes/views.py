from django.db.models import Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.mixins import RestaurantScopedMixin

from .models import RecipeItem, StockReservation
from .serializers import RecipeItemSerializer, StockReservationSerializer

ALL_STAFF = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "COOK", "CASHIER", "WAREHOUSE_MANAGER")
RECIPE_WRITERS = ("SUPER_ADMIN", "OWNER", "MANAGER")


class RecipeItemViewSet(RestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = RecipeItem.objects.select_related("menu_item", "ingredient", "restaurant").all()
    serializer_class = RecipeItemSerializer
    allowed_roles = ALL_STAFF
    filterset_fields = ["menu_item", "ingredient"]
    ordering_fields = ["id", "created_at"]
    ordering = ["id"]

    def get_permissions(self):
        self.allowed_roles = RECIPE_WRITERS if self.action in ("create", "update", "partial_update", "destroy") else ALL_STAFF
        return super().get_permissions()

    @action(detail=False, methods=["get"], url_path="cost-summary")
    def cost_summary(self, request):
        menu_item = request.query_params.get("menu_item")
        qs = self.get_queryset()
        if menu_item:
            qs = qs.filter(menu_item_id=menu_item)
        total = sum((item.cost for item in qs), start=0)
        return Response({"menu_item": menu_item, "total_cost": str(total)})


class StockReservationViewSet(RestaurantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = StockReservation.objects.select_related("ingredient", "order", "order_item").all()
    serializer_class = StockReservationSerializer
    allowed_roles = ALL_STAFF
    filterset_fields = ["order", "status", "ingredient"]
    ordering = ["-created_at"]
