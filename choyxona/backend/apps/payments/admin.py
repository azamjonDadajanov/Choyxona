from django.contrib import admin

from .models import Payment, Refund


class RefundInline(admin.TabularInline):
    model = Refund
    extra = 0
    readonly_fields = ["amount", "reason", "created_by", "created_at"]
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ["id", "order", "amount", "method", "restaurant", "created_by", "created_at"]
    list_filter = ["method", "restaurant", "created_at"]
    search_fields = ["order__id", "note"]
    date_hierarchy = "created_at"
    list_select_related = ["order", "restaurant", "created_by"]
    autocomplete_fields = ["order", "restaurant"]
    readonly_fields = ["restaurant", "order", "amount", "method", "note", "created_by", "created_at"]
    inlines = [RefundInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ["id", "payment", "order", "amount", "reason", "created_by", "created_at"]
    list_filter = ["restaurant", "created_at"]
    search_fields = ["reason", "order__id"]
    list_select_related = ["payment", "order", "created_by", "restaurant"]
    autocomplete_fields = ["payment", "order", "restaurant"]
    readonly_fields = ["restaurant", "payment", "order", "amount", "reason", "created_by", "created_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
