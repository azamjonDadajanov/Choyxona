from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.exceptions import BusinessError
from core.mixins import resolve_restaurant

from . import services
from .models import Order
from .serializers import (
    OrderCreateSerializer,
    OrderItemInputSerializer,
    OrderSerializer,
    OrderTransitionSerializer,
    SetOrderItemsSerializer,
)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "put", "delete", "head", "options"]
    search_fields = ["customer_name", "customer_phone", "comment"]
    ordering_fields = ["created_at", "total_amount", "status"]

    def get_queryset(self):
        qs = (
            Order.objects.select_related("restaurant", "table", "customer", "waiter", "created_by")
            .prefetch_related("items", "status_history__changed_by")
            .all()
        )
        user = self.request.user
        if user.is_superuser:
            requested = self.request.query_params.get("restaurant")
            if requested:
                qs = qs.filter(restaurant_id=requested)
        elif user.is_staff_role and getattr(user, "restaurant_id", None):
            qs = qs.filter(restaurant_id=user.restaurant_id)
        else:
            qs = qs.filter(customer=user)

        params = self.request.query_params
        if params.get("status"):
            statuses = [s.strip() for s in params["status"].split(",") if s.strip()]
            qs = qs.filter(status__in=statuses)
        if params.get("order_type"):
            qs = qs.filter(order_type=params["order_type"])
        if params.get("table"):
            qs = qs.filter(table_id=params["table"])
        if params.get("waiter"):
            qs = qs.filter(waiter_id=params["waiter"])
        if params.get("date_from"):
            qs = qs.filter(created_at__date__gte=params["date_from"])
        if params.get("date_to"):
            qs = qs.filter(created_at__date__lte=params["date_to"])
        if params.get("active") == "true":
            qs = qs.filter(status__in=Order.ACTIVE_STATUSES)
        if params.get("payment_status") == "UNPAID":
            qs = qs.filter(paid_amount__lte=0, total_amount__gt=0)
        elif params.get("payment_status") == "PARTIAL":
            qs = qs.filter(paid_amount__gt=0, paid_amount__lt=F_total())
        elif params.get("payment_status") == "PAID":
            qs = qs.filter(Q(paid_amount__gte=F_total()) | Q(total_amount__lte=0))
        return qs

    @extend_schema(request=OrderCreateSerializer, responses={201: OrderSerializer})
    def create(self, request, *args, **kwargs):
        user = request.user
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        is_staff = user.is_staff_role or user.is_superuser
        restaurant = getattr(user, "restaurant", None) if is_staff else resolve_restaurant(request)
        if restaurant is None:
            restaurant = serializer.validated_data.get("table").restaurant if data.get("table") else None
        if restaurant is None:
            raise BusinessError("No restaurant is configured.")
        if data.get("table") and data["table"].restaurant_id != restaurant.id:
            raise BusinessError("Table belongs to another restaurant.")
        if is_staff and data.get("waiter") and data["waiter"].restaurant_id not in (None, restaurant.id):
            raise BusinessError("Waiter belongs to another restaurant.")

        order, created = services.create_order(
            restaurant=restaurant,
            actor=user,
            items=data["items"],
            order_type=data["order_type"],
            table=data.get("table"),
            waiter=data.get("waiter") if is_staff else None,
            customer=None if is_staff else user,
            customer_name=data.get("customer_name") or ("" if is_staff else user.full_name),
            customer_phone=data.get("customer_phone") or ("" if is_staff else user.phone),
            comment=data.get("comment", ""),
            scheduled_at=data.get("scheduled_at"),
            idempotency_key=data.get("idempotency_key", ""),
            is_staff_order=is_staff,
        )
        order = self.get_queryset().get(pk=order.pk)
        return Response(
            OrderSerializer(order, context={"request": request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    @extend_schema(request=OrderTransitionSerializer, responses={200: OrderSerializer})
    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        order = self.get_object()
        serializer = OrderTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.transition_order(
            order.pk,
            serializer.validated_data["action"],
            request.user,
            serializer.validated_data.get("reason", ""),
        )
        order = self.get_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context={"request": request}).data)

    @extend_schema(request=SetOrderItemsSerializer, responses={200: OrderSerializer})
    @action(detail=True, methods=["put"], url_path="items")
    def set_items(self, request, pk=None):
        order = self.get_object()
        if not (request.user.is_superuser or (request.user.is_staff_role and request.user.restaurant_id == order.restaurant_id)):
            return Response({"detail": "Only staff can change order items."}, status=status.HTTP_403_FORBIDDEN)
        serializer = SetOrderItemsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.set_order_items(order.pk, serializer.validated_data["items"], request.user)
        order = self.get_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context={"request": request}).data)

    @extend_schema(request=OrderItemInputSerializer, responses={200: OrderSerializer})
    @action(detail=True, methods=["post"], url_path="add-item")
    def add_item(self, request, pk=None):
        order = self.get_object()
        if not (request.user.is_superuser or (request.user.is_staff_role and request.user.restaurant_id == order.restaurant_id)):
            return Response({"detail": "Only staff can change order items."}, status=status.HTTP_403_FORBIDDEN)
        serializer = OrderItemInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.add_order_item(order.pk, serializer.validated_data, request.user)
        order = self.get_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context={"request": request}).data)

    @action(detail=True, methods=["delete"], url_path=r"items/(?P<item_id>[^/.]+)")
    def remove_item(self, request, pk=None, item_id=None):
        order = self.get_object()
        if not (request.user.is_superuser or (request.user.is_staff_role and request.user.restaurant_id == order.restaurant_id)):
            return Response({"detail": "Only staff can change order items."}, status=status.HTTP_403_FORBIDDEN)
        services.remove_order_item(order.pk, int(item_id), request.user)
        order = self.get_queryset().get(pk=order.pk)
        return Response(OrderSerializer(order, context={"request": request}).data)

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        order = self.get_object()
        return Response(services.build_receipt(order))


def F_total():
    from django.db.models import F

    return F("total_amount")
