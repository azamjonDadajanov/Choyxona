from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import log_action
from core.exceptions import BusinessError
from core.mixins import resolve_restaurant
from core.permissions import RolePermission

from . import services

from core.models import AuditLog
from .serializers import AuditLogSerializer

ALL_STAFF = ("SUPER_ADMIN", "OWNER", "MANAGER", "WAITER", "COOK", "CASHIER", "WAREHOUSE_MANAGER")
REPORT_ROLES = ("SUPER_ADMIN", "OWNER", "MANAGER", "CASHIER")


class RestaurantView(APIView):
    permission_classes = []

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not (request.user and request.user.is_authenticated):
            from rest_framework.exceptions import NotAuthenticated

            raise NotAuthenticated()

    def get_restaurant(self, request):
        user = request.user
        restaurant = getattr(user, "restaurant", None)
        if restaurant is None and user.is_superuser:
            restaurant = resolve_restaurant(request)
        if restaurant is None:
            raise BusinessError("No restaurant is associated with your account.")
        return restaurant


class DashboardView(RestaurantView):
    allowed_roles = ALL_STAFF

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        return [IsAuthenticated(), RolePermission()]

    def get(self, request):
        return Response(services.get_dashboard(self.get_restaurant(request)))


class SummaryView(RestaurantView):
    allowed_roles = REPORT_ROLES

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        return [IsAuthenticated(), RolePermission()]

    @extend_schema(
        parameters=[
            OpenApiParameter("period", str, enum=["daily", "weekly", "monthly", "yearly"]),
            OpenApiParameter("date_from", str),
            OpenApiParameter("date_to", str),
        ]
    )
    def get(self, request):
        restaurant = self.get_restaurant(request)
        params = request.query_params
        date_from, date_to = services.resolve_range(
            params.get("period"), params.get("date_from"), params.get("date_to")
        )
        summary = services.get_summary(restaurant, date_from, date_to)
        summary["revenue_series"] = services.get_revenue_series(restaurant, date_from, date_to)
        return Response(summary)


class ExportView(RestaurantView):
    allowed_roles = ("SUPER_ADMIN", "OWNER", "MANAGER")

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        return [IsAuthenticated(), RolePermission()]

    @extend_schema(parameters=[OpenApiParameter("report", str, enum=["summary", "orders", "expenses", "stock"])])
    def get(self, request):
        restaurant = self.get_restaurant(request)
        params = request.query_params
        report_type = params.get("report", "summary")
        date_from, date_to = services.resolve_range(
            params.get("period"), params.get("date_from"), params.get("date_to")
        )
        summary = services.get_summary(restaurant, date_from, date_to)
        series = services.get_revenue_series(restaurant, date_from, date_to)

        wb = Workbook()
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="14532D", end_color="14532D", fill_type="solid")

        def write_header(ws, headers):
            ws.append(headers)
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill

        ws = wb.active
        ws.title = "Summary"
        write_header(ws, ["Metric", "Value"])
        rows = [
            ("Restaurant", restaurant.name),
            ("Date from", str(date_from)),
            ("Date to", str(date_to)),
            ("Gross revenue", str(summary["revenue"]["gross"])),
            ("Refunds", str(summary["revenue"]["refunds"])),
            ("Net revenue", str(summary["revenue"]["net"])),
            ("Expenses", str(summary["expenses"]["total"])),
            ("Estimated COGS", str(summary["estimated_cogs"])),
            ("Estimated profit", str(summary["estimated_profit"])),
            ("Orders total", summary["orders"]["total"]),
            ("Orders completed", summary["orders"]["completed"]),
            ("Average check", str(summary["orders"]["average_check"])),
            ("Reservations total", summary["reservations"]["total"]),
            ("Currency", restaurant.currency),
        ]
        for row in rows:
            ws.append(row)
        ws.column_dimensions["A"].width = 24
        ws.column_dimensions["B"].width = 28

        ws_revenue = wb.create_sheet("Revenue by day")
        write_header(ws_revenue, ["Date", "Revenue", "Orders", "Expenses"])
        for row in series:
            ws_revenue.append([row["date"], float(row["revenue"]), row["orders"], float(row["expenses"] or 0)])
        ws_revenue.column_dimensions["A"].width = 14

        ws_items = wb.create_sheet("Top items")
        write_header(ws_items, ["Menu item", "Quantity sold", "Revenue"])
        for row in summary["top_items"]:
            ws_items.append([row["name"], row["quantity"], float(row["revenue"])])
        ws_items.column_dimensions["A"].width = 30

        ws_stock = wb.create_sheet("Stock consumption")
        write_header(ws_stock, ["Ingredient", "Unit", "Movement", "Quantity", "Cost"])
        for row in summary["stock_consumption"]:
            ws_stock.append([row["ingredient"], row["unit"], row["movement_type"], float(row["quantity"]), float(row["cost"])])
        ws_stock.column_dimensions["A"].width = 26

        if report_type == "orders":
            ws_orders = wb.create_sheet("Orders")
            from apps.orders.models import Order

            write_header(ws_orders, ["Order", "Created", "Type", "Status", "Customer", "Total", "Paid", "Payment status"])
            orders = Order.objects.filter(
                restaurant=restaurant, created_at__date__range=(date_from, date_to)
            ).select_related("customer")
            for order in orders:
                ws_orders.append(
                    [
                        order.id,
                        timezone.localtime(order.created_at).strftime("%Y-%m-%d %H:%M"),
                        order.get_order_type_display(),
                        order.get_status_display(),
                        order.customer_name,
                        float(order.total_amount),
                        float(order.paid_amount),
                        order.payment_status,
                    ]
                )
            for col, width in zip("ABCDEFGH", [8, 18, 12, 14, 24, 12, 12, 14]):
                ws_orders.column_dimensions[col].width = width

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        filename = f"choyxona-{report_type}-{date_from}-{date_to}.xlsx"
        log_action(request.user, "report_exported", details={"report": report_type, "date_from": str(date_from), "date_to": str(date_to)}, restaurant=restaurant, request=request)
        response = HttpResponse(
            buffer.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = []
    allowed_roles = ("SUPER_ADMIN", "OWNER")
    filterset_fields = ["action", "model_name", "user"]
    search_fields = ["action", "object_id", "model_name"]
    ordering = ["-created_at"]

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated

        self.allowed_roles = ("SUPER_ADMIN", "OWNER")
        return [IsAuthenticated(), RolePermission()]

    def get_queryset(self):
        qs = AuditLog.objects.select_related("user", "restaurant").all()
        user = self.request.user
        if user.is_superuser:
            return qs
        return qs.filter(restaurant_id=getattr(user, "restaurant_id", None))
