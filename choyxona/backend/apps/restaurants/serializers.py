from rest_framework import serializers

from .models import Restaurant


class RestaurantSerializer(serializers.ModelSerializer):
    logo_image = serializers.SerializerMethodField()
    is_open_now = serializers.BooleanField(read_only=True)
    working_hours = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = [
            "id", "name", "logo", "logo_url", "logo_image", "description", "address", "phone", "email",
            "working_hours_open", "working_hours_close", "working_days", "is_active", "currency",
            "service_fee_percent", "settings", "is_open_now", "working_hours", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"logo": {"write_only": True, "required": False}}

    def get_logo_image(self, obj):
        request = self.context.get("request")
        url = obj.logo_image
        if url and request and url.startswith("/"):
            return request.build_absolute_uri(url)
        return url

    def get_working_hours(self, obj):
        return {
            "open": obj.working_hours_open.strftime("%H:%M"),
            "close": obj.working_hours_close.strftime("%H:%M"),
            "days": obj.working_days or [0, 1, 2, 3, 4, 5, 6],
        }

    def validate_working_days(self, value):
        if value in (None, ""):
            return []
        if not isinstance(value, list) or any(not isinstance(d, int) or d < 0 or d > 6 for d in value):
            raise serializers.ValidationError("Working days must be a list of numbers from 0 to 6.")
        return sorted(set(value))
