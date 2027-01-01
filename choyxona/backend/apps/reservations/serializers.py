from rest_framework import serializers

from apps.tables.models import Table

from .models import Reservation
from .services import create_reservation


class ReservationSerializer(serializers.ModelSerializer):
    table_number = serializers.CharField(source="table.number", read_only=True)
    table_type = serializers.CharField(source="table.table_type", read_only=True)
    table_capacity = serializers.IntegerField(source="table.capacity", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True, default=None)

    class Meta:
        model = Reservation
        fields = [
            "id", "restaurant", "user", "user_email", "table", "table_number", "table_type", "table_capacity",
            "customer_name", "customer_phone", "guests", "date", "start_time", "end_time", "status",
            "status_display", "note", "status_reason", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "user", "status", "status_reason", "created_at", "updated_at"]
        extra_kwargs = {"restaurant": {"required": False}}


class ReservationCreateSerializer(serializers.Serializer):
    table = serializers.PrimaryKeyRelatedField(queryset=Table.objects.filter(is_active=True))
    customer_name = serializers.CharField(max_length=150)
    customer_phone = serializers.CharField(max_length=32)
    guests = serializers.IntegerField(min_value=1, max_value=100)
    date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate_customer_phone(self, value):
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) < 7:
            raise serializers.ValidationError("Enter a valid phone number.")
        return value.strip()

    def create(self, validated_data):
        ctx = self.context
        return create_reservation(
            ctx["restaurant"],
            actor=ctx.get("actor"),
            is_staff=ctx.get("is_staff", False),
            user=ctx.get("user"),
            **validated_data,
        )
