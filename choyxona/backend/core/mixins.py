from django.db.models import Q
from rest_framework.permissions import IsAuthenticated

from .audit import log_action
from .permissions import RolePermission

STAFF_ROLES = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "COOK", "CASHIER", "WAREHOUSE_MANAGER")


def restaurant_for(user, requested=None):
    """Return the restaurant a user operates in. Super admins may pick any via query param."""
    if getattr(user, "is_superuser", False):
        return requested
    return getattr(user, "restaurant", None)


class RestaurantScopedMixin:
    """Scope querysets and creations to the current user's restaurant.

    Super admins see all restaurants; they must pass `restaurant` in query/payload to narrow.
    """

    permission_classes = [IsAuthenticated, RolePermission]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser:
            requested = self.request.query_params.get("restaurant")
            if requested:
                qs = qs.filter(restaurant_id=requested)
            return qs
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None:
            return qs.none()
        return qs.filter(restaurant=restaurant)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["restaurant"] = getattr(self.request.user, "restaurant", None)
        return ctx

    def perform_create(self, serializer):
        user = self.request.user
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None and user.is_superuser:
            restaurant = serializer.validated_data.get("restaurant")
            if restaurant is None:
                from apps.restaurants.models import Restaurant

                restaurant = Restaurant.objects.order_by("id").first()
        if restaurant is not None and "restaurant" not in serializer.validated_data:
            serializer.save(restaurant=restaurant)
        else:
            serializer.save()
        log_action(user, "create", serializer.instance, request=self.request)

    def perform_update(self, serializer):
        serializer.save()
        log_action(self.request.user, "update", serializer.instance, request=self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", instance, details={"repr": str(instance)}, request=self.request)
        instance.delete()


def resolve_restaurant(request):
    """Restaurant used for public read endpoints (unauthenticated visitors)."""
    from apps.restaurants.models import Restaurant

    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and not user.is_superuser and getattr(user, "restaurant_id", None):
        return user.restaurant
    requested = request.query_params.get("restaurant") if hasattr(request, "query_params") else None
    qs = Restaurant.objects.filter(is_active=True)
    if requested:
        found = qs.filter(pk=requested).first()
        if found:
            return found
    return qs.order_by("id").first()


class PublicRestaurantScopedMixin:
    """Public read access scoped to one restaurant, staff write access scoped to their restaurant."""

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = getattr(self.request, "user", None)
        restaurant = getattr(user, "restaurant", None) if user is not None and user.is_authenticated else None
        if restaurant is None:
            restaurant = resolve_restaurant(self.request)
        ctx["restaurant"] = restaurant
        return ctx

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_authenticated:
            if user.is_superuser:
                requested = self.request.query_params.get("restaurant")
                return qs.filter(restaurant_id=requested) if requested else qs
            if getattr(user, "restaurant_id", None):
                return qs.filter(restaurant_id=user.restaurant_id)
            return qs.none()
        restaurant = resolve_restaurant(self.request)
        if restaurant is None:
            return qs.none()
        return qs.filter(restaurant=restaurant)
