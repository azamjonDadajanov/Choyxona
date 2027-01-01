from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.mixins import resolve_restaurant
from core.permissions import RolePermission

from .models import Reservation
from .serializers import ReservationCreateSerializer, ReservationSerializer
from .services import transition_reservation

STAFF_ROLES = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "CASHIER")


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["status", "table", "date"]
    search_fields = ["customer_name", "customer_phone"]
    ordering_fields = ["date", "start_time", "created_at"]

    def get_queryset(self):
        qs = Reservation.objects.select_related("table", "restaurant", "user").all()
        user = self.request.user
        if user.is_superuser:
            pass
        elif user.role in STAFF_ROLES and getattr(user, "restaurant_id", None):
            qs = qs.filter(restaurant_id=user.restaurant_id)
        else:
            qs = qs.filter(user=user)
        params = self.request.query_params
        if params.get("date_from"):
            qs = qs.filter(date__gte=params["date_from"])
        if params.get("date_to"):
            qs = qs.filter(date__lte=params["date_to"])
        if params.get("upcoming") == "true":
            from django.utils import timezone

            qs = qs.filter(date__gte=timezone.localdate(), status__in=Reservation.ACTIVE_STATUSES)
        return qs

    def _is_staff(self):
        user = self.request.user
        return user.is_superuser or (user.role in STAFF_ROLES and bool(user.restaurant_id))

    @extend_schema(request=ReservationCreateSerializer, responses={201: ReservationSerializer})
    def create(self, request, *args, **kwargs):
        user = request.user
        is_staff = self._is_staff()
        serializer = ReservationCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        restaurant = getattr(user, "restaurant", None) if is_staff else resolve_restaurant(request)
        table = serializer.validated_data["table"]
        if restaurant is None:
            restaurant = table.restaurant
        if is_staff and table.restaurant_id != restaurant.id:
            return Response({"detail": "Table belongs to another restaurant."}, status=status.HTTP_400_BAD_REQUEST)
        if not is_staff and table.restaurant_id != restaurant.id:
            return Response({"detail": "Table is not available."}, status=status.HTTP_400_BAD_REQUEST)
        serializer.context.update(
            {
                "restaurant": restaurant,
                "actor": user,
                "is_staff": is_staff,
                "user": None if is_staff else user,
            }
        )
        reservation = serializer.save()
        return Response(
            ReservationSerializer(reservation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        reservation = self.get_object()
        serializer = ReservationTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reservation = transition_reservation(
            reservation.pk,
            serializer.validated_data["action"],
            request.user,
            serializer.validated_data.get("reason", ""),
        )
        return Response(ReservationSerializer(reservation).data)


from rest_framework import serializers as drf_serializers  # noqa: E402


class ReservationTransitionSerializer(drf_serializers.Serializer):
    action = drf_serializers.ChoiceField(choices=["confirm", "reject", "cancel", "complete", "no_show"])
    reason = drf_serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
