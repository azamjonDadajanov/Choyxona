from rest_framework import serializers

from apps.tables.models import Table
from apps.users.models import User

from .models import Order, OrderItem, OrderStatusHistory
from .services import build_receipt, get_available_actions


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "menu_item", "name", "unit_price", "quantity", "comment", "line_total"]
        read_only_fields = fields


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.full_name", read_only=True, default=None)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "from_status", "to_status", "changed_by", "changed_by_name", "note", "created_at"]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    payment_status = serializers.CharField(read_only=True)
    remaining_amount = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    order_type_display = serializers.CharField(source="get_order_type_display", read_only=True)
    table_number = serializers.CharField(source="table.number", read_only=True, default=None)
    waiter_name = serializers.CharField(source="waiter.full_name", read_only=True, default=None)
    waiter_id = serializers.IntegerField(source="waiter.id", read_only=True, default=None)
    customer_email = serializers.EmailField(source="customer.email", read_only=True, default=None)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    available_actions = serializers.SerializerMethodField()
    can_edit_items = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id", "restaurant", "customer", "customer_email", "created_by", "created_by_name", "order_type",
            "order_type_display", "status", "status_display", "table", "table_number", "waiter", "waiter_id",
            "waiter_name", "customer_name", "customer_phone", "comment", "scheduled_at", "subtotal",
            "service_fee", "total_amount", "paid_amount", "remaining_amount", "payment_status", "status_reason",
            "idempotency_key", "items", "status_history", "available_actions", "can_edit_items",
            "created_at", "updated_at", "accepted_at", "completed_at",
        ]
        read_only_fields = fields

    def get_available_actions(self, obj):
        request = self.context.get("request")
        return get_available_actions(obj, request.user if request else None)

    def get_can_edit_items(self, obj):
        request = self.context.get("request")
        if not request:
            return False
        user = request.user
        if user.is_superuser or (user.is_staff_role and user.restaurant_id == obj.restaurant_id):
            return obj.status in (Order.Status.NEW, Order.Status.ACCEPTED)
        return False


class OrderItemInputSerializer(serializers.Serializer):
    menu_item = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, max_value=50)
    comment = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class OrderCreateSerializer(serializers.Serializer):
    order_type = serializers.ChoiceField(choices=Order.Type.choices, default=Order.Type.TAKEAWAY)
    table = serializers.PrimaryKeyRelatedField(queryset=Table.objects.filter(is_active=True), required=False, allow_null=True)
    waiter = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(is_active=True), required=False, allow_null=True)
    customer_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    customer_phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    comment = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    scheduled_at = serializers.DateTimeField(required=False, allow_null=True)
    idempotency_key = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    items = OrderItemInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Add at least one item to the order.")
        return value

    def validate_customer_phone(self, value):
        if value:
            digits = "".join(ch for ch in value if ch.isdigit())
            if len(digits) < 7:
                raise serializers.ValidationError("Enter a valid phone number.")
        return value


class OrderTransitionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["accept", "reject", "prepare", "ready", "serve", "complete", "cancel"])
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class SetOrderItemsSerializer(serializers.Serializer):
    items = OrderItemInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Add at least one item to the order.")
        return value


class ReceiptSerializer(serializers.Serializer):
    """Read-only receipt shape (see OrderService.build_receipt)."""
