from django.contrib import admin

from apps.recipes.models import RecipeItem

from .models import Category, MenuItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "restaurant", "sort_order", "is_active", "item_count"]
    list_filter = ["is_active", "restaurant"]
    search_fields = ["name", "name_ru"]
    list_editable = ["sort_order", "is_active"]
    autocomplete_fields = ["restaurant"]
    list_select_related = ["restaurant"]

    @admin.display(description="Items")
    def item_count(self, obj):
        return obj.items.count()


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ["name", "restaurant", "category", "price", "prep_time_minutes", "is_available", "is_featured", "rating_avg", "rating_count"]
    list_filter = ["is_available", "is_featured", "category", "restaurant"]
    search_fields = ["name", "name_ru", "description"]
    list_editable = ["price", "is_available", "is_featured"]
    autocomplete_fields = ["restaurant", "category"]
    list_select_related = ["restaurant", "category"]
    readonly_fields = ["rating_avg", "rating_count", "recipe_cost_display", "margin_display", "created_at", "updated_at"]
    fieldsets = (
        (None, {"fields": ("restaurant", "category", "name", "name_ru", "price")}),
        ("Descriptions", {"fields": ("description", "description_ru")}),
        ("Media", {"fields": ("image", "image_url")}),
        ("Availability", {"fields": ("prep_time_minutes", "is_available", "is_featured")}),
        ("Calculated", {"fields": ("rating_avg", "rating_count", "recipe_cost_display", "margin_display")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Recipe cost")
    def recipe_cost_display(self, obj):
        return obj.recipe_cost if obj.pk else "-"

    @admin.display(description="Margin")
    def margin_display(self, obj):
        return obj.margin if obj.pk else "-"
