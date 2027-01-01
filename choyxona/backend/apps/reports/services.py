from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.expenses.models import Expense
from apps.orders.models import Order, OrderItem
from apps.payments.models import Payment, Refund
from apps.reservations.models import Reservation
from apps.reviews.models import Review
from apps.tables.models import Table
from apps.users.models import User
from apps.warehouse.models import Ingredient, StockMovement

ZERO = Decimal("0.00")


def parse_date(value, default):
    if not value:
        return default
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        from rest_framework.exceptions import ValidationError

        raise ValidationError({"date": "Use YYYY-MM-DD format."})


def resolve_range(period=None, date_from=None, date_to=None):
    today = timezone.localdate()
    if date_from or date_to:
        start = parse_date(date_from, today)
        end = parse_date(date_to, start)
        if end < start:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"date_to": "End date must be on or after start date."})
        return start, end
    if period == "weekly":
        start = today - timedelta(days=today.weekday())
        return start, today
    if period == "monthly":
        return today.replace(day=1), today
    if period == "yearly":
        return today.replace(month=1, day=1), today
    return today, today


def _sum(qs, field="amount"):
    return qs.aggregate(total=Sum(field))["total"] or ZERO


def get_summary(restaurant, date_from, date_to):
    base = {"restaurant": restaurant}
    payments = Payment.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
    refunds = Refund.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
    gross_revenue = _sum(payments)
    refund_total = _sum(refunds)
    net_revenue = gross_revenue - refund_total

    orders = Order.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
    completed = orders.filter(status=Order.Status.COMPLETED)
    expenses = Expense.objects.filter(restaurant=restaurant, date__range=(date_from, date_to))
    expense_total = _sum(expenses)
    consumption = StockMovement.objects.filter(
        restaurant=restaurant,
        movement_type__in=[StockMovement.Type.ORDER_DEDUCT, StockMovement.Type.OUT, StockMovement.Type.WASTE],
        created_at__date__range=(date_from, date_to),
    ).annotate(cost_value=F("quantity") * F("ingredient__purchase_price"))
    estimated_cogs = consumption.aggregate(total=Sum("cost_value"))["total"] or ZERO

    reservations = Reservation.objects.filter(restaurant=restaurant, date__range=(date_from, date_to))
    reservation_status = {row["status"]: row["count"] for row in reservations.values("status").annotate(count=Count("id"))}
    order_status = {row["status"]: row["count"] for row in orders.values("status").annotate(count=Count("id"))}

    top_items = (
        OrderItem.objects.filter(
            order__restaurant=restaurant,
            order__status=Order.Status.COMPLETED,
            order__completed_at__date__range=(date_from, date_to),
        )
        .values("menu_item_id", "name")
        .annotate(quantity=Sum("quantity"), revenue=Sum("line_total"))
        .order_by("-quantity")[:10]
    )

    consumption_rows = (
        consumption.values("ingredient__name", "ingredient__unit", "movement_type")
        .annotate(quantity=Sum("quantity"), cost=Sum("cost_value"))
        .order_by("-cost")
    )

    payment_methods = list(payments.values("method").annotate(total=Sum("amount")).order_by("-total"))
    order_types = list(orders.values("order_type").annotate(count=Count("id"), total=Sum("total_amount")))
    reviews = Review.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
    review_stats = reviews.aggregate(avg=Sum("rating"), count=Count("id")) if reviews.exists() else {"avg": None, "count": 0}

    return {
        "period": {"date_from": date_from, "date_to": date_to},
        "currency": restaurant.currency,
        "revenue": {
            "gross": gross_revenue,
            "refunds": refund_total,
            "net": net_revenue,
            "payments_count": payments.count(),
        },
        "expenses": {"total": expense_total, "count": expenses.count()},
        "estimated_cogs": estimated_cogs.quantize(Decimal("0.01")),
        "estimated_profit": (net_revenue - expense_total).quantize(Decimal("0.01")),
        "orders": {
            "total": orders.count(),
            "completed": completed.count(),
            "active": orders.filter(status__in=Order.ACTIVE_STATUSES).count(),
            "cancelled": orders.filter(status__in=[Order.Status.CANCELLED, Order.Status.REJECTED]).count(),
            "completed_total": _sum(completed, "total_amount"),
            "average_check": (_sum(completed, "total_amount") / completed.count()).quantize(Decimal("0.01")) if completed.count() else ZERO,
            "by_status": order_status,
            "by_type": order_types,
        },
        "reservations": {
            "total": reservations.count(),
            "by_status": reservation_status,
        },
        "top_items": [
            {
                "menu_item": row["menu_item_id"],
                "name": row["name"],
                "quantity": row["quantity"],
                "revenue": row["revenue"],
            }
            for row in top_items
        ],
        "stock_consumption": [
            {
                "ingredient": row["ingredient__name"],
                "unit": row["ingredient__unit"],
                "movement_type": row["movement_type"],
                "quantity": row["quantity"],
                "cost": (row["cost"] or ZERO).quantize(Decimal("0.01")),
            }
            for row in consumption_rows[:30]
        ],
        "payment_methods": payment_methods,
        "reviews": {"count": review_stats["count"] or 0, "average": round((review_stats["avg"] or 0) / review_stats["count"], 2) if review_stats["count"] else 0},
    }


def get_revenue_series(restaurant, date_from, date_to):
    days = (date_to - date_from).days + 1
    payments = (
        Payment.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Sum("amount"))
    )
    payment_map = {row["day"]: row["total"] for row in payments}
    refunds = (
        Refund.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Sum("amount"))
    )
    refund_map = {row["day"]: row["total"] for row in refunds}
    order_rows = (
        Order.objects.filter(restaurant=restaurant, created_at__date__range=(date_from, date_to))
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(count=Count("id"))
    )
    order_map = {row["day"]: row["count"] for row in order_rows}
    expense_rows = (
        Expense.objects.filter(restaurant=restaurant, date__range=(date_from, date_to))
        .values("date")
        .annotate(total=Sum("amount"))
    )
    expense_map = {row["date"]: row["total"] for row in expense_rows}

    series = []
    # Keep the chart readable: aggregate by month when the range is longer than 92 days.
    if days > 92:
        months = {}
        for day, total in payment_map.items():
            key = day.strftime("%Y-%m")
            months.setdefault(key, ZERO)
            months[key] += total
        for day, total in refund_map.items():
            key = day.strftime("%Y-%m")
            months.setdefault(key, ZERO)
            months[key] -= total
        for key in sorted(months):
            series.append({"date": key, "revenue": months[key], "orders": None, "expenses": None})
        return series

    current = date_from
    while current <= date_to:
        revenue = (payment_map.get(current, ZERO) or ZERO) - (refund_map.get(current, ZERO) or ZERO)
        series.append(
            {
                "date": current.isoformat(),
                "revenue": revenue,
                "orders": order_map.get(current, 0),
                "expenses": expense_map.get(current, ZERO) or ZERO,
            }
        )
        current += timedelta(days=1)
    return series


def get_dashboard(restaurant):
    today = timezone.localdate()
    today_summary = get_summary(restaurant, today, today)
    week_start = today - timedelta(days=6)
    series = get_revenue_series(restaurant, week_start, today)
    month_start = today.replace(day=1)
    month_summary = get_summary(restaurant, month_start, today)
    recent_orders = (
        Order.objects.filter(restaurant=restaurant)
        .select_related("table", "customer", "waiter")
        .order_by("-created_at")[:6]
    )
    upcoming_reservations = (
        Reservation.objects.filter(
            restaurant=restaurant, date__gte=today, status__in=Reservation.ACTIVE_STATUSES
        )
        .select_related("table")
        .order_by("date", "start_time")[:5]
    )
    low_stock = Ingredient.objects.filter(
        restaurant=restaurant, is_active=True, current_stock__lte=F("min_stock") + F("reserved_stock")
    )
    return {
        "currency": restaurant.currency,
        "today": today_summary,
        "month": {
            "revenue": month_summary["revenue"]["net"],
            "orders": month_summary["orders"]["total"],
            "profit": month_summary["estimated_profit"],
        },
        "active_orders": Order.objects.filter(restaurant=restaurant, status__in=Order.ACTIVE_STATUSES).count(),
        "new_orders": Order.objects.filter(restaurant=restaurant, status=Order.Status.NEW).count(),
        "tables": {
            "total": Table.objects.filter(restaurant=restaurant, is_active=True).count(),
            "occupied": Table.objects.filter(restaurant=restaurant, is_active=True, status=Table.Status.OCCUPIED).count(),
        },
        "pending_reservations": Reservation.objects.filter(
            restaurant=restaurant, status=Reservation.Status.PENDING
        ).count(),
        "pending_reviews": Review.objects.filter(restaurant=restaurant, status=Review.Status.PENDING).count(),
        "low_stock_count": low_stock.count(),
        "low_stock_items": [
            {"id": i.id, "name": i.name, "available": i.available_stock, "unit": i.unit, "min_stock": i.min_stock}
            for i in low_stock.order_by("name")[:5]
        ],
        "staff_count": User.objects.filter(restaurant=restaurant, is_active=True).exclude(role=User.Role.CUSTOMER).count(),
        "revenue_series": series,
        "orders_by_status": today_summary["orders"]["by_status"],
        "top_items": month_summary["top_items"][:5],
        "recent_orders": [
            {
                "id": o.id,
                "status": o.status,
                "status_display": o.get_status_display(),
                "order_type": o.order_type,
                "order_type_display": o.get_order_type_display(),
                "customer_name": o.customer_name,
                "table": o.table.number if o.table_id else None,
                "total_amount": o.total_amount,
                "created_at": o.created_at,
            }
            for o in recent_orders
        ],
        "upcoming_reservations": [
            {
                "id": r.id,
                "customer_name": r.customer_name,
                "guests": r.guests,
                "date": r.date,
                "start_time": r.start_time,
                "end_time": r.end_time,
                "status": r.status,
                "table": r.table.number,
            }
            for r in upcoming_reservations
        ],
    }
