from rest_framework import serializers

from apps.menu.models import MenuItem
from apps.warehouse.models import Ingredient

from .models import RecipeItem, StockReservation


class RecipeItemSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source="ingredient.name", read_only=True)
    ingredient_unit = serializers.CharField(source="ingredient.unit", read_only=True)
    menu_item_name = serializers.CharField(source="menu_item.name", read_only=True)
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    purchase_price = serializers.DecimalField(source="ingredient.purchase_price", max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = RecipeItem
        fields = [
            "id", "restaurant", "menu_item", "menu_item_name", "ingredient", "ingredient_name", "ingredient_unit",
            "quantity", "purchase_price", "cost", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "created_at", "updated_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        restaurant = self.context.get("restaurant")
        if restaurant is None and request and getattr(request.user, "restaurant_id", None):
            restaurant = request.user.restaurant
        if self.instance:
            restaurant = self.instance.restaurant
        menu_item = attrs.get("menu_item", getattr(self.instance, "menu_item", None))
        ingredient = attrs.get("ingredient", getattr(self.instance, "ingredient", None))
        if restaurant:
            if menu_item and menu_item.restaurant_id != restaurant.id:
                raise serializers.ValidationError({"menu_item": "Menu item belongs to another restaurant."})
            if ingredient and ingredient.restaurant_id != restaurant.id:
                raise serializers.ValidationError({"ingredient": "Ingredient belongs to another restaurant."})
        qs = RecipeItem.objects.filter(menu_item=menu_item, ingredient=ingredient)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError({"ingredient": "This ingredient is already in the recipe."})
        return attrs


class StockReservationSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source="ingredient.name", read_only=True)

    class Meta:
        model = StockReservation
        fields = ["id", "order", "order_item", "ingredient", "ingredient_name", "quantity", "status", "created_at"]
        read_only_fields = fields
