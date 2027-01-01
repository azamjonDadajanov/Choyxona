from rest_framework import serializers

from .models import Table


class TableSerializer(serializers.ModelSerializer):
    table_type_display = serializers.CharField(source="get_table_type_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Table
        fields = [
            "id", "restaurant", "number", "capacity", "table_type", "table_type_display", "status",
            "status_display", "description", "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "created_at", "updated_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def validate_capacity(self, value):
        if value < 1 or value > 100:
            raise serializers.ValidationError("Capacity must be between 1 and 100.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        restaurant = self.context.get("restaurant")
        if restaurant is None and request and self.instance:
            restaurant = self.instance.restaurant
        number = attrs.get("number", getattr(self.instance, "number", None))
        if restaurant and number:
            qs = Table.objects.filter(restaurant=restaurant, number=number)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"number": "A table with this number already exists."})
        return attrs
