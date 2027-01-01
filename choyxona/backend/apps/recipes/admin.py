from django.contrib import admin

from .models import RecipeItem, StockReservation


class RecipeItemInline(admin.TabularInline):
    model = RecipeItem
    extra = 0
    autocomplete_fields = ["ingredient"]
    readonly_fields = ["cost_display"]

    @admin.display(description="Cost")
    def cost_display(self, obj):
        return obj.cost if obj.pk else "-"


@admin.register(RecipeItem)
class RecipeItemAdmin(admin.ModelAdmin):
    list_display = ["menu_item", "ingredient", "quantity", "cost", "restaurant"]
    list_filter = ["restaurant", "menu_item__category"]
    search_fields = ["menu_item__name", "ingredient__name"]
    autocomplete_fields = ["menu_item", "ingredient", "restaurant"]
    list_select_related = ["menu_item", "ingredient", "restaurant"]


@admin.register(StockReservation)
class StockReservationAdmin(admin.ModelAdmin):
    list_display = ["order", "order_item", "ingredient", "quantity", "status", "created_at"]
    list_filter = ["status", "restaurant", "created_at"]
    search_fields = ["ingredient__name", "order__id"]
    list_select_related = ["order", "order_item", "ingredient", "restaurant"]
    readonly_fields = ["restaurant", "order", "order_item", "ingredient", "quantity", "status", "created_at", "updated_at"]
    autocomplete_fields = ["restaurant"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
