from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_action
from core.mixins import RestaurantScopedMixin
from core.permissions import RolePermission

from .models import Restaurant
from .serializers import RestaurantSerializer


class CurrentRestaurantView(APIView):
    """Public restaurant profile. Staff with a restaurant get their own; others get the first active one."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated(), RolePermission()]

    allowed_roles = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "COOK", "CASHIER", "WAREHOUSE_MANAGER")

    def get_object(self):
        user = self.request.user
        if user.is_authenticated and getattr(user, "restaurant_id", None):
            return Restaurant.objects.get(pk=user.restaurant_id)
        restaurant = Restaurant.objects.filter(is_active=True).order_by("id").first()
        if restaurant is None:
            from rest_framework.exceptions import NotFound

            raise NotFound("No restaurant is configured.")
        return restaurant

    def get(self, request):
        return Response(RestaurantSerializer(self.get_object(), context={"request": request}).data)

    def patch(self, request):
        if not (request.user.is_superuser or request.user.role in ("OWNER", "MANAGER")):
            return Response({"detail": "You cannot change restaurant settings."}, status=status.HTTP_403_FORBIDDEN)
        instance = self.get_object()
        serializer = RestaurantSerializer(instance, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, "update_settings", instance, request=request)
        return Response(serializer.data)

    def put(self, request):
        return self.patch(request)


class RestaurantViewSet(RestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    allowed_roles = ("SUPER_ADMIN",)
    search_fields = ["name", "address", "phone"]
    filterset_fields = ["is_active"]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Restaurant.objects.all()
        if getattr(user, "restaurant_id", None):
            return Restaurant.objects.filter(pk=user.restaurant_id)
        return Restaurant.objects.none()
