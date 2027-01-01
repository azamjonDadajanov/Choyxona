from rest_framework import serializers

from apps.recipes.models import RecipeItem

from .models import Category, MenuItem


class CategorySerializer(serializers.ModelSerializer):
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id", "restaurant", "name", "name_ru", "description", "image_url", "sort_order", "is_active",
            "item_count", "created_at",
        ]
        read_only_fields = ["id", "restaurant", "created_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def get_item_count(self, obj):
        return obj.items.count()

    def validate(self, attrs):
        request = self.context.get("request")
        restaurant = self.context.get("restaurant") or getattr(request.user, "restaurant", None) if request else None
        if restaurant is None and self.instance:
            restaurant = self.instance.restaurant
        name = attrs.get("name", getattr(self.instance, "name", None))
        if restaurant and name:
            qs = Category.objects.filter(restaurant=restaurant, name__iexact=name)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"name": "A category with this name already exists."})
        return attrs


class MenuItemRecipeSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(source="ingredient.name", read_only=True)
    ingredient_unit = serializers.CharField(source="ingredient.unit", read_only=True)
    cost = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = RecipeItem
        fields = ["id", "ingredient", "ingredient_name", "ingredient_unit", "quantity", "cost"]


class MenuItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_name_ru = serializers.CharField(source="category.name_ru", read_only=True)
    image_src = serializers.SerializerMethodField()
    recipe_cost = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    margin = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    recipe = MenuItemRecipeSerializer(source="recipe_items", many=True, read_only=True)

    class Meta:
        model = MenuItem
        fields = [
            "id", "restaurant", "category", "category_name", "category_name_ru", "name", "name_ru",
            "description", "description_ru", "price", "image", "image_url", "image_src",
            "prep_time_minutes", "is_available", "is_featured", "rating_avg", "rating_count",
            "recipe_cost", "margin", "recipe", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "rating_avg", "rating_count", "created_at", "updated_at"]
        extra_kwargs = {"image": {"write_only": True, "required": False}, "restaurant": {"required": False}}

    def get_image_src(self, obj):
        url = obj.image_src
        request = self.context.get("request")
        if url and url.startswith("/") and request:
            return request.build_absolute_uri(url)
        return url

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        restaurant = self.context.get("restaurant")
        if restaurant is None and request and self.instance:
            restaurant = self.instance.restaurant
        category = attrs.get("category", getattr(self.instance, "category", None))
        if category and restaurant and category.restaurant_id != restaurant.id:
            raise serializers.ValidationError({"category": "Category belongs to another restaurant."})
        name = attrs.get("name", getattr(self.instance, "name", None))
        if restaurant and name:
            qs = MenuItem.objects.filter(restaurant=restaurant, name__iexact=name)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"name": "A menu item with this name already exists."})
        return attrs
