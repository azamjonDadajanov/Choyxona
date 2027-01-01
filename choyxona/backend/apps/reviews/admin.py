from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "rating", "menu_item", "restaurant", "status", "has_reply", "created_at"]
    list_filter = ["status", "rating", "restaurant", "created_at"]
    search_fields = ["user__email", "comment", "menu_item__name"]
    list_select_related = ["user", "menu_item", "restaurant", "order"]
    autocomplete_fields = ["user", "menu_item", "order", "restaurant", "replied_by"]
    readonly_fields = ["replied_at", "created_at", "updated_at"]
    actions = ["approve_reviews", "reject_reviews"]

    @admin.display(boolean=True, description="Reply")
    def has_reply(self, obj):
        return bool(obj.admin_reply)

    @admin.action(description="Approve selected reviews")
    def approve_reviews(self, request, queryset):
        from .services import recompute_menu_item_rating, set_review_status

        for review in queryset:
            set_review_status(review.pk, Review.Status.APPROVED, request.user)

    @admin.action(description="Reject selected reviews")
    def reject_reviews(self, request, queryset):
        from .services import set_review_status

        for review in queryset:
            set_review_status(review.pk, Review.Status.REJECTED, request.user)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        from .services import recompute_menu_item_rating

        recompute_menu_item_rating(obj.menu_item)
