from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from core.exceptions import BusinessError
from core.mixins import RestaurantScopedMixin

from . import services
from .models import Payment, Refund
from .serializers import PaymentCreateSerializer, PaymentSerializer, RefundCreateSerializer, RefundSerializer

PAYMENT_ROLES = ("SUPER_ADMIN", "OWNER", "MANAGER", "CASHIER")


class PaymentViewSet(RestaurantScopedMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Payment.objects.select_related("order", "created_by", "restaurant").prefetch_related("refunds")
    serializer_class = PaymentSerializer
    allowed_roles = PAYMENT_ROLES
    filterset_fields = ["order", "method"]
    ordering_fields = ["created_at", "amount"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if params.get("date_from"):
            qs = qs.filter(created_at__date__gte=params["date_from"])
        if params.get("date_to"):
            qs = qs.filter(created_at__date__lte=params["date_to"])
        return qs

    @extend_schema(request=PaymentCreateSerializer, responses={201: PaymentSerializer})
    def create(self, request, *args, **kwargs):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.validated_data["order"]
        user = request.user
        if not user.is_superuser and order.restaurant_id != getattr(user, "restaurant_id", None):
            raise BusinessError("Order not found.")
        payment = services.add_payment(
            order.pk,
            serializer.validated_data["amount"],
            serializer.validated_data["method"],
            user,
            serializer.validated_data.get("note", ""),
        )
        payment = self.get_queryset().get(pk=payment.pk)
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class RefundViewSet(RestaurantScopedMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Refund.objects.select_related("payment", "order", "created_by", "restaurant").prefetch_related("payment__refunds")
    serializer_class = RefundSerializer
    allowed_roles = PAYMENT_ROLES
    filterset_fields = ["payment", "order"]
    ordering = ["-created_at"]

    @extend_schema(request=RefundCreateSerializer, responses={201: RefundSerializer})
    def create(self, request, *args, **kwargs):
        serializer = RefundCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = serializer.validated_data["payment"]
        user = request.user
        if not user.is_superuser and payment.restaurant_id != getattr(user, "restaurant_id", None):
            raise BusinessError("Payment not found.")
        refund = services.refund_payment(
            payment.pk, serializer.validated_data["amount"], serializer.validated_data["reason"], user
        )
        refund = self.get_queryset().get(pk=refund.pk)
        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)
