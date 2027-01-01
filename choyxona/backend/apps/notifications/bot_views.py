"""API endpoints used by the Telegram bot.

The bot authenticates with a shared service key (X-Bot-Token) and identifies the
Telegram user with X-Telegram-Id. All business rules stay in the same services
as the REST API, so the bot never duplicates them.
"""
import secrets

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied


class BotAuthError(APIException):
    status_code = 401
    default_detail = "Invalid or missing bot credentials."
    default_code = "bot_auth_error"
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.menu.models import Category, MenuItem
from apps.orders import services as order_services
from apps.orders.models import Order
from apps.orders.serializers import OrderCreateSerializer, OrderSerializer
from apps.reports import services as report_services
from apps.reservations import services as reservation_services
from apps.reservations.models import Reservation
from apps.reservations.serializers import ReservationCreateSerializer, ReservationSerializer
from apps.restaurants.models import Restaurant
from apps.reviews import services as review_services
from apps.reviews.serializers import ReviewCreateSerializer, ReviewSerializer
from apps.tables.models import Table
from apps.users.models import User
from apps.warehouse.models import Ingredient
from core.exceptions import BusinessError

ADMIN_ORDER_ROLES = (
    User.Role.SUPER_ADMIN,
    User.Role.OWNER,
    User.Role.MANAGER,
    User.Role.WAITER,
    User.Role.CASHIER,
)
ADMIN_RESERVATION_ROLES = (
    User.Role.SUPER_ADMIN,
    User.Role.OWNER,
    User.Role.MANAGER,
    User.Role.WAITER,
    User.Role.CASHIER,
)
MANAGEMENT_ROLES = (User.Role.SUPER_ADMIN, User.Role.OWNER, User.Role.MANAGER)


class BotAPIView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]
    authentication_classes = []

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        expected = getattr(settings, "BOT_API_KEY", "")
        provided = request.headers.get("X-Bot-Token", "")
        if not expected or not provided or not secrets.compare_digest(expected, provided):
            raise BotAuthError("Invalid bot token.")

    def get_telegram_user(self, request):
        telegram_id = request.headers.get("X-Telegram-Id")
        if not telegram_id:
            raise BotAuthError("X-Telegram-Id header is required.")
        try:
            telegram_id = int(telegram_id)
        except ValueError:
            raise BotAuthError("X-Telegram-Id header is invalid.")
        user = User.objects.select_related("restaurant").filter(telegram_id=telegram_id, is_active=True).first()
        if user is None:
            raise BusinessError("Telegram account is not linked. Use /link <code> first.")
        return user

    def default_restaurant(self, user):
        if getattr(user, "restaurant_id", None):
            return user.restaurant
        restaurant = Restaurant.objects.filter(is_active=True).order_by("id").first()
        if restaurant is None:
            raise BusinessError("No restaurant is configured.")
        return restaurant

    def require_admin(self, user, roles):
        if user.is_superuser or user.role == User.Role.SUPER_ADMIN:
            return self.default_restaurant(user)
        if user.role not in roles:
            raise PermissionDenied("You do not have permission for this action.")
        if getattr(user, "restaurant_id", None) is None:
            raise BusinessError("Your account is not assigned to a restaurant.")
        return user.restaurant


def user_payload(user):
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "role_display": user.get_role_display(),
        "language": user.language,
        "restaurant": user.restaurant.name if user.restaurant_id else None,
    }


class LinkAccountView(BotAPIView):
    def post(self, request):
        code = str(request.data.get("code", "")).strip().upper()
        telegram_id = request.data.get("telegram_id")
        username = str(request.data.get("username", "") or "")[:64]
        try:
            telegram_id = int(telegram_id)
        except (TypeError, ValueError):
            raise BusinessError("telegram_id is required.")
        if not code:
            raise BusinessError("Link code is required.")
        user = User.objects.filter(telegram_link_code__iexact=code).first()
        if user is None or not user.telegram_link_expires or user.telegram_link_expires < timezone.now():
            raise BusinessError("The link code is invalid or expired. Request a new code in your profile.")
        other = User.objects.filter(telegram_id=telegram_id).exclude(pk=user.pk).first()
        if other is not None:
            raise BusinessError("This Telegram account is already linked to another user.")
        user.telegram_id = telegram_id
        user.telegram_username = username
        user.telegram_link_code = ""
        user.telegram_link_expires = None
        user.save(update_fields=["telegram_id", "telegram_username", "telegram_link_code", "telegram_link_expires"])
        return Response({"detail": "Telegram account linked.", "user": user_payload(user)})


class MeView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        return Response({"user": user_payload(user)})


class RestaurantInfoView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.default_restaurant(user)
        return Response(
            {
                "id": restaurant.id,
                "name": restaurant.name,
                "description": restaurant.description,
                "address": restaurant.address,
                "phone": restaurant.phone,
                "email": restaurant.email,
                "currency": restaurant.currency,
                "working_hours": {
                    "open": restaurant.working_hours_open.strftime("%H:%M"),
                    "close": restaurant.working_hours_close.strftime("%H:%M"),
                },
                "is_open_now": restaurant.is_open_now(),
            }
        )


class MenuView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.default_restaurant(user)
        categories = Category.objects.filter(restaurant=restaurant, is_active=True).prefetch_related("items")
        data = []
        for category in categories:
            items = [
                {
                    "id": item.id,
                    "name": item.name,
                    "name_ru": item.name_ru,
                    "description": item.description,
                    "price": str(item.price),
                    "prep_time_minutes": item.prep_time_minutes,
                    "rating_avg": str(item.rating_avg),
                }
                for item in category.items.all()
                if item.is_available
            ]
            if items:
                data.append({"id": category.id, "name": category.name, "name_ru": category.name_ru, "items": items})
        return Response({"categories": data, "currency": restaurant.currency})


class BotOrderListView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        orders = (
            Order.objects.filter(customer=user)
            .prefetch_related("items")
            .select_related("table")[:10]
        )
        return Response(
            {
                "orders": [
                    {
                        "id": o.id,
                        "status": o.status,
                        "status_display": o.get_status_display(),
                        "order_type": o.order_type,
                        "total_amount": str(o.total_amount),
                        "paid_amount": str(o.paid_amount),
                        "payment_status": o.payment_status,
                        "created_at": o.created_at.isoformat(),
                        "items": [f"{i.quantity}x {i.name}" for i in o.items.all()],
                    }
                    for o in orders
                ]
            }
        )

    def post(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.default_restaurant(user)
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        table = data.get("table")
        if table is not None and table.restaurant_id != restaurant.id:
            raise BusinessError("Table not found.")
        order, _created = order_services.create_order(
            restaurant=restaurant,
            actor=user,
            items=data["items"],
            order_type=data["order_type"],
            table=table,
            customer=user,
            customer_name=data.get("customer_name") or user.full_name,
            customer_phone=data.get("customer_phone") or user.phone,
            comment=data.get("comment", ""),
            scheduled_at=data.get("scheduled_at"),
            idempotency_key=data.get("idempotency_key", ""),
            is_staff_order=False,
        )
        order = Order.objects.prefetch_related("items").get(pk=order.pk)
        return Response(
            {
                "id": order.id,
                "status": order.status,
                "total_amount": str(order.total_amount),
                "items": [f"{i.quantity}x {i.name}" for i in order.items.all()],
            },
            status=status.HTTP_201_CREATED,
        )


class BotOrderDetailView(BotAPIView):
    def get(self, request, pk):
        user = self.get_telegram_user(request)
        order = Order.objects.prefetch_related("items").filter(customer=user, pk=pk).first()
        if order is None:
            raise BusinessError("Order not found.")
        return Response(
            {
                "id": order.id,
                "status": order.status,
                "status_display": order.get_status_display(),
                "order_type_display": order.get_order_type_display(),
                "total_amount": str(order.total_amount),
                "paid_amount": str(order.paid_amount),
                "remaining_amount": str(order.remaining_amount),
                "payment_status": order.payment_status,
                "comment": order.comment,
                "status_reason": order.status_reason,
                "created_at": order.created_at.isoformat(),
                "items": [
                    {"name": i.name, "quantity": i.quantity, "unit_price": str(i.unit_price), "line_total": str(i.line_total)}
                    for i in order.items.all()
                ],
            }
        )


class BotOrderCancelView(BotAPIView):
    def post(self, request, pk):
        user = self.get_telegram_user(request)
        order = Order.objects.filter(customer=user, pk=pk).first()
        if order is None:
            raise BusinessError("Order not found.")
        order = order_services.transition_order(order.pk, "cancel", user, request.data.get("reason", ""))
        return Response({"id": order.id, "status": order.status, "status_display": order.get_status_display()})


class BotReservationListView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        reservations = Reservation.objects.filter(user=user).select_related("table")[:10]
        return Response(
            {
                "reservations": [
                    {
                        "id": r.id,
                        "date": r.date.isoformat(),
                        "start_time": r.start_time.strftime("%H:%M"),
                        "end_time": r.end_time.strftime("%H:%M"),
                        "guests": r.guests,
                        "table": r.table.number,
                        "status": r.status,
                        "status_display": r.get_status_display(),
                    }
                    for r in reservations
                ]
            }
        )

    def post(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.default_restaurant(user)
        serializer = ReservationCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        table = serializer.validated_data["table"]
        if table.restaurant_id != restaurant.id:
            raise BusinessError("Table not found.")
        serializer.context.update(
            {"restaurant": restaurant, "actor": user, "is_staff": False, "user": user}
        )
        reservation = serializer.save()
        return Response(ReservationSerializer(reservation).data, status=status.HTTP_201_CREATED)


class BotReservationCancelView(BotAPIView):
    def post(self, request, pk):
        user = self.get_telegram_user(request)
        reservation = Reservation.objects.filter(user=user, pk=pk).first()
        if reservation is None:
            raise BusinessError("Reservation not found.")
        reservation = reservation_services.transition_reservation(
            reservation.pk, "cancel", user, request.data.get("reason", "")
        )
        return Response({"id": reservation.id, "status": reservation.status, "status_display": reservation.get_status_display()})


class BotReviewCreateView(BotAPIView):
    def post(self, request):
        user = self.get_telegram_user(request)
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        review = review_services.create_review(
            user, data["order"], data["rating"], data.get("comment", ""), data.get("menu_item")
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class BotTablesAvailableView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.default_restaurant(user)
        tables = Table.objects.filter(restaurant=restaurant, is_active=True).exclude(status=Table.Status.INACTIVE)
        try:
            guests = int(request.query_params.get("guests", 0))
        except ValueError:
            guests = 0
        if guests:
            tables = tables.filter(capacity__gte=guests)
        return Response(
            {
                "tables": [
                    {"id": t.id, "number": t.number, "capacity": t.capacity, "table_type": t.table_type}
                    for t in tables.order_by("number")
                ]
            }
        )


class BotAdminOrderListView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, ADMIN_ORDER_ROLES)
        qs = Order.objects.filter(restaurant=restaurant).prefetch_related("items").select_related("table")
        status_filter = request.query_params.get("status")
        if status_filter == "ACTIVE":
            qs = qs.filter(status__in=Order.ACTIVE_STATUSES)
        elif status_filter:
            qs = qs.filter(status__in=status_filter.split(","))
        return Response(
            {
                "orders": [
                    {
                        "id": o.id,
                        "status": o.status,
                        "status_display": o.get_status_display(),
                        "order_type": o.order_type,
                        "order_type_display": o.get_order_type_display(),
                        "customer_name": o.customer_name,
                        "customer_phone": o.customer_phone,
                        "table": o.table.number if o.table_id else None,
                        "total_amount": str(o.total_amount),
                        "created_at": o.created_at.isoformat(),
                        "items": [f"{i.quantity}x {i.name}" for i in o.items.all()],
                        "available_actions": order_services.get_available_actions(o, user),
                    }
                    for o in qs[:15]
                ]
            }
        )


class BotAdminOrderTransitionView(BotAPIView):
    def post(self, request, pk):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, ADMIN_ORDER_ROLES)
        order = Order.objects.filter(restaurant=restaurant, pk=pk).first()
        if order is None:
            raise BusinessError("Order not found.")
        action = request.data.get("action")
        if action not in order_services.ACTION_MAP:
            raise BusinessError("Unknown order action.")
        order = order_services.transition_order(order.pk, action, user, request.data.get("reason", ""))
        order = Order.objects.prefetch_related("items").get(pk=order.pk)
        return Response(
            {
                "id": order.id,
                "status": order.status,
                "status_display": order.get_status_display(),
                "total_amount": str(order.total_amount),
            }
        )


class BotAdminReservationListView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, ADMIN_RESERVATION_ROLES)
        qs = Reservation.objects.filter(restaurant=restaurant).select_related("table")
        status_filter = request.query_params.get("status")
        if status_filter == "ACTIVE":
            qs = qs.filter(status__in=Reservation.ACTIVE_STATUSES)
        elif status_filter:
            qs = qs.filter(status__in=status_filter.split(","))
        return Response(
            {
                "reservations": [
                    {
                        "id": r.id,
                        "customer_name": r.customer_name,
                        "customer_phone": r.customer_phone,
                        "date": r.date.isoformat(),
                        "start_time": r.start_time.strftime("%H:%M"),
                        "end_time": r.end_time.strftime("%H:%M"),
                        "guests": r.guests,
                        "table": r.table.number,
                        "status": r.status,
                        "status_display": r.get_status_display(),
                    }
                    for r in qs[:15]
                ]
            }
        )


class BotAdminReservationTransitionView(BotAPIView):
    def post(self, request, pk):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, ADMIN_RESERVATION_ROLES)
        reservation = Reservation.objects.filter(restaurant=restaurant, pk=pk).first()
        if reservation is None:
            raise BusinessError("Reservation not found.")
        action = request.data.get("action")
        reservation = reservation_services.transition_reservation(
            reservation.pk, action, user, request.data.get("reason", "")
        )
        return Response(
            {"id": reservation.id, "status": reservation.status, "status_display": reservation.get_status_display()}
        )


class BotAdminSummaryView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, MANAGEMENT_ROLES)
        today = timezone.localdate()
        summary = report_services.get_summary(restaurant, today, today)
        low_stock = Ingredient.objects.filter(
            restaurant=restaurant, is_active=True, current_stock__lte=models_F_min()
        ).count()
        return Response(
            {
                "date": today.isoformat(),
                "currency": restaurant.currency,
                "revenue_net": str(summary["revenue"]["net"]),
                "refunds": str(summary["revenue"]["refunds"]),
                "orders_total": summary["orders"]["total"],
                "orders_completed": summary["orders"]["completed"],
                "orders_active": summary["orders"]["active"],
                "reservations_today": summary["reservations"]["total"],
                "pending_reservations": Reservation.objects.filter(
                    restaurant=restaurant, status=Reservation.Status.PENDING
                ).count(),
                "low_stock_count": low_stock,
                "top_items": [
                    {"name": row["name"], "quantity": row["quantity"]} for row in summary["top_items"][:3]
                ],
            }
        )


class BotAdminLowStockView(BotAPIView):
    def get(self, request):
        user = self.get_telegram_user(request)
        restaurant = self.require_admin(user, MANAGEMENT_ROLES)
        qs = Ingredient.objects.filter(
            restaurant=restaurant, is_active=True, current_stock__lte=models_F_min()
        ).order_by("name")
        return Response(
            {
                "items": [
                    {
                        "id": i.id,
                        "name": i.name,
                        "available": str(i.available_stock),
                        "min_stock": str(i.min_stock),
                        "unit": i.unit,
                    }
                    for i in qs[:20]
                ]
            }
        )


def models_F_min():
    from django.db.models import F

    return F("min_stock") + F("reserved_stock")
