from django.contrib import admin

from .models import Expense, ExpenseCategory


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "restaurant", "is_active", "created_at"]
    list_filter = ["is_active", "restaurant"]
    search_fields = ["name"]
    autocomplete_fields = ["restaurant"]


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["date", "category", "amount", "description", "created_by", "restaurant"]
    list_filter = ["category", "restaurant", "date"]
    search_fields = ["description", "category__name"]
    date_hierarchy = "date"
    list_select_related = ["category", "created_by", "restaurant"]
    autocomplete_fields = ["category", "created_by", "restaurant"]
    readonly_fields = ["created_at", "updated_at"]
