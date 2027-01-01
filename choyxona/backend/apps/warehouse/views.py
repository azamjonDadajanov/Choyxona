import django_filters
from django.db.models import F, Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.exceptions import BusinessError
from core.mixins import RestaurantScopedMixin
from core.permissions import RolePermission

from . import services
from .models import Ingredient, StockMovement
from .serializers import (
    IngredientSerializer,
    StockAdjustSerializer,
    StockMovementSerializer,
    StockReceiveSerializer,
    StockWriteOffSerializer,
)

ALL_STAFF = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "COOK", "CASHIER", "WAREHOUSE_MANAGER")
WAREHOUSE_WRITERS = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAREHOUSE_MANAGER")


class IngredientFilter(django_filters.FilterSet):
    low_stock = django_filters.BooleanFilter(method="filter_low_stock")
    search = django_filters.CharFilter(method="filter_search")

    class Meta:
        model = Ingredient
        fields = ["unit", "is_active"]

    def filter_low_stock(self, queryset, name, value):
        condition = Q(current_stock__lte=F("min_stock") + F("reserved_stock"))
        return queryset.filter(condition) if value else queryset.exclude(condition)

    def filter_search(self, queryset, name, value):
        return queryset.filter(name__icontains=value)


class IngredientViewSet(RestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = Ingredient.objects.select_related("restaurant").all()
    serializer_class = IngredientSerializer
    allowed_roles = ALL_STAFF
    filterset_class = IngredientFilter
    search_fields = ["name"]
    ordering_fields = ["name", "current_stock", "min_stock", "purchase_price", "updated_at"]
    ordering = ["name"]

    def get_permissions(self):
        if self.action in ("create", "update", "partial_update", "destroy", "receive", "write_off", "adjust"):
            self.allowed_roles = WAREHOUSE_WRITERS
        else:
            self.allowed_roles = ALL_STAFF
        return super().get_permissions()

    @action(detail=False, methods=["get"], url_path="low-stock")
    def low_stock(self, request):
        qs = self.filter_queryset(self.get_queryset()).filter(
            current_stock__lte=F("min_stock") + F("reserved_stock")
        )
        return Response(IngredientSerializer(qs, many=True).data)

    @extend_schema(request=StockReceiveSerializer, responses={201: StockMovementSerializer})
    @action(detail=True, methods=["post"], url_path="receive")
    def receive(self, request, pk=None):
        ingredient = self.get_object()
        serializer = StockReceiveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        movement = services.receive_stock(
            ingredient.pk,
            serializer.validated_data["quantity"],
            serializer.validated_data.get("unit_cost"),
            user=request.user,
            note=serializer.validated_data.get("note", ""),
        )
        return Response(StockMovementSerializer(movement).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=StockWriteOffSerializer, responses={201: StockMovementSerializer})
    @action(detail=True, methods=["post"], url_path="write-off")
    def write_off(self, request, pk=None):
        ingredient = self.get_object()
        serializer = StockWriteOffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        movement = services.write_off_stock(
            ingredient.pk,
            serializer.validated_data["quantity"],
            user=request.user,
            note=serializer.validated_data.get("note", ""),
            movement_type=serializer.validated_data["movement_type"],
        )
        return Response(StockMovementSerializer(movement).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=StockAdjustSerializer, responses={201: StockMovementSerializer})
    @action(detail=True, methods=["post"], url_path="adjust")
    def adjust(self, request, pk=None):
        ingredient = self.get_object()
        serializer = StockAdjustSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        movement = services.adjust_stock(
            ingredient.pk,
            serializer.validated_data["new_stock"],
            user=request.user,
            note=serializer.validated_data.get("note", ""),
        )
        return Response(StockMovementSerializer(movement).data, status=status.HTTP_201_CREATED)


class StockMovementViewSet(RestaurantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.select_related("ingredient", "created_by", "order").all()
    serializer_class = StockMovementSerializer
    allowed_roles = ALL_STAFF
    filterset_fields = ["ingredient", "movement_type", "order"]
    ordering_fields = ["created_at", "quantity"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        qs = super().get_queryset()
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        return qs
