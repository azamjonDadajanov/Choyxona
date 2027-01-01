from rest_framework import serializers

from .models import Expense, ExpenseCategory


class ExpenseCategorySerializer(serializers.ModelSerializer):
    expense_count = serializers.SerializerMethodField()

    class Meta:
        model = ExpenseCategory
        fields = ["id", "restaurant", "name", "is_active", "expense_count", "created_at"]
        read_only_fields = ["id", "restaurant", "created_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def get_expense_count(self, obj):
        return obj.expenses.count()

    def validate(self, attrs):
        restaurant = self.context.get("restaurant")
        if restaurant is None and self.instance:
            restaurant = self.instance.restaurant
        name = attrs.get("name", getattr(self.instance, "name", None))
        if restaurant and name:
            qs = ExpenseCategory.objects.filter(restaurant=restaurant, name__iexact=name)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError({"name": "This category already exists."})
        return attrs


class ExpenseSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default=None)
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Expense
        fields = [
            "id", "restaurant", "category", "category_name", "amount", "date", "description",
            "created_by", "created_by_name", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "restaurant", "created_by", "created_at", "updated_at"]
        extra_kwargs = {"restaurant": {"required": False}}

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        return value

    def validate(self, attrs):
        restaurant = self.context.get("restaurant")
        if restaurant is None and self.instance:
            restaurant = self.instance.restaurant
        category = attrs.get("category", getattr(self.instance, "category", None))
        if restaurant and category and category.restaurant_id != restaurant.id:
            raise serializers.ValidationError({"category": "Category belongs to another restaurant."})
        return attrs
