from rest_framework import viewsets

from core.mixins import RestaurantScopedMixin

from .models import Expense, ExpenseCategory
from .serializers import ExpenseCategorySerializer, ExpenseSerializer

EXPENSE_ROLES = ("SUPER_ADMIN", "OWNER", "MANAGER")


class ExpenseCategoryViewSet(RestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = ExpenseCategory.objects.select_related("restaurant").all()
    serializer_class = ExpenseCategorySerializer
    allowed_roles = EXPENSE_ROLES
    filterset_fields = ["is_active"]
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]


class ExpenseViewSet(RestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = Expense.objects.select_related("category", "created_by", "restaurant").all()
    serializer_class = ExpenseSerializer
    allowed_roles = EXPENSE_ROLES
    filterset_fields = ["category"]
    search_fields = ["description", "category__name"]
    ordering_fields = ["date", "amount", "created_at"]
    ordering = ["-date", "-id"]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if params.get("date_from"):
            qs = qs.filter(date__gte=params["date_from"])
        if params.get("date_to"):
            qs = qs.filter(date__lte=params["date_to"])
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None and user.is_superuser:
            restaurant = serializer.validated_data.get("category").restaurant
        serializer.save(restaurant=restaurant or serializer.validated_data.get("restaurant"), created_by=user)
        from core.audit import log_action

        log_action(user, "create", serializer.instance, request=self.request)

    def perform_update(self, serializer):
        serializer.save()
        from core.audit import log_action

        log_action(self.request.user, "update", serializer.instance, request=self.request)

    def perform_destroy(self, instance):
        from core.audit import log_action

        log_action(self.request.user, "delete", instance, details={"amount": str(instance.amount)}, request=self.request)
        instance.delete()
