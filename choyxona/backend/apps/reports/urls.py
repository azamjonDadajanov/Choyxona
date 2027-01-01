from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, DashboardView, ExportView, SummaryView

router = DefaultRouter()
router.register("audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("reports/dashboard/", DashboardView.as_view(), name="reports-dashboard"),
    path("reports/summary/", SummaryView.as_view(), name="reports-summary"),
    path("reports/export/", ExportView.as_view(), name="reports-export"),
    path("", include(router.urls)),
]
