from django.contrib import admin
from django.db.models import F, Q

from .models import Ingredient, StockMovement


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ["name", "restaurant", "unit", "current_stock", "reserved_stock", "available_stock_display", "min_stock", "purchase_price", "is_active"]
    list_filter = ["unit", "is_active", "restaurant"]
    search_fields = ["name"]
    list_editable = ["min_stock", "purchase_price", "is_active"]
    readonly_fields = ["current_stock", "reserved_stock", "created_at", "updated_at"]
    autocomplete_fields = ["restaurant"]
    list_select_related = ["restaurant"]

    @admin.display(description="Available")
    def available_stock_display(self, obj):
        return obj.available_stock

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("restaurant")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ["created_at", "ingredient", "movement_type", "quantity", "stock_after", "order", "created_by"]
    list_filter = ["movement_type", "restaurant", "created_at"]
    search_fields = ["ingredient__name", "note"]
    date_hierarchy = "created_at"
    list_select_related = ["ingredient", "order", "created_by", "restaurant"]
    autocomplete_fields = ["ingredient", "restaurant"]
    readonly_fields = ["restaurant", "ingredient", "movement_type", "quantity", "stock_after", "unit_cost", "order", "created_by", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
