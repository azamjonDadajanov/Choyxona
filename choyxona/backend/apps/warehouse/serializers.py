from decimal import Decimal

from rest_framework import serializers

from .models import Ingredient, StockMovement


class IngredientSerializer(serializers.ModelSerializer):
    available_stock = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    stock_value = serializers.DecimalField(max_digits=16, decimal_places=2, read_only=True)
    unit_display = serializers.CharField(source="get_unit_display", read_only=True)

    class Meta:
        model = Ingredient
        fields = [
            "id", "restaurant", "name", "unit", "unit_display", "current_stock", "reserved_stock",
            "available_stock", "min_stock", "purchase_price", "stock_value", "is_active", "is_low_stock",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "current_stock", "reserved_stock", "created_at", "updated_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name is required.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        restaurant = self.context.get("restaurant")
        if restaurant is None and request and self.instance:
            restaurant = self.instance.restaurant
        name = attrs.get("name", getattr(self.instance, "name", None))
        if restaurant and name:
            qs = Ingredient.objects.filter(restaurant=restaurant, name__iexact=name)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"name": "An ingredient with this name already exists."})
        return attrs


class StockMovementSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source="ingredient.name", read_only=True)
    ingredient_unit = serializers.CharField(source="ingredient.unit", read_only=True)
    movement_type_display = serializers.CharField(source="get_movement_type_display", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    order_number = serializers.IntegerField(source="order_id", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id", "ingredient", "ingredient_name", "ingredient_unit", "movement_type", "movement_type_display",
            "quantity", "stock_after", "unit_cost", "note", "order", "order_number", "created_by",
            "created_by_name", "created_at",
        ]
        read_only_fields = fields


class StockReceiveSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    unit_cost = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"), required=False, allow_null=True)
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class StockWriteOffSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    movement_type = serializers.ChoiceField(choices=["OUT", "WASTE"], default="OUT")
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class StockAdjustSerializer(serializers.Serializer):
    new_stock = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0"))
    note = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
