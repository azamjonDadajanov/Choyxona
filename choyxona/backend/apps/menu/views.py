from django.db.models import Count, Prefetch, Q
from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.recipes.models import RecipeItem
from core.audit import log_action
from core.mixins import PublicRestaurantScopedMixin
from core.permissions import RolePermission

from .filters import MenuItemFilter
from .models import Category, MenuItem
from .serializers import CategorySerializer, MenuItemSerializer

MENU_WRITERS = ("SUPER_ADMIN", "OWNER", "MANAGER")


class CategoryViewSet(PublicRestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = Category.objects.select_related("restaurant").annotate(item_count=Count("items"))
    serializer_class = CategorySerializer
    filterset_fields = ["is_active"]
    ordering_fields = ["sort_order", "name", "created_at"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        self.allowed_roles = MENU_WRITERS
        return [IsAuthenticated(), RolePermission()]

    def perform_create(self, serializer):
        user = self.request.user
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None and user.is_superuser:
            from core.mixins import resolve_restaurant

            restaurant = resolve_restaurant(self.request)
        serializer.save(restaurant=restaurant)
        log_action(user, "create", serializer.instance, request=self.request)

    def perform_update(self, serializer):
        serializer.save()
        log_action(self.request.user, "update", serializer.instance, request=self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", instance, details={"name": instance.name}, request=self.request)
        instance.delete()


class MenuItemViewSet(PublicRestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = MenuItem.objects.select_related("restaurant", "category").prefetch_related(
        Prefetch(
            "recipe_items",
            queryset=RecipeItem.objects.select_related("ingredient").order_by("id"),
        )
    )
    serializer_class = MenuItemSerializer
    filterset_class = MenuItemFilter
    search_fields = ["name", "name_ru", "description", "description_ru"]
    ordering_fields = ["price", "rating_avg", "name", "created_at", "prep_time_minutes"]
    ordering = ["name"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        self.allowed_roles = MENU_WRITERS
        return [IsAuthenticated(), RolePermission()]

    def get_queryset(self):
        qs = super().get_queryset()
        if not (self.request.user.is_authenticated and self.request.user.is_staff_role and not self.request.user.is_superuser):
            qs = qs.filter(is_available=True, category__is_active=True)
        if self.action == "list" and self.request.query_params.get("featured") in ("1", "true"):
            qs = qs.filter(is_featured=True)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None and user.is_superuser:
            from core.mixins import resolve_restaurant

            restaurant = resolve_restaurant(self.request)
        serializer.save(restaurant=restaurant)
        log_action(user, "create", serializer.instance, details={"price": str(serializer.instance.price)}, request=self.request)

    def perform_update(self, serializer):
        serializer.save()
        log_action(
            self.request.user, "update", serializer.instance,
            details={"price": str(serializer.instance.price), "is_available": serializer.instance.is_available},
            request=self.request,
        )

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", instance, details={"name": instance.name}, request=self.request)
        instance.delete()
