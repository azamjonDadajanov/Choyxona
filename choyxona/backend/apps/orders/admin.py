from django.contrib import admin

from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["line_total"]
    autocomplete_fields = ["menu_item"]


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ["from_status", "to_status", "changed_by", "note", "created_at"]
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "restaurant", "order_type", "status", "table", "waiter", "customer_name", "total_amount", "paid_amount", "payment_status_display", "created_at"]
    list_filter = ["status", "order_type", "restaurant", "created_at", "table__table_type"]
    search_fields = ["id", "customer_name", "customer_phone", "customer__email"]
    date_hierarchy = "created_at"
    list_select_related = ["restaurant", "table", "waiter", "customer"]
    autocomplete_fields = ["restaurant", "table", "waiter", "customer"]
    readonly_fields = ["subtotal", "service_fee", "total_amount", "paid_amount", "created_at", "updated_at", "accepted_at", "completed_at", "created_by"]
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    fieldsets = (
        ("Order", {"fields": ("restaurant", "customer", "created_by", "order_type", "status", "status_reason", "comment")}),
        ("Service", {"fields": ("table", "waiter", "scheduled_at", "customer_name", "customer_phone")}),
        ("Totals", {"fields": ("subtotal", "service_fee", "total_amount", "paid_amount")}),
        ("Timestamps", {"fields": ("created_at", "updated_at", "accepted_at", "completed_at")}),
    )

    @admin.display(description="Payment")
    def payment_status_display(self, obj):
        return obj.payment_status


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ["order", "name", "unit_price", "quantity", "line_total", "comment"]
    search_fields = ["name", "order__id"]
    list_select_related = ["order", "menu_item"]
    readonly_fields = ["line_total"]
    autocomplete_fields = ["menu_item", "order"]


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ["order", "from_status", "to_status", "changed_by", "note", "created_at"]
    list_filter = ["to_status", "created_at"]
    search_fields = ["order__id", "note"]
    list_select_related = ["order", "changed_by"]
    readonly_fields = ["order", "from_status", "to_status", "changed_by", "note", "created_at"]

    def has_add_permission(self, request):
        return False
