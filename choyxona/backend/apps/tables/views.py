from datetime import date as date_cls, time as time_cls

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.reservations.models import Reservation
from core.audit import log_action
from core.mixins import PublicRestaurantScopedMixin
from core.permissions import RolePermission

from .models import Table
from .serializers import TableSerializer

TABLE_MANAGERS = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER")


def parse_time(value):
    try:
        return time_cls.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError({"detail": "Time must use HH:MM or HH:MM:SS format."})


class TableViewSet(PublicRestaurantScopedMixin, viewsets.ModelViewSet):
    queryset = Table.objects.select_related("restaurant").all()
    serializer_class = TableSerializer
    filterset_fields = ["table_type", "status", "is_active"]
    ordering_fields = ["number", "capacity"]
    ordering = ["number"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        self.allowed_roles = TABLE_MANAGERS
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
        log_action(self.request.user, "delete", instance, details={"number": instance.number}, request=self.request)
        instance.delete()

    @action(detail=False, methods=["get"], url_path="available")
    def available(self, request):
        """Tables that fit the guest count and have no overlapping active reservation."""
        date_value = request.query_params.get("date") or str(date_cls.today())
        try:
            day = date_cls.fromisoformat(date_value)
        except ValueError:
            raise ValidationError({"date": "Use YYYY-MM-DD format."})
        start = parse_time(request.query_params.get("start_time"))
        end = parse_time(request.query_params.get("end_time"))
        if end <= start:
            raise ValidationError({"end_time": "End time must be after start time."})
        try:
            guests = int(request.query_params.get("guests", 1))
        except ValueError:
            raise ValidationError({"guests": "Guests must be a number."})
        qs = self.get_queryset().filter(is_active=True).exclude(status=Table.Status.INACTIVE)
        qs = qs.filter(capacity__gte=guests)
        overlapping = Reservation.objects.filter(
            table__in=qs,
            date=day,
            status__in=[Reservation.Status.PENDING, Reservation.Status.CONFIRMED],
            start_time__lt=end,
            end_time__gt=start,
        ).values_list("table_id", flat=True)
        qs = qs.exclude(id__in=overlapping)
        return Response(TableSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"], url_path="set-status")
    def set_status(self, request, pk=None):
        if not (request.user.is_superuser or request.user.role in ("OWNER", "MANAGER", "WAITER")):
            return Response({"detail": "You cannot change table status."}, status=403)
        table = self.get_object()
        new_status = request.data.get("status")
        if new_status not in dict(Table.Status.choices):
            raise ValidationError({"status": "Invalid status."})
        if new_status == Table.Status.OCCUPIED:
            from core.exceptions import BusinessError

            raise BusinessError("Tables become occupied when an order is accepted.")
        table.status = new_status
        table.save(update_fields=["status", "updated_at"])
        log_action(request.user, "table_status", table, details={"status": new_status}, request=request)
        return Response(TableSerializer(table).data)
