from decimal import Decimal

from rest_framework import serializers

from apps.orders.models import Order

from .models import Payment, Refund


class PaymentSerializer(serializers.ModelSerializer):
    method_display = serializers.CharField(source="get_method_display", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    refunded_amount = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    refundable_amount = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    order_total = serializers.DecimalField(source="order.total_amount", max_digits=14, decimal_places=2, read_only=True)
    order_paid_amount = serializers.DecimalField(source="order.paid_amount", max_digits=14, decimal_places=2, read_only=True)
    customer_name = serializers.CharField(source="order.customer_name", read_only=True)
    refunds = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id", "restaurant", "order", "order_total", "order_paid_amount", "customer_name", "amount",
            "method", "method_display", "note", "created_by", "created_by_name", "refunded_amount",
            "refundable_amount", "refunds", "created_at",
        ]
        read_only_fields = fields

    def get_refunds(self, obj):
        return [
            {
                "id": r.id,
                "amount": r.amount,
                "reason": r.reason,
                "created_at": r.created_at,
            }
            for r in obj.refunds.all()
        ]


class PaymentCreateSerializer(serializers.Serializer):
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.all())
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    method = serializers.ChoiceField(choices=Payment.Method.choices, default=Payment.Method.CASH)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class RefundSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    payment_method = serializers.CharField(source="payment.get_method_display", read_only=True)
    order_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Refund
        fields = [
            "id", "restaurant", "payment", "payment_method", "order", "order_id", "amount", "reason",
            "created_by", "created_by_name", "created_at",
        ]
        read_only_fields = fields


class RefundCreateSerializer(serializers.Serializer):
    payment = serializers.PrimaryKeyRelatedField(queryset=Payment.objects.all())
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    reason = serializers.CharField(max_length=255)
