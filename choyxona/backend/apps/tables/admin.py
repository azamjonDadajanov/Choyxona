from django.contrib import admin

from .models import Table


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ["number", "restaurant", "table_type", "capacity", "status", "is_active"]
    list_filter = ["table_type", "status", "is_active", "restaurant"]
    search_fields = ["number", "description"]
    list_editable = ["status", "is_active"]
    autocomplete_fields = ["restaurant"]
    list_select_related = ["restaurant"]
